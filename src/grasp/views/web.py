"""Vista web: rutas HTTP finas que solo pasan datos entre el navegador y el Controlador."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from grasp import config
from grasp.controllers.chat_controller import ChatController
from grasp.models.conversation import Conversation
from grasp.models.llm_client import OllamaClient
from grasp.models.tutor_prompt import TUTOR_PROMPT

STATIC = Path(__file__).parent / "static"

app = FastAPI(title="Grasp")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
# ponytail: una sola conversación para todos; una por sesión cuando haya varios usuarios
controller = ChatController(OllamaClient(config.OLLAMA_URL, config.MODEL), Conversation(TUTOR_PROMPT))


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.post("/chat")
def chat(q: Question):
    return StreamingResponse(controller.send(q.text), media_type="text/plain; charset=utf-8")


@app.post("/reset")
def reset():
    controller.reset()
    return {"ok": True}
