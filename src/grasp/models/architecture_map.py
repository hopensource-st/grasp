"""El mapa de arquitectura: un único ARQUITECTURA.md con las capas, qué hace cada archivo y cómo se conectan.

La estructura sale de code_structure (exacta); las descripciones de una frase las escribe el modelo,
archivo por archivo, y se guardan con la huella (hash) del archivo para no repetirlas si no cambia.
"""
import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path, PurePosixPath

from grasp.models.code_structure import FileInfo, Violation
from grasp.models.project_profile import ProjectProfile
from grasp.models.conversation import Message
from grasp.models.workspace import Workspace, WorkspaceError

MAP_FILE = "ARQUITECTURA.md"
MARKER = "<!-- Generado por Grasp."
DESCRIBE_PROMPT = ("Resume en UNA frase corta en español (máximo 15 palabras) la responsabilidad de este archivo. "
                   "Empieza con un verbo en presente y no digas «Este archivo». "
                   "Ejemplo: «Guarda las conversaciones en una base de datos SQLite.» "
                   "Responde solo con la frase.")
MAX_CHARS_TO_DESCRIBE = 8000  # el principio del archivo basta para saber de qué va


class FileDescriber:
    """Pide al modelo una frase por archivo y la recuerda mientras el archivo no cambie."""

    def __init__(self, client, db_path: Path):
        self.client = client
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(db_path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS descriptions ("
                       "root TEXT, path TEXT, hash TEXT, text TEXT, PRIMARY KEY (root, path))")

    def describe(self, workspace: Workspace, path: str) -> str:
        """Lanza OSError si Ollama falla."""
        content = workspace.read(path)
        # la huella incluye las instrucciones: si cambian, las descripciones se regeneran solas
        digest = hashlib.sha256((DESCRIBE_PROMPT + content).encode()).hexdigest()
        key = (str(workspace.root), path)
        with closing(sqlite3.connect(self.db_path)) as db:
            row = db.execute("SELECT text FROM descriptions WHERE root = ? AND path = ? AND hash = ?",
                             (*key, digest)).fetchone()
        if row:
            return row[0]
        lang = PurePosixPath(path).suffix.lstrip(".")
        messages = [Message("system", DESCRIBE_PROMPT),
                    Message("user", f"Archivo `{path}`:\n```{lang}\n{content[:MAX_CHARS_TO_DESCRIBE]}\n```")]
        reply = "".join(self.client.stream_chat(messages)).strip()
        text = reply.splitlines()[0].strip(" \"'*`") if reply else "(sin descripción)"
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("INSERT OR REPLACE INTO descriptions VALUES (?, ?, ?, ?)", (*key, digest, text))
        return text


def render_map(name: str, profile: ProjectProfile, files: list[FileInfo], descriptions: dict[str, str],
               violations: list[Violation]) -> str:
    """Construye el Markdown del mapa. Función pura: mismos datos, mismo resultado."""
    lines = [f"{MARKER} Se actualiza solo tras cada cambio en el código; los cambios a mano se perderán. -->",
             f"# Arquitectura: {name}", "",
             f"Tipo de proyecto: {profile.name}.", "", profile.map_intro, ""]

    by_layer = {layer: sorted((f for f in files if f.layer == layer), key=lambda f: f.path) for layer in profile.layers}
    for layer, layer_files in by_layer.items():
        if not layer_files:
            continue
        lines += [f"## {layer}", ""]
        for f in layer_files:
            lines.append(f"- `{f.path}`: {descriptions.get(f.path, '')}")
            names = [f"`{c}`" for c in f.classes] or [f"`{fn}()`" for fn in f.functions[:6]]
            if names:
                lines.append(f"  - {'Clases' if f.classes else 'Funciones'}: {', '.join(names)}")
        lines.append("")

    lines += ["## Conexiones", "", "```mermaid", "flowchart LR"]
    ordered = [f for layer_files in by_layer.values() for f in layer_files]
    ids = {f.path: f"n{i}" for i, f in enumerate(ordered)}
    file_names = [PurePosixPath(f.path).name for f in ordered]
    for layer, layer_files in by_layer.items():
        if layer_files:
            lines.append(f"  subgraph {layer}")
            for f in layer_files:
                label = PurePosixPath(f.path).name
                if file_names.count(label) > 1:  # dos archivos con el mismo nombre: mostrar la ruta
                    label = f.path
                # sin comillas, y "_" como código de carácter: Mermaid convertiría __main__ en negrita
                label = label.replace('"', "").replace("_", "#95;")
                lines.append(f'    {ids[f.path]}["{label}"]')
            lines.append("  end")
    bad = {(v.source.path, v.target.path) for v in violations}
    red_edges = []
    edge = 0
    for f in ordered:
        for target in sorted(f.uses):
            if target in ids:
                if (f.path, target) in bad:
                    lines.append(f"  {ids[f.path]} -. no permitido .-> {ids[target]}")
                    red_edges.append(edge)
                else:
                    lines.append(f"  {ids[f.path]} --> {ids[target]}")
                edge += 1
    if red_edges:
        lines.append(f"  linkStyle {','.join(map(str, red_edges))} stroke:#c0392b,stroke-width:2px")
    lines += ["```", "", "## Reglas de arquitectura", ""]
    lines += [f"- **Incumple:** {v}" for v in violations] or ["- Cumple: no hay dependencias prohibidas entre capas."]
    return "\n".join(lines) + "\n"


def map_status(workspace: Workspace) -> str:
    """"none": no hay mapa · "generated": lo creó Grasp con permiso del usuario (se actualiza solo) ·
    "manual": escrito a mano (se usa, pero nunca se toca)."""
    content = read_map(workspace)
    if content is None:
        return "none"
    return "generated" if content.startswith(MARKER) else "manual"


def read_map(workspace: Workspace) -> str | None:
    """El mapa del proyecto, sea generado por Grasp o escrito a mano. None si no hay."""
    try:
        return workspace.read(MAP_FILE)
    except WorkspaceError:
        return None


def write_map(workspace: Workspace, content: str) -> None:
    """Escribe ARQUITECTURA.md. Nunca sobrescribe uno escrito a mano (sin la marca de Grasp)."""
    path = workspace.resolve(MAP_FILE)
    if path.exists() and MARKER not in path.read_text(encoding="utf-8", errors="replace"):
        raise WorkspaceError(f"Ya existe un {MAP_FILE} escrito a mano. Renómbralo si quieres que Grasp genere el suyo.")
    path.write_text(content, encoding="utf-8")
