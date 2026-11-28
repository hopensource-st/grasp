from grasp.controllers.chat_controller import ChatController
from grasp.models.conversation import Conversation


class FakeClient:
    """Sustituye a OllamaClient: no necesita Ollama encendido."""

    def stream_chat(self, messages):
        yield from ["ho", "la"]


class BrokenClient:
    def stream_chat(self, messages):
        raise OSError("connection refused")
        yield  # convierte la función en generador


def test_send_guarda_pregunta_y_respuesta():
    conv = Conversation("eres un tutor")
    out = "".join(ChatController(FakeClient(), conv).send("hola"))
    assert out == "hola"
    assert [m.role for m in conv.messages] == ["system", "user", "assistant"]
    assert conv.messages[-1].content == "hola"


def test_si_ollama_falla_no_deja_la_pregunta_colgada():
    conv = Conversation("eres un tutor")
    out = "".join(ChatController(BrokenClient(), conv).send("hola"))
    assert "No puedo hablar con Ollama" in out
    assert [m.role for m in conv.messages] == ["system"]


def test_reset_conserva_solo_el_prompt():
    conv = Conversation("eres un tutor")
    controller = ChatController(FakeClient(), conv)
    "".join(controller.send("hola"))
    controller.reset()
    assert [m.role for m in conv.messages] == ["system"]
