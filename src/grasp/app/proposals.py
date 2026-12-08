"""Cambios propuestos en el modo Editar: nada se escribe hasta que la persona aprueba, y todo se puede deshacer."""
from grasp.app.session import Session
from grasp.domain.conversation import Message
from grasp.domain.design import Design
from grasp.domain.documents import DESIGN_FILE, REQUIREMENTS_FILE
from grasp.domain.file_change import FileChange, FileEdit, Replacement
from grasp.effects.code_edit import apply_changes, current_texts, undo_changes
from grasp.effects.project_files import read_sources
from grasp.effects.workspace import Workspace, WorkspaceError
from grasp.logic import change_plan
from grasp.logic.code_checks import check_change
from grasp.logic.naming import naming_problem
from grasp.logic.proposal_checks import classes_without_card, new_violations
from grasp.logic.python_merge import change_summary
from grasp.logic.reply_parser import parse_edits, requirements_in_text, split_replacements
from grasp.logic.write_myself import split_own_code
from grasp.prompts.tutor import QUIZ_INSTRUCTIONS


# Las dos mitades juntas: leer el proyecto (effects/code_edit.py) y decidir (logic/change_plan.py)

def apply_replacements(workspace: Workspace, blocks: list[Replacement]) -> tuple[list[FileEdit], list[str]]:
    """Los archivos como quedan tras los trozos BUSCAR/REEMPLAZAR (en memoria: aún no se escribe nada)."""
    current, _ = current_texts(workspace, list({b.path for b in blocks if b.path}))
    return change_plan.replace_blocks(blocks, current)


def complete_paths(workspace: Workspace, edits: list[FileEdit], seen: list[str]) -> list[FileEdit]:
    return change_plan.complete_paths(edits, workspace.list_files(), seen)


def plan_changes(workspace: Workspace, edits: list[FileEdit],
                 seen: list[str] | None = None) -> tuple[list[FileChange], list[str]]:
    """Calcula el contenido nuevo de cada archivo SIN escribir nada. Devuelve (cambios, errores)."""
    current, read_errors = current_texts(workspace, [e.path for e in edits])
    return change_plan.plan(edits, current, read_errors, workspace.list_files(), seen)


class ProposalService:
    """Invariante: sin plan en REQUISITOS.md no se propone ningún archivo de código nuevo."""

    def __init__(self, session: Session, client):
        self.session = session
        self.client = client  # para la pregunta de comprensión
        # ponytail: propuestas y deshacer en memoria; se pierden al cerrar Grasp
        self.proposals: dict[int, tuple[list[FileChange], list[str], list[str]]] = {}  # conversación → (cambios, errores, avisos)
        self.applied: list[tuple[Workspace, list[FileChange]]] = []  # para Deshacer, del más antiguo al último

    def discard(self, conversation_id: int) -> None:
        self.proposals.pop(conversation_id, None)

    def propose(self, conversation_id: int, reply: str, files: list[str], requirements: str | None,
                has_plan: bool, design: str | None = None, write_myself: bool = False) -> None:
        """Lee en la respuesta del modelo los cambios que propone y los deja pendientes, con errores y avisos."""
        workspace, profile = self.session.workspace, self.session.profile
        known = workspace.list_files()
        blocks, rest = split_replacements(reply, known)  # trozos BUSCAR/REEMPLAZAR (si los hay)
        replaced, replace_errors = apply_replacements(workspace, blocks)
        edits = parse_edits(rest, files[0] if len(files) == 1 and not blocks else None, profile.layer_folders,
                            known_paths=known)
        precise_paths = {e.path for e in replaced}
        edits = replaced + [e for e in edits if e.path not in precise_paths]
        if requirements is None and all(e.path != REQUIREMENTS_FILE for e in edits) \
                and (doc := requirements_in_text(reply)):  # el plan escrito en el chat: se propone igual
            edits.append(FileEdit(REQUIREMENTS_FILE, doc, guessed=True))
        if not (edits or replace_errors):
            return
        # los documentos van siempre en el contexto: el modelo los ha visto
        seen = files + [name for name, text in ((REQUIREMENTS_FILE, requirements), (DESIGN_FILE, design))
                        if text is not None]
        edits = complete_paths(workspace, edits, seen)
        changes, errors = plan_changes(workspace, edits, seen=seen)
        errors = replace_errors + errors
        if not has_plan:  # regla fija: sin plan no se crea código nuevo, lo diga o no el modelo
            blocked = [c for c in changes if c.old is None and c.path.endswith(profile.source_suffixes)]
            if blocked:
                changes = [c for c in changes if c not in blocked]
                errors.append("Antes de crear código nuevo hace falta el plan: " + REQUIREMENTS_FILE + " y " +
                              DESIGN_FILE + " con los pasos (- [ ] paso). Sigue primero el proceso de diseño "
                              "parte a parte; el código llegará paso a paso. No se ha creado: " +
                              ", ".join(f"`{c.path}`" for c in blocked) + ".")
        if write_myself:  # «Lo escribo yo»: el código lo escribe la persona (logic/write_myself.py)
            changes, own_code = split_own_code(changes, profile)
            errors += own_code
        warnings = [f"Ruta deducida por Grasp (el modelo no la indicó completa): `{e.path}`" for e in edits if e.guessed]
        warnings += [w for c in changes if c.old is None and (w := profile.misplaced(c.path))]
        warnings += [w for c in changes if c.old is None and (w := naming_problem(c.path))]
        warnings += [f"Se borra `{c.path}`: comprueba que nada lo usa." for c in changes if c.new is None]
        warnings += [f.text() for c in changes if c.new for f in check_change(c.path, c.old, c.new)]
        # leer el diseño antes de proponer, comprobado sin IA: clases sin ficha y dependencias al revés
        cards = [card.name for card in Design.parse((requirements or "") + "\n" + (design or "")).cards]
        warnings += classes_without_card(changes, cards, profile)
        if any(c.path.endswith(profile.source_suffixes) for c in changes):
            warnings += new_violations(read_sources(workspace, profile), changes, profile)
        warnings += [f"El modelo escribió solo una parte de `{c.path}`; Grasp la ha encajado en el archivo. Revisa el resultado."
                     for c in changes if c.merged]
        warnings += [f"Se elimina código entero en `{c.path}` ({s.removeprefix('Eliminado: ')}): comprueba que no se pierde nada necesario."
                     for c in changes if c.old for s in change_summary(c) if s.startswith("Eliminado")]
        warnings += [f"El modelo ha reescrito `{c.path}` entero: revisa que no haya cambiado líneas que no pediste."
                     for c in changes if c.old and c.new and not c.merged and c.path not in precise_paths
                     and c.old.count("\n") > 80]
        self.proposals[conversation_id] = (changes, errors, warnings)

    def offer(self, conversation_id: int, changes: list[FileChange], warnings: list[str] = ()) -> None:
        """Deja pendiente un cambio que prepara Grasp (no el modelo), como el test de las flechas: se ve y se
        aprueba igual que los demás."""
        self.proposals[conversation_id] = (changes, [], list(warnings))

    def get(self, conversation_id: int) -> dict | None:
        if conversation_id not in self.proposals:
            return None
        changes, errors, warnings = self.proposals[conversation_id]
        return {"changes": [{"path": c.path, "new_file": c.old is None, "deleted": c.new is None, "diff": c.diff(),
                             "added": c.line_counts()[0], "removed": c.line_counts()[1], "summary": change_summary(c)}
                            for c in changes],
                "errors": errors, "warnings": warnings}

    def quiz(self, conversation_id: int, max_chars: int) -> str:
        """Una pregunta corta para comprobar que la persona entiende los cambios antes de aplicarlos.
        max_chars: cuánto diff cabe. Lanza WorkspaceError si no hay propuesta y OSError si la IA falla."""
        changes = self.proposals.get(conversation_id, ([], [], []))[0]
        if not changes:
            raise WorkspaceError("No hay cambios pendientes.")
        diff = "\n\n".join(c.diff() for c in changes)[:max_chars]
        messages = [Message("system", QUIZ_INSTRUCTIONS), Message("user", f"```diff\n{diff}\n```")]
        return "".join(self.client.stream_chat(messages)).strip()

    def apply(self, conversation_id: int) -> list[str]:
        """Aplica los cambios pendientes. Lanza WorkspaceError si no hay o si algún archivo cambió."""
        changes = self.proposals.get(conversation_id, ([], [], []))[0]
        if not changes:
            raise WorkspaceError("No hay cambios pendientes que aplicar.")
        apply_changes(self.session.workspace, changes)
        del self.proposals[conversation_id]
        self.applied.append((self.session.workspace, changes))
        self.session.take_baseline()  # lo escrito por Grasp no es un intento de la persona: no se revisa como tal
        return [c.path for c in changes]

    def undo_last(self) -> list[str]:
        """Deshace los últimos cambios aplicados. Lanza WorkspaceError si no hay o si se editaron después."""
        if not self.applied:
            raise WorkspaceError("No hay cambios que deshacer.")
        workspace, changes = self.applied[-1]
        undo_changes(workspace, changes)
        self.applied.pop()
        return [c.path for c in changes]
