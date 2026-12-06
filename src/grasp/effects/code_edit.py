"""Leer y escribir los archivos del proyecto para los cambios propuestos: el texto actual, aplicar y deshacer.

El modelo no escribe archivos: Grasp calcula los cambios (logic/change_plan.py), los enseña y solo escribe
cuando la persona lo aprueba.
"""
from grasp.domain.file_change import FileChange
from grasp.effects.workspace import Workspace, WorkspaceError


def read_text(workspace: Workspace, rel: str) -> str | None:
    path = workspace.resolve(rel)
    return path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.is_file() else None


def current_texts(workspace: Workspace, paths: list[str]) -> tuple[dict[str, str | None], dict[str, str]]:
    """(ruta → texto actual o None si no existe, ruta → por qué no se pudo leer)."""
    texts, errors = {}, {}
    for rel in paths:
        try:
            texts[rel] = read_text(workspace, rel)
        except WorkspaceError as e:
            errors[rel] = str(e)
        except UnicodeDecodeError:
            errors[rel] = f"`{rel}` no es un archivo de texto."
    return texts, errors


def apply_changes(workspace: Workspace, changes: list[FileChange]) -> None:
    """Escribe los cambios. Antes comprueba que ningún archivo ha cambiado desde la propuesta:
    o se aplican todos, o ninguno."""
    for change in changes:
        if read_text(workspace, change.path) != change.old:
            raise WorkspaceError(f"`{change.path}` ha cambiado desde la propuesta. Pide los cambios de nuevo.")
    for change in changes:
        if change.new is None:
            workspace.resolve(change.path).unlink()
        else:
            write_file(workspace, change.path, change.new)


def undo_changes(workspace: Workspace, changes: list[FileChange]) -> None:
    """Deja los archivos como estaban antes de aplicar (borra los que se crearon).
    Si alguno se ha editado después, no deshace nada: se perdería ese trabajo."""
    for change in changes:
        if read_text(workspace, change.path) != change.new:
            raise WorkspaceError(f"`{change.path}` se ha modificado después de aplicar; no se puede deshacer sin perder esos cambios.")
    for change in changes:
        if change.old is None:
            workspace.resolve(change.path).unlink(missing_ok=True)
        else:
            write_file(workspace, change.path, change.old)


def write_file(workspace: Workspace, rel: str, text: str) -> None:
    """Escribe respetando los saltos de línea que ya usaba el archivo (Windows CRLF o Unix LF)."""
    path = workspace.resolve(rel)
    crlf = path.is_file() and b"\r\n" in path.read_bytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\n", "\r\n") if crlf else text, encoding="utf-8", newline="")
