import json
import urllib.request
from collections.abc import Iterator
from dataclasses import asdict

from grasp.models.conversation import Message


class OllamaClient:
    """Habla con la API HTTP de Ollama. Solo usa la librería estándar (urllib)."""

    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.url = self.base_url + "/api/chat"
        self.model = model

    def installed_models(self) -> list[str]:
        """Modelos descargados en Ollama. Lanza OSError si Ollama no está encendido."""
        with urllib.request.urlopen(self.base_url + "/api/tags", timeout=5) as resp:
            return [m["name"] for m in json.load(resp)["models"]]

    def pull(self) -> Iterator[str]:
        """Descarga el modelo; va devolviendo el progreso como texto."""
        body = json.dumps({"model": self.model}).encode()
        req = urllib.request.Request(self.base_url + "/api/pull", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            for line in resp:
                part = json.loads(line)
                if "error" in part:
                    raise OSError(part["error"])
                done, total = part.get("completed"), part.get("total")
                yield f"{part.get('status', '')} {done * 100 // total}%" if done and total else part.get("status", "")

    def stream_chat(self, messages: list[Message]) -> Iterator[str]:
        """Devuelve la respuesta trozo a trozo. Lanza OSError si Ollama no responde."""
        body = json.dumps({
            "model": self.model,
            "messages": [asdict(m) for m in messages],
            "stream": True,
        }).encode()
        req = urllib.request.Request(self.url, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            for line in resp:  # Ollama manda un JSON por línea
                part = json.loads(line)
                if "error" in part:
                    raise OSError(part["error"])
                yield part.get("message", {}).get("content", "")
