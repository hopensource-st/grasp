"""El diseño del proyecto: verlo dibujado y cambiarlo con el editor. Une la sesión con domain/design.py y
logic/diagrams.py.

El editor guarda directamente (es la propia persona quien edita) y siempre sobre el documento recién leído: cada
operación va por nombre («cambia la ficha Agenda»), así que lo escrito a mano en el resto se conserva. El último
cambio se puede deshacer.
"""
from grasp.app.session import Session
from grasp.domain.decisions import Decision, DecisionError, parse_decisions, with_decision, without_decision
from grasp.domain.design import Card, Design, DesignError, Relation
from grasp.domain.documents import DESIGN_FILE, REQUIREMENTS_FILE
from grasp.domain.file_change import FileChange
from grasp.domain.scale import Load, estimate, with_scale_section
from grasp.effects.code_edit import apply_changes, read_text, undo_changes
from grasp.effects.workspace import WorkspaceError
from grasp.logic.diagrams import design_views

CARD, RELATION, DECISION = "ficha", "relacion", "decision"
MAX_SQL_FILES = 10  # los .sql que se dibujan en «Entidad-relación»
# lo que queda en REQUISITOS.md (proceso antiguo) cuando el editor pasa las fichas a DISEÑO.md
MOVED_TEXT = "Las fichas de clase y sus relaciones están ahora en `DISEÑO.md`, donde las cambia el editor de diseño."


def _card(op: dict) -> Card:
    text = lambda key: str(op.get(key) or "").strip()  # noqa: E731
    items = lambda key: tuple(s for s in (str(v).strip() for v in op.get(key) or ()) if s)  # noqa: E731
    return Card(text("name"), text("role"), text("responsibility"), items("attributes"), items("methods"),
                items("collaborators"), text("invariants"), text("notes"))


def _relation(op: dict) -> Relation:
    return Relation(*(str(op.get(k) or "").strip() for k in ("origin", "kind", "target", "multiplicity")))


def operate(design: Design, op: dict, remove: bool = False) -> Design:
    """Una operación del editor sobre el diseño. Lanza DesignError con el motivo, escrito para la persona."""
    if op.get("type") == CARD:
        if remove:
            return design.without_card(str(op.get("name") or ""))
        return design.with_card(_card(op), str(op.get("old_name") or "").strip() or None)
    if op.get("type") == RELATION:
        relation = _relation(op)
        return design.without_relation(relation) if remove else design.with_relation(relation)
    raise DesignError("El editor solo sabe cambiar fichas, relaciones y decisiones.")


def operate_decision(design: str | None, op: dict, remove: bool = False) -> str:
    """Añadir, cambiar o quitar una decisión de DISEÑO.md. Lanza DesignError con el motivo."""
    text = lambda key: str(op.get(key) or "").strip()  # noqa: E731
    old = (text("old_title"), text("old_text")) if text("old_text") else None
    try:
        if remove:
            return without_decision(design, text("title"), text("text"))
        return with_decision(design, Decision(text("title"), text("text"), text("reason"), text("cost")), old)
    except DecisionError as e:
        raise DesignError(str(e)) from e


class DesignService:
    def __init__(self, session: Session):
        self.session = session
        self.last: list[FileChange] = []  # el último cambio del editor, para «Deshacer»
        self.last_root = None  # y en qué carpeta: al cambiar de proyecto ya no se puede deshacer

    def _texts(self) -> tuple[str | None, str | None]:
        """REQUISITOS.md y DISEÑO.md tal como están en el disco (con saltos «\\n»). Lanza WorkspaceError sin carpeta."""
        if self.session.workspace is None:
            raise WorkspaceError("Primero abre la carpeta del proyecto.")
        return (read_text(self.session.workspace, REQUIREMENTS_FILE),
                read_text(self.session.workspace, DESIGN_FILE))

    def _sql(self) -> dict[str, str]:
        """Los .sql del proyecto (ruta → contenido), para dibujar y revisar la base de datos real."""
        files = {}
        for path in self.session.workspace.list_files((".sql",))[:MAX_SQL_FILES]:
            try:
                files[path] = read_text(self.session.workspace, path) or ""
            except (WorkspaceError, UnicodeDecodeError):
                continue
        return files

    def _result(self, requirements: str | None, design: str | None, error: str | None = None) -> dict:
        parsed = Design.parse((requirements or "") + "\n" + (design or ""))
        # fichas y relaciones como datos: los formularios del editor se rellenan con ellas
        cards = [{"name": c.name, "role": c.role, "responsibility": c.responsibility, "attributes": list(c.attributes),
                  "methods": list(c.methods), "collaborators": list(c.collaborators), "invariants": c.invariants,
                  "notes": c.notes} for c in parsed.cards]
        relations = [{"origin": r.origin, "kind": r.kind, "target": r.target, "multiplicity": r.multiplicity}
                     for r in parsed.relations]
        return {"views": [v.as_dict() for v in design_views(requirements, design, self._sql())], "problems": parsed.problems(),
                "cards": cards, "relations": relations, "decisions": [d.as_dict() for d in parse_decisions(design)],
                "error": error, "can_undo": self._can_undo()}

    def _can_undo(self) -> bool:
        return bool(self.last) and self.session.workspace is not None and self.session.workspace.root == self.last_root

    def view(self) -> dict:
        """«Ver diseño»: las nueve vistas con su «cómo se lee» y los avisos de lo que no cumple las reglas."""
        return self._result(*self._texts())

    def _changed(self, op: dict, remove: bool) -> tuple[str | None, str]:
        """(REQUISITOS.md, DISEÑO.md) tras la operación. Si las fichas aún están en REQUISITOS.md (proceso antiguo),
        primero pasan a DISEÑO.md con su texto tal cual."""
        requirements, design = self._texts()
        if op.get("type") == DECISION:  # las decisiones son texto de DISEÑO.md: no hace falta mover fichas
            return requirements, operate_decision(design, op, remove)
        old = Design.parse(requirements or "")
        new = Design.parse(design or "")
        if old.cards or old.relations:
            old, cards, relations = old.taking_cards(MOVED_TEXT)
            new = new.with_moved(cards, relations)
            requirements = old.render()
        return requirements, operate(new, op, remove).render()

    def preview(self, op: dict, remove: bool = False) -> dict:
        """Cómo quedaría, sin guardar nada: la vista en directo mientras se rellena el formulario. Si la operación no
        vale, devuelve el diseño actual con el motivo en «error»."""
        try:
            return self._result(*self._changed(op, remove))
        except DesignError as e:
            return self._result(*self._texts(), error=str(e))

    def save(self, op: dict, remove: bool = False) -> dict:
        """Aplica la operación y la guarda. Lanza DesignError si no vale (no se escribe nada)."""
        before = dict(zip((REQUIREMENTS_FILE, DESIGN_FILE), self._texts()))
        after = dict(zip((REQUIREMENTS_FILE, DESIGN_FILE), self._changed(op, remove)))
        changes = [FileChange(path, before[path], after[path]) for path in before if before[path] != after[path]]
        apply_changes(self.session.workspace, changes)  # comprueba que nada ha cambiado entre medias
        self.last, self.last_root = changes, self.session.workspace.root
        return self.view()

    def scale(self, load: dict, save: bool = False) -> dict:
        """La calculadora de escala. Con save, escribe la sección «## Escala» de REQUISITOS.md (se puede deshacer
        como cualquier cambio del editor). Lanza ScaleError si un dato no vale."""
        result = estimate(Load(*(float(load.get(k) or 0) for k in ("users", "actions", "reads", "item_bytes")),
                               years=float(load.get("years") or 5), peak=float(load.get("peak") or 10)))
        if not save:
            return {"estimate": result.as_dict()}
        requirements, _ = self._texts()
        change = FileChange(REQUIREMENTS_FILE, requirements, with_scale_section(requirements, result.section))
        apply_changes(self.session.workspace, [change])
        self.last, self.last_root = [change], self.session.workspace.root
        return {**self.view(), "estimate": result.as_dict()}

    def undo(self) -> dict:
        """Deshace el último cambio del editor. Si después se ha editado el documento a mano, no deshace nada
        (se perdería ese trabajo) y lanza WorkspaceError."""
        if not self._can_undo():
            raise WorkspaceError("No hay ningún cambio del editor que deshacer.")
        undo_changes(self.session.workspace, self.last)
        self.last = []
        return self.view()
