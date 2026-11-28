from dataclasses import dataclass


@dataclass
class Message:
    role: str  # "system" | "user" | "assistant"
    content: str


class Conversation:
    """Historial de mensajes. El primero siempre es el prompt de sistema (las instrucciones del tutor)."""

    def __init__(self, system_prompt: str = ""):
        self.system_prompt = system_prompt
        self.messages: list[Message] = []
        self.reset()

    def add(self, role: str, content: str) -> None:
        self.messages.append(Message(role, content))

    def remove_last(self) -> None:
        if len(self.messages) > 1 or not self.system_prompt:
            self.messages.pop()

    def reset(self) -> None:
        # ponytail: el historial crece sin límite; recortar si se llena el contexto del modelo
        self.messages = [Message("system", self.system_prompt)] if self.system_prompt else []
