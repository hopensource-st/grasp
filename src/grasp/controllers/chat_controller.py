import threading
from collections.abc import Iterator
from pathlib import PurePosixPath

from grasp.models.architecture_map import MAP_FILE, FileDescriber, map_status, read_map, render_map, write_map
from grasp.models.code_edit import EDIT_INSTRUCTIONS, FileChange, apply_changes, parse_edits, plan_changes, undo_changes
from grasp.models.code_structure import analyze, find_violations, source_signature
from grasp.models.conversation import Conversation, Message, estimate_tokens
from grasp.models.conversation_store import ConversationStore
from grasp.models.llm_client import OllamaClient
from grasp.models.project_profile import ProjectProfile, detect_profile
from grasp.models.workspace import Workspace, WorkspaceError


class ChatController:
    """Coordina la Vista con los modelos: conversaciones guardadas, carpeta de proyecto y cliente de Ollama."""

    def __init__(self, client: OllamaClient, store: ConversationStore, max_context_tokens: int,
                 describer: FileDescriber | None = None):
        self.client = client  # se reciben desde fuera: en los tests se cambian por otros
        self.store = store
        self.describer = describer
        # se reserva un cuarto del contexto para que quepa la respuesta del modelo
        self.history_tokens = max_context_tokens * 3 // 4
        # ponytail: una sola carpeta abierta, en memoria; guardarla por conversación si hace falta
        self.workspace: Workspace | None = None
        self.profile: ProjectProfile | None = None
        self._map_lock = threading.Lock()
        self._map_signature: tuple | None = None  # huella del código cuando se generó el mapa
        # ponytail: propuestas y deshacer en memoria; se pierden al cerrar Grasp
        self.proposals: dict[int, tuple[list[FileChange], list[str]]] = {}  # conversación → (cambios, errores)
        self.applied: list[tuple[Workspace, list[FileChange]]] = []         # para Deshacer, del más antiguo al último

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
        profile = detect_profile(path)
        self.workspace = Workspace(path, profile.ignored_dirs, profile.listed_suffixes)
        self.profile = profile
        self._map_signature = None  # al abrir, comprobar si el código cambió mientras Grasp estaba cerrado
        return self.workspace

    def close_workspace(self) -> None:
        self.workspace = None
        self.profile = None

    # --- mapa de arquitectura ---

    def read_map(self) -> str | None:
        return read_map(self.workspace) if self.workspace else None

    def map_status(self) -> str | None:
        return map_status(self.workspace) if self.workspace else None

    def generate_map(self) -> Iterator[str]:
        """Analiza el proyecto, describe cada archivo y escribe ARQUITECTURA.md. Va informando del progreso."""
        workspace = self.workspace  # por si se cambia de carpeta a mitad
        if workspace is None:
            yield "*No hay ninguna carpeta de proyecto abierta.*"
            return
        if not self._map_lock.acquire(blocking=False):  # el botón y la actualización automática no se pisan
            yield "*El mapa ya se está actualizando, espera unos segundos.*"
            return
        try:
            profile = self.profile
            signature = source_signature(workspace, profile)  # antes de leer: si algo cambia durante, se repetirá
            files = analyze(workspace, profile)
            if not files:
                yield f"*No he encontrado archivos de código ({', '.join(profile.source_suffixes)}) en la carpeta.*"
                return
            descriptions = {}
            for i, f in enumerate(files, 1):
                yield f"Describiendo `{f.path}` ({i}/{len(files)})\n"
                try:
                    descriptions[f.path] = self.describer.describe(workspace, f.path)
                except OSError as e:
                    yield f"\n*No puedo hablar con Ollama: {e}*"
                    return
            content = render_map(workspace.root.name, profile, files, descriptions, find_violations(files, profile))
            try:
                write_map(workspace, content)
            except WorkspaceError as e:
                yield f"\n*{e}*"
                return
            if workspace is self.workspace:
                self._map_signature = signature
        finally:
            self._map_lock.release()

    def refresh_map_if_changed(self) -> bool:
        """Si el usuario ya aprobó el mapa y el código ha cambiado, lo regenera. Devuelve True si lo hizo.
        Se llama cada pocos segundos desde un hilo en segundo plano."""
        if self.map_status() != "generated":  # sin permiso (no hay mapa) o escrito a mano: no se toca
            return False
        if source_signature(self.workspace, self.profile) == self._map_signature:
            return False
        for _ in self.generate_map():  # mismo proceso que el botón; solo se describen los archivos cambiados
            pass
        return True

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

    def send(self, conversation_id: int, text: str, files: list[str] = (), edit: bool = False) -> Iterator[str] | None:
        """Devuelve la respuesta trozo a trozo, o None si la conversación no existe.
        Con edit=True (modo Editar), el modelo propone cambios que quedan pendientes de aprobación."""
        conversation = self.store.get(conversation_id)
        if conversation is None:
            return None
        return self._stream(conversation, text, list(files), edit)

    def _stream(self, conversation: Conversation, text: str, files: list[str], edit: bool = False) -> Iterator[str]:
        if not self.client.model:
            yield "*Primero elige un modelo de IA.*"
            return
        if edit and self.workspace is None:
            yield "*Para editar código, primero abre la carpeta del proyecto.*"
            return
        self.proposals.pop(conversation.id, None)  # una propuesta nueva sustituye a la anterior
        extra = []
        if self.workspace and self.profile.tutor_notes:  # p. ej. buenas prácticas de Unity
            extra.append(Message("system", self.profile.tutor_notes))
        project_map = self.read_map()
        if project_map:  # el mapa va siempre: es el resumen de todo el proyecto
            extra.append(Message("system", "Mapa de arquitectura del proyecto del usuario "
                                           "(resumen de todos sus archivos y conexiones):\n\n" + project_map))
            files = [f for f in files if f != MAP_FILE]
        if files:
            try:
                extra.append(self._files_message(files))
            except WorkspaceError as e:
                yield f"*{e}*"
                return
        if edit:  # al final: los modelos pequeños obedecen más a lo último que leen
            extra.append(Message("system", EDIT_INSTRUCTIONS))
        if sum(estimate_tokens(m.content) for m in extra) > self.history_tokens * 2 // 3:
            yield ("*El mapa y los archivos elegidos son demasiado grandes para la memoria del modelo. "
                   "Quita algún archivo o sube `GRASP_CONTEXT_TOKENS`.*")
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
        if edit:
            edits = parse_edits("".join(reply), files[0] if len(files) == 1 else None)
            if edits:
                self.proposals[conversation.id] = plan_changes(self.workspace, edits)

    # --- cambios propuestos (modo Editar): nada se escribe hasta que el usuario aprueba ---

    def get_proposal(self, conversation_id: int) -> dict | None:
        if conversation_id not in self.proposals:
            return None
        changes, errors = self.proposals[conversation_id]
        return {"changes": [{"path": c.path, "new_file": c.old is None, "diff": c.diff()} for c in changes],
                "errors": errors}

    def apply_proposal(self, conversation_id: int) -> list[str]:
        """Aplica los cambios pendientes. Lanza WorkspaceError si no hay o si algún archivo cambió."""
        changes, _ = self.proposals.get(conversation_id, ([], []))
        if not changes:
            raise WorkspaceError("No hay cambios pendientes que aplicar.")
        apply_changes(self.workspace, changes)
        del self.proposals[conversation_id]
        self.applied.append((self.workspace, changes))
        return [c.path for c in changes]

    def reject_proposal(self, conversation_id: int) -> None:
        self.proposals.pop(conversation_id, None)

    def undo_last(self) -> list[str]:
        """Deshace los últimos cambios aplicados. Lanza WorkspaceError si no hay o si se editaron después."""
        if not self.applied:
            raise WorkspaceError("No hay cambios que deshacer.")
        workspace, changes = self.applied[-1]
        undo_changes(workspace, changes)
        self.applied.pop()
        return [c.path for c in changes]
