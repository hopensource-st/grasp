"""Elegir el perfil de un proyecto mirando su carpeta (qué carpetas y archivos tiene)."""
from pathlib import Path

from grasp.domain.project_profile import ANDROID, DATA_LIBRARIES, DATA_SUFFIXES, DATOS, MVC, UNITY, ProjectProfile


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
    # sin "models": en datos también existe (src/models/ con los modelos estadísticos, como en cookiecutter-data-science)
    mvc_folders = any((root / d).is_dir() or (root / "src" / d).is_dir()
                      for d in ("controllers", "views", "controladores", "vistas"))
    if not mvc_folders and _looks_like_data(root):  # una aplicación MVC que usa pandas sigue siendo MVC
        return DATOS
    return MVC
