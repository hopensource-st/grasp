"""El límite del modo Editar: documentos, tests y arreglos pequeños. El código de verdad lo escribe la persona.

Grasp enseña a diseñar y a pensar: si la IA escribe el código grande, la persona aprueba sin entender. Por eso, en
cada propuesta, un archivo de código puede cambiar como mucho MAX_LINES líneas, y no se crean archivos de código
nuevos. Los documentos (DISEÑO.md, REQUISITOS.md...) y los tests no tienen límite: son diseño y comprobación.
Se comprueba aquí, sin IA: el modelo recibe la regla, pero un modelo pequeño no siempre obedece.
"""
import re

from grasp.domain.file_change import FileChange
from grasp.domain.project_profile import ProjectProfile
from grasp.logic.code_checks import added_lines

MAX_LINES = 10
TEST_FILE = re.compile(r"(^|/)(tests?/|test_[^/]*$|[^/]*_test\.py$|[^/]*Tests?\.(java|kt|cs)$)")
WRITE_IT = ("Escríbelo tú en tu editor y pide «Revisar mi intento»: así el código grande lo piensas tú y Grasp te "
            "corrige.")


def is_test(path: str) -> bool:
    return bool(TEST_FILE.search(path))


def changed_lines(old: str | None, new: str | None) -> int:
    """Cuántas líneas toca el cambio: las nuevas o cambiadas, o las borradas si son más."""
    added = len(added_lines(old, new or "")) if new is not None else 0
    removed = len(added_lines(new, old or "")) if old is not None else 0
    return max(added, removed)


def over_limit(change: FileChange, profile: ProjectProfile) -> str | None:
    """El motivo si el cambio se pasa del límite, o None si se puede aplicar."""
    if not change.path.endswith(profile.source_suffixes) or is_test(change.path):
        return None  # documentos, configuración y tests: sin límite
    if change.old is None:
        return (f"`{change.path}` es un archivo de código nuevo: el modo Editar no crea código, solo documentos, tests "
                f"y arreglos de hasta {MAX_LINES} líneas. {WRITE_IT}")
    lines = changed_lines(change.old, change.new)
    if lines > MAX_LINES:
        what = "borrarlo" if change.new is None else f"el cambio toca {lines} líneas"
        return (f"`{change.path}`: {what}, y el modo Editar solo aplica arreglos de hasta {MAX_LINES} líneas por "
                f"archivo. {WRITE_IT}")
    return None


def split_by_limit(changes: list[FileChange], profile: ProjectProfile) -> tuple[list[FileChange], list[str]]:
    """(los cambios que se pueden aplicar, el motivo de cada uno que se queda fuera)."""
    allowed, blocked = [], []
    for change in changes:
        reason = over_limit(change, profile)
        (blocked if reason else allowed).append(reason or change)
    return allowed, blocked
