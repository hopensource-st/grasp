"""Fachada provisional: monta los servicios de app/ y les pasa cada petición de la Vista.

Antes, ChatController lo hacía todo (457 líneas, seis responsabilidades). Ahora cada asunto tiene su servicio:
Session (proyecto abierto), ChatService (preguntas), ProposalService (cambios propuestos) y ProjectService
(mapa y plan). Esta fachada mantiene los mismos métodos para que la Vista y los tests no cambien; desaparecerá
cuando la Vista llame directamente a los servicios (paso «mover cada pieza a su carpeta por rol» de DISEÑO.md).
"""
from collections.abc import Iterator
from pathlib import Path

from grasp.app.chat import ChatService
from grasp.app.project import ProjectService
from grasp.app.proposals import ProposalService
from grasp.app.session import Session
from grasp.models.architecture_map import FileDescriber
from grasp.models.conversation import Conversation
from grasp.models.conversation_store import ConversationStore
from grasp.models.file_selector import FileSelector
from grasp.models.test_runner import TestResult
from grasp.models.workspace import Workspace


class ChatController:
    def __init__(self, client, store: ConversationStore, max_context_tokens: int,
                 describer: FileDescriber | None = None, selector: FileSelector | None = None,
                 snapshots_dir: Path | None = None):
        self.store = store
        self.session = Session(snapshots_dir)
        self.project = ProjectService(self.session, describer)
        self.proposals = ProposalService(self.session, client)
        self.chat = ChatService(self.session, client, store, self.proposals, max_context_tokens, selector)

    # --- estado que consulta la Vista ---

    @property
    def workspace(self) -> Workspace | None:
        return self.session.workspace

    @property
    def profile(self):
        return self.session.profile

    @property
    def usage(self) -> dict[int, dict | None]:
        return self.chat.usage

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

    # --- carpeta de proyecto ---

    def open_workspace(self, path: str) -> Workspace:
        """Lanza WorkspaceError si la carpeta no existe."""
        workspace = self.session.open(path)
        self.project.workspace_opened()
        return workspace

    def close_workspace(self) -> None:
        self.session.close()

    # --- plan, diseño y mapa ---

    def progress(self) -> dict | None:
        return self.project.progress()

    def run_checks(self) -> TestResult | None:
        return self.project.run_checks()

    def complete_step(self) -> dict | None:
        return self.project.complete_step()

    def design_view(self) -> str | None:
        return self.project.design_view()

    def read_map(self) -> str | None:
        return self.session.read_map()

    def map_status(self) -> str | None:
        return self.project.map_status()

    def generate_map(self) -> Iterator[str]:
        return self.project.generate_map()

    def refresh_map_if_changed(self) -> bool:
        return self.project.refresh_map_if_changed()

    # --- chat ---

    def send(self, conversation_id: int, text: str, files: list[str] = (), edit: bool = False,
             auto_files: bool = False, review: bool = False) -> Iterator[str] | None:
        return self.chat.send(conversation_id, text, files, edit, auto_files, review)

    # --- cambios propuestos (modo Editar) ---

    def get_proposal(self, conversation_id: int) -> dict | None:
        return self.proposals.get(conversation_id)

    def proposal_quiz(self, conversation_id: int) -> str:
        # ~1/3 de la memoria del modelo en letras (1 token ≈ 3 letras)
        return self.proposals.quiz(conversation_id, self.chat.context_tokens)

    def apply_proposal(self, conversation_id: int) -> list[str]:
        return self.proposals.apply(conversation_id)

    def reject_proposal(self, conversation_id: int) -> None:
        self.proposals.discard(conversation_id)

    def undo_last(self) -> list[str]:
        return self.proposals.undo_last()
