"""Atender una pregunta: reunir los datos, pedir a logic/tutor_context.py qué se envía, hablar con la IA y guardar."""
from collections.abc import Iterator
from pathlib import PurePosixPath

from grasp.app.proposals import ProposalService
from grasp.app.session import Session
from grasp.logic import tutor_context
from grasp.logic.tutor_context import EDIT, REVIEW, TUTOR, Situation
from grasp.logic import python_merge
from grasp.effects.attempt import changes_since, snapshot
from grasp.logic.code_checks import check_change
from grasp.domain.conversation import Conversation, MemoryPlan, Message, estimate_tokens
from grasp.effects.conversation_store import ConversationStore
from grasp.logic.error_trace import Trace, excerpt, find_trace
from grasp.app.file_selector import FileSelector
from grasp.domain.documents import DESIGN_FILE, MAP_FILE, REQUIREMENTS_FILE
from grasp.domain.design_process import NEW, STEP, WORK_CYCLES, current_part
from grasp.domain.work_item import WorkItem, path_of
from grasp.domain.project_profile import ANDROID, for_new_project
from grasp.logic.process_hints import hint as process_hint
from grasp.logic.study_plan import has_plan
from grasp.effects.workspace import WorkspaceError
from grasp.prompts.context import ERROR_HEADER, FILES_HEADER, OWN_DIFF_HEADER


DOCUMENTS = (MAP_FILE, REQUIREMENTS_FILE, DESIGN_FILE)  # van siempre en el contexto: no se mandan otra vez como archivos


class ChatService:
    def __init__(self, session: Session, client, store: ConversationStore, proposals: ProposalService,
                 max_context_tokens: int, selector: FileSelector | None = None):
        self.session = session
        self.client = client  # se reciben desde fuera: en los tests se cambian por otros
        self.store = store
        self.proposals = proposals
        self.selector = selector
        self.default_context_tokens = max_context_tokens  # si el cliente no dice su memoria (p. ej. en tests)
        self.usage: dict[int, dict | None] = {}  # conversación → tokens de su última respuesta (solo con una API)

    @property
    def context_tokens(self) -> int:
        """Memoria de trabajo del modelo elegido ahora (cambia si se cambia de modelo)."""
        return getattr(self.client, "context_tokens", None) or self.default_context_tokens

    def send(self, conversation_id: int, text: str, files: list[str] = (), edit: bool = False,
             auto_files: bool = False, review: bool = False, cycle: str = STEP,
             debug_step: int | None = None, write_myself: bool = False,
             work: str | None = None) -> Iterator[str] | None:
        """Devuelve la respuesta trozo a trozo, o None si la conversación no existe.
        edit=True (modo Editar): el modelo propone cambios que quedan pendientes de aprobación.
        review=True (modo Revisar): el modelo corrige lo que la persona ha escrito desde que empezó el paso.
        auto_files=True: si el usuario no marcó archivos, Grasp elige los que hacen falta.
        cycle: con el plan hecho, seguir el paso (STEP), diseñar una funcionalidad (FEATURE) o un cambio (CHANGE).
        debug_step: en Tutor, el paso de la depuración en seis pasos en que está la persona (1 a 6), o None.
        write_myself=True («Lo escribo yo»): en Editar, Grasp no toca el código; solo documentos y tests.
        work: en una funcionalidad o una reestructuración, el nombre de su archivo en cambios/ (sin «.md»)."""
        conversation = self.store.get(conversation_id)
        if conversation is None:
            return None
        return self._stream(conversation, text, list(files), edit, auto_files, review, cycle, debug_step, write_myself,
                            work)

    def _read_work(self, cycle: str, work: str | None) -> WorkItem | None:
        """El archivo del cambio elegido, o None si no hay (o el ciclo no lo usa)."""
        if cycle not in WORK_CYCLES or not work or any(c in work for c in "/\\"):
            return None
        text = self.session.read_document(path_of(work))
        return WorkItem.parse(work, text) if text else None

    def _stream(self, conversation: Conversation, text: str, files: list[str], edit: bool = False,
                auto_files: bool = False, review: bool = False, cycle: str = STEP,
                debug_step: int | None = None, write_myself: bool = False, work: str | None = None) -> Iterator[str]:
        workspace, profile, baseline = self.session.workspace, self.session.profile, self.session.baseline
        if not self.client.model:
            yield "*Primero elige un modelo de IA.*"
            return
        if (edit or review) and workspace is None:
            yield f"*Para {'editar' if edit else 'revisar'} código, primero abre la carpeta del proyecto.*"
            return
        attempt, findings, notice = "", [], ""
        if review:
            now = snapshot(workspace, profile.source_suffixes)
            attempt = changes_since(baseline, now)
            if not attempt:
                yield ("*No veo cambios en tu código desde que empezó este paso. Escribe tu intento en el editor, "
                       "guarda los archivos y pide la revisión otra vez.*")
                return
            findings = [f for path, code in now.items() if code != baseline.get(path)
                        for f in check_change(path, baseline.get(path), code)]
            if findings:  # se enseñan antes que la respuesta del modelo, y se guardan con ella
                notice = "**Avisos automáticos (sin IA):**\n\n" + "\n".join(f"- {f.text()}" for f in findings) + "\n\n---\n\n"
                yield notice
        # ¿Ha pegado un error? (solo en Tutor: Editar y Revisar tienen su propio guion)
        trace = None if edit or review else find_trace(text, workspace.list_files() if workspace else [])
        if trace:
            notice = (f"*Error detectado: `{trace.error[:200]}`"
                      + ("; Grasp ha abierto " + ", ".join(f"`{f.path}` (línea {f.line})" for f in trace.frames)
                         if trace.frames else "") + ".*\n\n")
            yield notice
        if edit:  # una propuesta nueva sustituye a la anterior; preguntar por ella (Tutor) no la descarta
            self.proposals.discard(conversation.id)

        project_map = self.session.read_map()
        requirements, design = self.session.read_requirements(), self.session.read_design()
        if workspace is None and cycle == NEW:  # desarrollo nuevo sin carpeta: lo acordado está en el borrador
            draft = self.store.draft(conversation.id)
            requirements, design = draft.get(REQUIREMENTS_FILE), draft.get(DESIGN_FILE)
        # sin código aún, el perfil lo dicen los documentos o el primer mensaje (domain/project_profile.py)
        first = conversation.messages[0].content if conversation.messages else text
        has_code = workspace is not None and any(f.endswith(profile.source_suffixes) for f in workspace.list_files())
        profile = for_new_project(profile, has_code, requirements, first)
        if cycle == NEW and not (edit or review) and not has_plan(requirements, design):
            # qué botón pulsar, sin IA; se enseña pero no se guarda (logic/process_hints.py)
            if tip := process_hint(text, current_part(requirements, design, profile is ANDROID)):
                yield tip
        # qué se envía al modelo lo decide logic/tutor_context.py; aquí solo se le dan los datos
        situation = Situation(
            profile=profile, mode=EDIT if edit else REVIEW if review else TUTOR,
            has_workspace=workspace is not None, requirements=requirements, design=design, cycle=cycle,
            work=self._read_work(cycle, work),
            project_map=project_map, files=tuple(files), memory_tokens=self.context_tokens,
            question=text, debugging=trace is not None, findings=tuple(findings),
            debug_step=None if edit or review else debug_step, write_myself=write_myself,
            # con un modelo grande (API), ediciones precisas: solo el trozo que cambia (menos tokens, sin reescrituras)
            precise=getattr(self.client, "remote", None) is not None)
        tutor = tutor_context.build(situation)
        # en Revisar va el diff, y con un error, el trozo donde falla: no hacen falta archivos enteros
        files = [] if review or (trace and trace.frames) else [f for f in files if f not in DOCUMENTS]
        memory = MemoryPlan(self.context_tokens, sum(estimate_tokens(m.content) for m in tutor.fixed(conversation.system_prompt)), edit)

        own = None  # lo que prepara Grasp en lugar de archivos: el diff (Revisar) o dónde falla (error)
        if review:
            own = Message("system", OWN_DIFF_HEADER + f"```diff\n{attempt}\n```")
            if not memory.fits(estimate_tokens(own.content)):
                yield ("*Has cambiado demasiado código para revisarlo de una vez. Pide la revisión más a menudo, "
                       "con cambios más pequeños.*")
                return
        elif trace and trace.frames:
            own = self._error_message(trace)
        elif not files and auto_files and workspace is not None and self.selector is not None:
            chosen = self._choose_files(conversation, text, project_map, edit)
            files = self._fitting(chosen, memory)
            if files:  # se informa, pero no se guarda en el historial
                yield "*Archivos consultados: " + ", ".join(f"`{f}`" for f in files) + "*\n\n"
            if left_out := [f for f in chosen if f not in files]:
                yield ("*No caben en la memoria del modelo: " + ", ".join(f"`{f}`" for f in left_out) +
                       ". Pregunta por partes concretas o usa un modelo con más memoria.*\n\n")

        material = []  # lo que prepara Grasp para esta pregunta: archivos, diff o trozo del error
        files_tokens = 0
        if files:
            try:
                files_message = self._files_message(files)
            except WorkspaceError as e:
                yield f"*{e}*"
                return
            files_tokens = estimate_tokens(files_message.content)
            if not memory.fits(files_tokens):
                yield ("*Los archivos elegidos son demasiado grandes para la memoria del modelo "
                       f"(~{files_tokens} tokens; caben ~{memory.max_files_tokens()}). Quita alguno o pregunta por partes concretas.*")
                return
            material.append(files_message)
        if own is not None:
            files_tokens = estimate_tokens(own.content)
            material.append(own)
        extra = tutor.extra(material)

        conversation.add("user", text)
        reply = [notice]
        try:
            window = conversation.context_window(self.context_tokens - memory.reply_tokens(files_tokens), extra)
            for chunk in self.client.stream_chat(window):
                reply.append(chunk)
                yield chunk
        except OSError as e:  # URLError y los errores de Ollama o de la API son OSError
            yield f"\n\n*No puedo hablar con la IA: {e}*"
            return  # no se guarda nada: así no queda una pregunta sin respuesta
        # el gasto de esta respuesta, ya: el mapa se actualiza en segundo plano y pisaría la cifra
        self.usage[conversation.id] = getattr(self.client, "last_usage", None)
        self.store.add_message(conversation.id, "user", text)
        self.store.add_message(conversation.id, "assistant", "".join(reply))
        if edit:
            self.proposals.propose(conversation.id, "".join(reply), files, requirements, situation.has_plan, design,
                                   write_myself)

    def _files_message(self, files: list[str]) -> Message:
        """Mensaje con el contenido actual de los archivos elegidos. Lanza WorkspaceError."""
        workspace = self.session.workspace
        if workspace is None:
            raise WorkspaceError("No hay ninguna carpeta de proyecto abierta.")
        parts = [FILES_HEADER]
        for rel in files:
            lang = PurePosixPath(rel).suffix.lstrip(".")
            parts.append(f"### {rel}\n```{lang}\n{workspace.read(rel)}\n```")
        return Message("system", "\n\n".join(parts))

    def _error_message(self, trace: Trace) -> Message:
        """Los trozos del proyecto donde ha fallado, con la línea marcada. Unas 17 líneas por sitio:
        cabe siempre en la memoria y es justo lo que hay que mirar."""
        parts = [ERROR_HEADER.format(error=trace.error)]
        for frame in trace.frames:
            try:
                code = self.session.workspace.read(frame.path)
            except WorkspaceError:
                continue
            parts.append(f"### {frame.path}, línea {frame.line}\n```\n{excerpt(code, frame.line)}\n```")
        return Message("system", "\n\n".join(parts))

    def _choose_files(self, conversation: Conversation, text: str, project_map: str | None,
                      edit: bool = False) -> list[str]:
        """Pide al modelo qué archivos hacen falta. Si falla, se sigue sin archivos."""
        valid = [f for f in self.session.workspace.list_files() if f.endswith(self.session.profile.source_suffixes)]
        if not valid:
            return []
        summary = project_map or self._names_summary(valid)  # sin mapa: archivos con sus clases y métodos
        previous = [m.content for m in conversation.messages if m.role == "user"][-1:]  # para "y ahora cámbialo"
        try:
            return self.selector.select("\n".join(previous + [text]), summary, valid, about_project=edit)
        except OSError:
            return []

    def _names_summary(self, paths: list[str]) -> str:
        """Una línea por archivo con lo que define ("- `models/x.py`: Clase, Clase.metodo"), sin IA.
        Así el selector sabe en qué archivo está cada cosa aunque no haya mapa."""
        lines = []
        for path in paths:
            try:
                names = python_merge.defined_names(self.session.workspace.read(path)) if path.endswith(".py") else None
            except WorkspaceError:
                names = None
            lines.append(f"- `{path}`" + (": " + ", ".join(sorted(names)) if names else ""))
        return "\n".join(lines)

    def _fitting(self, files: list[str], memory: MemoryPlan) -> list[str]:
        """Los archivos elegidos que caben en la memoria, en orden de importancia."""
        kept = []
        for f in files:
            try:
                if memory.fits(estimate_tokens(self._files_message(kept + [f]).content)):
                    kept.append(f)
            except WorkspaceError:
                continue
        return kept
