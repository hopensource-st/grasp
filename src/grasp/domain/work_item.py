"""Un cambio con archivo propio: una funcionalidad nueva o una reestructuración, cada una en cambios/<nombre>.md.

Un proyecto tiene un solo REQUISITOS.md y un solo DISEÑO.md, pero muchas funcionalidades a lo largo de su vida. Cada
una se diseña en su archivo, sin mezclarse con el proyecto ni con las demás:

    # Funcionalidad: Exportar a PDF

    - Tipo: funcionalidad
    - Estado: en curso

    ## Frase
    La persona necesita que, cuando ..., la aplicación ..., porque ...

    ## Contratos que cambian
    No hace falta: no hay operaciones públicas nuevas.

Como en el proyecto, una parte está hecha cuando su sección está en el archivo. Algunas se pueden saltar («No hace
falta: ...»): decidir que algo no hace falta también es diseñar, y el motivo queda escrito. Al terminar, lo importante
se integra en DISEÑO.md (logic/work_integration.py) y el estado pasa a «integrado».

Los arreglos de fallos y los cambios pequeños no tienen archivo: su registro es el test que los comprueba.
"""
import re
from dataclasses import dataclass

from grasp.domain.design_process import FEATURE, RESTRUCTURE, headings, plain

WORK_DIR = "cambios"
KINDS = {FEATURE: "Funcionalidad", RESTRUCTURE: "Reestructurar"}  # tipo → cómo empieza el título del archivo
IN_PROGRESS, INTEGRATED = "en curso", "integrado"
SKIP_PREFIX = "No hace falta:"
MAX_SLUG = 60

FIELD = re.compile(r"^[ \t]*[-*][ \t]+\**(?P<key>tipo|estado)\**[ \t]*:[ \t*]*(?P<value>.*?)[ \t*]*\r?$", re.M | re.I)
TITLE = re.compile(r"^#[ \t]+(?:[^:\n]+:[ \t]*)?(?P<name>.+?)[ \t]*\r?$", re.M)
SECTION = re.compile(r"^##[ \t]+(?P<heading>.+?)[ \t]*\r?\n(?P<body>.*?)(?=^##[ \t]|\Z)", re.M | re.S)


class WorkError(ValueError):
    """Algo que no se puede hacer con un cambio, con el motivo escrito para la persona."""


@dataclass(frozen=True)
class WorkPart:
    key: str              # nombre interno: su formulario está en logic/part_forms.py y su guion en prompts/
    heading: str          # la sección que la deja hecha
    skippable: bool = False


FRASE = WorkPart("frase", "Frase")
CONTRATOS = WorkPart("contratos", "Contratos que cambian", skippable=True)
FICHAS = WorkPart("fichas", "Fichas", skippable=True)
COMPORTAMIENTO = WorkPart("comportamiento", "Comportamiento", skippable=True)
BLINDAR = WorkPart("blindar", "Blindar")
EVALUAR = WorkPart("evaluar", "Evaluar")
PASOS = WorkPart("pasos", "Pasos")
DUELE = WorkPart("duele", "Qué duele")
AHORA = WorkPart("ahora", "Cómo es ahora")
RED = WorkPart("red", "Lo que no puede cambiar")

PARTS = {
    FEATURE: (FRASE, CONTRATOS, FICHAS, COMPORTAMIENTO, BLINDAR, EVALUAR, PASOS),
    # primero se fija con tests lo que hay; después se mueven piezas en pasos pequeños
    RESTRUCTURE: (DUELE, AHORA, FICHAS, RED, PASOS),
}


def slug(name: str) -> str:
    """El nombre del archivo: «Exportar a PDF» → «exportar-a-pdf». Lanza WorkError si no queda nada."""
    text = re.sub(r"[^a-z0-9]+", "-", plain(name)).strip("-")[:MAX_SLUG].strip("-")
    if not text:
        raise WorkError("Ponle un nombre con alguna letra o número, p. ej. «Exportar a PDF».")
    return text


def path_of(work_slug: str) -> str:
    return f"{WORK_DIR}/{work_slug}.md"


def new_document(name: str, kind: str) -> str:
    """El archivo recién creado: título, tipo y estado. Lanza WorkError si el tipo no existe o falta el nombre."""
    if kind not in KINDS:
        raise WorkError(f"Tipo de cambio desconocido: «{kind}».")
    name = " ".join(name.split())
    if not name:
        raise WorkError("Ponle un nombre al cambio, p. ej. «Exportar a PDF».")
    return f"# {KINDS[kind]}: {name}\n\n- Tipo: {kind}\n- Estado: {IN_PROGRESS}\n\n"  # el hueco: antes de la 1.ª sección


@dataclass(frozen=True)
class WorkItem:
    slug: str
    name: str
    kind: str
    status: str
    text: str

    @classmethod
    def parse(cls, work_slug: str, text: str) -> "WorkItem | None":
        """El cambio de un archivo de cambios/, o None si no lo es (le falta «- Tipo: funcionalidad»)."""
        fields = {m["key"].lower(): plain(m["value"]) for m in FIELD.finditer(text)}
        kind = next((k for k in KINDS if fields.get("tipo", "").startswith(plain(k)[:8])), None)
        if kind is None:
            return None
        title = TITLE.search(text)
        status = INTEGRATED if fields.get("estado", "").startswith("integrad") else IN_PROGRESS
        return cls(work_slug, title["name"] if title else work_slug, kind, status, text)

    @property
    def path(self) -> str:
        return path_of(self.slug)

    @property
    def parts(self) -> tuple[WorkPart, ...]:
        return PARTS[self.kind]

    def part(self, key: str) -> WorkPart:
        """Lanza WorkError si este tipo de cambio no tiene esa parte."""
        found = next((p for p in self.parts if p.key == key), None)
        if found is None:
            raise WorkError(f"Un cambio de tipo «{self.kind}» no tiene la parte «{key}».")
        return found

    def section(self, part: WorkPart) -> str | None:
        """El texto de la sección de esa parte (sin el título), o None si aún no está."""
        for m in SECTION.finditer(self.text):
            if plain(m["heading"]) == plain(part.heading):
                return m["body"].strip("\n")
        return None

    def is_done(self, part: WorkPart) -> bool:
        return plain(part.heading) in headings(self.text)

    def skip_reason(self, part: WorkPart) -> str | None:
        """El motivo, si la parte se ha saltado («No hace falta: ...»)."""
        first = (self.section(part) or "").strip().split("\n")[0]  # debajo pueden ir las respuestas del formulario
        return first[len(SKIP_PREFIX):].strip().rstrip(".") if first.startswith(SKIP_PREFIX) else None

    @property
    def current(self) -> WorkPart | None:
        """La primera parte sin hacer, o None si están todas (listo para integrar)."""
        return next((p for p in self.parts if not self.is_done(p)), None)

    def as_dict(self) -> dict:
        current = self.current
        return {"slug": self.slug, "name": self.name, "kind": self.kind, "status": self.status, "path": self.path,
                "current": current.key if current else None,
                "number": self.parts.index(current) + 1 if current else len(self.parts),
                "total": len(self.parts),
                "parts": [{"key": p.key, "heading": p.heading, "done": self.is_done(p), "skippable": p.skippable,
                           "skipped": self.skip_reason(p) is not None} for p in self.parts]}
