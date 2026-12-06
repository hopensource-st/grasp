"""IA en internet con la clave del usuario: cualquier API compatible con la de OpenAI (Infomaniak, Groq, OpenRouter…).

Para ordenadores sin tarjeta gráfica, donde Ollama tarda demasiado. Ojo: con una API, lo que se pregunta y el código
que Grasp lee del proyecto se envían a ese servicio. Solo usa la librería estándar (urllib).
"""
import json
import re
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import asdict

from grasp.domain.conversation import Message

# Infomaniak (Suiza): la dirección lleva el número de producto, que Grasp averigua con la clave
INFOMANIAK = "https://api.infomaniak.com"

# id: (nombre, dirección de la API, dónde se consigue la clave)
PROVIDERS = {
    "infomaniak": ("Infomaniak (Suiza, energía renovable)", INFOMANIAK,
                   "https://manager.infomaniak.com/v3/ng/profile/user/token/list"),
    "groq": ("Groq (gratis)", "https://api.groq.com/openai/v1", "https://console.groq.com/keys"),
    "gemini": ("Google Gemini (gratis)", "https://generativelanguage.googleapis.com/v1beta/openai",
               "https://aistudio.google.com/apikey"),
    "openrouter": ("OpenRouter", "https://openrouter.ai/api/v1", "https://openrouter.ai/keys"),
    "deepseek": ("DeepSeek", "https://api.deepseek.com/v1", "https://platform.deepseek.com/api_keys"),
    "openai": ("OpenAI", "https://api.openai.com/v1", "https://platform.openai.com/api-keys"),
    "mistral": ("Mistral", "https://api.mistral.ai/v1", "https://console.mistral.ai/api-keys"),
    "otro": ("Otro (compatible con OpenAI)", "", ""),
}
# modelos que no sirven para conversar (voz, imágenes, embeddings, filtros)
NOT_CHAT = re.compile(r"whisper|tts|embed|bge|mini_?lm|guard|moderation|image|dall-e|audio|transcribe|vision-only|"
                      r"rerank", re.I)
# memoria de trabajo con una API: los modelos admiten mucho más, pero cada token enviado se paga
API_CONTEXT_TOKENS = 32768


class ApiClient:
    """Mismos métodos que OllamaClient para conversar (stream_chat, model y context_tokens)."""

    def __init__(self, base_url: str, key: str, model: str | None, context_tokens: int = API_CONTEXT_TOKENS):
        self.base_url = base_url.rstrip("/")
        self.key = key
        self.model = model
        self.context_tokens = context_tokens  # no se envía: lo usa el controlador para recortar el historial
        self.usage_ok = True    # si la API admite pedir el gasto de tokens (stream_options); se aprende al primer 400
        self.last_usage = None  # tokens de la última respuesta

    def _request(self, path: str, body: dict | None = None, timeout: int = 120):
        """Abre la petición. Lanza OSError con el mensaje de la API si falla."""
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
                   "User-Agent": "Grasp/1.0"}  # algunas APIs (Groq) rechazan el User-Agent de urllib
        data = json.dumps(body).encode() if body is not None else None
        try:
            return urllib.request.urlopen(urllib.request.Request(self.base_url + path, data, headers), timeout=timeout)
        except urllib.error.HTTPError as e:
            raise OSError(_api_error(e)) from None

    def models(self) -> list[str]:
        """Los modelos de chat que ofrece la API con esta clave. Lanza OSError si la clave no vale."""
        with self._request("/models", timeout=20) as resp:
            data = json.load(resp)
        ids = [m["id"].removeprefix("models/") for m in data.get("data", []) if isinstance(m, dict) and m.get("id")]
        return sorted(i for i in ids if not NOT_CHAT.search(i))

    def ping(self) -> None:
        """Una pregunta mínima para comprobar clave y modelo. Lanza OSError si la API falla."""
        body = {"model": self.model, "messages": [{"role": "user", "content": "Responde solo: ok"}], "max_tokens": 5}
        with self._request("/chat/completions", body, timeout=60) as resp:
            json.load(resp)["choices"][0]

    def stream_chat(self, messages: list[Message]) -> Iterator[str]:
        """Devuelve la respuesta trozo a trozo (eventos «data: …» del servidor). Lanza OSError si la API falla.
        Al terminar, last_usage dice los tokens gastados: {"entrada": …, "salida": …} (None si la API no lo dice)."""
        body = {"model": self.model, "messages": _plain(messages), "stream": True}
        if self.usage_ok:
            body["stream_options"] = {"include_usage": True}  # el gasto llega en el último evento
        self.last_usage = None
        try:
            resp = self._request("/chat/completions", body)
        except OSError as e:
            if not (self.usage_ok and str(e).startswith("Error 400")):
                raise
            self.usage_ok = False  # esta API no admite stream_options: se pide sin él (y ya no se vuelve a probar)
            del body["stream_options"]
            resp = self._request("/chat/completions", body)
        with resp:
            for raw in resp:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                part = json.loads(payload)
                if "error" in part:
                    raise OSError(part["error"].get("message", str(part["error"])))
                if usage := part.get("usage"):
                    self.last_usage = {"entrada": usage.get("prompt_tokens"), "salida": usage.get("completion_tokens")}
                for choice in part.get("choices") or []:
                    if choice.get("delta", {}).get("content"):
                        yield choice["delta"]["content"]


def _plain(messages: list[Message]) -> list[dict]:
    """Los mensajes para la API, con los de sistema seguidos juntos en uno: Grasp manda varios (tutor, mapa,
    archivos…) y algunos modelos (Apertus) solo admiten uno; la API respondía «Bad Request»."""
    out = []
    for m in messages:
        if out and m.role == "system" and out[-1]["role"] == "system":
            out[-1]["content"] += "\n\n" + m.content
        else:
            out.append(asdict(m))
    return out


def _api_error(e: urllib.error.HTTPError) -> str:
    """Un mensaje que se entienda a partir del error de la API."""
    try:
        detail = json.loads(e.read())
        detail = detail[0] if isinstance(detail, list) else detail  # Gemini a veces lo manda en una lista
        error = detail.get("error")
        if isinstance(error, dict):  # Infomaniak: {"error": {"description": …, "errors": [{"description": …}]}}
            message = error.get("message") or "; ".join(
                filter(None, [error.get("description")] + [x.get("description") for x in error.get("errors") or []]))
        else:
            message = str(error)
        message = message or e.reason
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        message = e.reason
    if e.code in (401, 403):
        return f"La clave no es válida o no tiene permiso ({message})"
    if e.code == 429:
        return f"Has llegado al límite de uso de tu cuenta; espera un poco o cambia de modelo ({message})"
    return f"Error {e.code} de la API: {message}"


def infomaniak_url(key: str) -> str:
    """La dirección compatible con OpenAI de Infomaniak, con el número de producto de AI Services de esa clave.
    Lanza OSError si la clave no vale o la cuenta no tiene AI Services."""
    try:
        with ApiClient(INFOMANIAK, key, None)._request("/1/ai", timeout=20) as resp:
            products = json.load(resp).get("data") or []
    except ValueError:
        raise OSError("Infomaniak respondió algo inesperado") from None
    if not products:
        raise OSError("Tu cuenta de Infomaniak no tiene AI Services: actívalo en el Manager.")
    return f"{INFOMANIAK}/2/ai/{products[0]['product_id']}/openai/v1"


class AIClient:
    """El cliente que usa Grasp: Ollama (en este ordenador) o, si se ha elegido, una API en internet."""

    def __init__(self, local, remote: ApiClient | None = None):
        self.local = local
        self.remote = remote

    @property
    def active(self):
        return self.remote or self.local

    @property
    def model(self):
        return self.active.model

    @property
    def context_tokens(self):
        return self.active.context_tokens

    @property
    def last_usage(self):
        return getattr(self.active, "last_usage", None)  # Ollama no lo dice: None

    def stream_chat(self, messages: list[Message]) -> Iterator[str]:
        return self.active.stream_chat(messages)
