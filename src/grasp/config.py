"""Configuración leída de variables de entorno (así Docker puede cambiarla sin tocar código)."""
import os
from pathlib import Path

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
# Si se define, fija el modelo y Grasp no pregunta cuál usar (útil en Docker o para probar otros).
# Si no, el usuario elige al primer arranque entre los de domain/model_catalog.py.
MODEL_OVERRIDE = os.environ.get("GRASP_MODEL") or None
# Sustituyen los modelos que se ofrecen como "Ligero", "Potente" y "Teoría y datos" (nombres exactos de Ollama).
MODEL_LIGHT = os.environ.get("GRASP_MODEL_LIGERO") or None
MODEL_POWERFUL = os.environ.get("GRASP_MODEL_POTENTE") or None
MODEL_DATA = os.environ.get("GRASP_MODEL_DATOS") or None
HOST = os.environ.get("GRASP_HOST", "127.0.0.1")
PORT = int(os.environ.get("GRASP_PORT", "8000"))
# Tamaño de la "memoria de trabajo" del modelo en tokens. qwen2.5-coder admite hasta 32768;
# más contexto = recuerda más mensajes, pero usa más memoria de la tarjeta gráfica.
# Si no se define, cada modelo usa el suyo (model_catalog.py).
CONTEXT_TOKENS = int(os.environ["GRASP_CONTEXT_TOKENS"]) if os.environ.get("GRASP_CONTEXT_TOKENS") else None
# Dónde se guardan las conversaciones y el registro.
DATA_DIR = Path(os.environ.get("GRASP_DATA") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Grasp")
# Nombres con los que se puede llamar al servidor. Solo este ordenador: Grasp puede leer archivos del disco.
ALLOWED_HOSTS = os.environ.get("GRASP_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
