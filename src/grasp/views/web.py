"""Vista web: rutas HTTP finas que solo pasan datos entre el navegador y el Controlador."""
import json
import logging
import threading
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from grasp import config
from grasp.controllers.chat import ChatController
from grasp.controllers.ai_model import AIModelController
from grasp.models.architecture_map import FileDescriber
from grasp.models.settings import Settings
from grasp.ollama_setup import gpu_memory_gb
from grasp.models.conversation_store import ConversationStore
from grasp.models.file_selector import FileSelector
from grasp.models.api_client import AIClient
from grasp.models.llm_client import OllamaClient
from grasp.models.model_catalog import build_options
from grasp.models.tutor_prompt import TUTOR_PROMPT
from grasp.models.workspace import WorkspaceError

STATIC = Path(__file__).parent / "static"

app = FastAPI(title="Grasp")
# Grasp lee archivos del disco: solo atiende peticiones dirigidas a este ordenador (evita ataques de "DNS rebinding")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.ALLOWED_HOSTS)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
ollama = OllamaClient(config.OLLAMA_URL, None)  # el modelo y su memoria los pone AIModelController
client = AIClient(ollama)  # Ollama o, si se elige, una API en internet con la clave del usuario
ai_model_controller = AIModelController(ollama, Settings(config.DATA_DIR / "settings.json"), gpu_memory_gb(),
                                   config.MODEL_OVERRIDE, build_options(config.MODEL_LIGHT, config.MODEL_POWERFUL, config.MODEL_DATA),
                                   config.CONTEXT_TOKENS, ai=client)
controller = ChatController(
    client,
    ConversationStore(config.DATA_DIR / "grasp.db", TUTOR_PROMPT),
    8192,  # solo si el cliente no dice su memoria (tests)
    FileDescriber(client, config.DATA_DIR / "grasp.db"),
    FileSelector(client),
    config.DATA_DIR / "fotos",  # foto del código al empezar cada paso (modo Revisar)
)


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


class Folder(BaseModel):
    path: str = Field(min_length=1, max_length=1000)


def workspace_info():
    ws = controller.workspace
    if ws is None:
        return {"root": None}
    return {"root": str(ws.root), "name": ws.root.name, "files": ws.list_files(), "map": controller.map_status(),
            "profile": controller.profile.name, "plan": controller.progress()}


def keep_map_updated():
    """Hilo en segundo plano: cada pocos segundos, si el código cambió, actualiza ARQUITECTURA.md."""
    while True:
        time.sleep(MAP_CHECK_SECONDS)
        try:
            controller.refresh_map_if_changed()
        except Exception:  # un fallo puntual (archivo bloqueado, carpeta cerrada a mitad...) no debe parar el hilo
            logging.exception("No se pudo actualizar el mapa")


MAP_CHECK_SECONDS = 5  # ponytail: sondeo sencillo; usar watchdog (avisos del sistema de archivos) si se queda corto
threading.Thread(target=keep_map_updated, daemon=True).start()


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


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
    return controller.usage.get(conversation_id)


@app.get("/conversations")
def list_conversations():
    return controller.list_conversations()


@app.post("/conversations")
def create_conversation():
    conversation = controller.create()
    return {"id": conversation.id, "title": conversation.title}


@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: int):
    conversation = controller.get(conversation_id)
    if conversation is None:
        raise HTTPException(404, "Conversación no encontrada")
    return {"id": conversation.id, "title": conversation.title,
            "messages": [{"role": m.role, "content": m.content} for m in conversation.messages]}


@app.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: int):
    if not controller.delete(conversation_id):
        raise HTTPException(404, "Conversación no encontrada")
    return {"ok": True}


@app.delete("/conversations")
def delete_all_conversations():
    controller.delete_all()
    return {"ok": True}


@app.delete("/conversations/{conversation_id}/messages")
def clear_conversation(conversation_id: int):
    if not controller.clear(conversation_id):
        raise HTTPException(404, "Conversación no encontrada")
    return {"ok": True}


@app.get("/workspace")
def get_workspace():
    return workspace_info()


@app.post("/workspace")
def open_workspace(folder: Folder):
    try:
        controller.open_workspace(folder.path)
    except WorkspaceError as e:
        raise HTTPException(400, str(e))
    return workspace_info()


@app.delete("/workspace")
def close_workspace():
    controller.close_workspace()
    return {"root": None}


@app.get("/workspace/map")
def get_map():
    return {"content": controller.read_map()}


@app.post("/workspace/map")
def generate_map():
    return StreamingResponse(controller.generate_map(), media_type="text/plain; charset=utf-8")


@app.post("/conversations/{conversation_id}/chat")
def chat(conversation_id: int, q: Question):
    stream = controller.send(conversation_id, q.text, q.files, edit=q.mode == "edit", auto_files=q.auto_files,
                             review=q.mode == "review")
    if stream is None:
        raise HTTPException(404, "Conversación no encontrada")
    return StreamingResponse(stream, media_type="text/plain; charset=utf-8")


@app.post("/workspace/check")
def run_checks():
    try:
        result = controller.run_checks()
    except WorkspaceError as e:
        raise HTTPException(409, str(e))
    return {"status": result.status, "output": result.output} if result else {"status": None, "output": ""}


@app.post("/workspace/plan/step-done")
def complete_step():
    try:
        return {"plan": controller.complete_step()}
    except WorkspaceError as e:
        raise HTTPException(409, str(e))


# --- cambios propuestos (modo Editar) ---

@app.get("/conversations/{conversation_id}/proposal")
def get_proposal(conversation_id: int):
    return {"proposal": controller.get_proposal(conversation_id)}


@app.post("/conversations/{conversation_id}/proposal/quiz")
def proposal_quiz(conversation_id: int):
    try:
        return {"question": controller.proposal_quiz(conversation_id)}
    except WorkspaceError as e:
        raise HTTPException(409, str(e))
    except OSError as e:
        raise HTTPException(503, f"No puedo hablar con Ollama: {e}")


@app.post("/conversations/{conversation_id}/proposal/apply")
def apply_proposal(conversation_id: int):
    try:
        return {"applied": controller.apply_proposal(conversation_id)}
    except WorkspaceError as e:
        raise HTTPException(409, str(e))


@app.delete("/conversations/{conversation_id}/proposal")
def reject_proposal(conversation_id: int):
    controller.reject_proposal(conversation_id)
    return {"ok": True}


@app.post("/changes/undo")
def undo_changes():
    try:
        return {"undone": controller.undo_last()}
    except WorkspaceError as e:
        raise HTTPException(409, str(e))
