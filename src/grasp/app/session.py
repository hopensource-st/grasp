"""El proyecto abierto: carpeta, perfil y foto del código al empezar el paso. Lo comparten los demás servicios."""
from pathlib import Path

from grasp.effects.architecture_map import read_map
from grasp.effects.attempt import load_snapshot, save_snapshot, snapshot, snapshot_file
from grasp.effects.profile_detection import detect_profile
from grasp.domain.project_profile import ProjectProfile
from grasp.domain.documents import DESIGN_FILE, REQUIREMENTS_FILE
from grasp.effects.workspace import Workspace, WorkspaceError


class Session:
    """Invariante: sin carpeta abierta no hay perfil (workspace y profile son None a la vez)."""

    def __init__(self, snapshots_dir: Path | None = None):
        # ponytail: una sola carpeta abierta, en memoria; guardarla por conversación si hace falta
        self.workspace: Workspace | None = None
        self.profile: ProjectProfile | None = None
        self.baseline: dict[str, str] = {}  # foto del código al empezar el paso: el modo Revisar corrige lo de después
        self.snapshots_dir = snapshots_dir  # dónde se guarda esa foto; None (tests): solo en memoria

    def open(self, path: str) -> Workspace:
        """Lanza WorkspaceError si la carpeta no existe."""
        profile = detect_profile(path)
        self.workspace = Workspace(path, profile.ignored_dirs, profile.listed_suffixes)
        self.profile = profile
        saved = load_snapshot(self._snapshot_path()) if self.snapshots_dir else None
        if saved is None:
            self.take_baseline()
        else:  # paso a medias de otra vez: se sigue revisando desde donde empezó
            self.baseline = saved
        return self.workspace

    def close(self) -> None:
        self.workspace = None
        self.profile = None

    def _snapshot_path(self) -> Path:
        return snapshot_file(self.snapshots_dir, self.workspace.root)

    def take_baseline(self) -> None:
        """Nueva foto del código: lo que se escriba a partir de ahora es el intento del paso."""
        self.baseline = snapshot(self.workspace, self.profile.source_suffixes)
        if self.snapshots_dir:
            save_snapshot(self._snapshot_path(), self.baseline)

    # --- documentos del proyecto ---

    def read_document(self, name: str) -> str | None:
        """Contenido de un documento del proyecto, o None si no hay carpeta abierta o no existe."""
        if self.workspace is None:
            return None
        try:
            return self.workspace.read(name)
        except WorkspaceError:
            return None

    def read_requirements(self) -> str | None:
        return self.read_document(REQUIREMENTS_FILE)

    def read_design(self) -> str | None:
        return self.read_document(DESIGN_FILE)

    def read_map(self) -> str | None:
        return read_map(self.workspace) if self.workspace else None
