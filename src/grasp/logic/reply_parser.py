"""Leer la respuesta del modelo en el modo Editar: qué archivos propone, con qué contenido, qué trozos
BUSCAR/REEMPLAZAR trae y si ha escrito el documento de requisitos en el chat.

Lógica pura: recibe texto y devuelve FileEdit y Replacement. No lee ni escribe archivos.
"""
import re
import textwrap

from grasp.domain.file_change import FileEdit, Replacement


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


CODE_BLOCK = re.compile(r"^[ \t]*(?P<fence>```|~~~)(?P<lang>[\w#+]*)[^\n]*\n(?P<code>.*?)^[ \t]*(?P=fence)", re.M | re.S)

# Un documento Markdown (```markdown) con bloques de código dentro (p. ej. el árbol de carpetas en REQUISITOS.md):
# el primer ``` de dentro cerraría el documento y se perdería el resto. normalize_fences busca dónde acaba de
# verdad y cambia sus marcas de fuera por ~~~ (también válidas en Markdown), que un ``` de dentro no cierra.
# La misma regla está en web/static/js/render.js (normalizeFences) para que el chat lo muestre igual.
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


SR_BLOCK = re.compile(r"^[ \t]*<{5,9}[ \t]*BUSCAR[^\n]*\n(?P<search>.*?)^[ \t]*={5,9}[ \t]*\n(?P<replace>.*?)"
                      r"^[ \t]*>{5,9}[ \t]*REEMPLAZAR[^\n]*(?:\n|\Z)", re.M | re.S | re.I)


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
