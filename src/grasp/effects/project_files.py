"""Leer el código del proyecto para analizarlo (logic/code_structure.py) y saber si ha cambiado."""
from grasp.domain.project_profile import ProjectProfile
from grasp.effects.workspace import Workspace, WorkspaceError


def read_sources(workspace: Workspace, profile: ProjectProfile) -> dict[str, str]:
    """Ruta → texto de cada archivo de código del perfil. Los que no se pueden leer (binarios, enormes) no cuentan."""
    sources = {}
    for path in workspace.list_files():
        if path.endswith(profile.source_suffixes):
            try:
                sources[path] = workspace.read(path)
            except WorkspaceError:
                continue
    return sources


def source_signature(workspace: Workspace, profile: ProjectProfile) -> tuple:
    """Huella barata del código: ruta, fecha de modificación y tamaño de cada archivo de código.
    Si cambia (archivo nuevo, borrado o editado), hay que actualizar el mapa."""
    signature = []
    for path in workspace.list_files():
        if path.endswith(profile.source_suffixes):
            try:
                st = (workspace.root / path).stat()
            except OSError:  # borrado justo ahora
                continue
            signature.append((path, st.st_mtime_ns, st.st_size))
    return tuple(signature)
