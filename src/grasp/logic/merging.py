"""Encajar texto nuevo en el que ya había: secciones de Markdown, trozos BUSCAR/REEMPLAZAR y omisiones.

Lógica pura: recibe textos y devuelve textos. (La fusión de Python está en models/python_merge.py.)
"""
import re


# Comentarios con los que los modelos se saltan código ("# ... resto igual"): aplicarlos borraría ese código
OMISSION = re.compile(r"^\s*(?:#|//|/\*|<!--)\s*(?:\.\.\.|…|\(?resto|el resto|sin cambios|igual que antes|existing code)",
                      re.M | re.I)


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
