"""Modo Revisar: la persona escribe el código y el tutor lo corrige como un profesor, sin dárselo hecho.

Grasp guarda una foto del código al empezar cada paso; al revisar, el modelo ve solo lo que ha cambiado desde entonces.
La foto se guarda en disco (carpeta de datos de Grasp, un JSON por proyecto): sobrevive a cerrar Grasp a mitad de paso.
"""
import difflib
import hashlib
import json
from pathlib import Path

from grasp.models.workspace import Workspace, WorkspaceError

REVIEW_INSTRUCTIONS = """\
MODO REVISAR: la persona ha escrito este código ELLA MISMA para el paso actual y quiere aprender a hacerlo bien. \
Actúa como un profesor que corrige:
1. Lo que está bien, en una línea (concreto, no un elogio genérico).
2. El problema MÁS importante, solo uno: primero errores, después seguridad (datos sin validar, contraseñas \
o claves en el código, SQL montado con texto), después diseño (capas, responsabilidades) y nombres. \
Cita archivo y línea y nombra el concepto.
3. Una pista o una pregunta que la lleve a arreglarlo. NO escribas el código corregido.
Si Grasp ha encontrado avisos automáticos, NUNCA digas que el código está bien: empieza por ellos.
Si no hay nada importante que corregir, dilo y dile que pulse «Paso hecho».
"""


def snapshot(workspace: Workspace, suffixes: tuple[str, ...]) -> dict[str, str]:
    """Contenido actual de los archivos de código del proyecto."""
    files = {}
    for rel in workspace.list_files():
        if rel.endswith(suffixes):
            try:
                files[rel] = workspace.read(rel).replace("\r\n", "\n")
            except WorkspaceError:  # archivo binario, enorme o borrado justo ahora: no cuenta
                continue
    return files


def changes_since(before: dict[str, str], after: dict[str, str]) -> str:
    """Diferencias (formato diff) entre dos fotos del código. "" si no ha cambiado nada."""
    parts = []
    for path in sorted(before.keys() | after.keys()):
        old, new = before.get(path), after.get(path)
        if old != new:
            parts.extend(difflib.unified_diff((old or "").splitlines(), (new or "").splitlines(),
                                              f"antes/{path}", f"ahora/{path}", lineterm="", n=4))
    return "\n".join(parts)


def snapshot_file(folder: Path, project_root: Path) -> Path:
    """Dónde se guarda la foto de un proyecto: un nombre sacado de su ruta."""
    return folder / (hashlib.sha256(str(project_root).lower().encode()).hexdigest()[:16] + ".json")


def save_snapshot(path: Path, files: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(files, ensure_ascii=False), encoding="utf-8")


def load_snapshot(path: Path) -> dict[str, str] | None:
    """La foto guardada, o None si no hay (o está estropeada: entonces se hace una nueva)."""
    try:
        files = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return files if isinstance(files, dict) else None
