"""Conectar los servicios entre sí. Lo usan el montaje real (assembly.py) y los tests, con un cliente de IA falso."""
from dataclasses import dataclass
from pathlib import Path

from grasp.app.chat import ChatService
from grasp.app.design import DesignService
from grasp.app.describer import FileDescriber
from grasp.app.file_selector import FileSelector
from grasp.app.new_development import NewDevelopmentService
from grasp.app.project import ProjectService
from grasp.app.proposals import ProposalService
from grasp.app.session import Session
from grasp.app.work import WorkService
from grasp.effects.conversation_store import ConversationStore


@dataclass(frozen=True)
class Services:
    store: ConversationStore     # conversaciones guardadas
    session: Session             # el proyecto abierto
    project: ProjectService      # carpeta, mapa y plan
    proposals: ProposalService   # cambios del modo Editar
    chat: ChatService            # preguntas
    design: DesignService        # «Ver diseño» y el editor
    development: NewDevelopmentService  # «Desarrollo nuevo»: en qué parte, «Parte hecha» y el borrador
    work: WorkService            # funcionalidades y reestructuraciones, cada una en su archivo de cambios/


def build_services(client, store: ConversationStore, max_context_tokens: int,
                   describer: FileDescriber | None = None, selector: FileSelector | None = None,
                   snapshots_dir: Path | None = None) -> Services:
    """client: la IA (Ollama, una API o, en los tests, una falsa). max_context_tokens: memoria del modelo si el
    cliente no la dice. describer y selector son opcionales: sin ellos no hay mapa ni elección de archivos."""
    session = Session(snapshots_dir)
    proposals = ProposalService(session, client)
    return Services(store, session, ProjectService(session, describer), proposals,
                    ChatService(session, client, store, proposals, max_context_tokens, selector),
                    DesignService(session), NewDevelopmentService(session, store), WorkService(session))
