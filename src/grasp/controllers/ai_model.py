from collections.abc import Iterator
from dataclasses import asdict

from grasp.models.api_client import PROVIDERS, AIClient, ApiClient, infomaniak_url
from grasp.models.llm_client import OllamaClient
from grasp.models.model_catalog import DEFAULT_OPTIONS, ModelOption, find_option, recommended_option
from grasp.models.settings import Settings


class AIModelController:
    """Elegir, descargar y recordar el modelo de IA: uno de Ollama en este ordenador o uno en internet (API)."""

    def __init__(self, client: OllamaClient, settings: Settings, gpu_memory_gb: float | None,
                 override: str | None = None, options: tuple[ModelOption, ...] = DEFAULT_OPTIONS,
                 context_override: int | None = None, ai: AIClient | None = None, make_api=ApiClient,
                 find_infomaniak=infomaniak_url):
        self.client = client      # Ollama
        self.settings = settings
        self.gpu_memory_gb = gpu_memory_gb
        self.override = override  # GRASP_MODEL: fija el modelo y no se pregunta
        self.options = options    # Ligero, Potente y Teoría y datos (GRASP_MODEL_LIGERO / _POTENTE / _DATOS)
        self.context_override = context_override  # GRASP_CONTEXT_TOKENS: manda sobre el valor de cada modelo
        self.ai = ai              # lo que usa el tutor: Ollama o la API
        self.make_api = make_api  # en los tests se cambia por uno falso
        self.find_infomaniak = find_infomaniak  # la dirección de Infomaniak a partir de la clave (falsa en los tests)
        self._use(override or settings.get("model"))
        api = settings.get("api")
        if ai and api and settings.get("usar_api") and not override:
            ai.remote = make_api(api["url"], api["key"], api["model"])

    def _use(self, model_id: str | None) -> None:
        """Deja el modelo elegido en el cliente, con la memoria de trabajo que le corresponde."""
        option = find_option(model_id, self.options) if model_id else None
        self.client.model = model_id
        self.client.context_tokens = self.context_override or (option.context_tokens if option else 8192)

    def status(self) -> dict:
        try:
            installed = set(self.client.installed_models())
        except OSError:
            installed = None
        api = self.settings.get("api") or {}
        using_api = bool(self.ai and self.ai.remote)
        return {
            "model": self.client.model,
            "ready": using_api or (installed is not None and self.client.model in installed),
            "usar_api": using_api,
            # la clave nunca vuelve a la página: solo el final, para reconocerla
            "api": {k: api.get(k) for k in ("provider", "url", "model")} | {"key_hint": "…" + api["key"][-4:]}
            if api.get("key") else None,
            "providers": [{"id": k, "name": n, "url": u, "keys": keys} for k, (n, u, keys) in PROVIDERS.items()],
            "ollama": installed is not None,
            "fixed": self.override is not None,
            "gpu_memory_gb": round(self.gpu_memory_gb, 1) if self.gpu_memory_gb else None,
            "recommended": recommended_option(self.gpu_memory_gb, self.options).id,
            "options": [asdict(o) | {"installed": installed is not None and o.id in installed}
                        for o in self.options],
        }

    def choose(self, model_id: str, remove_previous: bool = False) -> Iterator[dict]:
        """Descarga el modelo si hace falta y lo deja como elegido. Va informando del progreso.

        Con remove_previous, borra el modelo anterior DESPUÉS de que el nuevo esté listo:
        si la descarga fallara, el usuario no se queda sin ninguno."""
        previous = self.client.model
        if self.override:
            yield {"error": "El modelo está fijado con la variable GRASP_MODEL."}
            return
        if find_option(model_id, self.options) is None:  # solo modelos de la lista: nadie puede pedir descargar cualquier cosa
            yield {"error": f"Modelo desconocido: {model_id}"}
            return
        try:
            if model_id not in self.client.installed_models():
                for status, percent in self.client.pull(model_id):
                    yield {"status": status, "percent": percent}
        except OSError as e:
            yield {"error": f"No se pudo descargar el modelo: {e}"}
            return
        self._use(model_id)
        self.settings.set("model", model_id)
        if self.ai:  # elegir un modelo de este ordenador deja de usar la API (su clave se queda guardada)
            self.ai.remote = None
            self.settings.set("usar_api", False)
        # solo se borran modelos de nuestra lista: otros modelos de Ollama pueden usarse fuera de Grasp
        old = find_option(previous, self.options) if remove_previous and previous != model_id else None
        if old:
            yield {"status": f"Borrando {old.name} para liberar espacio…"}
            try:
                self.client.delete(previous)
            except OSError as e:
                yield {"status": f"No se pudo borrar {previous}: {e}"}  # no es grave: el nuevo ya funciona
        yield {"done": True, "model": model_id}

    def _api(self, provider: str, url: str, key: str, model: str | None = None) -> ApiClient:
        """El cliente para esa API. Sin clave, usa la guardada (si es la misma API). Lanza ValueError si falta algo
        y OSError si Infomaniak no reconoce la clave."""
        if provider not in PROVIDERS:
            raise ValueError(f"Proveedor desconocido: {provider}")
        saved = self.settings.get("api") or {}
        if provider == "infomaniak":  # la dirección depende de la clave (lleva el número de producto)
            key = key.strip() or (saved.get("key", "") if saved.get("provider") == provider else "")
            if not key:
                raise ValueError("Escribe tu clave de la API.")
            same = saved.get("provider") == provider and saved.get("key") == key
            return self.make_api(saved["url"] if same else self.find_infomaniak(key), key, model)
        url = PROVIDERS[provider][1] or url.strip()
        if not url.startswith(("https://", "http://")):
            raise ValueError("Escribe la dirección de la API (empieza por https://).")
        key = key.strip() or (saved.get("key", "") if saved.get("url") == url else "")
        if not key:
            raise ValueError("Escribe tu clave de la API.")
        return self.make_api(url, key, model)

    def api_models(self, provider: str, url: str = "", key: str = "") -> dict:
        """Los modelos que ofrece la API con esa clave: {"models": [...]} o {"error": ...}."""
        try:
            return {"models": self._api(provider, url, key).models()}
        except (OSError, ValueError) as e:
            return {"error": f"No se pudo consultar la API: {e}"}

    def use_api(self, provider: str, url: str, key: str, model: str) -> dict:
        """Prueba la API con una pregunta mínima y, si responde, la deja elegida. {"done": True} o {"error": ...}."""
        if self.override or not self.ai:
            return {"error": "El modelo está fijado con la variable GRASP_MODEL."}
        try:
            api = self._api(provider, url, key, model.strip())
        except ValueError as e:
            return {"error": str(e)}
        except OSError as e:
            return {"error": f"No se pudo consultar la API: {e}"}
        if not api.model:
            return {"error": "Elige un modelo."}
        try:
            api.ping()
        except (OSError, ValueError, KeyError, IndexError) as e:
            return {"error": f"La API no respondió bien: {e}"}
        self.settings.set("api", {"provider": provider, "url": api.base_url, "key": api.key, "model": api.model})
        self.settings.set("usar_api", True)
        self.ai.remote = api
        return {"done": True, "model": api.model}
