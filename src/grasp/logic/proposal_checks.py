"""Leer el diseño antes de proponer, comprobado SIN IA: avisos sobre los cambios que propone el modo Editar.

El modelo recibe la instrucción de partir del diseño, pero un modelo pequeño no siempre obedece. Estos avisos no
dependen de él:
- una clase nueva que no tiene ficha en el diseño (el diseño y el código empiezan a separarse);
- un import nuevo que va contra las reglas de dependencias del perfil (la regla de las flechas).
"""
import re

from grasp.domain.file_change import FileChange
from grasp.domain.process import plain
from grasp.domain.project_profile import ProjectProfile
from grasp.logic.code_structure import analyze, find_violations

TEST_FILE = re.compile(r"(^|/)(tests?/|test_[^/]*$|[^/]*_test\.py$|[^/]*Test\.java$)")


def _classes(path: str, text: str | None, profile: ProjectProfile) -> set[str]:
    if not text:
        return set()
    return {c for info in analyze({path: text}, profile) for c in info.classes}


def classes_without_card(changes: list[FileChange], card_names: list[str], profile: ProjectProfile) -> list[str]:
    """Avisos por cada clase nueva que no tiene ficha. Si el proyecto aún no tiene fichas, nada: no hay diseño con
    el que comparar. Los tests no cuentan."""
    if not card_names:
        return []
    known = {plain(n) for n in card_names}
    out = []
    for c in changes:
        if not c.new or not c.path.endswith(profile.source_suffixes) or TEST_FILE.search(c.path):
            continue
        for name in sorted(_classes(c.path, c.new, profile) - _classes(c.path, c.old, profile)):
            if plain(name) not in known:
                out.append(f"La propuesta crea la clase «{name}» (`{c.path}`), que no tiene ficha en DISEÑO.md: el diseño "
                           "y el código empiezan a separarse. Añade su ficha en «Ver diseño» o pide que la incluya.")
    return out


def new_violations(sources: dict[str, str], changes: list[FileChange], profile: ProjectProfile) -> list[str]:
    """Avisos por cada dependencia nueva que va contra las reglas del perfil. sources: el código de ahora."""
    if not profile.forbidden:
        return []
    after = dict(sources)
    for c in changes:
        if c.new is None:
            after.pop(c.path, None)
        elif c.path.endswith(profile.source_suffixes):
            after[c.path] = c.new
    before = {str(v) for v in find_violations(analyze(sources, profile), profile)}
    return [f"La propuesta añade una dependencia al revés: {v}." for v in
            sorted(str(v) for v in find_violations(analyze(after, profile), profile)) if v not in before]

