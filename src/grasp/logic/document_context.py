"""Qué parte de los documentos y del mapa se envía al modelo cuando no caben enteros (inmersión 1 de DISEÑO.md).

Sin IA y de menos a más recorte, hasta que cabe:
1. Enteros, si caben: en un proyecto pequeño no se pierde nada.
2. Por secciones: enteras la de la parte actual si ya existe (el plan, por ejemplo), la de la anterior (de la que
   parte lo que se está haciendo) y las decisiones del proyecto; de las demás, solo el título, y de
   las fichas, su nombre y su responsabilidad (el índice). Las fichas que nombra la pregunta o que corresponden a
   los archivos marcados van enteras. El modelo sabe así qué existe, aunque no lo vea todo.
3. Si aún no cabe, se corta: el total nunca pasa de lo que le toca.

El mapa igual: entero si cabe; si no, la lista de archivos sin el diagrama; si no, solo los archivos relevantes.
"""
import re
from collections.abc import Callable
from pathlib import PurePosixPath

from grasp.domain.conversation import estimate_tokens
from grasp.domain.design import Design
from grasp.domain.design_process import plain
from grasp.prompts.context import CUT_NOTE

SECTION = re.compile(r"^##[ \t]+(.+?)[ \t]*$")
FENCE = re.compile(r"^[ \t]*(```|~~~)")
WORD = re.compile(r"\w+")
MAP_FILE_LINE = re.compile(r"^- `(?P<path>[^`]+)`")


def split_sections(document: str) -> tuple[str, list[tuple[str, str]]]:
    """(lo que va antes del primer «##», [(título, texto con su título)]). Un «##» dentro de código no cuenta."""
    preamble: list[str] = []
    sections: list[tuple[str, list[str]]] = []
    fence = False
    for line in document.replace("\r\n", "\n").split("\n"):
        m = None if fence else SECTION.match(line)
        if m:
            sections.append((m[1], [line]))
        else:
            (sections[-1][1] if sections else preamble).append(line)
        fence ^= bool(FENCE.match(line))
    return "\n".join(preamble), [(title, "\n".join(lines).rstrip()) for title, lines in sections]


def words(text: str) -> set[str]:
    """Las palabras de un texto, sin tildes ni mayúsculas: para ver si nombra una ficha o un archivo."""
    return {w for w in WORD.findall(plain(text))}


def cut(text: str, budget: int) -> str:
    """El texto recortado para que no pase de `budget` tokens, avisando de que falta el final."""
    if estimate_tokens(text) <= budget:
        return text
    keep = max(0, (budget - estimate_tokens(CUT_NOTE) - 1) * 3)  # -1: estimate_tokens redondea hacia arriba
    return text[:keep].rstrip() + "\n" + CUT_NOTE


def condense(document: str, keep: Callable[[str], bool], relevant: Callable[[str], bool]) -> str:
    """El documento por secciones: enteras las que pide `keep(título)`; de las demás, el título, y de sus fichas el
    índice (nombre: responsabilidad), salvo las que pide `relevant(nombre)`, que van enteras."""
    preamble, sections = split_sections(document)
    title = next((line for line in preamble.split("\n") if line.startswith("# ")), "")
    out = [title] if title else []
    for heading, text in sections:
        if keep(heading):
            out.append(text)
            continue
        cards = Design.parse(text).cards
        if not cards:
            out.append(f"## {heading} (resumida)")
            continue
        out.append(f"## {heading} (índice)")
        out += [c.render().replace("\r\n", "\n").rstrip() if relevant(c.name) else f"- {c.name}: {c.responsibility}"
                for c in cards]
    return "\n".join(out)


def fit_documents(documents: list[tuple[str, str]], budget: int | None, keep: Callable[[str], bool],
                  relevant: Callable[[str], bool]) -> tuple[list[tuple[str, str]], bool]:
    """Los documentos [(nombre, texto)] que caben en `budget` tokens, y si se han resumido. budget None: sin límite."""
    if budget is None or sum(estimate_tokens(t) for _, t in documents) <= budget:
        return documents, False
    condensed = [(name, condense(text, keep, relevant)) for name, text in documents]
    total = sum(estimate_tokens(t) for _, t in condensed)
    if total > budget:  # aún no cabe: cada uno se corta en proporción a lo que ocupa
        condensed = [(name, cut(text, budget * estimate_tokens(text) // total)) for name, text in condensed]
    return condensed, True


def fit_map(project_map: str, budget: int | None, relevant: Callable[[str], bool]) -> tuple[str, bool]:
    """El mapa que cabe en `budget` tokens, y si se ha resumido. relevant(ruta): archivos que importan ahora."""
    if budget is None or estimate_tokens(project_map) <= budget:
        return project_map, False
    lines = project_map.replace("\r\n", "\n").split("\n")
    files = [line for line in lines if line.startswith("#") or MAP_FILE_LINE.match(line)]  # sin diagrama ni detalle
    text = "\n".join(files)
    if estimate_tokens(text) > budget:
        text = "\n".join(line for line in files
                         if line.startswith("#") or relevant(MAP_FILE_LINE.match(line)["path"]))
    return cut(text, budget), True


def path_matches(path: str, names: set[str]) -> bool:
    """¿El archivo se llama como alguna de esas palabras? models/contacto.py ↔ «contacto»."""
    return plain(PurePosixPath(path).stem).replace("_", "") in names
