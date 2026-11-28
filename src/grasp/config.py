"""Configuración leída de variables de entorno (así Docker puede cambiarla sin tocar código)."""
import os

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("GRASP_MODEL", "qwen2.5-coder:7b")
HOST = os.environ.get("GRASP_HOST", "127.0.0.1")
PORT = int(os.environ.get("GRASP_PORT", "8000"))
