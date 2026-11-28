from collections.abc import Iterator

from grasp.models.conversation import Conversation
from grasp.models.llm_client import OllamaClient


class ChatController:
    """Recibe la pregunta de la Vista, la guarda en la conversación y pide la respuesta al modelo."""

    def __init__(self, client: OllamaClient, conversation: Conversation):
        self.client = client  # se recibe desde fuera: en los tests se cambia por uno falso
        self.conversation = conversation

    def send(self, text: str) -> Iterator[str]:
        self.conversation.add("user", text)
        reply = []
        try:
            for chunk in self.client.stream_chat(self.conversation.messages):
                reply.append(chunk)
                yield chunk
        except OSError as e:  # URLError y los errores de Ollama son OSError
            self.conversation.remove_last()  # no dejar una pregunta sin respuesta en el historial
            yield f"\n[No puedo hablar con Ollama: {e}. ¿Está encendido?]"
            return
        self.conversation.add("assistant", "".join(reply))

    def reset(self) -> None:
        self.conversation.reset()
