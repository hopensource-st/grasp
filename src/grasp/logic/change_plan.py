"""Calcular los cambios propuestos a partir de lo que hay en cada archivo, SIN leer ni escribir nada.

Quien llama lee antes los textos actuales (effects/code_edit.py: current_texts) y se los pasa:
- current: ruta → texto actual, o None si el archivo no existe;
- read_errors: ruta → por qué no se pudo leer;
- files: todas las rutas del proyecto.
"""
from dataclasses import replace

from grasp.domain.file_change import FileChange, FileEdit, Replacement
from grasp.logic import python_merge
from grasp.logic.merging import OMISSION, merge_markdown, replace_once


def replace_blocks(blocks: list[Replacement], current: dict[str, str | None]) -> tuple[list[FileEdit], list[str]]:
    """Los archivos como quedan tras aplicar los trozos BUSCAR/REEMPLAZAR, y los problemas.
    Si un trozo de un archivo no encaja, ese archivo no se cambia entero: mejor nada que medio cambio."""
    texts, errors, failed = {}, [], set()
    for block in blocks:
        if block.path is None:
            errors.append("El modelo propone cambiar un trozo de código sin decir de qué archivo.")
            continue
        if block.path in failed:
            continue
        if block.path not in texts:
            old = current.get(block.path)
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


def complete_paths(edits: list[FileEdit], files: list[str], seen: list[str]) -> list[FileEdit]:
    """Rutas a las que les falta la carpeta de arriba: "models/contacto.py" por "agenda/models/contacto.py".
    Si solo hay un archivo así y el modelo lo tenía delante, es ese. Si no, se deja: plan avisa."""
    completed = []
    for edit in edits:
        same = [f for f in files if f.endswith("/" + edit.path)]
        if len(same) == 1 and same[0] in seen and edit.path not in files:
            edit = replace(edit, path=same[0], guessed=True)
        completed.append(edit)
    return completed


def plan(edits: list[FileEdit], current: dict[str, str | None], read_errors: dict[str, str], files: list[str],
         seen: list[str] | None = None) -> tuple[list[FileChange], list[str]]:
    """El contenido nuevo de cada archivo. Devuelve (cambios, errores).
    seen: archivos cuyo contenido tenía el modelo delante. Un archivo existente que no vio no se toca:
    sus cambios serían inventados. None = no comprobarlo."""
    planned: dict[str, FileChange] = {}
    errors = []
    for edit in edits:
        if edit.path in read_errors:
            errors.append(read_errors[edit.path])
            continue
        old = current.get(edit.path)
        if old is None and (same := [f for f in files if f.endswith("/" + edit.path)]):
            errors.append(f"`{edit.path}` no existe, pero sí `{same[0]}`. Seguramente el modelo quería cambiar ese: "
                          "márcalo en la lista de archivos y pídelo de nuevo.")
            continue
        # borrar no exige haberlo leído: lo conoce por el mapa y la tarjeta enseña lo que se pierde
        if old is not None and seen is not None and edit.path not in seen and edit.content is not None:
            errors.append(f"El modelo propone cambiar `{edit.path}` sin haberlo leído. "
                          "Márcalo en la lista de archivos y pídelo de nuevo.")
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
