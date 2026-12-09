"""Qué se envía al modelo en cada pregunta, y en qué orden.

Es lógica pura: recibe la situación (modo, perfil, documentos del proyecto, error pegado, avisos) y devuelve los
mensajes. No lee archivos ni habla con la IA; eso lo hace quien la usa (controllers/chat.py).

El orden importa: los modelos pequeños hacen más caso a lo último que leen. Por eso el contexto (consejos, mapa,
requisitos) va primero, después lo que prepara Grasp (archivos, diff o trozo del error), y al final la fase y las
instrucciones del modo.
"""
from collections.abc import Callable
from dataclasses import dataclass

from grasp.logic.code_checks import Finding, review_note
from grasp.domain.conversation import Message, estimate_tokens
from grasp.domain.design import Design
from grasp.logic.data_question import is_data_question
from grasp.logic.document_context import fit_documents, fit_map, path_matches, words
from grasp.domain.project_profile import ANDROID, DATOS, ProjectProfile
from grasp.domain.documents import DESIGN_FILE, REQUIREMENTS_FILE
from grasp.domain.design_process import ARQUITECTURA, CYCLES, FREE, NEW, PLAN, STEP, WORK_CYCLES, current_part, full_cycle, plain
from grasp.domain.work_item import WorkItem
from grasp.logic.part_forms import without_answers
from grasp.logic.study_plan import edit_note, has_plan, phase_note
from grasp.prompts.context import CONDENSED_NOTE, MAP_CONDENSED_NOTE, MAP_HEADER, REQUIREMENTS_HEADER
from grasp.prompts.editing import EDIT_INSTRUCTIONS, REPLACE_INSTRUCTIONS, WRITE_MYSELF_NOTE
from grasp.domain.debugging import STEPS as DEBUG_STEPS
from grasp.prompts.tutor import (DATA_INSTRUCTIONS, DEBUG_INSTRUCTIONS, DEBUG_STEP_INSTRUCTIONS, DESIGN_FIRST_NOTE,
                                 REVIEW_INSTRUCTIONS)

TUTOR, EDIT, REVIEW = "tutor", "edit", "review"
DOCUMENTS_SHARE, MAP_SHARE = 4, 8  # REQUISITOS.md y DISEÑO.md, hasta 1/4 de la memoria; el mapa, hasta 1/8


@dataclass(frozen=True)
class Situation:
    """Todo lo que hace falta saber para decidir qué se envía. Sin carpeta abierta, has_workspace=False."""
    profile: ProjectProfile             # perfil del proyecto (el genérico si no hay carpeta)
    mode: str = TUTOR                   # TUTOR, EDIT o REVIEW
    has_workspace: bool = False
    requirements: str | None = None     # contenido de REQUISITOS.md (None si no existe)
    design: str | None = None           # contenido de DISEÑO.md (None si no existe)
    cycle: str = STEP                   # con plan: seguir el paso o un tipo de cambio (funcionalidad, arreglo...)
    work: WorkItem | None = None        # funcionalidad o reestructuración: su archivo de cambios/
    project_map: str | None = None      # contenido de ARQUITECTURA.md
    question: str = ""
    debugging: bool = False             # la persona ha pegado un error
    debug_step: int | None = None       # depuración en seis pasos: en cuál está (1 a 6), o None
    findings: tuple[Finding, ...] = ()  # avisos automáticos (modo Revisar)
    precise: bool = False               # modelo grande (API): ediciones BUSCAR/REEMPLAZAR
    write_myself: bool = False          # «Lo escribo yo»: en Editar, el código lo escribe la persona
    files: tuple[str, ...] = ()         # archivos que ha marcado la persona: sus fichas van enteras
    memory_tokens: int | None = None    # memoria del modelo; None: sin límite (los documentos van enteros)

    def __post_init__(self):
        if self.mode not in (TUTOR, EDIT, REVIEW):
            raise ValueError(f"Modo desconocido: {self.mode!r}")
        if self.cycle not in CYCLES:
            raise ValueError(f"Ciclo desconocido: {self.cycle!r}")
        if self.debug_step is not None and not 1 <= self.debug_step <= len(DEBUG_STEPS):
            raise ValueError(f"Paso de depuración desconocido: {self.debug_step!r}")

    def share(self, fraction: int) -> int | None:
        """La parte de la memoria del modelo que toca (1/fraction), o None si no hay límite."""
        return self.memory_tokens // fraction if self.memory_tokens else None

    @property
    def has_plan(self) -> bool:
        return has_plan(self.requirements, self.design)

    @property
    def documents(self) -> str:
        """Los dos documentos juntos, para buscar en ellos (las fichas pueden estar en cualquiera)."""
        return (self.requirements or "") + "\n" + (self.design or "")


@dataclass(frozen=True)
class TutorContext:
    """Los mensajes de una pregunta, salvo la conversación y el material (archivos, diff o error)."""
    context: tuple[Message, ...]    # consejos del perfil, mapa y requisitos
    phase: Message | None           # en qué parte del diseño o en qué paso del plan estáis
    instructions: Message | None    # guion del modo (Editar, Revisar, error, datos)

    def _last(self) -> list[Message]:
        return [m for m in (self.phase, self.instructions) if m is not None]

    def fixed(self, system_prompt: str) -> list[Message]:
        """Lo que va siempre: sirve para calcular cuánta memoria queda para archivos y conversación."""
        return [Message("system", system_prompt), *self.context, *self._last()]

    def extra(self, material: list[Message]) -> list[Message]:
        """Lo que acompaña a la conversación, en orden: contexto, material y, al final, fase e instrucciones."""
        return [*self.context, *material, *self._last()]


def mode_instructions(s: Situation) -> str | None:
    """El guion del modo. Editar y Revisar tienen el suyo; en Tutor, un error pegado o una pregunta de datos."""
    if s.mode == EDIT:
        text = (REPLACE_INSTRUCTIONS if s.precise else EDIT_INSTRUCTIONS) + s.profile.layout_rules
        if s.write_myself:
            text += "\n" + WRITE_MYSELF_NOTE
        if not s.has_plan:
            return text + "\n" + edit_note(s.requirements, s.design, s.profile is ANDROID)
        if Design.parse(s.documents).cards:  # hay diseño: el cambio parte de él y lo mantiene al día
            return text + "\n" + DESIGN_FIRST_NOTE
        return text
    if s.mode == REVIEW:
        return REVIEW_INSTRUCTIONS + ("\n" + review_note(list(s.findings)) if s.findings else "")
    if s.debug_step is not None:  # el guion del paso manda: también si pega la traza en el primero
        step = DEBUG_STEPS[s.debug_step - 1]
        return DEBUG_STEP_INSTRUCTIONS.format(number=s.debug_step, title=step.title, goal=step.goal, done=step.done)
    if s.debugging:
        return DEBUG_INSTRUCTIONS
    if s.profile is DATOS or is_data_question(s.question):
        return DATA_INSTRUCTIONS
    return None


def wants_phase(s: Situation) -> bool:
    """¿Se le dice al modelo en qué fase estáis? No en una pregunta suelta, ni sin carpeta salvo en «Desarrollo
    nuevo» (lo acordado va al borrador), ni en Editar sin plan (ya lo dice su nota), ni en un proyecto de datos sin
    REQUISITOS.md: quien analiza datos viene a por consejo, no a seguir un proceso."""
    return ((s.has_workspace or s.cycle == NEW) and s.cycle != FREE and not (s.mode == EDIT and not s.has_plan)
            and not (s.profile is DATOS and s.requirements is None and s.design is None))


def _keep_section(s: Situation) -> Callable[[str], bool]:
    """Las secciones que van enteras aunque no quepa todo: la de la parte actual si ya existe (el plan, si lo hay),
    la de la anterior (la parte actual se construye sobre ella: las fichas salen de los contratos) y las decisiones
    del proyecto, que todo cambio debe respetar. Con plan, también la arquitectura: al programar, el modelo tiene
    que saber con qué lenguaje, librerías y carpetas se hace el código, y suele ser corta."""
    cycle = full_cycle(s.profile is ANDROID)
    part = PLAN if s.has_plan else current_part(s.requirements, s.design, s.profile is ANDROID)
    parts = ([part] + ([cycle[cycle.index(part) - 1]] if cycle.index(part) > 0 else [])
             + ([ARQUITECTURA] if s.has_plan else []))
    return lambda heading: (any(p.done_in({plain(heading)}) for p in parts)
                            or plain(heading).startswith("decisiones"))


def _relevant_card(s: Situation) -> Callable[[str], bool]:
    """Las fichas que van enteras: las que nombra la pregunta o las de los archivos marcados (contacto.py ↔ Contacto)."""
    asked = words(s.question)
    return lambda name: plain(name) in asked or any(path_matches(f, {plain(name)}) for f in s.files)


def _relevant_path(s: Situation) -> Callable[[str], bool]:
    """Los archivos del mapa que importan ahora: los marcados y los que nombra la pregunta."""
    asked = words(s.question)
    return lambda path: path in s.files or path_matches(path, asked)


def build(s: Situation) -> TutorContext:
    context = []
    if s.has_workspace and s.profile.tutor_notes:  # p. ej. buenas prácticas de Unity
        context.append(Message("system", s.profile.tutor_notes))
    # lo acordado va siempre, como el mapa: el código debe seguirlo. Si no caben enteros, por secciones
    work = s.work if s.cycle in WORK_CYCLES else None  # el archivo del cambio va junto a los del proyecto
    documents = [(name, text) for name, text in ((REQUIREMENTS_FILE, s.requirements), (DESIGN_FILE, s.design),
                                                 (work.path if work else "", without_answers(work.text) if work else None))
                 if text]
    budget = s.share(DOCUMENTS_SHARE)
    if budget is not None:  # los encabezados y el aviso también ocupan
        budget -= sum(estimate_tokens(REQUIREMENTS_HEADER.format(file=name) + CONDENSED_NOTE) for name, _ in documents)
    documents, condensed = fit_documents(documents, budget, _keep_section(s), _relevant_card(s))
    if s.project_map:  # el mapa va siempre: es el resumen de todo el proyecto
        text, map_condensed = fit_map(s.project_map, s.share(MAP_SHARE), _relevant_path(s))
        context.append(Message("system", MAP_HEADER + (MAP_CONDENSED_NOTE if map_condensed else "") + text))
    for name, text in documents:
        context.append(Message("system", REQUIREMENTS_HEADER.format(file=name) + (CONDENSED_NOTE if condensed else "")
                               + text))
    phase = (Message("system", phase_note(s.requirements, s.design, s.profile is ANDROID, s.cycle, s.work))
             if wants_phase(s) else None)
    instructions = mode_instructions(s)
    return TutorContext(tuple(context), phase, Message("system", instructions) if instructions else None)
