"""Un cambio de archivo propuesto: qué se escribe (FileEdit), qué cambia respecto a lo que había (FileChange)
y un trozo BUSCAR/REEMPLAZAR (Replacement). Solo datos y lo que se calcula de ellos; no tocan el disco."""
import difflib
from dataclasses import dataclass

from grasp.models import python_merge


@dataclass
class FileEdit:
    path: str
    content: str | None  # None = borrar el archivo
    guessed: bool = False  # el modelo no dijo la ruta: la dedujo Grasp


@dataclass
class FileChange:
    path: str
    old: str | None   # None = el archivo no existía
    new: str | None   # None = se borra
    merged: bool = False  # el modelo escribió solo una parte y Grasp la encajó en el archivo

    def diff(self) -> str:
        old_lines = (self.old or "").splitlines()
        return "\n".join(difflib.unified_diff(old_lines, (self.new or "").splitlines(), self.path, self.path, lineterm="", n=2))

    def line_counts(self) -> tuple[int, int]:
        """(líneas añadidas, líneas quitadas)."""
        lines = self.diff().splitlines()[2:]
        return (sum(l.startswith("+") for l in lines), sum(l.startswith("-") for l in lines))

    def summary(self) -> list[str]:
        """Qué funciones/clases/métodos se añaden, cambian o eliminan (calculado, no lo dice el modelo)."""
        if self.new is None:
            return ["Archivo borrado"]
        return python_merge.describe_changes(self.old, self.new) if self.path.endswith(".py") else []


@dataclass
class Replacement:
    path: str | None  # None: el modelo no dijo el archivo
    search: str
    replace: str
