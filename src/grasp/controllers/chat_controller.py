from collections.abc import Iterator

from grasp.models.conversation import Conversation
from grasp.models.conversation_store import ConversationStore
from grasp.models.llm_client import OllamaClient


class ChatController:
    """Coordina la Vista con los modelos: conversaciones guardadas y el cliente de Ollama."""

    def __init__(self, client: OllamaClient, store: ConversationStore, max_context_tokens: int):
        self.client = client  # se reciben desde fuera: en los tests se cambian por otros
        self.store = store
        # se reserva un cuarto del contexto para que quepa la respuesta del modelo
        self.history_tokens = max_context_tokens * 3 // 4

    def list(self) -> list[dict]:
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

    def send(self, conversation_id: int, text: str) -> Iterator[str] | None:
        """Devuelve la respuesta trozo a trozo, o None si la conversación no existe."""
        conversation = self.store.get(conversation_id)
        if conversation is None:
            return None
        return self._stream(conversation, text)

    def _stream(self, conversation: Conversation, text: str) -> Iterator[str]:
        conversation.add("user", text)
        reply = []
        try:
            for chunk in self.client.stream_chat(conversation.context_window(self.history_tokens)):
                reply.append(chunk)
                yield chunk
        except OSError as e:  # URLError y los errores de Ollama son OSError
            yield f"\n\n*No puedo hablar con Ollama: {e}. ¿Está encendido?*"
            return  # no se guarda nada: así no queda una pregunta sin respuesta
        self.store.add_message(conversation.id, "user", text)
        self.store.add_message(conversation.id, "assistant", "".join(reply))
