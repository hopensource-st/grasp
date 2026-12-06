"""Errores pegados en el chat: reconocer la traza, encontrar el sitio en el proyecto y enseñar a depurar.

Sin IA: la traza dice el tipo de error y en qué archivo y línea pasó. Grasp busca esas líneas en el proyecto
y se las da al modelo, que explica el error con un guion fijo (DEBUG_INSTRUCTIONS en prompts/tutor.py).
"""
import re
from dataclasses import dataclass
from pathlib import PurePosixPath

FRAME_PATTERNS = (
    re.compile(r'File "(?P<path>[^"]+)", line (?P<line>\d+)'),             # Python
    re.compile(r"\bat [\w.$<>]+\((?P<path>[\w$]+\.(?:java|kt)):(?P<line>\d+)\)"),  # Java y Kotlin (Android)
    re.compile(r"\bin (?P<path>\S+\.cs):line (?P<line>\d+)"),                # C# (.NET y Unity)
    re.compile(r"\((?:at )?(?P<path>[\w./\\-]+\.cs):(?P<line>\d+)\)"),       # Unity: (at Assets/x.cs:12)
)
ERROR_LINE = re.compile(r"^\s*(?:Exception in thread \"[^\"]*\" )?(?P<error>[\w.]*(?:Error|Exception|Warning|Exit|Interrupt)\b.*)$",
                        re.M)
CONTEXT_LINES = 8  # líneas antes y después de la que falla
MAX_FRAMES = 3     # los sitios del proyecto que se enseñan (los más cercanos al error)


@dataclass(frozen=True)
class Frame:
    path: str  # ruta dentro del proyecto
    line: int


@dataclass(frozen=True)
class Trace:
    error: str           # p. ej. "ZeroDivisionError: division by zero"
    frames: list[Frame]  # del proyecto, el más cercano al error primero


def find_trace(text: str, project_files: list[str]) -> Trace | None:
    """La traza del mensaje, o None si no hay. Solo se quedan los sitios que están en el proyecto
    (no los de Python o de librerías)."""
    found = [(m["path"], int(m["line"]), m.start()) for p in FRAME_PATTERNS for m in p.finditer(text)]
    errors = ERROR_LINE.findall(text)
    if not found or not errors:
        return None
    python = bool(FRAME_PATTERNS[0].search(text))
    found.sort(key=lambda f: f[2], reverse=python)  # Python: el último es el más cercano al error; Java/C#: el primero
    frames = []
    for raw, line, _ in found:
        path = _in_project(raw, project_files)
        if path and Frame(path, line) not in frames:
            frames.append(Frame(path, line))
    error = errors[-1] if python else errors[0]
    return Trace(error.strip(), frames[:MAX_FRAMES])


def _in_project(raw: str, project_files: list[str]) -> str | None:
    """La ruta del proyecto que acaba igual que la de la traza (las trazas traen rutas absolutas
    o solo el nombre del archivo, como Java). Tiene que coincidir la ruta entera del proyecto: así
    ".../Lib/json/__init__.py" de Python no se confunde con "grasp/__init__.py"."""
    parts = PurePosixPath(raw.replace("\\", "/")).parts
    bare_name = len(parts) == 1
    for rel in sorted(project_files, key=lambda r: -len(PurePosixPath(r).parts)):  # la más larga primero
        rel_parts = PurePosixPath(rel).parts
        tail = [p.lower() for p in parts[-len(rel_parts):]]
        if tail == [p.lower() for p in rel_parts] or bare_name and rel_parts[-1].lower() == parts[0].lower():
            return rel
    return None


def excerpt(code: str, line: int) -> str:
    """Las líneas alrededor de `line`, numeradas, con >> en la que falla."""
    lines = code.splitlines()
    start, end = max(1, line - CONTEXT_LINES), min(len(lines), line + CONTEXT_LINES)
    return "\n".join(f"{'>>' if n == line else '  '} {n:4} | {lines[n - 1]}" for n in range(start, end + 1))
