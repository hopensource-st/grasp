"""Montaje: crea las piezas reales (IA, base de datos, carpeta de datos), las conecta y devuelve la aplicación web.

Es el único sitio que lo conoce todo; por eso las demás piezas no crean nada y se pueden probar por separado.
Lo usan __main__.py (la ventana) y Docker: `uvicorn grasp.assembly:create_app --factory`.
"""
from fastapi import FastAPI

from grasp import config
from grasp.app.ai_model import AIModelController
from grasp.app.describer import FileDescriber
from grasp.app.file_selector import FileSelector
from grasp.app.services import build_services
from grasp.domain.model_catalog import build_options
from grasp.effects.ai.api import AIClient
from grasp.effects.ai.ollama import OllamaClient
from grasp.effects.ai.ollama_setup import gpu_memory_gb
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.settings import Settings
from grasp.prompts.tutor import TUTOR_PROMPT
from grasp.web.server import create_app as create_web_app


def create_app() -> FastAPI:
    ollama = OllamaClient(config.OLLAMA_URL, None)  # el modelo y su memoria los pone AIModelController
    client = AIClient(ollama)  # Ollama o, si se elige, una API en internet con la clave del usuario
    ai_model = AIModelController(ollama, Settings(config.DATA_DIR / "settings.json"), gpu_memory_gb(),
                                 config.MODEL_OVERRIDE,
                                 build_options(config.MODEL_LIGHT, config.MODEL_POWERFUL, config.MODEL_DATA),
                                 config.CONTEXT_TOKENS, ai=client)
    services = build_services(
        client,
        ConversationStore(config.DATA_DIR / "grasp.db", TUTOR_PROMPT),
        8192,  # solo si el cliente no dice su memoria
        FileDescriber(client, config.DATA_DIR / "grasp.db"),
        FileSelector(client),
        config.DATA_DIR / "fotos",  # foto del código al empezar cada paso (modo Revisar)
    )
    return create_web_app(services, ai_model, config.ALLOWED_HOSTS)
