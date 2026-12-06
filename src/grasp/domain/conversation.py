from dataclasses import dataclass


@dataclass
class Message:
    role: str  # "system" | "user" | "assistant"
    content: str


def estimate_tokens(text: str) -> int:
    # ponytail: estimación aproximada (1 token ≈ 3 caracteres, conservadora para español y código);
    # usar el recuento real de Ollama (prompt_eval_count) si hiciera falta precisión
    return len(text) // 3 + 1


@dataclass(frozen=True)
class MemoryPlan:
    """Cómo se reparte la memoria de trabajo del modelo (contexto) entre lo fijo (instrucciones, mapa),
    los archivos del proyecto, el historial y la respuesta. Todo tiene que caber a la vez."""
    context_tokens: int
    fixed_tokens: int        # instrucciones del tutor, consejos del perfil, mapa, instrucciones de edición
    edit: bool = False
    min_history_tokens: int = 512  # sitio mínimo para la pregunta y algo de conversación

    def reply_tokens(self, files_tokens: int) -> int:
        """Sitio para la respuesta: un cuarto de la memoria. En modo Editar puede reescribir lo que cambia
        (en Python, solo las funciones: no el archivo entero), así que se reserva más, hasta un tercio."""
        base = self.context_tokens // 4
        return max(base, min(files_tokens + 512, self.context_tokens // 3)) if self.edit else base

    def fits(self, files_tokens: int) -> bool:
        used = self.fixed_tokens + files_tokens + self.reply_tokens(files_tokens) + self.min_history_tokens
        return used <= self.context_tokens

    def max_files_tokens(self) -> int:
        """Lo máximo que pueden ocupar los archivos (para decírselo al usuario)."""
        low, high = 0, self.context_tokens
        while low < high:  # búsqueda binaria: fits() es cierto hasta un punto y luego falso
            mid = (low + high + 1) // 2
            low, high = (mid, high) if self.fits(mid) else (low, mid - 1)
        return low if self.fits(low) else 0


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

    def context_window(self, max_tokens: int, extra: list[Message] = ()) -> list[Message]:
        """Prompt de sistema + `extra` (p. ej. archivos del proyecto) + los mensajes más recientes que quepan.

        El último mensaje se incluye siempre, aunque sea muy largo.
        """
        budget = max_tokens - estimate_tokens(self.system_prompt) - sum(estimate_tokens(m.content) for m in extra)
        picked: list[Message] = []
        for message in reversed(self.messages):
            cost = estimate_tokens(message.content)
            if cost > budget and picked:
                break
            picked.append(message)
            budget -= cost
        system = [Message("system", self.system_prompt)] if self.system_prompt else []
        return system + list(extra) + picked[::-1]
