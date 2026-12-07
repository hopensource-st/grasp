"""Elegir el perfil de un proyecto mirando su carpeta (qué carpetas y archivos tiene)."""
from pathlib import Path

from grasp.domain.project_profile import ANDROID, DATA_LIBRARIES, DATA_SUFFIXES, DATOS, MVC, ROLES, UNITY, ProjectProfile
from grasp.domain.roles import role_of_folder

MIN_ROLES = 3  # con menos, puede ser casualidad (un MVC con domain/ y ui/)


def _looks_like_roles(root: Path) -> bool:
    """Carpetas de al menos tres roles distintos en la raíz, en src/ o un nivel por debajo (src/paquete/)."""
    places = [root, root / "src"] + [d for base in (root, root / "src") if base.is_dir()
                                    for d in base.iterdir() if d.is_dir() and not d.name.startswith(".")]
    for place in places:
        try:
            found = {role_of_folder(d.name) for d in place.iterdir() if d.is_dir()} - {None}
        except OSError:
            continue
        if len(found) >= MIN_ROLES:
            return True
    return False


def _looks_like_android(root: Path) -> bool:
    """El manifiesto de Android en su sitio: app/src/main/ (lo normal) o src/main/ (proyecto de un solo módulo)."""
    return (root / "src" / "main" / "AndroidManifest.xml").is_file() or any(root.glob("*/src/main/AndroidManifest.xml"))


def _looks_like_data(root: Path) -> bool:
    """Notebooks o archivos de R en los dos primeros niveles, o librerías de datos entre las dependencias."""
    if any(p.suffix.lower() in DATA_SUFFIXES for pattern in ("*", "*/*") for p in root.glob(pattern)):
        return True
    for name in ("requirements.txt", "pyproject.toml", "environment.yml"):
        try:
            if DATA_LIBRARIES.search((root / name).read_text(encoding="utf-8", errors="replace")):
                return True
        except OSError:
            continue
    return False


def detect_profile(root: str | Path) -> ProjectProfile:
    root = Path(root)
    if (root / "Assets").is_dir() and (root / "ProjectSettings").is_dir():
        return UNITY
    if _looks_like_android(root):
        return ANDROID
    if _looks_like_roles(root):
        return ROLES
    # sin "models": en datos también existe (src/models/ con los modelos estadísticos, como en cookiecutter-data-science)
    mvc_folders = any((root / d).is_dir() or (root / "src" / d).is_dir()
                      for d in ("controllers", "views", "controladores", "vistas"))
    if not mvc_folders and _looks_like_data(root):  # una aplicación MVC que usa pandas sigue siendo MVC
        return DATOS
    return MVC
