"""Los cambios con archivo propio (funcionalidades y reestructuraciones): crearlos, rellenar sus partes con los
formularios e integrarlos en DISEÑO.md. Une la sesión con domain/work_item.py, logic/part_forms.py y
logic/work_integration.py.

Como el editor de diseño, guarda directamente (es la propia persona quien rellena el formulario) y siempre sobre el
archivo recién leído. El último guardado se puede deshacer.
"""
from __future__ import annotations  # «list» es también un método de la clase: sin esto, Python 3.13 lee list[...] como el método

from datetime import date

from grasp.app.session import Session
from grasp.domain.documents import DESIGN_FILE
from grasp.domain.file_change import FileChange
from grasp.domain.work_item import WORK_DIR, WorkError, WorkItem, new_document, path_of, slug
from grasp.effects.code_edit import apply_changes, read_text, undo_changes
from grasp.effects.workspace import WorkspaceError
from grasp.logic.merging import add_sections
from grasp.logic.part_forms import check, form_for, missing, saved_answers, section
from grasp.logic.work_integration import integrate


class WorkService:
    def __init__(self, session: Session):
        self.session = session
        self.last: list[FileChange] = []  # el último guardado, para «Deshacer»

    def _workspace(self):
        if self.session.workspace is None:
            raise WorkspaceError("Primero abre la carpeta del proyecto.")
        return self.session.workspace

    def read(self, work_slug: str) -> WorkItem:
        """El cambio, leído del disco. Lanza WorkError si no existe o no es un cambio."""
        if not work_slug or any(c in work_slug for c in "/\\"):  # solo archivos de cambios/, sin subcarpetas
            raise WorkError(f"Nombre de cambio no válido: «{work_slug}».")
        text = read_text(self._workspace(), path_of(work_slug))
        item = WorkItem.parse(work_slug, text) if text is not None else None
        if item is None:
            raise WorkError(f"No encuentro el cambio «{work_slug}» en {WORK_DIR}/.")
        return item

    def list(self) -> list[dict]:
        """Los cambios de la carpeta cambios/: primero los que están en curso."""
        if self.session.workspace is None:
            return []
        folder = self.session.workspace.resolve(WORK_DIR)
        items = []
        for file in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            if item := WorkItem.parse(file.stem, read_text(self.session.workspace, path_of(file.stem)) or ""):
                items.append(item.as_dict())
        return sorted(items, key=lambda i: (i["status"] != "en curso", i["name"].lower()))

    def create(self, name: str, kind: str) -> dict:
        """Crea cambios/<nombre>.md. Lanza WorkError si el nombre no vale o ya hay uno igual."""
        document = new_document(name, kind)
        path = path_of(slug(name))
        if read_text(self._workspace(), path) is not None:
            raise WorkError(f"Ya hay un cambio con ese nombre: `{path}`. Elígelo en la lista o ponle otro nombre.")
        self._write([FileChange(path, None, document)])
        self.last = []  # «Deshacer» es para lo escrito en los formularios: no borra el archivo recién creado
        return self.get(slug(name))

    def get(self, work_slug: str, part: str | None = None) -> dict:
        """El cambio con el formulario de una parte (la actual, si no se dice; la última, si están todas hechas),
        relleno con lo que se guardó, y lo que pone ahora su sección."""
        item = self.read(work_slug)
        key = part or (item.current or item.parts[-1]).key
        form = form_for(item.kind, item.part(key).key)
        body = item.section(item.part(key))
        answers = saved_answers(body)
        return {**item.as_dict(), "form": form.as_dict(), "answers": answers, "section": body,
                "check": check(form, answers) if answers else None, "can_undo": bool(self.last)}

    def preview(self, work_slug: str, part: str, answers: dict) -> dict:
        """Cómo quedaría la sección, lo que falta y los avisos, sin guardar nada."""
        item = self.read(work_slug)
        return check(form_for(item.kind, item.part(part).key), answers)

    def save(self, work_slug: str, part: str, answers: dict) -> dict:
        """Escribe la sección de esa parte en el archivo del cambio. Lanza WorkError si falta algo obligatorio."""
        item = self.read(work_slug)
        form = form_for(item.kind, item.part(part).key)
        if problems := missing(form, answers):
            raise WorkError(" ".join(problems))
        self._write([FileChange(item.path, item.text, add_sections(item.text, section(form, answers), ""))])
        return self.get(work_slug, part)

    def integrate(self, work_slug: str) -> dict:
        """Pasa lo importante a DISEÑO.md y marca el cambio como integrado (logic/work_integration.py)."""
        item = self.read(work_slug)
        design = read_text(self._workspace(), DESIGN_FILE)
        new_design, new_item = integrate(design, item, date.today().strftime("%d/%m/%Y"))
        self._write([FileChange(DESIGN_FILE, design, new_design), FileChange(item.path, item.text, new_item)])
        return self.get(work_slug)

    def undo(self) -> dict:
        """Deshace el último guardado. Lanza WorkspaceError si no hay o si después se editó a mano."""
        if not self.last:
            raise WorkspaceError("No hay ningún guardado que deshacer.")
        undo_changes(self._workspace(), self.last)
        self.last = []
        return {"undone": True}

    def _write(self, changes: list[FileChange]) -> None:
        apply_changes(self._workspace(), changes)  # comprueba que nada ha cambiado entre medias
        self.last = changes
