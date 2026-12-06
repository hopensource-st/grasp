"""Qué se envía al modelo en cada pregunta, y en qué orden.

Es lógica pura: recibe la situación (modo, perfil, documentos del proyecto, error pegado, avisos) y devuelve los
mensajes. No lee archivos ni habla con la IA; eso lo hace quien la usa (controllers/chat.py).

El orden importa: los modelos pequeños hacen más caso a lo último que leen. Por eso el contexto (consejos, mapa,
requisitos) va primero, después lo que prepara Grasp (archivos, diff o trozo del error), y al final la fase y las
instrucciones del modo.
"""
from dataclasses import dataclass

from grasp.logic.code_checks import Finding, review_note
from grasp.domain.conversation import Message
from grasp.logic.data_question import is_data_question
from grasp.logic.design_view import parse_cards
from grasp.domain.project_profile import ANDROID, DATOS, ProjectProfile
from grasp.domain.documents import DESIGN_FILE, REQUIREMENTS_FILE
from grasp.domain.process import CYCLES, STEP
from grasp.logic.study_plan import edit_note, has_plan, phase_note
from grasp.prompts.context import MAP_HEADER, REQUIREMENTS_HEADER
from grasp.prompts.editing import EDIT_INSTRUCTIONS, REPLACE_INSTRUCTIONS
from grasp.prompts.tutor import DATA_INSTRUCTIONS, DEBUG_INSTRUCTIONS, DESIGN_FIRST_NOTE, REVIEW_INSTRUCTIONS

TUTOR, EDIT, REVIEW = "tutor", "edit", "review"


@dataclass(frozen=True)
class Situation:
    """Todo lo que hace falta saber para decidir qué se envía. Sin carpeta abierta, has_workspace=False."""
    profile: ProjectProfile             # perfil del proyecto (el genérico si no hay carpeta)
    mode: str = TUTOR                   # TUTOR, EDIT o REVIEW
    has_workspace: bool = False
    requirements: str | None = None     # contenido de REQUISITOS.md (None si no existe)
    design: str | None = None           # contenido de DISEÑO.md (None si no existe)
    cycle: str = STEP                   # con plan: seguir el paso, funcionalidad nueva o cambio pequeño
    project_map: str | None = None      # contenido de ARQUITECTURA.md
    question: str = ""
    debugging: bool = False             # la persona ha pegado un error
    findings: tuple[Finding, ...] = ()  # avisos automáticos (modo Revisar)
    precise: bool = False               # modelo grande (API): ediciones BUSCAR/REEMPLAZAR

    def __post_init__(self):
        if self.mode not in (TUTOR, EDIT, REVIEW):
            raise ValueError(f"Modo desconocido: {self.mode!r}")
        if self.cycle not in CYCLES:
            raise ValueError(f"Ciclo desconocido: {self.cycle!r}")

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
        if not s.has_plan:
            return text + "\n" + edit_note(s.requirements, s.design, s.profile is ANDROID)
        if parse_cards(s.documents):  # hay diseño: el cambio parte de él y lo mantiene al día
            return text + "\n" + DESIGN_FIRST_NOTE
        return text
    if s.mode == REVIEW:
        return REVIEW_INSTRUCTIONS + ("\n" + review_note(list(s.findings)) if s.findings else "")
    if s.debugging:
        return DEBUG_INSTRUCTIONS
    if s.profile is DATOS or is_data_question(s.question):
        return DATA_INSTRUCTIONS
    return None


def wants_phase(s: Situation) -> bool:
    """¿Se le dice al modelo en qué fase estáis? No sin carpeta, ni en Editar sin plan (ya lo dice su nota),
    ni en un proyecto de datos sin REQUISITOS.md: quien analiza datos viene a por consejo, no a seguir un proceso."""
    return (s.has_workspace and not (s.mode == EDIT and not s.has_plan)
            and not (s.profile is DATOS and s.requirements is None and s.design is None))


def build(s: Situation) -> TutorContext:
    context = []
    if s.has_workspace and s.profile.tutor_notes:  # p. ej. buenas prácticas de Unity
        context.append(Message("system", s.profile.tutor_notes))
    if s.project_map:  # el mapa va siempre: es el resumen de todo el proyecto
        context.append(Message("system", MAP_HEADER + s.project_map))
    # lo acordado va siempre, como el mapa: el código debe seguirlo
    # ponytail: enteros; cuando crezcan, solo las secciones que hagan falta (inmersión 1 de DISEÑO.md)
    for name, text in ((REQUIREMENTS_FILE, s.requirements), (DESIGN_FILE, s.design)):
        if text:
            context.append(Message("system", REQUIREMENTS_HEADER.format(file=name) + text))
    phase = (Message("system", phase_note(s.requirements, s.design, s.profile is ANDROID, s.cycle))
             if wants_phase(s) else None)
    instructions = mode_instructions(s)
    return TutorContext(tuple(context), phase, Message("system", instructions) if instructions else None)
