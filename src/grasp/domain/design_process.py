"""El proceso de diseño que enseña Grasp: sus partes, en qué documento va cada una y en cuál está el proyecto.

Nueve partes a nivel de sistema; la inmersión baja al nivel de objetos con sus propias subpartes:

    1. Aclarar  2. Requisitos  3. Escala                          → REQUISITOS.md (el qué)
    4. Contratos  5. Arquitectura  6. Datos                       → DISEÑO.md (el cómo)
    7. Inmersión: fichas, relaciones, secuencia, estados, blindar (y recursos XML en Android)
    8. Cuellos de botella y evaluación  9. Plan

Una parte está hecha cuando su sección está en alguno de los dos documentos: Grasp sabe en cuál estáis sin
preguntar al modelo. Las secciones del proceso antiguo cuentan por su equivalente («## Clases» son las fichas,
«## Pseudocódigo» la secuencia), así un proyecto empezado antes sigue desde la primera parte que le falte.

Ese es el ciclo completo (una aplicación nueva): la persona lo elige con «Desarrollo nuevo», y si no hay carpeta
abierta lo acordado se guarda como borrador de la conversación. Sin plan también puede hacer una pregunta suelta.
Con el plan hecho, elige en cada pregunta: seguir el paso del plan, diseñar una funcionalidad nueva, reestructurar
(lo mismo, organizado de otra forma), arreglar un fallo o un cambio pequeño.
En un proyecto local de una persona, escala, arquitectura y cuellos de botella se resumen en una línea.
"""
import re
import unicodedata
from dataclasses import dataclass

from grasp.domain.documents import DESIGN_FILE, REQUIREMENTS_FILE

SYSTEM, OBJECTS = "sistema", "objetos"     # nivel de cada parte
# con plan: seguir el paso, o un cambio de uno de cuatro tipos. Funcionalidad y reestructurar tienen archivo propio en
# cambios/ (domain/work_item.py); arreglar un fallo y el cambio pequeño, no: su registro es el test que los comprueba
STEP, FEATURE, RESTRUCTURE, BUGFIX, CHANGE = "paso", "funcionalidad", "reestructurar", "arreglo", "cambio"
WORK_CYCLES = (FEATURE, RESTRUCTURE)
NEW, FREE = "nuevo", "suelta"  # sin plan: desarrollo nuevo (las nueve partes, también sin carpeta) o pregunta suelta
CYCLES = (STEP, FEATURE, RESTRUCTURE, BUGFIX, CHANGE, NEW, FREE)

# «- Alcance: local, una persona», también con negritas («- **Alcance:** local») y sin guion: los modelos pequeños
# lo olvidan, y sin la línea Escala y Cuellos de botella no se aligeran
SCOPE = re.compile(r"^[ \t]*(?:[-*][ \t]+)?\**alcance\**[ \t]*:[ \t*]*(?P<value>.*?)[ \t*]*\r?$", re.M | re.I)
HEADING = re.compile(r"^#{2,3}[ \t]*(.+?)[ \t]*\r?$", re.M)


def plain(text: str) -> str:
    """Minúsculas y sin tildes: «## Pseudocodigo» cuenta como «## Pseudocódigo»."""
    return unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()


def headings(document: str | None) -> set[str]:
    """Títulos de sección (## y ###) del documento, en minúsculas y sin tildes."""
    return {plain(h) for h in HEADING.findall(document or "")}


@dataclass(frozen=True)
class Part:
    key: str               # nombre interno; sus textos para el modelo están en prompts/process_scripts.py
    heading: str           # la sección que escribe y que la deja hecha
    document: str          # REQUIREMENTS_FILE o DESIGN_FILE
    marks: tuple[str, ...]  # cómo empiezan (sin tildes) los títulos que la cuentan hecha, también los antiguos
    level: str = SYSTEM
    light_when_local: bool = False  # en un proyecto local de una persona, una sola línea

    def done_in(self, found: set[str]) -> bool:
        return any(h.startswith(m) for h in found for m in self.marks)


ACLARAR = Part("aclarar", "Aclarar", REQUIREMENTS_FILE, ("aclarar", "objetivo"))
REQUISITOS = Part("requisitos", "Requisitos funcionales", REQUIREMENTS_FILE, ("requisitos funcionales",))
ESCALA = Part("escala", "Escala", REQUIREMENTS_FILE, ("escala",), light_when_local=True)
CONTRATOS = Part("contratos", "Contratos", DESIGN_FILE, ("contratos",))
ARQUITECTURA = Part("arquitectura", "Arquitectura de alto nivel", DESIGN_FILE, ("arquitectura", "stack"),
                    light_when_local=True)
DATOS = Part("datos", "Datos", DESIGN_FILE, ("datos", "modelo de datos"))
FICHAS = Part("fichas", "Fichas de clase", DESIGN_FILE, ("fichas", "clases"), OBJECTS)
RELACIONES = Part("relaciones", "Relaciones", DESIGN_FILE, ("relaciones",), OBJECTS)
SECUENCIA = Part("secuencia", "Secuencia", DESIGN_FILE, ("secuencia", "pseudocodigo"), OBJECTS)
ESTADOS = Part("estados", "Estados", DESIGN_FILE, ("estados",), OBJECTS)
BLINDAR = Part("blindar", "Blindar", DESIGN_FILE, ("blindar",), OBJECTS)
RECURSOS_XML = Part("recursos_xml", "Recursos XML", DESIGN_FILE, ("recursos xml",), OBJECTS)
CUELLOS = Part("cuellos", "Cuellos de botella", DESIGN_FILE, ("cuellos de botella",), light_when_local=True)
PLAN = Part("plan", "Plan de implementación", DESIGN_FILE, ("plan",))

# las nueve partes de nivel de sistema, con el nombre que ve la persona; la 7 son las subpartes de objetos
SYSTEM_PARTS = ("Aclarar", "Requisitos", "Escala", "Contratos", "Arquitectura", "Datos", "Inmersión",
                "Cuellos de botella y evaluación", "Plan")
INMERSION = 7


def full_cycle(xml: bool = False) -> list[Part]:
    """Las partes del ciclo completo, en orden. xml=True (Android): con los recursos XML en la inmersión."""
    objects = [FICHAS, RELACIONES, SECUENCIA, ESTADOS, BLINDAR] + ([RECURSOS_XML] if xml else [])
    return [ACLARAR, REQUISITOS, ESCALA, CONTRATOS, ARQUITECTURA, DATOS, *objects, CUELLOS, PLAN]


def current_part(requirements: str | None, design: str | None, xml: bool = False) -> Part:
    """La primera parte cuya sección aún no está en los documentos (el plan, si están todas)."""
    found = headings(requirements) | headings(design)
    parts = full_cycle(xml)
    return next((p for p in parts[:-1] if not p.done_in(found)), parts[-1])


def system_number(part: Part) -> int:
    """En qué parte de las nueve está (1 a 9): las de objetos son la 7, la inmersión."""
    if part.level == OBJECTS:
        return INMERSION
    order = [ACLARAR, REQUISITOS, ESCALA, CONTRATOS, ARQUITECTURA, DATOS, None, CUELLOS, PLAN]
    return order.index(part) + 1


def part_label(part: Part, xml: bool = False) -> str:
    """El número que ve la persona: «3» para Escala; las de objetos, dentro de la inmersión: «7.1», «7.2»..."""
    if part.level != OBJECTS:
        return str(system_number(part))
    objects = [p for p in full_cycle(xml) if p.level == OBJECTS]
    return f"{INMERSION}.{objects.index(part) + 1}"


def is_local(requirements: str | None) -> bool:
    """¿Proyecto local de una persona? Lo dice la línea «- Alcance: local, una persona» de Aclarar.
    Sin esa línea, no: mejor pensar la escala de más que de menos."""
    m = SCOPE.search(requirements or "")
    return bool(m) and plain(m["value"]).startswith("local")
