"""Elegir automáticamente qué archivos del proyecto necesita ver el tutor para una pregunta.

Dos fuentes que se complementan:
1. El modelo: una consulta corta con el mapa (o la lista de archivos) y la pregunta.
2. Palabras en común (sin IA) entre la pregunta y la línea de cada archivo en el mapa.
Solo se aceptan rutas que existen de verdad: lo que el modelo se invente se descarta.
ponytail: dos pasos fijos (elegir → responder) en vez de que el modelo use herramientas en bucle;
los modelos pequeños no siguen bien ese bucle.
"""
import re
import unicodedata
from pathlib import PurePosixPath

from grasp.models.conversation import Message

SELECT_PROMPT = """\
Eres un buscador de archivos. Con el resumen del proyecto y la petición del usuario, responde SOLO con las rutas \
de los archivos que hay que leer para responder: entre 1 y {max_files}, el más relacionado primero, una por línea, \
tal cual aparecen en el resumen.
- Si la petición trata de cómo funciona, qué hace o cómo cambiar algo de ESTE proyecto, elige siempre al menos uno.
- Responde "ninguno" solo si es teoría general sin relación con el proyecto (por ejemplo: "¿qué es la herencia?")."""

# Palabras demasiado comunes para indicar de qué archivo se habla
STOPWORDS = {"como", "cuando", "donde", "desde", "entre", "sobre", "para", "porque", "este", "esta", "estos",
             "estas", "pasa", "hace", "quiero", "puedo", "tiene", "cual", "cuales", "codigo", "proyecto",
             "archivo", "archivos", "clase", "clases", "metodo", "funcion", "usuario", "grasp"}
MIN_SHARED_WORDS = 2


class FileSelector:
    def __init__(self, client, max_files: int = 3):
        self.client = client
        self.max_files = max_files

    def select(self, request: str, project_summary: str, valid_paths: list[str], about_project: bool = False) -> list[str]:
        """Rutas elegidas, la más importante primero. Lanza OSError si Ollama falla.
        about_project=True (modo Editar): la petición seguro que trata del proyecto, así que aunque el modelo
        diga "ninguno" se usa la coincidencia por palabras."""
        messages = [Message("system", SELECT_PROMPT.format(max_files=self.max_files)),
                    Message("user", f"Resumen del proyecto:\n{project_summary}\n\nPetición: {request}")]
        reply = "".join(self.client.stream_chat(messages))
        chosen = match_paths(reply, valid_paths)
        if chosen or about_project:  # si hay código relacionado, se añade lo que coincida por palabras
            extra = keyword_match(request, project_summary, valid_paths)
            if extra and extra not in chosen:
                chosen.append(extra)
        return chosen[:self.max_files]


def match_paths(reply: str, valid_paths: list[str]) -> list[str]:
    """Rutas válidas que aparecen en la respuesta. Acepta la ruta completa o solo el nombre del archivo
    si no hay dos archivos con ese nombre."""
    names = [PurePosixPath(p).name for p in valid_paths]
    found: list[tuple[int, str]] = []
    for path, name in zip(valid_paths, names):
        match = re.search(rf"(?<![\w./-]){re.escape(path)}(?![\w/-])", reply)
        if not match and names.count(name) == 1:
            match = re.search(rf"(?<![\w./-]){re.escape(name)}(?![\w/-])", reply)
        if match:
            found.append((match.start(), path))
    return [path for _, path in sorted(found)]


def _words(text: str) -> set[str]:
    """Palabras de 4+ letras, en minúsculas y sin tildes, quitando las demasiado comunes.
    ChatController y chat_controller dan las mismas palabras: "chat" y "controller"."""
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text).replace("_", " ")
    plain = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return {w for w in re.findall(r"[a-z]{4,}", plain) if w not in STOPWORDS}


def keyword_match(request: str, project_summary: str, valid_paths: list[str]) -> str | None:
    """El archivo cuya línea del resumen comparte más palabras con la petición (mínimo MIN_SHARED_WORDS)."""
    wanted = _words(request)
    lines = project_summary.splitlines()
    best, best_score = None, MIN_SHARED_WORDS - 1
    for path in valid_paths:
        line = next((l for l in lines if path in l), path)
        score = len(wanted & _words(line.replace("_", " ").replace("/", " ")))
        if score > best_score:
            best, best_score = path, score
    return best
