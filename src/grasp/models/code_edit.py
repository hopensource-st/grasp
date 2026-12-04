"""Cambios de código propuestos por el modelo: entenderlos, comprobarlos, aplicarlos y deshacerlos.

El modelo no escribe archivos: responde con el contenido COMPLETO de cada archivo que cambia.
Grasp calcula las diferencias, las enseña y solo escribe cuando el usuario lo aprueba.
ponytail: archivo completo y no "buscar/reemplazar" porque los modelos pequeños no copian texto exacto
de forma fiable; volver a buscar/reemplazar si se usan modelos grandes con archivos enormes.
"""
import difflib
import re
import textwrap
from dataclasses import dataclass, replace
from pathlib import PurePosixPath

from grasp.models import python_merge
from grasp.models.workspace import Workspace, WorkspaceError

EDIT_INSTRUCTIONS = """\
MODO EDITAR: la persona YA te ha pedido que cambies su código. Esto anula la regla de no dar la solución: \
no hagas preguntas, propón los cambios ahora. Si se sale del paso actual del plan, hazlo igual y dilo en una frase.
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
    r"(?:[ \t]*\n)?[ \t]*(?P<fence>```|~~~)[^\n]*\n(?P<code>.*?)^[ \t]*(?P=fence)",  # puede ir sangrado (en una lista)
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


CODE_BLOCK = re.compile(r"^[ \t]*(?P<fence>```|~~~)(?P<lang>[\w#+]*)[^\n]*\n(?P<code>.*?)^[ \t]*(?P=fence)", re.M | re.S)

# Un documento Markdown (```markdown) con bloques de código dentro (p. ej. el árbol de carpetas en REQUISITOS.md):
# el primer ``` de dentro cerraría el documento y se perdería el resto. normalize_fences busca dónde acaba de
# verdad y cambia sus marcas de fuera por ~~~ (también válidas en Markdown), que un ``` de dentro no cierra.
# La misma regla está en index.html (normalizeFences) para que el chat lo muestre igual.
FENCE_LINE = re.compile(r"^[ \t]*```(?P<lang>[\w#+.-]*)[^\n]*$", re.M)
DOC_LANGS = {"markdown", "md"}


def _pairs_ok(fences: list[re.Match]) -> bool:
    """Se emparejan como bloques normales: abre cualquiera y cierra uno sin lenguaje."""
    return len(fences) % 2 == 0 and all(not f["lang"] for f in fences[1::2])


def _doc_end(rest: list[re.Match]) -> int | None:
    """Posición (en rest) de la marca que cierra el documento: la última sin lenguaje tal que lo de dentro
    y lo de después se emparejan bien. Si ninguna lo cumple (el modelo dejó una marca suelta de más), la última
    con lo de dentro bien emparejado. None si no hay ninguna."""
    bare = [j for j in range(len(rest) - 1, -1, -1) if not rest[j]["lang"] and _pairs_ok(rest[:j])]
    return next((j for j in bare if _pairs_ok(rest[j + 1:])), bare[0] if bare else None)


def _md_sections(doc: str) -> tuple[str, list[tuple[str, str]]]:
    """(lo que va antes del primer "## ", [(título en minúsculas, texto de la sección)]).
    Los "## " dentro de bloques de código no cuentan."""
    head, sections, fence = [], [], None
    for line in doc.splitlines(keepends=True):
        mark = line.lstrip()[:3]
        if mark in ("```", "~~~"):
            fence = None if fence == mark else (fence or mark)
        if fence is None and line.startswith("## "):
            sections.append([line[3:].strip().lower(), line])
        elif sections:
            sections[-1][1] += line
        else:
            head.append(line)
    return "".join(head), [(t, s) for t, s in sections]


def merge_markdown(old: str, new: str) -> str | None:
    """Si a la propuesta le faltan secciones "## " que tiene el archivo, se conservan: las que trae sustituyen
    a las del mismo título y las nuevas se añaden detrás de la que las precede en la propuesta.
    None si no falta ninguna (la propuesta es el documento entero)."""
    old_head, old_secs = _md_sections(old)
    new_head, new_secs = _md_sections(new)
    new_by_title = dict(new_secs)
    if not old_secs or all(t in new_by_title for t, _ in old_secs):
        return None
    result = [(t, new_by_title.get(t, s)) for t, s in old_secs]
    after = None  # título de la sección anterior en la propuesta
    for t, s in new_secs:
        if t not in dict(old_secs):
            at = next((i + 1 for i, (rt, _) in enumerate(result) if rt == after), len(result))
            result.insert(at, (t, s if s.endswith("\n\n") else s.rstrip("\n") + "\n\n"))
        after = t
    head = new_head if new_head.strip() else old_head
    return head + "".join(s if s.endswith("\n") else s + "\n" for _, s in result)


def normalize_fences(text: str) -> str:
    fences = list(FENCE_LINE.finditer(text))
    swaps = []  # marcas que pasan de ``` a ~~~
    k = 0
    while k < len(fences):
        if fences[k]["lang"].lower() in DOC_LANGS:
            end = _doc_end(fences[k + 1:])
            if end:  # 0 o None: no hay bloques dentro (o no se sabe): se deja como está
                swaps += [fences[k], fences[k + 1 + end]]
                after = fences[k + 2 + end:]
                if len(after) % 2 and _pairs_ok(after[:-1]) and not after[-1]["lang"]:
                    swaps.append(after[-1])  # la marca suelta del final: sobra y convertiría el resto en código
                    break
                k += end + 2
                continue
        k += 2  # un bloque normal: su apertura y su cierre
    for f in sorted(swaps, key=lambda f: f.start(), reverse=True):
        stray = f is swaps[-1] and len(swaps) % 2
        text = text[:f.start()] + ("" if stray else f[0].replace("```", "~~~", 1)) + text[f.end():]
    return text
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
    reply = normalize_fences(reply)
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


# --- Ediciones precisas (modelos grandes, por API): solo el trozo que cambia ---
# Los modelos grandes copian el texto exacto de forma fiable: en vez del archivo (o la clase) entero, escriben
# qué líneas hay ahora y cómo quedan. Gastan muchos menos tokens y no pueden cambiar lo que no se pidió.
REPLACE_INSTRUCTIONS = """\
MODO EDITAR: la persona ya te ha pedido el cambio: hazlo ahora, sin preguntas. Si se sale del paso actual \
del plan, hazlo igual y dilo en una frase.
1. Explica cada cambio en UNA línea: `archivo`: qué cambia y por qué (el concepto, en pocas palabras). \
Sin introducción ni resumen.
2. En un archivo que ya existe, escribe solo el trozo que cambia, así:

archivo: ruta/del/archivo.py
<<<<<<< BUSCAR
las líneas que hay ahora, copiadas tal cual (con su sangría), las justas para que no se repitan en el archivo
=======
cómo quedan esas líneas
>>>>>>> REEMPLAZAR

Varios trozos: un bloque por trozo, en el orden del archivo. Para quitar líneas, deja vacío lo de REEMPLAZAR.
3. Archivo nuevo: "archivo: ruta" y debajo el archivo entero en un bloque de código.
4. Borrar un archivo: una línea "borrar: ruta" y por qué.
Solo archivos que te han compartido o que aparecen en el mapa, con su ruta exacta.
"""

SR_BLOCK = re.compile(r"^[ \t]*<{5,9}[ \t]*BUSCAR[^\n]*\n(?P<search>.*?)^[ \t]*={5,9}[ \t]*\n(?P<replace>.*?)"
                      r"^[ \t]*>{5,9}[ \t]*REEMPLAZAR[^\n]*(?:\n|\Z)", re.M | re.S | re.I)


@dataclass
class Replacement:
    path: str | None  # None: el modelo no dijo el archivo
    search: str
    replace: str


def split_replacements(reply: str, known_paths: list[str] = ()) -> tuple[list[Replacement], str]:
    """Los bloques BUSCAR/REEMPLAZAR de la respuesta y el resto del texto sin ellos (ahí pueden venir archivos
    nuevos o "borrar:", que lee parse_edits). Un bloque sin ruta cerca es del mismo archivo que el anterior."""
    blocks, path = [], None
    for m in SR_BLOCK.finditer(reply):
        path = _path_nearby(reply[:m.start()], list(known_paths)) or path
        blocks.append(Replacement(path, m["search"], m["replace"]))
    rest = SR_BLOCK.sub("", reply)
    # los modelos suelen meter los bloques entre ```: sin ellos, esas marcas quedan vacías y sobran
    return blocks, CODE_BLOCK.sub(lambda b: b[0] if b["code"].strip() else "", rest)


def _indent(line: str) -> str:
    return line[:len(line) - len(line.lstrip())]


def replace_once(text: str, search: str, replace: str) -> tuple[str, str]:
    """(texto con el trozo cambiado, "") o (texto sin tocar, el problema). Primero busca el trozo exacto; si no
    está, línea a línea sin contar la sangría ni los espacios del final (los modelos a veces los cambian), y
    entonces mueve la sangría de lo nuevo para que encaje donde estaba lo viejo."""
    if not search.strip():
        return text, "el trozo a buscar está vacío"
    # exacto, pero empezando en una línea: a mitad de línea faltaría su sangría y lo nuevo quedaría descolocado
    starts = [m.start() for m in re.finditer(r"(?m)^" + re.escape(search), text)]
    if len(starts) == 1:
        return text[:starts[0]] + replace + text[starts[0] + len(search):], ""
    if len(starts) > 1:
        return text, "el trozo a buscar aparece varias veces"
    lines = text.splitlines(keepends=True)
    want = search.strip("\n").splitlines()
    stripped = [w.strip() for w in want]
    hits = [i for i in range(len(lines) - len(want) + 1)
            if [line.strip() for line in lines[i:i + len(want)]] == stripped]
    if len(hits) != 1:
        return text, "no encuentro el trozo a buscar" if not hits else "el trozo a buscar aparece varias veces"
    i = hits[0]
    have, wrote = _indent(lines[i]), _indent(next(w for w in want if w.strip()))
    new = []
    for line in replace.strip("\n").splitlines():
        if line.startswith(wrote):  # misma sangría relativa, colgada de la del archivo
            line = have + line[len(wrote):]
        new.append(line)
    tail = "\n" if lines[i + len(want) - 1].endswith("\n") else ""
    return "".join(lines[:i]) + ("\n".join(new) + tail if new else "") + "".join(lines[i + len(want):]), ""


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
