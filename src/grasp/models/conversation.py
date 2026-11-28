from dataclasses import dataclass


@dataclass
class Message:
    role: str  # "system" | "user" | "assistant"
    content: str


def estimate_tokens(text: str) -> int:
    # ponytail: estimación aproximada (1 token ≈ 3 caracteres, conservadora para español y código);
    # usar el recuento real de Ollama (prompt_eval_count) si hiciera falta precisión
    return len(text) // 3 + 1


class Conversation:
    """Una conversación: su id, su título y los mensajes del usuario y del tutor.

    El prompt de sistema no se guarda con los mensajes: se añade al enviarlos al modelo,
    así un cambio en las instrucciones del tutor se aplica también a conversaciones antiguas.
    """

    def __init__(self, system_prompt: str = "", id: int | None = None,
                 title: str = "Nueva conversación", messages: list[Message] | None = None):
        self.system_prompt = system_prompt
        self.id = id
        self.title = title
        self.messages = messages if messages is not None else []

    def add(self, role: str, content: str) -> None:
        self.messages.append(Message(role, content))

    def context_window(self, max_tokens: int) -> list[Message]:
        """Prompt de sistema + los mensajes más recientes que quepan en max_tokens.

        El último mensaje se incluye siempre, aunque sea muy largo.
        """
        budget = max_tokens - estimate_tokens(self.system_prompt)
        picked: list[Message] = []
        for message in reversed(self.messages):
            cost = estimate_tokens(message.content)
            if cost > budget and picked:
                break
            picked.append(message)
            budget -= cost
        system = [Message("system", self.system_prompt)] if self.system_prompt else []
        return system + picked[::-1]
