from grasp.app.services import build_services
from grasp.domain.conversation import Conversation, Message
from grasp.effects.conversation_store import ConversationStore


class FakeClient:
    """Sustituye a OllamaClient: no necesita Ollama encendido. Guarda lo que recibió."""
    model = "fake:7b"


    def __init__(self):
        self.received = None

    def stream_chat(self, messages):
        self.received = messages
        yield from ["ho", "la"]


class BrokenClient:
    model = "fake:7b"

    def stream_chat(self, messages):
        raise OSError("connection refused")
        yield  # convierte la función en generador


def make(tmp_path, client=None):
    store = ConversationStore(tmp_path / "test.db", "eres un tutor")
    return build_services(client or FakeClient(), store, max_context_tokens=8192), store


def test_send_guarda_pregunta_respuesta_y_titulo(tmp_path):
    controller, store = make(tmp_path)
    conv = controller.store.create()
    out = "".join(controller.chat.send(conv.id, "¿Qué es una clase?"))
    assert out == "hola"
    saved = store.get(conv.id)
    assert [(m.role, m.content) for m in saved.messages] == [("user", "¿Qué es una clase?"), ("assistant", "hola")]
    assert saved.title == "¿Qué es una clase?"


def test_el_modelo_recibe_prompt_e_historial(tmp_path):
    client = FakeClient()
    controller, _ = make(tmp_path, client)
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "primera"))
    "".join(controller.chat.send(conv.id, "segunda"))
    assert [m.role for m in client.received] == ["system", "user", "assistant", "user"]
    assert client.received[0].content == "eres un tutor"


def test_si_ollama_falla_no_guarda_nada(tmp_path):
    controller, store = make(tmp_path, BrokenClient())
    conv = controller.store.create()
    out = "".join(controller.chat.send(conv.id, "hola"))
    assert "No puedo hablar con la IA" in out
    assert store.get(conv.id).messages == []


def test_conversaciones_independientes_y_borrado(tmp_path):
    controller, _ = make(tmp_path)
    a, b = controller.store.create(), controller.store.create()
    "".join(controller.chat.send(a.id, "solo en A"))
    assert controller.store.get(b.id).messages == []
    assert controller.store.delete(a.id)
    assert controller.store.get(a.id) is None
    assert [c["id"] for c in controller.store.list()] == [b.id]
    assert controller.chat.send(a.id, "hola") is None  # conversación que ya no existe


def test_vaciar_olvida_mensajes_pero_conserva_la_conversacion(tmp_path):
    controller, _ = make(tmp_path)
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "algo que olvidar"))
    assert controller.store.clear_messages(conv.id)
    cleared = controller.store.get(conv.id)
    assert cleared.messages == [] and cleared.title == "Nueva conversación"
    assert not controller.store.clear_messages(999)


def test_borrar_todas(tmp_path):
    controller, _ = make(tmp_path)
    for _ in range(3):
        "".join(controller.chat.send(controller.store.create().id, "hola"))
    controller.store.delete_all()
    assert controller.store.list() == []


def test_context_window_recorta_lo_antiguo_y_conserva_lo_reciente():
    conv = Conversation("sistema", messages=[Message("user", "x" * 3000) for _ in range(10)])
    window = conv.context_window(max_tokens=3000)  # caben ~2 mensajes de 1000 tokens
    assert window[0].role == "system"
    assert 1 < len(window) < 11
    assert window[1:] == conv.messages[-(len(window) - 1):]  # son los más recientes, en orden


def test_context_window_incluye_siempre_el_ultimo_mensaje():
    conv = Conversation("sistema", messages=[Message("user", "x" * 100_000)])
    assert len(conv.context_window(max_tokens=100)) == 2


def test_sin_modelo_elegido_avisa_y_no_guarda(tmp_path):
    client = FakeClient()
    client.model = None
    controller, store = make(tmp_path, client)
    conv = controller.store.create()
    assert "elige un modelo" in "".join(controller.chat.send(conv.id, "hola"))
    assert client.received is None and store.get(conv.id).messages == []
