"""Leer y escribir el mapa de arquitectura (ARQUITECTURA.md) en la carpeta del proyecto."""
from grasp.domain.documents import MAP_FILE, MAP_MARKER
from grasp.effects.workspace import Workspace, WorkspaceError


def map_status(workspace: Workspace) -> str:
    """"none": no hay mapa · "generated": lo creó Grasp con permiso del usuario (se actualiza solo) ·
    "manual": escrito a mano (se usa, pero nunca se toca)."""
    content = read_map(workspace)
    if content is None:
        return "none"
    return "generated" if content.startswith(MAP_MARKER) else "manual"


def read_map(workspace: Workspace) -> str | None:
    """El mapa del proyecto, sea generado por Grasp o escrito a mano. None si no hay."""
    try:
        return workspace.read(MAP_FILE)
    except WorkspaceError:
        return None


def write_map(workspace: Workspace, content: str) -> None:
    """Escribe ARQUITECTURA.md. Nunca sobrescribe uno escrito a mano (sin la marca de Grasp)."""
    path = workspace.resolve(MAP_FILE)
    if path.exists() and MAP_MARKER not in path.read_text(encoding="utf-8", errors="replace"):
        raise WorkspaceError(f"Ya existe un {MAP_FILE} escrito a mano. Renómbralo si quieres que Grasp genere el suyo.")
    path.write_text(content, encoding="utf-8")
