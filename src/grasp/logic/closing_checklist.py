"""El checklist de cierre del manual (apartado 10): lo que se repasa antes de dar un paso por terminado.

Algunos puntos los puede comprobar Grasp sin IA, con los avisos del código (logic/code_checks.py), las reglas de
dependencias del perfil y el último resultado de «Comprobar». Esos salen ya marcados o con lo que falla. El resto
solo los puede juzgar la persona: Grasp los recuerda, pero no los marca por ella.
"""
from dataclasses import dataclass

from grasp.domain.project_profile import ProjectProfile
from grasp.logic.code_checks import Finding, check
from grasp.logic.code_structure import analyze, find_violations

OK, WARNING = "ok", "aviso"  # lo que dice la comprobación automática; None: lo juzga la persona
MAX_DETAILS = 3


@dataclass(frozen=True)
class Item:
    text: str
    auto: str | None = None
    details: tuple[str, ...] = ()

    def as_dict(self) -> dict:
        return {"text": self.text, "auto": self.auto, "details": list(self.details)}


TESTS = "Los tests pasan."
ROLE = "Cada pieza está en su rol por lo que ES, no por su tema."
IMPORT_TEST = "El dominio pasa el test del import: no toca archivos, red ni pantalla, ni depende de capas de fuera."
VALID = "Cada clase nace válida por su constructor."
VERBS = "Cada verbo tiene su test: el caso feliz y el borde que lo rompe."
EDGES = "Bordes probados: vacío, 0, 1, muchos, tiempo agotado, a medias."
ERRORS = "Ningún error tragado."
WRITES = "Si hay varias escrituras, sé qué queda si falla a la mitad."
PATTERN_PAIN = "Cada patrón usado tiene su dolor nombrado."
NO_SPECULATION = "Ningún patrón especulativo (si no hace falta hoy, fuera)."
LADDER = "Paré en el primer peldaño de la escalera de la pereza que aguantaba."
NAMES = "Nombres: métodos con verbo + objeto, variables con el nombre de lo que guardan, clases que dicen su trabajo."

CORE_KINDS = ("world_in_core", "io_in_model")
ERROR_KINDS = ("hidden_error", "bare_except", "empty_catch")
NAME_KINDS = ("vague_name",)


def _from_findings(text: str, findings: list[Finding], kinds: tuple[str, ...], extra: list[str] = ()) -> Item:
    # una línea con dos avisos (p. ej. un except que lo atrapa todo y devuelve None) se nombra una vez
    found = list(dict.fromkeys(f"`{f.path}`, línea {f.line}" for f in findings if f.kind in kinds)) + list(extra)
    if not found:
        return Item(text, OK)
    more = [f"y {len(found) - MAX_DETAILS} más"] if len(found) > MAX_DETAILS else []
    return Item(text, WARNING, tuple(found[:MAX_DETAILS] + more))


def _tests(status: str | None) -> Item:
    if status == "verde":
        return Item(TESTS, OK)
    if status == "rojo":
        return Item(TESTS, WARNING, ("Alguno falla: pulsa «Comprobar» para ver cuál.",))
    if status == "sin_tests":
        return Item(TESTS, WARNING, ("El proyecto no tiene tests.",))
    return Item(TESTS, None, ("Sin comprobar desde el último cambio: pulsa «Comprobar».",))


def closing_checklist(sources: dict[str, str], profile: ProjectProfile, tests_status: str | None) -> list[Item]:
    """Los puntos del checklist, en el orden del manual. sources: ruta → código; tests_status: el último resultado
    de «Comprobar» si el código no ha cambiado desde entonces (None si no se sabe)."""
    findings = [f for path, code in sources.items() for f in check(path, code)]
    violations = [str(v) for v in find_violations(analyze(sources, profile), profile)] if profile.forbidden else []
    return [
        _tests(tests_status),
        Item(ROLE),
        _from_findings(IMPORT_TEST, findings, CORE_KINDS, violations),
        Item(VALID),
        Item(VERBS),
        Item(EDGES),
        _from_findings(ERRORS, findings, ERROR_KINDS),
        Item(WRITES),
        Item(PATTERN_PAIN),
        Item(NO_SPECULATION),
        Item(LADDER),
        _from_findings(NAMES, findings, NAME_KINDS),
    ]
