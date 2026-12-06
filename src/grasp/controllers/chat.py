import threading
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

from grasp.models.architecture_map import MAP_FILE, FileDescriber, map_status, read_map, render_map, write_map
from grasp.models import python_merge
from grasp.models.code_edit import (FileChange, FileEdit, apply_changes,
                                    apply_replacements, complete_paths, naming_problem, split_replacements, parse_edits, plan_changes, requirements_in_text, undo_changes, write_file)
from grasp.models.code_structure import analyze, find_violations, source_signature
from grasp.models.conversation import Conversation, MemoryPlan, Message, estimate_tokens
from grasp.models.conversation_store import ConversationStore
from grasp.models.file_selector import FileSelector
from grasp.models.llm_client import OllamaClient
from grasp.models.project_profile import ANDROID, DATOS, ProjectProfile, detect_profile
from grasp.models.data_question import is_data_question
from grasp.models.design_view import parse_cards, render_design, undesigned_classes
from grasp.models.study_plan import REQUIREMENTS_FILE, current_index, edit_note, mark_done, parse_steps, phase_note
from grasp.models.test_runner import FAILED, NO_TESTS, TestResult, run_tests
from grasp.prompts.context import ERROR_HEADER, FILES_HEADER, MAP_HEADER, OWN_DIFF_HEADER, REQUIREMENTS_HEADER
from grasp.prompts.editing import EDIT_INSTRUCTIONS, REPLACE_INSTRUCTIONS
from grasp.prompts.tutor import (DATA_INSTRUCTIONS, DEBUG_INSTRUCTIONS, DESIGN_FIRST_NOTE, QUIZ_INSTRUCTIONS,
                                 REVIEW_INSTRUCTIONS)
from grasp.models.error_trace import Trace, excerpt, find_trace
from grasp.models.attempt import (changes_since, load_snapshot, save_snapshot, snapshot,
                                  snapshot_file)
from grasp.models.code_checks import check_change, review_note
from grasp.models.workspace import Workspace, WorkspaceError


class ChatController:
    """Coordina la Vista con los modelos: conversaciones guardadas, carpeta de proyecto y cliente de Ollama."""

    def __init__(self, client: OllamaClient, store: ConversationStore, max_context_tokens: int,
                 describer: FileDescriber | None = None, selector: FileSelector | None = None,
                 snapshots_dir: Path | None = None):
        self.client = client  # se reciben desde fuera: en los tests se cambian por otros
        self.store = store
        self.describer = describer
        self.selector = selector
        self.default_context_tokens = max_context_tokens  # si el cliente no dice su memoria (p. ej. en tests)
        # ponytail: una sola carpeta abierta, en memoria; guardarla por conversación si hace falta
        self.workspace: Workspace | None = None
        self.profile: ProjectProfile | None = None
        self._map_lock = threading.Lock()
        self._map_signature: tuple | None = None  # huella del código cuando se generó el mapa
        # ponytail: propuestas y deshacer en memoria; se pierden al cerrar Grasp
        self.proposals: dict[int, tuple[list[FileChange], list[str], list[str]]] = {}  # conversación → (cambios, errores, avisos)
        self.applied: list[tuple[Workspace, list[FileChange]]] = []         # para Deshacer, del más antiguo al último
        self.usage: dict[int, dict | None] = {}  # conversación → tokens de su última respuesta (solo con una API)
        self.baseline: dict[str, str] = {}  # foto del código al empezar el paso: el modo Revisar corrige lo de después
        self.snapshots_dir = snapshots_dir  # dónde se guarda esa foto; None (tests): solo en memoria

    @property
    def context_tokens(self) -> int:
        """Memoria de trabajo del modelo elegido ahora (cambia si se cambia de modelo)."""
        return getattr(self.client, "context_tokens", None) or self.default_context_tokens

    # --- conversaciones ---

    def list_conversations(self) -> list[dict]:
        return self.store.list()

    def create(self) -> Conversation:
        return self.store.create()

    def get(self, conversation_id: int) -> Conversation | None:
        return self.store.get(conversation_id)

    def delete(self, conversation_id: int) -> bool:
        return self.store.delete(conversation_id)

    def clear(self, conversation_id: int) -> bool:
        return self.store.clear_messages(conversation_id)

    def delete_all(self) -> None:
        self.store.delete_all()

    # --- carpeta de proyecto (solo lectura) ---

    def open_workspace(self, path: str) -> Workspace:
        """Lanza WorkspaceError si la carpeta no existe."""
        profile = detect_profile(path)
        self.workspace = Workspace(path, profile.ignored_dirs, profile.listed_suffixes)
        self.profile = profile
        self._map_signature = None  # al abrir, comprobar si el código cambió mientras Grasp estaba cerrado
        saved = load_snapshot(self._snapshot_path()) if self.snapshots_dir else None
        if saved is None:
            self._take_baseline()
        else:  # paso a medias de otra vez: se sigue revisando desde donde empezó
            self.baseline = saved
        return self.workspace

    def _snapshot_path(self) -> Path:
        return snapshot_file(self.snapshots_dir, self.workspace.root)

    def _take_baseline(self) -> None:
        self.baseline = snapshot(self.workspace, self.profile.source_suffixes)
        if self.snapshots_dir:
            save_snapshot(self._snapshot_path(), self.baseline)

    # --- plan de implementación (pasos de REQUISITOS.md) ---

    def progress(self) -> dict | None:
        """Pasos del plan y cuál es el actual, para la barra de progreso. None si no hay plan."""
        steps = parse_steps(self._read_requirements() or "")
        if not steps:
            return None
        return {"steps": [{"text": s.text, "done": s.done} for s in steps], "current": current_index(steps)}

    def run_checks(self) -> TestResult | None:
        """«Comprobar»: ejecuta los tests del proyecto. None si no es un proyecto Python (aún no se sabe comprobar).
        Lanza WorkspaceError si no hay carpeta abierta."""
        if self.workspace is None:
            raise WorkspaceError("Primero abre la carpeta del proyecto.")
        if not any(f.endswith(".py") for f in self.workspace.list_files()):
            return None  # ponytail: solo pytest; JUnit (Java) y el Test Runner de Unity cuando haga falta
        return run_tests(self.workspace.root)

    def complete_step(self) -> dict | None:
        """Marca el paso actual como hecho en REQUISITOS.md y empieza el siguiente (nueva foto del código).
        Si el paso tiene criterios, antes pasa los tests: con alguno en rojo (o sin tests) no avanza.
        Lanza WorkspaceError si no hay paso pendiente o si los tests no lo permiten."""
        document = self._read_requirements()
        steps = parse_steps(document or "")
        index = current_index(steps)
        if index is None:
            raise WorkspaceError("No hay ningún paso pendiente en el plan.")
        if steps[index].criteria and (result := self.run_checks()):  # sin Python o sin pytest, se deja avanzar
            if result.status == FAILED:
                raise WorkspaceError("Los tests no pasan todavía: pulsa «Comprobar» para ver qué falla.")
            if result.status == NO_TESTS:
                raise WorkspaceError("Este paso tiene criterios de aceptación, pero el proyecto no tiene tests. "
                                     "Escribe un test por criterio (archivos test_*.py) y vuelve a probar.")
        write_file(self.workspace, REQUIREMENTS_FILE, mark_done(document.replace("\r\n", "\n"), index))
        self._take_baseline()
        return self.progress()

    def design_view(self) -> str | None:
        """«Ver diseño»: REQUISITOS.md dibujado y explicado (models/design_view.py). None si no hay."""
        document = self._read_requirements()
        return render_design(document, self.profile is ANDROID) if document is not None else None

    def close_workspace(self) -> None:
        self.workspace = None
        self.profile = None

    # --- mapa de arquitectura ---

    def read_map(self) -> str | None:
        return read_map(self.workspace) if self.workspace else None

    def map_status(self) -> str | None:
        return map_status(self.workspace) if self.workspace else None

    def generate_map(self) -> Iterator[str]:
        """Analiza el proyecto, describe cada archivo y escribe ARQUITECTURA.md. Va informando del progreso."""
        workspace = self.workspace  # por si se cambia de carpeta a mitad
        if workspace is None:
            yield "*No hay ninguna carpeta de proyecto abierta.*"
            return
        if not self._map_lock.acquire(blocking=False):  # el botón y la actualización automática no se pisan
            yield "*El mapa ya se está actualizando, espera unos segundos.*"
            return
        try:
            profile = self.profile
            signature = source_signature(workspace, profile)  # antes de leer: si algo cambia durante, se repetirá
            files = analyze(workspace, profile)
            if not files:
                yield f"*No he encontrado archivos de código ({', '.join(profile.source_suffixes)}) en la carpeta.*"
                return
            descriptions = {}
            for i, f in enumerate(files, 1):
                yield f"Describiendo `{f.path}` ({i}/{len(files)})\n"
                try:
                    descriptions[f.path] = self.describer.describe(workspace, f.path)
                except OSError as e:
                    yield f"\n*No puedo hablar con Ollama: {e}*"
                    return
            content = render_map(workspace.root.name, profile, files, descriptions, find_violations(files, profile))
            try:
                write_map(workspace, content)
            except WorkspaceError as e:
                yield f"\n*{e}*"
                return
            if workspace is self.workspace:
                self._map_signature = signature
        finally:
            self._map_lock.release()

    def refresh_map_if_changed(self) -> bool:
        """Si el usuario ya aprobó el mapa y el código ha cambiado, lo regenera. Devuelve True si lo hizo.
        Se llama cada pocos segundos desde un hilo en segundo plano."""
        if self.map_status() != "generated":  # sin permiso (no hay mapa) o escrito a mano: no se toca
            return False
        if source_signature(self.workspace, self.profile) == self._map_signature:
            return False
        for _ in self.generate_map():  # mismo proceso que el botón; solo se describen los archivos cambiados
            pass
        return True

    def _files_message(self, files: list[str]) -> Message:
        """Mensaje con el contenido actual de los archivos elegidos. Lanza WorkspaceError."""
        if self.workspace is None:
            raise WorkspaceError("No hay ninguna carpeta de proyecto abierta.")
        parts = [FILES_HEADER]
        for rel in files:
            lang = PurePosixPath(rel).suffix.lstrip(".")
            parts.append(f"### {rel}\n```{lang}\n{self.workspace.read(rel)}\n```")
        return Message("system", "\n\n".join(parts))

    # --- chat ---

    def send(self, conversation_id: int, text: str, files: list[str] = (), edit: bool = False,
             auto_files: bool = False, review: bool = False) -> Iterator[str] | None:
        """Devuelve la respuesta trozo a trozo, o None si la conversación no existe.
        edit=True (modo Editar): el modelo propone cambios que quedan pendientes de aprobación.
        review=True (modo Revisar): el modelo corrige lo que la persona ha escrito desde que empezó el paso.
        auto_files=True: si el usuario no marcó archivos, Grasp elige los que hacen falta."""
        conversation = self.store.get(conversation_id)
        if conversation is None:
            return None
        return self._stream(conversation, text, list(files), edit, auto_files, review)

    def _stream(self, conversation: Conversation, text: str, files: list[str], edit: bool = False,
                auto_files: bool = False, review: bool = False) -> Iterator[str]:
        if not self.client.model:
            yield "*Primero elige un modelo de IA.*"
            return
        if (edit or review) and self.workspace is None:
            yield f"*Para {'editar' if edit else 'revisar'} código, primero abre la carpeta del proyecto.*"
            return
        attempt, findings, notice = "", [], ""
        if review:
            now = snapshot(self.workspace, self.profile.source_suffixes)
            attempt = changes_since(self.baseline, now)
            if not attempt:
                yield ("*No veo cambios en tu código desde que empezó este paso. Escribe tu intento en el editor, "
                       "guarda los archivos y pide la revisión otra vez.*")
                return
            findings = [f for path, code in now.items() if code != self.baseline.get(path)
                        for f in check_change(path, self.baseline.get(path), code)]
            if findings:  # se enseñan antes que la respuesta del modelo, y se guardan con ella
                notice = "**Avisos automáticos (sin IA):**\n\n" + "\n".join(f"- {f.text()}" for f in findings) + "\n\n---\n\n"
                yield notice
        # ¿Ha pegado un error? (solo en Tutor: Editar y Revisar tienen su propio guion)
        trace = None if edit or review else find_trace(text, self.workspace.list_files() if self.workspace else [])
        if trace:
            notice = (f"*Error detectado: `{trace.error[:200]}`"
                      + ("; Grasp ha abierto " + ", ".join(f"`{f.path}` (línea {f.line})" for f in trace.frames)
                         if trace.frames else "") + ".*\n\n")
            yield notice
        if edit:  # una propuesta nueva sustituye a la anterior; preguntar por ella (Tutor) no la descarta
            self.proposals.pop(conversation.id, None)

        context = []  # todo menos los archivos: consejos del perfil, mapa e instrucciones de edición
        if self.workspace and self.profile.tutor_notes:  # p. ej. buenas prácticas de Unity
            context.append(Message("system", self.profile.tutor_notes))
        project_map = self.read_map()
        if project_map:  # el mapa va siempre: es el resumen de todo el proyecto
            context.append(Message("system", MAP_HEADER + project_map))
        requirements = self._read_requirements()
        if requirements:  # el plan acordado va siempre, como el mapa: el código debe seguirlo
            context.append(Message("system", REQUIREMENTS_HEADER.format(file=REQUIREMENTS_FILE) + requirements))
        has_plan = bool(parse_steps(requirements or ""))
        xml = self.profile is ANDROID  # en Android, el diseño incluye los recursos XML
        # en Revisar va el diff, y con un error, el trozo donde falla: no hacen falta archivos enteros
        files = [] if review or (trace and trace.frames) else [f for f in files if f not in (MAP_FILE, REQUIREMENTS_FILE)]
        mode_instructions = None
        # con un modelo grande (API), ediciones precisas: solo el trozo que cambia (menos tokens, sin reescrituras)
        precise = getattr(self.client, "remote", None) is not None
        if edit:
            mode_instructions = (REPLACE_INSTRUCTIONS if precise else EDIT_INSTRUCTIONS) + self.profile.layout_rules
            if not has_plan:
                mode_instructions += "\n" + edit_note(requirements, xml)
            elif parse_cards(requirements):  # hay diseño: el cambio parte de él y lo mantiene al día
                mode_instructions += "\n" + DESIGN_FIRST_NOTE
        elif review:
            mode_instructions = REVIEW_INSTRUCTIONS + ("\n" + review_note(findings) if findings else "")
        elif trace:
            mode_instructions = DEBUG_INSTRUCTIONS
        elif self.profile is DATOS or is_data_question(text):  # pregunta de datos o estadística: su propio guion
            mode_instructions = DATA_INSTRUCTIONS
        # en qué fase o paso estáis: va casi al final, que es a lo que más caso hacen los modelos pequeños.
        # En un proyecto de datos sin REQUISITOS.md no se empuja el proceso: quien analiza viene a por consejo
        wants_phase = self.workspace and not (edit and not has_plan) and not (self.profile is DATOS and requirements is None)
        phase = Message("system", phase_note(requirements, xml)) if wants_phase else None
        fixed = [Message("system", conversation.system_prompt), *context, *([phase] if phase else []),
                 *([Message("system", mode_instructions)] if mode_instructions else [])]
        memory = MemoryPlan(self.context_tokens, sum(estimate_tokens(m.content) for m in fixed), edit)

        own = None  # lo que prepara Grasp en lugar de archivos: el diff (Revisar) o dónde falla (error)
        if review:
            own = Message("system", OWN_DIFF_HEADER + f"```diff\n{attempt}\n```")
            if not memory.fits(estimate_tokens(own.content)):
                yield ("*Has cambiado demasiado código para revisarlo de una vez. Pide la revisión más a menudo, "
                       "con cambios más pequeños.*")
                return
        elif trace and trace.frames:
            own = self._error_message(trace)
        elif not files and auto_files and self.workspace is not None and self.selector is not None:
            chosen = self._choose_files(conversation, text, project_map, edit)
            files = self._fitting(chosen, memory)
            if files:  # se informa, pero no se guarda en el historial
                yield "*Archivos consultados: " + ", ".join(f"`{f}`" for f in files) + "*\n\n"
            if left_out := [f for f in chosen if f not in files]:
                yield ("*No caben en la memoria del modelo: " + ", ".join(f"`{f}`" for f in left_out) +
                       ". Pregunta por partes concretas o usa un modelo con más memoria.*\n\n")

        extra = list(context)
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
            extra.append(files_message)
        if own is not None:
            files_tokens = estimate_tokens(own.content)
            extra.append(own)
        if phase:
            extra.append(phase)
        if mode_instructions:  # al final: los modelos pequeños obedecen más a lo último que leen
            extra.append(Message("system", mode_instructions))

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
            known = self.workspace.list_files()
            blocks, rest = split_replacements("".join(reply), known)  # trozos BUSCAR/REEMPLAZAR (si los hay)
            replaced, replace_errors = apply_replacements(self.workspace, blocks)
            edits = parse_edits(rest, files[0] if len(files) == 1 and not blocks else None, self.profile.layer_folders,
                                known_paths=known)
            precise_paths = {e.path for e in replaced}
            edits = replaced + [e for e in edits if e.path not in precise_paths]
            if requirements is None and all(e.path != REQUIREMENTS_FILE for e in edits) \
                    and (doc := requirements_in_text("".join(reply))):  # el plan escrito en el chat: se propone igual
                edits.append(FileEdit(REQUIREMENTS_FILE, doc, guessed=True))
            if edits or replace_errors:
                seen = files + ([REQUIREMENTS_FILE] if requirements is not None else [])  # va siempre en el contexto
                edits = complete_paths(self.workspace, edits, seen)
                changes, errors = plan_changes(self.workspace, edits, seen=seen)
                errors = replace_errors + errors
                if not has_plan:  # regla fija: sin plan no se crea código nuevo, lo diga o no el modelo
                    blocked = [c for c in changes if c.old is None and c.path.endswith(self.profile.source_suffixes)]
                    if blocked:
                        changes = [c for c in changes if c not in blocked]
                        errors.append("Antes de crear código nuevo hace falta el plan: " + REQUIREMENTS_FILE +
                                      " con sus requisitos, el diseño y los pasos (- [ ] paso). Pide primero ese "
                                      "documento; el código llegará paso a paso. No se ha creado: " +
                                      ", ".join(f"`{c.path}`" for c in blocked) + ".")
                warnings = [f"Ruta deducida por Grasp (el modelo no la indicó completa): `{e.path}`" for e in edits if e.guessed]
                warnings += [w for c in changes if c.old is None and (w := self.profile.misplaced(c.path))]
                warnings += [w for c in changes if c.old is None and (w := naming_problem(c.path))]
                warnings += [f"Se borra `{c.path}`: comprueba que nada lo usa." for c in changes if c.new is None]
                warnings += [f.text() for c in changes if c.new for f in check_change(c.path, c.old, c.new)]
                warnings += [f"El modelo escribió solo una parte de `{c.path}`; Grasp la ha encajado en el archivo. Revisa el resultado."
                             for c in changes if c.merged]
                warnings += [f"Se elimina código entero en `{c.path}` ({s.removeprefix('Eliminado: ')}): comprueba que no se pierde nada necesario."
                             for c in changes if c.old for s in c.summary() if s.startswith("Eliminado")]
                warnings += [f"El modelo ha reescrito `{c.path}` entero: revisa que no haya cambiado líneas que no pediste."
                             for c in changes if c.old and c.new and not c.merged and c.path not in precise_paths
                             and c.old.count("\n") > 80]
                self.proposals[conversation.id] = (changes, errors, warnings)

    def _error_message(self, trace: Trace) -> Message:
        """Los trozos del proyecto donde ha fallado, con la línea marcada. Unas 17 líneas por sitio:
        cabe siempre en la memoria y es justo lo que hay que mirar."""
        parts = [ERROR_HEADER.format(error=trace.error)]
        for frame in trace.frames:
            try:
                code = self.workspace.read(frame.path)
            except WorkspaceError:
                continue
            parts.append(f"### {frame.path}, línea {frame.line}\n```\n{excerpt(code, frame.line)}\n```")
        return Message("system", "\n\n".join(parts))

    def _read_requirements(self) -> str | None:
        """Contenido de REQUISITOS.md, o None si no hay carpeta abierta o no existe."""
        if self.workspace is None:
            return None
        try:
            return self.workspace.read(REQUIREMENTS_FILE)
        except WorkspaceError:
            return None

    def _choose_files(self, conversation: Conversation, text: str, project_map: str | None,
                      edit: bool = False) -> list[str]:
        """Pide al modelo qué archivos hacen falta. Si falla, se sigue sin archivos."""
        valid = [f for f in self.workspace.list_files() if f.endswith(self.profile.source_suffixes)]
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
                names = python_merge.defined_names(self.workspace.read(path)) if path.endswith(".py") else None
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

    # --- cambios propuestos (modo Editar): nada se escribe hasta que el usuario aprueba ---

    def get_proposal(self, conversation_id: int) -> dict | None:
        if conversation_id not in self.proposals:
            return None
        changes, errors, warnings = self.proposals[conversation_id]
        return {"changes": [{"path": c.path, "new_file": c.old is None, "deleted": c.new is None, "diff": c.diff(),
                             "added": c.line_counts()[0], "removed": c.line_counts()[1], "summary": c.summary()}
                            for c in changes],
                "errors": errors, "warnings": warnings}

    def proposal_quiz(self, conversation_id: int) -> str:
        """Una pregunta corta para comprobar que la persona entiende los cambios antes de aplicarlos.
        Lanza WorkspaceError si no hay propuesta y OSError si Ollama falla."""
        changes = self.proposals.get(conversation_id, ([], [], []))[0]
        if not changes:
            raise WorkspaceError("No hay cambios pendientes.")
        diff = "\n\n".join(c.diff() for c in changes)[:self.context_tokens]  # ~1/3 de la memoria (1 token ≈ 3 letras)
        messages = [Message("system", QUIZ_INSTRUCTIONS), Message("user", f"```diff\n{diff}\n```")]
        return "".join(self.client.stream_chat(messages)).strip()

    def apply_proposal(self, conversation_id: int) -> list[str]:
        """Aplica los cambios pendientes. Lanza WorkspaceError si no hay o si algún archivo cambió."""
        changes = self.proposals.get(conversation_id, ([], [], []))[0]
        if not changes:
            raise WorkspaceError("No hay cambios pendientes que aplicar.")
        apply_changes(self.workspace, changes)
        del self.proposals[conversation_id]
        self.applied.append((self.workspace, changes))
        self._take_baseline()  # lo escrito por Grasp no es un intento de la persona: no se revisa como tal
        return [c.path for c in changes]

    def reject_proposal(self, conversation_id: int) -> None:
        self.proposals.pop(conversation_id, None)

    def undo_last(self) -> list[str]:
        """Deshace los últimos cambios aplicados. Lanza WorkspaceError si no hay o si se editaron después."""
        if not self.applied:
            raise WorkspaceError("No hay cambios que deshacer.")
        workspace, changes = self.applied[-1]
        undo_changes(workspace, changes)
        self.applied.pop()
        return [c.path for c in changes]
