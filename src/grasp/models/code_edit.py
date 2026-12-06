"""Cambios propuestos sobre el proyecto: calcularlos leyendo los archivos, aplicarlos y deshacerlos.

El modelo no escribe archivos: Grasp calcula las diferencias, las enseña y solo escribe cuando la persona
lo aprueba. Leer la respuesta está en logic/reply_parser.py y encajar texto, en logic/merging.py.
"""
from dataclasses import replace

from grasp.logic.merging import OMISSION, merge_markdown, replace_once
from grasp.models import python_merge
from grasp.models.file_change import FileChange, FileEdit, Replacement
from grasp.models.workspace import Workspace, WorkspaceError


def _read(workspace: Workspace, rel: str) -> str | None:
    path = workspace.resolve(rel)
    return path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.is_file() else None


def apply_replacements(workspace: Workspace, blocks: list[Replacement]) -> tuple[list[FileEdit], list[str]]:
    """Los archivos como quedan tras aplicar los trozos (en memoria: aún no se escribe nada) y los problemas.
    Si un trozo de un archivo no encaja, ese archivo no se cambia entero: mejor nada que medio cambio."""
    texts, errors, failed = {}, [], set()
    for block in blocks:
        if block.path is None:
            errors.append("El modelo propone cambiar un trozo de código sin decir de qué archivo.")
            continue
        if block.path in failed:
            continue
        if block.path not in texts:
            old = _read(workspace, block.path)
            if old is None:
                errors.append(f"El modelo quiere cambiar `{block.path}`, pero no existe.")
                failed.add(block.path)
                continue
            texts[block.path] = old
        new, problem = replace_once(texts[block.path], block.search, block.replace)
        if problem:
            errors.append(f"`{block.path}`: {problem}, así que no se cambia este archivo. Pide el cambio otra vez.")
            failed.add(block.path)
            del texts[block.path]
            continue
        texts[block.path] = new
    return [FileEdit(path, text) for path, text in texts.items()], errors


def complete_paths(workspace: Workspace, edits: list[FileEdit], seen: list[str]) -> list[FileEdit]:
    """Rutas a las que les falta la carpeta de arriba: "models/contacto.py" por "agenda/models/contacto.py".
    Si solo hay un archivo así y el modelo lo tenía delante, es ese. Si no, se deja: plan_changes avisa."""
    files = workspace.list_files()
    completed = []
    for edit in edits:
        same = [f for f in files if f.endswith("/" + edit.path)]
        if len(same) == 1 and same[0] in seen and edit.path not in files:
            edit = replace(edit, path=same[0], guessed=True)
        completed.append(edit)
    return completed


def plan_changes(workspace: Workspace, edits: list[FileEdit],
                 seen: list[str] | None = None) -> tuple[list[FileChange], list[str]]:
    """Calcula el contenido nuevo de cada archivo SIN escribir nada. Devuelve (cambios, errores).
    seen: archivos cuyo contenido tenía el modelo delante. Un archivo existente que no vio no se toca:
    sus cambios serían inventados. None = no comprobarlo."""
    planned: dict[str, FileChange] = {}
    errors = []
    for edit in edits:
        try:
            old = _read(workspace, edit.path)
            if old is None and (same := [f for f in workspace.list_files() if f.endswith("/" + edit.path)]):
                errors.append(f"`{edit.path}` no existe, pero sí `{same[0]}`. Seguramente el modelo quería cambiar ese: "
                              "márcalo en la lista de archivos y pídelo de nuevo.")
                continue
            # borrar no exige haberlo leído: lo conoce por el mapa y la tarjeta enseña lo que se pierde
            if old is not None and seen is not None and edit.path not in seen and edit.content is not None:
                errors.append(f"El modelo propone cambiar `{edit.path}` sin haberlo leído. "
                              "Márcalo en la lista de archivos y pídelo de nuevo.")
                continue
        except (WorkspaceError, UnicodeDecodeError) as e:
            errors.append(str(e) if isinstance(e, WorkspaceError) else f"`{edit.path}` no es un archivo de texto.")
            continue
        if edit.content is None:  # borrar: la tarjeta lo enseña entero en rojo antes de aprobar
            if old is None:
                errors.append(f"El modelo propone borrar `{edit.path}`, pero no existe.")
            else:
                planned[edit.path] = FileChange(edit.path, old, None)
            continue
        new = edit.content if edit.content.endswith("\n") else edit.content + "\n"
        merged = False
        if old is not None and edit.path.endswith(".py") and python_merge.is_partial(old, new):
            try:  # solo vienen las clases/funciones que cambian: se encajan
                new = python_merge.merge(old, new, OMISSION)
            except python_merge.MergeError as e:
                errors.append(f"En `{edit.path}`: {e} Pide los cambios de nuevo.")
                continue
            if new is None:
                errors.append(f"No he podido encajar el fragmento propuesto en `{edit.path}`. Pide los cambios de nuevo.")
                continue
            merged = True
        elif old is not None and edit.path.endswith(".md") and (md := merge_markdown(old, new)) is not None:
            new, merged = md, True  # solo vienen algunas secciones: las demás del archivo se conservan
        elif OMISSION.search(new):  # archivo completo abreviado: aplicarlo borraría lo que falta
            errors.append(f"La propuesta para `{edit.path}` omite partes del archivo (\"...\"). Pide los cambios de nuevo.")
            continue
        old_lines = old.count("\n") if old else 0
        if old_lines > 10 and new.count("\n") < old_lines // 2:  # un fragmento de ejemplo no es el archivo entero
            errors.append(f"La propuesta borraría más de la mitad de `{edit.path}`. Si de verdad quieres eso, pídelo explícitamente.")
            continue
        if new != old:
            planned[edit.path] = FileChange(edit.path, old, new, merged)  # si un archivo sale dos veces, vale el último
    return list(planned.values()), errors


def apply_changes(workspace: Workspace, changes: list[FileChange]) -> None:
    """Escribe los cambios. Antes comprueba que ningún archivo ha cambiado desde la propuesta:
    o se aplican todos, o ninguno."""
    for change in changes:
        if _read(workspace, change.path) != change.old:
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
        if _read(workspace, change.path) != change.new:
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
