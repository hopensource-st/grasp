"""El proceso en cada pregunta: qué parte del diseño toca o en qué paso del plan estáis, como mensaje para el modelo.

El plan son casillas de Markdown en DISEÑO.md (o en REQUISITOS.md, en los proyectos del proceso antiguo):

    - [x] Crear la clase Contacto con validación
      - Comprueba: dado un email sin @, cuando creo un Contacto, entonces lanza ValueError
    - [ ] Guardar los contactos en SQLite

El primer paso sin marcar es el paso actual: el tutor se centra en él y no se adelanta.
Las líneas «Comprueba:» bajo un paso son sus criterios de aceptación (Spec Driven Development): los tests
del proyecto deben comprobarlos, y «Paso hecho» no avanza si esos tests fallan.

Antes del plan, el diseño se hace por partes (domain/design_process.py): Grasp sabe en cuál estáis por las secciones que
ya tienen los documentos, y solo le cuenta esa al modelo.
"""
import re
from dataclasses import dataclass

from grasp.domain.documents import DESIGN_FILE, REQUIREMENTS_FILE
from grasp.domain.design_process import (BUGFIX, CHANGE, OBJECTS, STEP, SYSTEM_PARTS, WORK_CYCLES, Part, current_part,
                                  full_cycle, is_local, system_number)
from grasp.domain.work_item import INTEGRATED, WorkItem
from grasp.prompts.process_scripts import (ALL_STEPS_DONE, ANDROID_EXTRA, BUGFIX_NOTE, CHANGE_NOTE, CRITERIA_HEADER,
                                   EDIT_NOTE, EXPLORE_STEP, FINISH_WITH_TESTS, FINISH_WITHOUT_TESTS, FOCUS, LEVELS,
                                   LOCAL_NOTE, NEW_DOCUMENT_TITLE, NO_WORK_NOTE, OBJECTS_TITLE, PART_NOTE, PART_TEXTS,
                                   STACK_NOTE, STEP_HEADER, STEPS_DONE, TESTS_FIRST, WORK_INTEGRATED_NOTE,
                                   WORK_KIND_TITLES, WORK_NOTE, WORK_PART_GOALS, WORK_READY_NOTE)

CHECKBOX = re.compile(r"^[ \t]*[-*][ \t]+\[(?P<mark>[ xX])\][ \t]+(?P<text>.+?)[ \t]*$", re.M)
CRITERION = re.compile(r"^[ \t]+[-*][ \t]+Comprueba:[ \t]*(?P<text>.+?)[ \t]*$", re.M | re.I)  # con sangría
STACK_HEADING = re.compile(r"^#+[ \t]*stack", re.M | re.I)  # «### Stack» en la arquitectura, o «## Stack» a mano


@dataclass(frozen=True)
class Step:
    text: str
    done: bool
    criteria: tuple[str, ...] = ()


def parse_steps(document: str | None) -> list[Step]:
    document = (document or "").replace("\r\n", "\n")
    boxes = list(CHECKBOX.finditer(document))
    ends = [b.start() for b in boxes[1:]] + [len(document)]  # los criterios de un paso van hasta el siguiente paso
    return [Step(b["text"], b["mark"] != " ", tuple(c["text"] for c in CRITERION.finditer(document, b.end(), end)))
            for b, end in zip(boxes, ends)]


def current_index(steps: list[Step]) -> int | None:
    """Posición del primer paso sin hacer, o None si están todos hechos (o no hay pasos)."""
    return next((i for i, s in enumerate(steps) if not s.done), None)


def mark_done(document: str, index: int) -> str:
    """El documento con la casilla número `index` marcada. El resto queda igual, letra por letra."""
    m = list(CHECKBOX.finditer(document))[index]
    return document[:m.start("mark")] + "x" + document[m.end("mark"):]


def plan_document(requirements: str | None, design: str | None) -> tuple[str, str | None]:
    """Dónde está el plan: DISEÑO.md; si no tiene pasos y REQUISITOS.md sí (proceso antiguo), REQUISITOS.md."""
    if not parse_steps(design) and parse_steps(requirements):
        return REQUIREMENTS_FILE, requirements
    return DESIGN_FILE, design


def has_plan(requirements: str | None, design: str | None) -> bool:
    return bool(parse_steps(plan_document(requirements, design)[1]))


def _format(part: Part, requirements: str | None, xml: bool) -> str:
    _, _, full, light = PART_TEXTS[part.key]
    local = part.light_when_local and is_local(requirements)
    return ((light or full) if local else full) + (ANDROID_EXTRA.get(part.key, "") if xml else "")


def _title(part: Part, xml: bool) -> str:
    if part.level != OBJECTS:
        return part.heading.upper()
    objects = [p for p in full_cycle(xml) if p.level == OBJECTS]
    return OBJECTS_TITLE.format(number=objects.index(part) + 1, total=len(objects), title=part.heading.upper())


def part_note(requirements: str | None, design: str | None, xml: bool = False) -> str:
    """Mensaje para el modelo antes del plan: solo la parte actual, para que no lo suelte todo de golpe."""
    part = current_part(requirements, design, xml)
    goal, question, _, _ = PART_TEXTS[part.key]
    number = system_number(part)
    local = part.light_when_local and is_local(requirements)
    done = ", ".join(SYSTEM_PARTS[:number - 1]) or "ninguna"
    if part.level == OBJECTS:  # dentro de la inmersión, también qué subpartes de objetos están hechas
        objects = [p for p in full_cycle(xml) if p.level == OBJECTS]
        inside = [p.heading for p in objects[:objects.index(part)]]
        if inside:
            done += f" (de la inmersión: {', '.join(inside)})"
    return PART_NOTE.format(number=number, title=_title(part, xml), done=done,
                            later=", ".join(SYSTEM_PARTS[number:]) or "ninguna", level=LEVELS[part.level],
                            goal=goal + ("." + LOCAL_NOTE.rstrip(".") if local else ""), question=question,
                            format=_format(part, requirements, xml), heading=part.heading, file=part.document)


def edit_note(requirements: str | None, design: str | None, xml: bool = False) -> str:
    """Modo Editar sin plan: qué sección se puede escribir ahora y en qué documento (Grasp bloquea el código nuevo
    hasta que haya plan, en app/proposals.py). Se guarda de parte en parte, como se ha hablado."""
    part = current_part(requirements, design, xml)
    existing = requirements if part.document == REQUIREMENTS_FILE else design
    title = "" if existing is not None else NEW_DOCUMENT_TITLE[part.document]  # documento nuevo: con su título
    return EDIT_NOTE.format(heading=part.heading, format=_format(part, requirements, xml), title=title,
                            file=part.document)


def is_exploration(step: Step) -> bool:
    return step.text.lower().startswith("explorar")


def work_note(cycle: str, work: WorkItem | None) -> str:
    """Mensaje para el modelo en una funcionalidad o una reestructuración: en qué parte de su archivo estáis."""
    kind = WORK_KIND_TITLES[cycle]
    if work is None:
        return NO_WORK_NOTE.format(kind=kind)
    names = dict(kind=kind, name=work.name, file=work.path)
    if work.status == INTEGRATED:
        return WORK_INTEGRATED_NOTE.format(**names)
    part = work.current
    if part is None:
        return WORK_READY_NOTE.format(**names)
    done = [p.heading + (f" (no hace falta: {reason})" if (reason := work.skip_reason(p)) is not None else "")
            for p in work.parts if work.is_done(p)]
    return WORK_NOTE.format(**names, number=work.parts.index(part) + 1, total=len(work.parts), heading=part.heading,
                            done=", ".join(done) or "ninguna", goal=WORK_PART_GOALS[part.key])


def phase_note(requirements: str | None, design: str | None = None, xml: bool = False, cycle: str = STEP,
               work: WorkItem | None = None) -> str:
    """Mensaje para el modelo: en qué parte del diseño o en qué paso estáis. None en un documento: no existe.
    xml=True: proyecto Android. cycle: con plan, lo que ha elegido la persona (el paso o un tipo de cambio).
    work: en una funcionalidad o una reestructuración, su archivo de cambios/ (None si aún no lo ha creado)."""
    steps = parse_steps(plan_document(requirements, design)[1])
    if not steps:
        return part_note(requirements, design, xml)
    if cycle in WORK_CYCLES:
        return work_note(cycle, work)
    if cycle == BUGFIX:
        return BUGFIX_NOTE
    if cycle == CHANGE:
        return CHANGE_NOTE
    i = current_index(steps)
    if i is None:
        return ALL_STEPS_DONE
    done = [s.text for s in steps if s.done]
    criteria = steps[i].criteria
    header = (STEP_HEADER.format(number=i + 1, total=len(steps), text=steps[i].text)
              + (STEPS_DONE.format(done="; ".join(done)) if done else ""))
    if is_exploration(steps[i]) and not criteria:
        return header + EXPLORE_STEP
    return (header
            + (CRITERIA_HEADER + "".join(f"- {c}\n" for c in criteria) + TESTS_FIRST if criteria else "")
            + (STACK_NOTE if STACK_HEADING.search(design or "") else "")  # sin stack escrito no hay nada que seguir
            + FOCUS + (FINISH_WITH_TESTS if criteria else FINISH_WITHOUT_TESTS))
