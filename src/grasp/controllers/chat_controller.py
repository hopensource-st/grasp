from collections.abc import Iterator
from pathlib import PurePosixPath

from grasp.models.conversation import Conversation, Message, estimate_tokens
from grasp.models.conversation_store import ConversationStore
from grasp.models.llm_client import OllamaClient
from grasp.models.workspace import Workspace, WorkspaceError


class ChatController:
    """Coordina la Vista con los modelos: conversaciones guardadas, carpeta de proyecto y cliente de Ollama."""

    def __init__(self, client: OllamaClient, store: ConversationStore, max_context_tokens: int):
        self.client = client  # se reciben desde fuera: en los tests se cambian por otros
        self.store = store
        # se reserva un cuarto del contexto para que quepa la respuesta del modelo
        self.history_tokens = max_context_tokens * 3 // 4
        # ponytail: una sola carpeta abierta, en memoria; guardarla por conversación si hace falta
        self.workspace: Workspace | None = None

    # --- conversaciones ---

    def list_conversations(self) -> list[dict]:
        return self.store.list()

    def create(self) -> Conversation:
        return self.store.create()

    def get(self, conversation_id: int) -> Conversation | None:
        return self.store.get(conversation_id)

    def delete(self, conversation_id: int) -> bool:
        return self.store.delete(conversation_id)

    def clear(self, conversation_id: int) -> bool:
        return self.store.clear_messages(conversation_id)

    def delete_all(self) -> None:
        self.store.delete_all()

    # --- carpeta de proyecto (solo lectura) ---

    def open_workspace(self, path: str) -> Workspace:
        """Lanza WorkspaceError si la carpeta no existe."""
        self.workspace = Workspace(path)
        return self.workspace

    def close_workspace(self) -> None:
        self.workspace = None

    def _files_message(self, files: list[str]) -> Message:
        """Mensaje con el contenido actual de los archivos elegidos. Lanza WorkspaceError."""
        if self.workspace is None:
            raise WorkspaceError("No hay ninguna carpeta de proyecto abierta.")
        parts = ["Archivos del proyecto del usuario (contenido actual). Úsalos para responder "
                 "y cita el archivo cuando hables de él:"]
        for rel in files:
            lang = PurePosixPath(rel).suffix.lstrip(".")
            parts.append(f"### {rel}\n```{lang}\n{self.workspace.read(rel)}\n```")
        return Message("system", "\n\n".join(parts))

    # --- chat ---

    def send(self, conversation_id: int, text: str, files: list[str] = ()) -> Iterator[str] | None:
        """Devuelve la respuesta trozo a trozo, o None si la conversación no existe."""
        conversation = self.store.get(conversation_id)
        if conversation is None:
            return None
        return self._stream(conversation, text, list(files))

    def _stream(self, conversation: Conversation, text: str, files: list[str]) -> Iterator[str]:
        extra = []
        if files:
            try:
                extra = [self._files_message(files)]
            except WorkspaceError as e:
                yield f"*{e}*"
                return
            if estimate_tokens(extra[0].content) > self.history_tokens * 2 // 3:
                yield ("*Los archivos elegidos son demasiado grandes para la memoria del modelo. "
                       "Quita alguno o sube `GRASP_CONTEXT_TOKENS`.*")
                return

        conversation.add("user", text)
        reply = []
        try:
            for chunk in self.client.stream_chat(conversation.context_window(self.history_tokens, extra)):
                reply.append(chunk)
                yield chunk
        except OSError as e:  # URLError y los errores de Ollama son OSError
            yield f"\n\n*No puedo hablar con Ollama: {e}. ¿Está encendido?*"
            return  # no se guarda nada: así no queda una pregunta sin respuesta
        self.store.add_message(conversation.id, "user", text)
        self.store.add_message(conversation.id, "assistant", "".join(reply))
