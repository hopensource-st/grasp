"""«Lo escribo yo»: el interruptor con el que la persona escribe su código y Grasp no lo toca.

Por defecto, el modo Editar escribe lo que haga falta (documentos, tests y código), siempre con permiso y siguiendo
el diseño. Con «Lo escribo yo» activado, Grasp sigue proponiendo documentos y tests, pero ningún archivo de código:
dice qué clases y métodos hacen falta, la persona los escribe y pide «Revisar mi intento».
Se comprueba aquí, sin IA: el modelo recibe la regla, pero un modelo pequeño no siempre obedece.
"""
import re

from grasp.domain.file_change import FileChange
from grasp.domain.project_profile import ProjectProfile

TEST_FILE = re.compile(r"(^|/)(tests?/|test_[^/]*$|[^/]*_test\.py$|[^/]*Tests?\.(java|kt|cs)$)")
WRITE_IT = "Con «Lo escribo yo» activado, el código lo escribes tú: hazlo en tu editor y pide «Revisar mi intento»."


def is_test(path: str) -> bool:
    return bool(TEST_FILE.search(path))


def is_code(path: str, profile: ProjectProfile) -> bool:
    """Código de la aplicación: lo que «Lo escribo yo» reserva a la persona (los tests no cuentan)."""
    return path.endswith(profile.source_suffixes) and not is_test(path)


def split_own_code(changes: list[FileChange], profile: ProjectProfile) -> tuple[list[FileChange], list[str]]:
    """(los cambios que Grasp puede aplicar, el motivo de cada archivo de código que se queda fuera)."""
    allowed, blocked = [], []
    for change in changes:
        if is_code(change.path, profile):
            blocked.append(f"`{change.path}`: no se ha tocado. {WRITE_IT}")
        else:
            allowed.append(change)
    return allowed, blocked
