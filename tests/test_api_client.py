import io

from grasp.controllers.model_controller import ModelController
from grasp.models.api_client import AIClient, ApiClient
from grasp.models.conversation import Message
from grasp.models.settings import Settings
from test_model_controller import FakeOllama


class FakeApi:
    """Sustituye a ApiClient: no sale a internet."""
    instances = []

    def __init__(self, base_url, key, model, context_tokens=32768):
        self.base_url, self.key, self.model, self.context_tokens = base_url, key, model, context_tokens
        self.fail = key == "mala"
        FakeApi.instances.append(self)

    def models(self):
        if self.fail:
            raise OSError("La clave no es válida")
        return ["llama-x", "qwen-y"]

    def ping(self):
        if self.fail:
            raise OSError("La clave no es válida")

    def stream_chat(self, messages):
        yield "hola"


def make(tmp_path, ollama=None, find=None):
    ollama = ollama or FakeOllama()
    ai = AIClient(ollama)
    extra = {"find_infomaniak": find} if find else {}
    return ModelController(ollama, Settings(tmp_path / "settings.json"), None, ai=ai, make_api=FakeApi, **extra), ai


def test_usar_api_se_guarda_y_se_recuerda(tmp_path):
    controller, ai = make(tmp_path)
    assert controller.use_api("groq", "", "clave-secreta-1234", "llama-x") == {"done": True, "model": "llama-x"}
    assert ai.model == "llama-x" and ai.context_tokens == 32768 and "".join(ai.stream_chat([])) == "hola"
    status = controller.status()
    assert status["ready"] and status["usar_api"]
    assert status["api"]["key_hint"] == "…1234" and "clave-secreta" not in str(status)  # la clave no sale

    _, again = make(tmp_path)  # al volver a abrir Grasp
    assert again.remote.key == "clave-secreta-1234" and again.model == "llama-x"


def test_sin_clave_usa_la_guardada_solo_si_es_la_misma_api(tmp_path):
    controller, _ = make(tmp_path)
    controller.use_api("groq", "", "clave-secreta-1234", "llama-x")
    assert controller.use_api("groq", "", "", "qwen-y")["done"]
    assert FakeApi.instances[-1].key == "clave-secreta-1234"
    assert "clave" in controller.use_api("openai", "", "", "gpt-x")["error"]  # a otra API no se le manda


def test_una_clave_mala_no_cambia_nada(tmp_path):
    controller, ai = make(tmp_path, FakeOllama(installed=["qwen2.5-coder:7b"]))
    assert "no es válida" in controller.use_api("groq", "", "mala", "llama-x")["error"]
    assert "no es válida" in controller.api_models("groq", "", "mala")["error"]
    assert ai.remote is None and not controller.status()["usar_api"]


def test_otro_proveedor_necesita_direccion(tmp_path):
    controller, _ = make(tmp_path)
    assert "dirección" in controller.use_api("otro", "", "k", "m")["error"]
    assert controller.use_api("otro", "http://localhost:1234/v1", "k", "m")["done"]


def test_infomaniak_averigua_la_direccion_con_la_clave(tmp_path):
    asked = []

    def find(key):
        asked.append(key)
        if key == "mala":
            raise OSError("La clave no es válida")
        return "https://api.infomaniak.com/2/ai/42/openai/v1"

    controller, ai = make(tmp_path, find=find)
    assert controller.use_api("infomaniak", "", "clave-1", "mistral")["done"]
    assert ai.remote.base_url == "https://api.infomaniak.com/2/ai/42/openai/v1"
    assert controller.use_api("infomaniak", "", "", "apertus")["done"]  # la clave y la dirección guardadas
    assert asked == ["clave-1"]
    assert "no es válida" in controller.use_api("infomaniak", "", "mala", "m")["error"]


def test_elegir_un_modelo_local_deja_la_api(tmp_path):
    controller, ai = make(tmp_path, FakeOllama(installed=["qwen2.5-coder:7b"]))
    controller.use_api("groq", "", "clave-secreta-1234", "llama-x")
    list(controller.choose(controller.options[0].id))
    assert ai.remote is None and not controller.status()["usar_api"]
    assert controller.status()["api"]["model"] == "llama-x"  # la clave se queda para volver a ella


def test_lee_la_respuesta_trozo_a_trozo(monkeypatch):
    api = ApiClient("u", "k", "m")
    events = b'data: {"choices": [{"delta": {"content": "Ho"}}]}\n\ndata: {"choices": [{"delta": {"content": "la"}}]}\n\ndata: [DONE]\n'
    monkeypatch.setattr(api, "_request", lambda path, body=None, timeout=120: io.BytesIO(events))
    assert "".join(api.stream_chat([Message("user", "hola")])) == "Hola"


def test_los_mensajes_de_sistema_seguidos_van_juntos():
    from grasp.models.api_client import _plain
    plain = _plain([Message("system", "tutor"), Message("system", "mapa"), Message("user", "hola")])
    assert [m["role"] for m in plain] == ["system", "user"] and plain[0]["content"] == "tutor\n\nmapa"


def test_lee_lo_que_gasta_y_si_la_api_no_lo_admite_sigue_sin_el(monkeypatch):
    api = ApiClient("u", "k", "m")
    events = (b'data: {"choices": [{"delta": {"content": "ok"}}]}\n\n'
              b'data: {"choices": [], "usage": {"prompt_tokens": 1200, "completion_tokens": 40}}\n\ndata: [DONE]\n')
    sent = []

    def request(path, body=None, timeout=120):
        sent.append("stream_options" in body)
        if "stream_options" in body and len(sent) > 1:
            raise OSError("Error 400 de la API: stream_options no admitido")
        return io.BytesIO(events)

    monkeypatch.setattr(api, "_request", request)
    assert "".join(api.stream_chat([Message("user", "hola")])) == "ok"
    assert api.last_usage == {"entrada": 1200, "salida": 40}
    assert "".join(api.stream_chat([Message("user", "hola")])) == "ok"  # 400 con stream_options: otra vez sin él
    assert sent == [True, True, False] and not api.usage_ok
    assert AIClient(object(), api).last_usage == {"entrada": 1200, "salida": 40}
