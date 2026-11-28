"""Configuración leída de variables de entorno (así Docker puede cambiarla sin tocar código)."""
import os
from pathlib import Path

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("GRASP_MODEL", "qwen2.5-coder:7b")
HOST = os.environ.get("GRASP_HOST", "127.0.0.1")
PORT = int(os.environ.get("GRASP_PORT", "8000"))
# Tamaño de la "memoria de trabajo" del modelo en tokens. qwen2.5-coder admite hasta 32768;
# más contexto = recuerda más mensajes, pero usa más memoria de la tarjeta gráfica.
CONTEXT_TOKENS = int(os.environ.get("GRASP_CONTEXT_TOKENS", "8192"))
# Dónde se guardan las conversaciones y el registro.
DATA_DIR = Path(os.environ.get("GRASP_DATA") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Grasp")
# Nombres con los que se puede llamar al servidor. Solo este ordenador: Grasp puede leer archivos del disco.
ALLOWED_HOSTS = os.environ.get("GRASP_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
