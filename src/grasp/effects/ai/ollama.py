import json
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import asdict

from grasp.domain.conversation import Message

NANOSECONDS = 1e9  # Ollama mide los tiempos en nanosegundos
# B6: cuánto se espera cada trozo de la respuesta. Cuenta la espera de cada trozo, no la respuesta entera: cubre que
# el modelo se cargue y diga su primera palabra (con un modelo grande o en parte en el procesador, más de medio
# minuto) sin cortar una respuesta larga que ya va llegando.
WAIT_SECONDS = 120
TOO_SLOW = (f"Ollama no ha respondido en {WAIT_SECONDS // 60} minutos. Puede que el modelo no quepa en la memoria "
            "del ordenador o que Ollama se haya quedado colgado: prueba a reiniciarlo o a elegir un modelo más pequeño.")


def usage_of(last: dict) -> dict:
    """Lo que gastó la respuesta, del último trozo de Ollama: tokens leídos y escritos, y cuánto tardó en cargar
    el modelo, en leer el contexto y en escribir. Con la caché, «entrada» cuenta solo lo que tuvo que leer de nuevo."""
    seconds = lambda key: round(last.get(key, 0) / NANOSECONDS, 1)
    return {"entrada": last.get("prompt_eval_count", 0), "salida": last.get("eval_count", 0),
            "carga_s": seconds("load_duration"), "leer_s": seconds("prompt_eval_duration"),
            "escribir_s": seconds("eval_duration")}


class OllamaClient:
    """Habla con la API HTTP de Ollama. Solo usa la librería estándar (urllib)."""

    def __init__(self, base_url: str, model: str | None, context_tokens: int = 8192):
        self.base_url = base_url.rstrip("/")
        self.url = self.base_url + "/api/chat"
        self.model = model
        self.context_tokens = context_tokens
        self.last_usage: dict | None = None  # lo que gastó la última respuesta (usage_of)

    def installed_models(self) -> list[str]:
        """Modelos descargados en Ollama. Lanza OSError si Ollama no está encendido."""
        with urllib.request.urlopen(self.base_url + "/api/tags", timeout=5) as resp:
            return [m["name"] for m in json.load(resp)["models"]]

    def pull(self, model: str) -> Iterator[tuple[str, int | None]]:
        """Descarga un modelo. Devuelve (estado, porcentaje) según avanza. Lanza OSError si falla."""
        body = json.dumps({"model": model}).encode()
        req = urllib.request.Request(self.base_url + "/api/pull", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            for line in resp:
                part = json.loads(line)
                if "error" in part:
                    raise OSError(part["error"])
                done, total = part.get("completed"), part.get("total")
                yield part.get("status", ""), (done * 100 // total if done and total else None)

    def delete(self, model: str) -> None:
        """Borra un modelo descargado para liberar disco. Lanza OSError si falla."""
        body = json.dumps({"model": model}).encode()
        req = urllib.request.Request(self.base_url + "/api/delete", body, {"Content-Type": "application/json"},
                                     method="DELETE")
        urllib.request.urlopen(req, timeout=30).close()

    def stream_chat(self, messages: list[Message]) -> Iterator[str]:
        """Devuelve la respuesta trozo a trozo. Lanza OSError si Ollama no responde.
        Al terminar, last_usage dice lo que ha gastado (None si Ollama no llegó al final)."""
        self.last_usage = None
        body = json.dumps({
            "model": self.model,
            "messages": [asdict(m) for m in messages],
            "stream": True,
            "options": {"num_ctx": self.context_tokens},  # tamaño de contexto fijo y conocido
        }).encode()
        req = urllib.request.Request(self.url, body, {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=WAIT_SECONDS) as resp:
                for line in resp:  # Ollama manda un JSON por línea
                    part = json.loads(line)
                    if "error" in part:
                        raise OSError(part["error"])
                    if part.get("done"):  # el último trozo trae las cifras
                        self.last_usage = usage_of(part)
                    yield part.get("message", {}).get("content", "")
        except TimeoutError as e:  # fallar alto y claro, en vez de esperar para siempre
            raise OSError(TOO_SLOW) from e
        except urllib.error.URLError as e:
            if isinstance(e.reason, TimeoutError):  # el tiempo se agotó al conectar
                raise OSError(TOO_SLOW) from e
            raise
