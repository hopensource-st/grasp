"""Frontera web: rutas HTTP finas que pasan datos entre la página y los servicios de app/.

No crea nada: recibe los servicios ya montados (assembly.py) en create_app.
"""
import json
import logging
import mimetypes
import threading
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from grasp.app.ai_model import AIModelController
from grasp.app.services import Services
from grasp.app.new_development import DevelopmentError
from grasp.domain.debugging import STEPS as DEBUG_STEPS
from grasp.domain.design import DesignError
from grasp.domain.scale import ScaleError
from grasp.domain.work_item import WorkError
from grasp.effects.workspace import WorkspaceError

STATIC = Path(__file__).parent / "static"
# Windows a veces asocia .js a text/plain en el registro, y el navegador rechaza así los módulos de JavaScript
mimetypes.add_type("text/javascript", ".js")
MAP_CHECK_SECONDS = 5  # ponytail: sondeo sencillo; usar watchdog (avisos del sistema de archivos) si se queda corto


class ModelChoice(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    remove_previous: bool = False


class ApiChoice(BaseModel):
    """Una IA en internet: proveedor, dirección (solo para «otro»), clave (vacía: la guardada) y modelo."""
    provider: str = Field(min_length=1, max_length=40)
    url: str = Field(default="", max_length=300)
    key: str = Field(default="", max_length=500)
    model: str = Field(default="", max_length=200)


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)
    files: list[str] = Field(default=[], max_length=50)  # rutas relativas dentro de la carpeta abierta
    mode: Literal["tutor", "review", "edit"] = "tutor"  # review: corrige tu intento · edit: propone cambios
    auto_files: bool = True                            # si no se marcan archivos, Grasp elige los necesarios
    write_myself: bool = False                         # «Lo escribo yo»: en Editar, Grasp no toca el código
    # con plan: el paso o un tipo de cambio; sin plan: desarrollo nuevo (las nueve partes) o pregunta suelta
    cycle: Literal["paso", "funcionalidad", "reestructurar", "arreglo", "cambio", "nuevo", "suelta"] = "paso"
    work: str | None = Field(None, max_length=80)  # funcionalidad o reestructuración: su archivo de cambios/
    debug_step: int | None = Field(None, ge=1, le=len(DEBUG_STEPS))  # depuración en seis pasos: en cuál está


ARROW_TEST_TEXT = ("Este test lee los imports de cada archivo de Python y falla si alguno va contra la regla de las "
                   "flechas (hacia el dominio). Así la regla se comprueba sola cada vez que pasas los tests. Léelo "
                   "antes de aprobarlo: viene comentado.")


class FreshStatic(StaticFiles):
    """Los archivos de la página con «Cache-Control: no-cache»: el navegador (y la ventana del exe) puede guardarlos,
    pero pregunta antes de usarlos. Sin esto, tras actualizar Grasp podía usar el JavaScript viejo con el HTML nuevo
    y la página salía a medias. Preguntar cuesta poco: si no ha cambiado, el servidor responde «304» sin el archivo."""

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response


class Element(BaseModel):
    """Una operación del editor de diseño: una ficha o una relación (app/design.py)."""
    type: Literal["ficha", "relacion", "decision"]
    name: str = ""
    old_name: str = ""  # si se renombra la ficha
    role: str = ""
    responsibility: str = ""
    attributes: list[str] = []
    methods: list[str] = []
    collaborators: list[str] = []
    invariants: str = ""
    notes: str = ""
    origin: str = ""
    kind: str = ""
    target: str = ""
    multiplicity: str = ""
    title: str = ""  # decisión: título, texto, motivo y lo que cuesta (old_*: cómo era, si se cambia)
    text: str = ""
    reason: str = ""
    cost: str = ""
    old_title: str = ""
    old_text: str = ""
    remove: bool = False  # quitarla en vez de añadirla o cambiarla


class Scale(BaseModel):
    """Los datos de la calculadora de escala (domain/scale.py)."""
    users: float = 0
    actions: float = 0
    reads: float = 80
    item_bytes: float = 0
    years: float = 5
    peak: float = 10
    save: bool = False  # escribir «## Escala» en REQUISITOS.md


class NewWork(BaseModel):
    """Un cambio nuevo con archivo propio (app/work.py)."""
    name: str = Field(min_length=1, max_length=120)
    kind: Literal["funcionalidad", "reestructurar"]


class WorkAnswers(BaseModel):
    """Lo escrito en el formulario de una parte: clave → texto, o lista de filas en los campos que se repiten."""
    part: str = Field(min_length=1, max_length=40)
    answers: dict = {}


class Folder(BaseModel):
    path: str = Field(min_length=1, max_length=1000)


def create_app(services: Services, ai_model_controller: AIModelController, allowed_hosts: list[str]) -> FastAPI:
    """La aplicación web con sus rutas, y el hilo que mantiene el mapa al día."""
    app = FastAPI(title="Grasp")
    # Grasp lee archivos del disco: solo atiende peticiones dirigidas a este ordenador (evita ataques de "DNS rebinding")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)
    app.mount("/static", FreshStatic(directory=STATIC), name="static")

    def workspace_info():
        ws = services.session.workspace
        if ws is None:
            return {"root": None}
        return {"root": str(ws.root), "name": ws.root.name, "files": ws.list_files(), "map": services.project.map_status(),
                "profile": services.session.profile.name, "plan": services.project.progress(),
                "arrow_test": services.project.arrow_test_offer()}

    def keep_map_updated():
        """Hilo en segundo plano: cada pocos segundos, si el código cambió, actualiza ARQUITECTURA.md."""
        while True:
            time.sleep(MAP_CHECK_SECONDS)
            try:
                services.project.refresh_map_if_changed()
            except Exception:  # un fallo puntual (archivo bloqueado, carpeta cerrada a mitad...) no debe parar el hilo
                logging.exception("No se pudo actualizar el mapa")

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})

    @app.get("/model")
    def model_status():
        return ai_model_controller.status()

    @app.post("/model")
    def choose_model(choice: ModelChoice):
        lines = (json.dumps(event, ensure_ascii=False) + "\n" for event in ai_model_controller.choose(choice.id, choice.remove_previous))
        return StreamingResponse(lines, media_type="application/x-ndjson")  # un JSON por línea: el progreso

    @app.post("/model/api/models")
    def api_models(choice: ApiChoice):
        return ai_model_controller.api_models(choice.provider, choice.url, choice.key)

    @app.post("/model/api")
    def use_api(choice: ApiChoice):
        return ai_model_controller.use_api(choice.provider, choice.url, choice.key, choice.model)

    @app.get("/conversations/{conversation_id}/usage")
    def usage(conversation_id: int):
        """Tokens que gastó la última respuesta de esa conversación ({"entrada", "salida"}), o null (Ollama no lo dice)."""
        return services.chat.usage.get(conversation_id)

    @app.get("/conversations")
    def list_conversations():
        return services.store.list()

    @app.post("/conversations")
    def create_conversation():
        conversation = services.store.create()
        return {"id": conversation.id, "title": conversation.title}

    @app.get("/conversations/{conversation_id}")
    def get_conversation(conversation_id: int):
        conversation = services.store.get(conversation_id)
        if conversation is None:
            raise HTTPException(404, "Conversación no encontrada")
        return {"id": conversation.id, "title": conversation.title,
                "messages": [{"role": m.role, "content": m.content} for m in conversation.messages]}

    @app.delete("/conversations/{conversation_id}")
    def delete_conversation(conversation_id: int):
        if not services.store.delete(conversation_id):
            raise HTTPException(404, "Conversación no encontrada")
        return {"ok": True}

    @app.delete("/conversations")
    def delete_all_conversations():
        services.store.delete_all()
        return {"ok": True}

    @app.delete("/conversations/{conversation_id}/messages")
    def clear_conversation(conversation_id: int):
        if not services.store.clear_messages(conversation_id):
            raise HTTPException(404, "Conversación no encontrada")
        return {"ok": True}

    @app.get("/workspace")
    def get_workspace():
        return workspace_info()

    @app.post("/workspace")
    def open_workspace(folder: Folder):
        try:
            services.project.open_workspace(folder.path)
        except WorkspaceError as e:
            raise HTTPException(400, str(e))
        return workspace_info()

    @app.delete("/workspace")
    def close_workspace():
        services.project.close_workspace()
        return {"root": None}

    @app.get("/workspace/map")
    def get_map():
        return {"content": services.session.read_map()}

    @app.post("/workspace/map")
    def generate_map():
        return StreamingResponse(services.project.generate_map(), media_type="text/plain; charset=utf-8")

    def design_call(action):
        try:
            return action()
        except (WorkspaceError, DesignError, ScaleError) as e:
            raise HTTPException(400, str(e))

    @app.get("/design")
    def get_design():
        return design_call(services.design.view)

    @app.post("/design/preview")
    def preview_design(e: Element):
        return design_call(lambda: services.design.preview(e.model_dump(), e.remove))

    @app.post("/design/elements")
    def save_design(e: Element):
        return design_call(lambda: services.design.save(e.model_dump(), e.remove))

    @app.post("/design/scale")
    def scale_design(s: Scale):
        return design_call(lambda: services.design.scale(s.model_dump(), s.save))

    @app.post("/design/undo")
    def undo_design():
        return design_call(services.design.undo)

    # --- funcionalidades y reestructuraciones: cada una en su archivo de cambios/, con un formulario por parte ---

    def work_call(action):
        try:
            return action()
        except (WorkspaceError, WorkError, DesignError) as e:
            raise HTTPException(400, str(e))

    @app.get("/work")
    def list_work():
        return {"items": services.work.list()}

    @app.post("/work")
    def create_work(w: NewWork):
        return work_call(lambda: services.work.create(w.name, w.kind))

    @app.post("/work/undo")
    def undo_work():
        return work_call(services.work.undo)

    @app.get("/work/{work_slug}")
    def get_work(work_slug: str, part: str | None = None):
        return work_call(lambda: services.work.get(work_slug, part))

    @app.post("/work/{work_slug}/preview")
    def preview_work(work_slug: str, a: WorkAnswers):
        return work_call(lambda: services.work.preview(work_slug, a.part, a.answers))

    @app.post("/work/{work_slug}/save")
    def save_work(work_slug: str, a: WorkAnswers):
        return work_call(lambda: services.work.save(work_slug, a.part, a.answers))

    @app.post("/work/{work_slug}/integrate")
    def integrate_work(work_slug: str):
        return work_call(lambda: services.work.integrate(work_slug))

    @app.post("/conversations/{conversation_id}/chat")
    def chat(conversation_id: int, q: Question):
        stream = services.chat.send(conversation_id, q.text, q.files, edit=q.mode == "edit", auto_files=q.auto_files,
                                 review=q.mode == "review", cycle=q.cycle, debug_step=q.debug_step,
                                 write_myself=q.write_myself, work=q.work)
        if stream is None:
            raise HTTPException(404, "Conversación no encontrada")
        return StreamingResponse(stream, media_type="text/plain; charset=utf-8")

    @app.post("/workspace/check")
    def run_checks():
        try:
            result = services.project.run_checks()
        except WorkspaceError as e:
            raise HTTPException(409, str(e))
        steps = [s.as_dict() for s in DEBUG_STEPS]  # si fallan, la página guía la depuración con estos pasos
        return ({"status": result.status, "output": result.output, "debug_steps": steps} if result
                else {"status": None, "output": "", "debug_steps": steps})

    # --- «Desarrollo nuevo»: en qué parte estás, «Parte hecha» y el borrador sin carpeta ---

    @app.get("/process")
    def process_status(conversation: int | None = None):
        return services.development.status(conversation)

    @app.post("/conversations/{conversation_id}/part-done")
    def part_done(conversation_id: int):
        try:
            return services.development.part_done(conversation_id)
        except (DevelopmentError, WorkspaceError) as e:
            raise HTTPException(409, str(e))

    @app.post("/conversations/{conversation_id}/draft/save")
    def save_draft(conversation_id: int):
        try:
            return services.development.save_draft(conversation_id)
        except (DevelopmentError, WorkspaceError) as e:
            raise HTTPException(409, str(e))

    def development_call(action):
        try:
            return action()
        except (DevelopmentError, WorkspaceError) as e:
            raise HTTPException(400, str(e))

    @app.get("/process/form")
    def process_form(conversation: int | None = None, part: str | None = None):
        return development_call(lambda: services.development.form(conversation, part))

    @app.post("/process/form/preview")
    def process_form_preview(a: WorkAnswers, conversation: int | None = None):
        return development_call(lambda: services.development.preview(conversation, a.part, a.answers))

    @app.post("/process/form/save")
    def process_form_save(a: WorkAnswers, conversation: int | None = None):
        return development_call(lambda: services.development.save_form(conversation, a.part, a.answers))

    @app.post("/process/form/undo")
    def process_form_undo():
        return development_call(services.development.undo_form)

    @app.get("/workspace/closing")
    def closing_checklist():
        try:
            return {"items": services.project.closing()}
        except WorkspaceError as e:
            raise HTTPException(409, str(e))

    @app.post("/workspace/plan/step-done")
    def complete_step():
        try:
            return {"plan": services.project.complete_step()}
        except WorkspaceError as e:
            raise HTTPException(409, str(e))


    # --- cambios propuestos (modo Editar) ---

    @app.get("/conversations/{conversation_id}/proposal")
    def get_proposal(conversation_id: int):
        return {"proposal": services.proposals.get(conversation_id)}

    @app.post("/conversations/{conversation_id}/arrow-test")
    def propose_arrow_test(conversation_id: int):
        """El test de las flechas, como cambio propuesto en esta conversación."""
        try:
            change = services.project.arrow_test_change()
        except WorkspaceError as e:
            raise HTTPException(400, str(e))
        services.proposals.offer(conversation_id, [change], [ARROW_TEST_TEXT])
        return {"proposal": services.proposals.get(conversation_id)}

    @app.post("/conversations/{conversation_id}/proposal/quiz")
    def proposal_quiz(conversation_id: int):
        try:
            return {"question": services.proposals.quiz(conversation_id, services.chat.context_tokens)}
        except WorkspaceError as e:
            raise HTTPException(409, str(e))
        except OSError as e:
            raise HTTPException(503, f"No puedo hablar con Ollama: {e}")

    @app.post("/conversations/{conversation_id}/proposal/apply")
    def apply_proposal(conversation_id: int):
        try:
            return {"applied": services.proposals.apply(conversation_id)}
        except WorkspaceError as e:
            raise HTTPException(409, str(e))

    @app.delete("/conversations/{conversation_id}/proposal")
    def reject_proposal(conversation_id: int):
        services.proposals.discard(conversation_id)
        return {"ok": True}

    @app.post("/changes/undo")
    def undo_changes():
        try:
            return {"undone": services.proposals.undo_last()}
        except WorkspaceError as e:
            raise HTTPException(409, str(e))

    threading.Thread(target=keep_map_updated, daemon=True).start()
    return app
