"""El proyecto a lo largo del tiempo: mapa de arquitectura, plan de pasos, «Comprobar» y «Paso hecho»."""
import threading
from collections.abc import Iterator

from grasp.app.session import Session
from grasp.app.describer import FileDescriber
from grasp.domain.file_change import FileChange
from grasp.domain.project_profile import ROLES
from grasp.effects.architecture_map import map_status, write_map
from grasp.logic import arrow_test
from grasp.logic.map_render import render_map
from grasp.effects.code_edit import write_file
from grasp.effects.project_files import read_sources, source_signature
from grasp.logic.closing_checklist import closing_checklist
from grasp.logic.code_structure import analyze, find_violations
from grasp.logic.study_plan import current_index, mark_done, parse_steps, plan_document
from grasp.effects.test_runner import FAILED, NO_TESTS, TestResult, run_tests
from grasp.effects.workspace import Workspace, WorkspaceError


class ProjectService:
    def __init__(self, session: Session, describer: FileDescriber | None = None):
        self.session = session
        self.describer = describer
        self._map_lock = threading.Lock()
        self._map_signature: tuple | None = None  # huella del código cuando se generó el mapa
        self._last_check: tuple[tuple, str] | None = None  # (huella del código, resultado) del último «Comprobar»

    def open_workspace(self, path: str) -> Workspace:
        """Lanza WorkspaceError si la carpeta no existe."""
        workspace = self.session.open(path)
        self._map_signature = None  # al abrir, comprobar si el código cambió mientras Grasp estaba cerrado
        return workspace

    def arrow_test_offer(self) -> bool:
        """¿Tiene sentido ofrecer el test de las flechas? Proyecto por roles, con Python en carpetas de rol y sin
        el test todavía."""
        ws = self.session.workspace
        return (ws is not None and self.session.profile is ROLES and not ws.resolve(arrow_test.PATH).exists()
                and arrow_test.arrow_test(ws.list_files()) is not None)

    def arrow_test_change(self) -> FileChange:
        """El test de las flechas como archivo nuevo, para proponerlo (no se escribe sin permiso).
        Lanza WorkspaceError si no se puede ofrecer."""
        ws = self.session.workspace
        if ws is None:
            raise WorkspaceError("Primero abre la carpeta del proyecto.")
        if ws.resolve(arrow_test.PATH).exists():
            raise WorkspaceError(f"Ya existe `{arrow_test.PATH}`.")
        text = arrow_test.arrow_test(ws.list_files()) if self.session.profile is ROLES else None
        if text is None:
            raise WorkspaceError("El test de las flechas es para proyectos de Python organizados por roles (carpetas "
                                 "domain, logic, effects, app, web o sus nombres en español).")
        return FileChange(arrow_test.PATH, None, text)

    def close_workspace(self) -> None:
        self.session.close()

    # --- plan de implementación (pasos de DISEÑO.md, o de REQUISITOS.md en el proceso antiguo) ---

    def _plan(self) -> tuple[str, str | None]:
        return plan_document(self.session.read_requirements(), self.session.read_design())

    def progress(self) -> dict | None:
        """Pasos del plan y cuál es el actual, para la barra de progreso. None si no hay plan."""
        steps = parse_steps(self._plan()[1])
        if not steps:
            return None
        return {"steps": [{"text": s.text, "done": s.done} for s in steps], "current": current_index(steps)}

    def run_checks(self) -> TestResult | None:
        """«Comprobar»: ejecuta los tests del proyecto. None si no es un proyecto Python (aún no se sabe comprobar).
        Lanza WorkspaceError si no hay carpeta abierta."""
        workspace = self.session.workspace
        if workspace is None:
            raise WorkspaceError("Primero abre la carpeta del proyecto.")
        if not any(f.endswith(".py") for f in workspace.list_files()):
            return None  # ponytail: solo pytest; JUnit (Java) y el Test Runner de Unity cuando haga falta
        signature = (str(workspace.root), source_signature(workspace, self.session.profile))
        result = run_tests(workspace.root)
        self._last_check = (signature, result.status)
        return result

    def closing(self) -> list[dict]:
        """El checklist de cierre del paso, con lo que Grasp puede comprobar sin IA ya comprobado. El resultado de
        los tests es el del último «Comprobar», si el código no ha cambiado desde entonces (si no, no se sabe)."""
        workspace, profile = self.session.workspace, self.session.profile
        if workspace is None:
            raise WorkspaceError("Primero abre la carpeta del proyecto.")
        signature = (str(workspace.root), source_signature(workspace, profile))
        status = self._last_check[1] if self._last_check and self._last_check[0] == signature else None
        return [item.as_dict() for item in closing_checklist(read_sources(workspace, profile), profile, status)]

    def complete_step(self) -> dict | None:
        """Marca el paso actual como hecho en el documento del plan y empieza el siguiente (nueva foto del código).
        Si el paso tiene criterios, antes pasa los tests: con alguno en rojo (o sin tests) no avanza.
        Lanza WorkspaceError si no hay paso pendiente o si los tests no lo permiten."""
        name, document = self._plan()
        steps = parse_steps(document)
        index = current_index(steps)
        if index is None:
            raise WorkspaceError("No hay ningún paso pendiente en el plan.")
        if steps[index].criteria and (result := self.run_checks()):  # sin Python o sin pytest, se deja avanzar
            if result.status == FAILED:
                raise WorkspaceError("Los tests no pasan todavía: pulsa «Comprobar» para ver qué falla.")
            if result.status == NO_TESTS:
                raise WorkspaceError("Este paso tiene criterios de aceptación, pero el proyecto no tiene tests. "
                                     "Escribe un test por criterio (archivos test_*.py) y vuelve a probar.")
        write_file(self.session.workspace, name, mark_done(document.replace("\r\n", "\n"), index))
        self.session.take_baseline()
        return self.progress()

    # --- mapa de arquitectura ---

    def map_status(self) -> str | None:
        return map_status(self.session.workspace) if self.session.workspace else None

    def generate_map(self) -> Iterator[str]:
        """Analiza el proyecto, describe cada archivo y escribe ARQUITECTURA.md. Va informando del progreso."""
        workspace = self.session.workspace  # por si se cambia de carpeta a mitad
        if workspace is None:
            yield "*No hay ninguna carpeta de proyecto abierta.*"
            return
        if not self._map_lock.acquire(blocking=False):  # el botón y la actualización automática no se pisan
            yield "*El mapa ya se está actualizando, espera unos segundos.*"
            return
        try:
            profile = self.session.profile
            signature = source_signature(workspace, profile)  # antes de leer: si algo cambia durante, se repetirá
            files = analyze(read_sources(workspace, profile), profile)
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
            if workspace is self.session.workspace:
                self._map_signature = signature
        finally:
            self._map_lock.release()

    def refresh_map_if_changed(self) -> bool:
        """Si el usuario ya aprobó el mapa y el código ha cambiado, lo regenera. Devuelve True si lo hizo.
        Se llama cada pocos segundos desde un hilo en segundo plano."""
        if self.map_status() != "generated":  # sin permiso (no hay mapa) o escrito a mano: no se toca
            return False
        if source_signature(self.session.workspace, self.session.profile) == self._map_signature:
            return False
        for _ in self.generate_map():  # mismo proceso que el botón; solo se describen los archivos cambiados
            pass
        return True
