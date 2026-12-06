"""Una frase por archivo para el mapa de arquitectura: la escribe el modelo y se recuerda mientras no cambie."""
import hashlib
from pathlib import Path, PurePosixPath

from grasp.domain.conversation import Message
from grasp.effects.description_cache import DescriptionCache
from grasp.effects.workspace import Workspace
from grasp.prompts.project import DESCRIBE_PROMPT

MAX_CHARS_TO_DESCRIBE = 8000  # el principio del archivo basta para saber de qué va


class FileDescriber:
    """Pide al modelo una frase por archivo y la recuerda mientras el archivo no cambie."""

    def __init__(self, client, db_path: Path):
        self.client = client
        self.cache = DescriptionCache(db_path)

    def describe(self, workspace: Workspace, path: str) -> str:
        """Lanza OSError si la IA falla."""
        content = workspace.read(path)
        # la huella incluye las instrucciones: si cambian, las descripciones se regeneran solas
        digest = hashlib.sha256((DESCRIBE_PROMPT + content).encode()).hexdigest()
        root = str(workspace.root)
        if (saved := self.cache.get(root, path, digest)) is not None:
            return saved
        lang = PurePosixPath(path).suffix.lstrip(".")
        messages = [Message("system", DESCRIBE_PROMPT),
                    Message("user", f"Archivo `{path}`:\n```{lang}\n{content[:MAX_CHARS_TO_DESCRIBE]}\n```")]
        reply = "".join(self.client.stream_chat(messages)).strip()
        text = reply.splitlines()[0].strip(" \"'*`") if reply else "(sin descripción)"
        self.cache.put(root, path, digest, text)
        return text
