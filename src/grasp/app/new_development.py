"""«Desarrollo nuevo»: las nueve partes del proceso, también sin carpeta abierta.

Coordina: con carpeta, lo acordado va a REQUISITOS.md y DISEÑO.md; sin carpeta, al borrador de la conversación
(en la base de datos). La parte en que está se calcula igual en los dos casos: por las secciones ya escritas
(domain/design_process.py). «Parte hecha» guarda las secciones de la última respuesta del tutor; «Guardar en una carpeta»
pasa el borrador a los documentos de la carpeta abierta.

Cada parte tiene además su formulario (logic/project_forms.py), como la calculadora de escala: la persona lo rellena,
ve al momento cómo queda la sección y los avisos, y la guarda sin pasar por el modelo.
"""
from grasp.app.session import Session
from grasp.domain.documents import DESIGN_FILE, REQUIREMENTS_FILE
from grasp.domain.design_process import (PLAN, SYSTEM_PARTS, current_part, full_cycle, headings, is_local,
                                         part_label, system_number)
from grasp.domain.project_profile import ANDROID, for_new_project
from grasp.domain.file_change import FileChange
from grasp.effects.code_edit import apply_changes, undo_changes, write_file
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.workspace import WorkspaceError
from grasp.logic.merging import add_sections, reply_sections
from grasp.logic.part_forms import check, missing, saved_answers, section, section_body
from grasp.logic.project_forms import project_form
from grasp.logic.study_plan import parse_steps, plan_document
from grasp.logic.template_leftovers import leftovers
from grasp.prompts.process_scripts import NEW_DOCUMENT_TITLE


class DevelopmentError(ValueError):
    """Algo que no se puede hacer ahora, con el motivo escrito para la persona."""


class NewDevelopmentService:
    def __init__(self, session: Session, store: ConversationStore):
        self.session = session
        self.store = store
        self.last: list[FileChange] = []  # el último guardado de un formulario, con carpeta, para «Deshacer»

    def documents(self, conversation_id: int | None) -> tuple[str | None, str | None]:
        """(REQUISITOS.md, DISEÑO.md): los de la carpeta abierta, o si no hay, el borrador de la conversación."""
        if self.session.workspace is not None:
            return self.session.read_requirements(), self.session.read_design()
        draft = self.store.draft(conversation_id) if conversation_id is not None else {}
        return draft.get(REQUIREMENTS_FILE), draft.get(DESIGN_FILE)

    def _xml(self, conversation_id: int | None, requirements: str | None) -> bool:
        """¿Android (con la parte de recursos XML)? Como en el chat: sin código, lo dicen los documentos o el primer
        mensaje (domain/project_profile.py, for_new_project)."""
        workspace, profile = self.session.workspace, self.session.profile
        conversation = self.store.get(conversation_id) if conversation_id is not None else None
        first = conversation.messages[0].content if conversation and conversation.messages else None
        has_code = workspace is not None and any(f.endswith(profile.source_suffixes) for f in workspace.list_files())
        return for_new_project(profile, has_code, requirements, first) is ANDROID

    def status(self, conversation_id: int | None) -> dict:
        """En qué parte está, si hay plan, si hay borrador y si se puede guardar en la carpeta abierta."""
        requirements, design = self.documents(conversation_id)
        has_plan = bool(parse_steps(plan_document(requirements, design)[1]))
        part = current_part(requirements, design, self._xml(conversation_id, requirements))
        draft = bool(conversation_id is not None and self.store.draft(conversation_id))
        number = system_number(part)
        xml = self._xml(conversation_id, requirements)
        return {"part": None if has_plan else {"number": number, "name": SYSTEM_PARTS[number - 1],
                                                "label": part_label(part, xml),
                                                "heading": part.heading, "document": part.document},
                "has_plan": has_plan, "draft": draft,
                "can_save": draft and self.session.workspace is not None}

    def part_done(self, conversation_id: int) -> dict:
        """Guarda las secciones de la última respuesta del tutor en su documento (o en el borrador) y pasa a la parte
        siguiente. Lanza DevelopmentError si la respuesta no trae la sección de la parte actual."""
        conversation = self.store.get(conversation_id)
        if conversation is None:
            raise DevelopmentError("Conversación no encontrada.")
        requirements, design = self.documents(conversation_id)
        part = current_part(requirements, design, self._xml(conversation_id, requirements))
        # la última respuesta que trae la sección, no la última sin más: entre medias puede haber una duda o la
        # corrección de la pregunta antes de aplicar (visto usando Grasp)
        replies = (reply_sections(m.content) for m in reversed(conversation.messages) if m.role == "assistant")
        sections = next((s for s in replies if part.done_in(headings(s))), None)
        if sections is None:
            raise DevelopmentError(f"Ninguna respuesta del tutor trae aún la sección «{part.heading}». Pídele: "
                               f"«Escribe la sección {part.heading} completa, con su formato», y vuelve a pulsar "
                               "«Parte hecha».")
        if part is PLAN and not parse_steps(sections):
            raise DevelopmentError("La última respuesta no trae el plan con sus pasos («- [ ] paso»). Pídeselo al tutor.")
        current = requirements if part.document == REQUIREMENTS_FILE else design
        text = add_sections(current, sections, NEW_DOCUMENT_TITLE[part.document])
        if self.session.workspace is not None:
            write_file(self.session.workspace, part.document, text)  # pulsar el botón es el permiso
        else:
            self.store.save_draft(conversation_id, part.document, text)
        # se guarda igual, pero si trae restos de la plantilla se avisa con la frase (logic/template_leftovers.py)
        copied = leftovers(sections)
        warning = ("Ojo: trae frases de la plantilla, sin cambiar por lo vuestro: " +
                   "; ".join(f"«{line[:80]}»" for line in copied[:3]) +
                   ". Cámbialas en el documento o pídeselo al tutor.") if copied else None
        return {**self.status(conversation_id), "saved": part.heading, "warning": warning,
                "where": part.document if self.session.workspace is not None else "borrador"}

    def save_draft(self, conversation_id: int) -> dict:
        """Pasa el borrador a la carpeta abierta: cada sección se encaja en su documento (si ya existe, las del mismo
        título se sustituyen). Después el borrador se borra: desde ahí manda la carpeta."""
        workspace = self.session.workspace
        if workspace is None:
            raise WorkspaceError("Primero abre la carpeta donde quieres guardar el diseño.")
        draft = self.store.draft(conversation_id)
        if not draft:
            raise DevelopmentError("Esta conversación no tiene borrador que guardar.")
        for document, text in draft.items():
            existing = self.session.read_document(document)
            write_file(workspace, document, add_sections(existing, reply_sections(text) or text,
                                                         NEW_DOCUMENT_TITLE[document]) if existing else text)
        self.store.clear_draft(conversation_id)
        return {**self.status(conversation_id), "saved": sorted(draft)}

    # --- los formularios de cada parte ---

    def _part(self, conversation_id: int | None, key: str | None):
        """(parte, REQUISITOS.md, DISEÑO.md, ¿Android?): la que se pide, o la actual. Lanza DevelopmentError."""
        requirements, design = self.documents(conversation_id)
        xml = self._xml(conversation_id, requirements)
        if key is None:
            return current_part(requirements, design, xml), requirements, design, xml
        part = next((p for p in full_cycle(xml) if p.key == key), None)
        if part is None:
            raise DevelopmentError(f"El proceso no tiene la parte «{key}».")
        return part, requirements, design, xml

    def _form(self, part, requirements):
        return project_form(part.key, part.light_when_local and is_local(requirements))

    def form(self, conversation_id: int | None, key: str | None = None) -> dict:
        """El formulario de una parte (la actual si no se dice), relleno con lo guardado, y lo que pone su sección."""
        part, requirements, design, xml = self._part(conversation_id, key)
        form = self._form(part, requirements)
        document = requirements if part.document == REQUIREMENTS_FILE else design
        body = section_body(document, part.heading)
        answers = saved_answers(body)
        found = headings(requirements) | headings(design)
        current = current_part(requirements, design, xml)
        where = part.document if self.session.workspace is not None else "el borrador"
        return {"name": "Desarrollo nuevo", "current": current.key, "form": form.as_dict(), "answers": answers,
                "section": body, "path": where,
                "can_undo": bool(self.last) and self.session.workspace is not None,
                "check": check(form, answers) if answers else None,
                "parts": [{"key": p.key, "heading": p.heading, "number": part_label(p, xml), "done": p.done_in(found),
                           "skippable": self._form(p, requirements).skippable,
                           "skipped": (section_body(requirements if p.document == REQUIREMENTS_FILE else design,
                                                    p.heading) or "").startswith("No hace falta:")}
                          for p in full_cycle(xml)]}

    def preview(self, conversation_id: int | None, key: str, answers: dict) -> dict:
        part, requirements, _, _ = self._part(conversation_id, key)
        return check(self._form(part, requirements), answers)

    def save_form(self, conversation_id: int | None, key: str, answers: dict) -> dict:
        """Escribe la sección de esa parte en su documento (o en el borrador, sin carpeta). Lanza DevelopmentError
        si falta algo obligatorio, o si no hay carpeta ni conversación donde guardarla."""
        part, requirements, design, _ = self._part(conversation_id, key)
        form = self._form(part, requirements)
        if problems := missing(form, answers):
            raise DevelopmentError(" ".join(problems))
        current = requirements if part.document == REQUIREMENTS_FILE else design
        text = add_sections(current, section(form, answers), NEW_DOCUMENT_TITLE[part.document])
        if self.session.workspace is not None:  # pulsar «Guardar» es el permiso
            change = FileChange(part.document, current, text)
            apply_changes(self.session.workspace, [change])
            self.last = [change]
        elif conversation_id is not None and self.store.get(conversation_id) is not None:
            self.store.save_draft(conversation_id, part.document, text)
        else:
            raise DevelopmentError("Escribe primero algo en el chat (o abre una carpeta): sin carpeta, lo que "
                                   "guardas va al borrador de la conversación.")
        return self.form(conversation_id, key)

    def undo_form(self) -> dict:
        """Deshace el último guardado de un formulario. Lanza WorkspaceError si no hay o si después se editó."""
        if not self.last or self.session.workspace is None:
            raise WorkspaceError("No hay ningún guardado que deshacer.")
        undo_changes(self.session.workspace, self.last)
        self.last = []
        return {"undone": True}

