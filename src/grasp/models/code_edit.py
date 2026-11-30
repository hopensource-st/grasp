"""Cambios de código propuestos por el modelo: entenderlos, comprobarlos, aplicarlos y deshacerlos.

El modelo no escribe archivos: responde con el contenido COMPLETO de cada archivo que cambia.
Grasp calcula las diferencias, las enseña y solo escribe cuando el usuario lo aprueba.
ponytail: archivo completo y no "buscar/reemplazar" porque los modelos pequeños no copian texto exacto
de forma fiable; volver a buscar/reemplazar si se usan modelos grandes con archivos enormes.
"""
import difflib
import re
import textwrap
from dataclasses import dataclass
from pathlib import PurePosixPath

from grasp.models import python_merge
from grasp.models.workspace import Workspace, WorkspaceError

EDIT_INSTRUCTIONS = """\
MODO EDITAR: la persona YA te ha pedido que cambies su código. Esto anula la regla de no dar la solución: \
no hagas preguntas, propón los cambios ahora.
1. Explica cada cambio para que la persona pueda revisarlo con conocimiento de causa: UNA línea por punto, \
sin introducción ni resumen final. Por cada cambio:
   - Qué: archivo y función o clase que cambia.
   - Por qué: el problema que resuelve y el concepto de POO, arquitectura o buena práctica que aplica.
   - Qué revisar: si cambia el comportamiento, si se quita alguna línea o algo deja de hacerse.
2. Después de las explicaciones, para CADA archivo: una línea "archivo: ruta" JUSTO encima de su bloque de código \
(ver reglas). Ejemplo:

archivo: models/contacto.py
```python
class Contacto:
    def __init__(self, nombre):
        self.nombre = nombre
```

archivo: views/contacto.py
```python
class ContactoView:
    def mostrar(self, contacto):
        print(contacto.nombre)
```

Reglas:
- Python: escribe solo las clases y funciones COMPLETAS que cambian o se añaden (Grasp las encaja en el archivo); \
para una clase, basta con la línea "class Nombre:" y los métodos que cambian. No toques nada más.
- Otros lenguajes: el archivo entero, sin abreviar con "...".
- Solo archivos del proyecto que te han compartido o que aparecen en el mapa, con su ruta exacta.
- Cambia solo lo necesario; el resto del archivo queda igual.
- Para BORRAR un archivo que sobra (duplicado, sustituido por otro o que ya no se usa): una línea \
"borrar:" con la ruta, sin bloque de código, y explica por qué. Renombrar = borrar el viejo y crear el nuevo. Ejemplo:

borrar: models/contacto_antiguo.py
"""

# La ruta va en la línea anterior al bloque de código. Se aceptan las formas que usan los modelos:
# "archivo: ruta", "### Archivo: ruta", "**ruta**", "ruta" sola, o una frase con `ruta` entre comillas invertidas
PATH = r"[\w./-]+\.\w+"
EDIT_BLOCK = re.compile(
    rf"^[ \t]*(?:(?:\#{{1,4}}\s*)?(?:\*\*)?(?:archivo:\s*)?`?(?P<path>{PATH})`?(?:\*\*)?:?"
    rf"|[^\n]*`(?P<quoted>{PATH})`[^\n]*)[ \t]*\n"  # si hay varias, la última ruta entre comillas de la línea
    r"(?:[ \t]*\n)?[ \t]*```[^\n]*\n(?P<code>.*?)^[ \t]*```",  # el bloque puede ir sangrado (dentro de una lista)
    re.M | re.S | re.I)
DELETE_LINE = re.compile(  # "borrar: ruta", o "archivo: ruta" y debajo "borrar" (el modelo copió el ejemplo a medias)
    rf"^[ \t]*(?:[-*]\s*)?(?:\*\*)?(?:(?:borrar|eliminar):\s*`?(?P<path>{PATH})`?"
    rf"|archivo:\s*`?(?P<before>{PATH})`?[ \t]*\n[ \t]*(?:borrar|eliminar)\b)", re.M | re.I)
# La ruta en la primera línea DENTRO del bloque, como comentario: "# archivo: views/contacto.py"
INNER_PATH = re.compile(rf"\A[ \t]*(?:#|//|<!--)[ \t]*(?:(?:archivo|file|ruta):?[ \t]*)?`?(?P<path>{PATH})`?"
                        r"[ \t]*(?:-->)?[ \t]*\n", re.I)

# Comentarios con los que los modelos se saltan código ("# ... resto igual"): aplicarlos borraría ese código
OMISSION = re.compile(r"^\s*(?:#|//|/\*|<!--)\s*(?:\.\.\.|…|\(?resto|el resto|sin cambios|igual que antes|existing code)",
                      re.M | re.I)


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


CODE_BLOCK = re.compile(r"^[ \t]*```(?P<lang>[\w#+]*)[^\n]*\n(?P<code>.*?)^[ \t]*```", re.M | re.S)
LANG_SUFFIX = {"python": ".py", "py": ".py", "java": ".java", "csharp": ".cs", "cs": ".cs", "c#": ".cs"}


def _path_nearby(before: str, known_paths: list[str]) -> str | None:
    """Ruta mencionada en las 6 líneas anteriores al bloque (p. ej. "- Qué: `models/x.py`",
    "1. **archivo: views/x.py**" o "Lo creamos en `views/x.py`."). Gana la más cercana al código.
    Vale una ruta que existe, o una nueva si va entre comillas invertidas o detrás de "archivo:"."""
    lines = [line for line in before.splitlines() if line.strip()][-6:]
    for line in reversed(lines):
        for p in reversed(re.findall(PATH, line)):
            if p in known_paths or f"`{p}`" in line or re.search(rf"archivo:\W*{re.escape(p)}", line, re.I):
                return p.removeprefix("./")
    return None


def parse_edits(reply: str, only_shared_file: str | None = None,
                layer_folders: dict[str, str] | None = None, known_paths: list[str] = ()) -> list[FileEdit]:
    """Los archivos completos que propone el modelo.

    only_shared_file: si el usuario compartió un solo archivo y la respuesta trae un solo bloque de código
    sin ruta, ese bloque es ese archivo (los modelos pequeños a veces ponen la ruta lejos del código).
    layer_folders: palabra de capa → carpeta (p. ej. "vista" → "views"). Para bloques sin ruta cuya frase
    anterior nombra una capa, se deduce la ruta con el nombre de la clase. Se marcan como `guessed`."""
    named = list(EDIT_BLOCK.finditer(reply))
    edits = []
    for m in named:
        code = textwrap.dedent(m["code"])
        inner = INNER_PATH.match(code)  # la ruta dentro del bloque manda sobre la de fuera
        edits.append(FileEdit(inner["path"].removeprefix("./"), code[inner.end():]) if inner else
                     FileEdit((m["path"] or m["quoted"]).strip().removeprefix("./"), code))
    unnamed = [b for b in CODE_BLOCK.finditer(reply) if not any(m.start() <= b.start() < m.end() for m in named)]
    for block in list(unnamed):  # y sobre cualquier deducción
        code = textwrap.dedent(block["code"])
        if inner := INNER_PATH.match(code):
            edits.append(FileEdit(inner["path"].removeprefix("./"), code[inner.end():]))
            unnamed.remove(block)
    taken = {e.path for e in edits}
    for block in list(unnamed):  # ruta mencionada poco antes del bloque
        path = _path_nearby(reply[:block.start()], list(known_paths))
        if path and path not in taken:
            edits.append(FileEdit(path, textwrap.dedent(block["code"])))
            taken.add(path)
            unnamed.remove(block)
    # último recurso, DESPUÉS de buscar rutas: si no, una Vista nueva acababa dentro del Modelo compartido
    if not edits and only_shared_file and len(unnamed) == 1:
        return [FileEdit(only_shared_file, textwrap.dedent(unnamed[0]["code"]), guessed=True)]
    for m in DELETE_LINE.finditer(reply):  # "borrar: ruta"
        path = (m["path"] or m["before"]).removeprefix("./")
        if path not in taken:
            edits.append(FileEdit(path, None))
            taken.add(path)
    if layer_folders:  # archivos nuevos: deducir la ruta por la capa y la clase
        for block in unnamed:
            suffix = LANG_SUFFIX.get(block["lang"].lower(), ".py")
            path = _guess_path(reply[:block.start()], block["code"], layer_folders, suffix)
            if path and path not in taken:
                edits.append(FileEdit(path, textwrap.dedent(block["code"]), guessed=True))
                taken.add(path)
    return edits


REQUIREMENT_SECTIONS = ("objetivo", "usuarios", "requisitos funcionales", "requisitos no funcionales",
                        "casos de uso", "fuera de alcance")


def requirements_in_text(reply: str) -> str | None:
    """Si el modelo escribió el documento de requisitos en el chat en vez de como archivo, ese texto
    (sin los bloques de código, salvo diagramas Mermaid). None si no parece un documento de requisitos."""
    if sum(s in reply.lower() for s in REQUIREMENT_SECTIONS) < 3:
        return None
    text = CODE_BLOCK.sub(lambda b: b[0] if b["lang"].lower() == "mermaid" else "", reply).strip()
    return (text if text.startswith("# ") else "# Requisitos\n\n" + text) + "\n"


def _guess_path(before: str, code: str, layer_folders: dict[str, str], suffix: str) -> str | None:
    """Ruta deducida de las 2 líneas anteriores al bloque ("**Controlador (AgendaController.py)**",
    "El controlador maneja…") y de la clase que define el código."""
    context = " ".join([line for line in before.splitlines() if line.strip()][-2:])
    cls = re.search(r"^\s*(?:public\s+)?class\s+(\w+)", code, re.M)
    mentioned = re.search(rf"([\w-]+){re.escape(suffix)}\b", context)  # p. ej. "Contacto.py"
    stem = mentioned[1] if mentioned else (cls[1] if cls else None)

    # Capa: manda el nombre de la clase (AgendaController → controllers); si no, la primera palabra de capa
    folder = next((f for word, f in layer_folders.items() if cls and cls[1].lower().endswith(word)), None)
    if folder is None:
        hits = [(m.start(), f) for word, f in layer_folders.items()
                for m in [re.search(rf"\b{word}\b", context.lower())] if m]
        folder = min(hits)[1] if hits and cls else None

    if stem and suffix == ".py":  # estilo Python (PEP 8): ContactoView en views/ → views/contacto.py
        stem = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", stem).lower().replace("-", "_")
        if folder:  # la carpeta ya dice la capa: no se repite en el nombre
            words = [w for w, f in layer_folders.items() if f == folder]
            stem = next((s for w in words if (s := stem.removesuffix("_" + w)) != stem), stem)
    if folder and stem:
        return f"{folder}/{stem}{suffix}"
    if not cls and (stem == "main" or re.search(r"\b(principal|main|arranca|ejecuta)", context.lower())):
        return "main" + suffix if suffix == ".py" else None
    return None


def naming_problem(path: str) -> str | None:
    """Aviso si el nombre de un archivo nuevo no sigue la convención de su lenguaje."""
    p = PurePosixPath(path)
    if p.suffix == ".py":
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", p.stem):
            return (f"`{path}`: en Python los módulos van en minúsculas con guion bajo (snake_case), "
                    "sin guiones ni mayúsculas; con un guion no se puede importar.")
        layer = p.parent.name.lower()
        if layer and any(p.stem.endswith("_" + w) for w in {layer, layer.removesuffix("s")}):
            return f"`{path}`: sobra el final `_{layer.removesuffix('s')}`; la carpeta `{p.parent.name}/` ya indica la capa."
    elif p.suffix in (".java", ".cs") and not re.fullmatch(r"[A-Z][A-Za-z0-9]*", p.stem):
        lang = "Java" if p.suffix == ".java" else "C#"
        return f"`{path}`: en {lang} el archivo se llama igual que su clase pública, en PascalCase."
    return None


def _read(workspace: Workspace, rel: str) -> str | None:
    path = workspace.resolve(rel)
    return path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.is_file() else None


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
