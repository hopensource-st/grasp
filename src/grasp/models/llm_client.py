import json
import urllib.request
from collections.abc import Iterator
from dataclasses import asdict

from grasp.models.conversation import Message


class OllamaClient:
    """Habla con la API HTTP de Ollama. Solo usa la librería estándar (urllib)."""

    def __init__(self, base_url: str, model: str, context_tokens: int = 8192):
        self.base_url = base_url.rstrip("/")
        self.url = self.base_url + "/api/chat"
        self.model = model
        self.context_tokens = context_tokens

    def installed_models(self) -> list[str]:
        """Modelos descargados en Ollama. Lanza OSError si Ollama no está encendido."""
        with urllib.request.urlopen(self.base_url + "/api/tags", timeout=5) as resp:
            return [m["name"] for m in json.load(resp)["models"]]

    def stream_chat(self, messages: list[Message]) -> Iterator[str]:
        """Devuelve la respuesta trozo a trozo. Lanza OSError si Ollama no responde."""
        body = json.dumps({
            "model": self.model,
            "messages": [asdict(m) for m in messages],
            "stream": True,
            "options": {"num_ctx": self.context_tokens},  # tamaño de contexto fijo y conocido
        }).encode()
        req = urllib.request.Request(self.url, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            for line in resp:  # Ollama manda un JSON por línea
                part = json.loads(line)
                if "error" in part:
                    raise OSError(part["error"])
                yield part.get("message", {}).get("content", "")
