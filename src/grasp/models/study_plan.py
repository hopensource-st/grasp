"""Plan de implementación: los pasos pequeños de REQUISITOS.md, escritos como casillas de Markdown.

    - [x] Crear la clase Contacto con validación
    - [ ] Guardar los contactos en SQLite

El primer paso sin marcar es el paso actual: el tutor se centra en él y no se adelanta.
"""
import re
from dataclasses import dataclass

CHECKBOX = re.compile(r"^[ \t]*[-*][ \t]+\[(?P<mark>[ xX])\][ \t]+(?P<text>.+?)[ \t]*$", re.M)


@dataclass(frozen=True)
class Step:
    text: str
    done: bool


def parse_steps(document: str) -> list[Step]:
    return [Step(m["text"], m["mark"] != " ") for m in CHECKBOX.finditer(document)]


def current_index(steps: list[Step]) -> int | None:
    """Posición del primer paso sin hacer, o None si están todos hechos (o no hay pasos)."""
    return next((i for i, s in enumerate(steps) if not s.done), None)


def mark_done(document: str, index: int) -> str:
    """El documento con la casilla número `index` marcada. El resto queda igual, letra por letra."""
    m = list(CHECKBOX.finditer(document))[index]
    return document[:m.start("mark")] + "x" + document[m.end("mark"):]


def step_note(steps: list[Step]) -> str | None:
    """Mensaje para el modelo: en qué paso estáis. None si no hay plan."""
    i = current_index(steps)
    if not steps:
        return None
    if i is None:
        return "Todos los pasos del plan están hechos. Ayuda a revisar el conjunto o a añadir pasos nuevos al plan."
    done = [s.text for s in steps if s.done]
    return (f"PASO ACTUAL ({i + 1} de {len(steps)}): {steps[i].text}\n"
            + (f"Ya hechos: {'; '.join(done)}.\n" if done else "")
            + "Céntrate solo en este paso: no adelantes código ni conceptos de los pasos siguientes. "
              "Cuando el paso esté terminado y la persona lo entienda, dile que pulse «Paso hecho».")
