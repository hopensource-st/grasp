"""La carpeta de proyecto abierta en Grasp. Solo lectura: lista y lee archivos de texto dentro de ella."""
import os
from pathlib import Path

# Carpetas que nunca interesan al tutor (dependencias, compilados, control de versiones...)
IGNORED_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__", ".pytest_cache",
                ".mypy_cache", ".ruff_cache", ".idea", ".vscode", "build", "dist", "out", "target", ".gradle"}
MAX_FILES = 2000          # ponytail: corte fijo para carpetas enormes; añadir paginación o búsqueda si se queda corto
MAX_FILE_BYTES = 200_000  # archivos más grandes no caben en el contexto del modelo de todas formas


class WorkspaceError(Exception):
    """Ruta no permitida o archivo que no se puede leer. El mensaje se puede mostrar al usuario."""


class Workspace:
    def __init__(self, root: str | Path, ignored_dirs=frozenset(), listed_suffixes: tuple[str, ...] | None = None):
        """ignored_dirs y listed_suffixes los pone el perfil del proyecto (p. ej. Unity ignora Library/)."""
        self.root = Path(root).expanduser().resolve()
        if not self.root.is_dir():
            raise WorkspaceError(f"La carpeta no existe: {root}")
        self.ignored_dirs = IGNORED_DIRS | set(ignored_dirs)
        self.listed_suffixes = listed_suffixes

    def list_files(self, suffixes: tuple[str, ...] | None = None) -> list[str]:
        """Rutas relativas (con /) de los archivos del proyecto, sin las carpetas ignoradas. suffixes: solo los que
        acaban así (si no, los que pida el perfil)."""
        wanted = suffixes or self.listed_suffixes
        files = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            # quitar de dirnames hace que os.walk no entre en esas carpetas
            dirnames[:] = sorted(d for d in dirnames if d not in self.ignored_dirs and not d.startswith("."))
            for name in sorted(filenames):
                if wanted and not name.endswith(wanted):
                    continue
                path = Path(dirpath) / name
                if path.stat().st_size <= MAX_FILE_BYTES:
                    files.append(path.relative_to(self.root).as_posix())
                    if len(files) >= MAX_FILES:
                        return files
        return files

    def resolve(self, rel_path: str) -> Path:
        """Convierte una ruta relativa en absoluta, comprobando que no sale de la carpeta del proyecto."""
        path = (self.root / rel_path).resolve()
        if not path.is_relative_to(self.root):  # bloquea "../../secreto" y rutas absolutas
            raise WorkspaceError(f"Ruta fuera del proyecto: {rel_path}")
        return path

    def read(self, rel_path: str) -> str:
        path = self.resolve(rel_path)
        if not path.is_file():
            raise WorkspaceError(f"No existe el archivo: {rel_path}")
        if path.stat().st_size > MAX_FILE_BYTES:
            raise WorkspaceError(f"Archivo demasiado grande: {rel_path}")
        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raise WorkspaceError(f"No es un archivo de texto: {rel_path}") from None
