"""Perfiles de proyecto: cada tipo de proyecto tiene su arquitectura, sus archivos y sus reglas.

- "mvc": aplicaciones Python/Java con Modelo-Vista-Controlador.
- "unity": videojuegos en Unity (C#), con arquitectura por componentes.
Grasp elige el perfil solo, mirando la carpeta (detect_profile).
"""
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


@dataclass(frozen=True)
class ProjectProfile:
    id: str
    name: str
    source_suffixes: tuple[str, ...]          # archivos que entran en el mapa
    layers: tuple[str, ...]                   # orden en el que se muestran en el mapa
    classify: Callable[[str, str], str]       # (ruta, código) → capa
    forbidden: dict[tuple[str, str], str]     # (capa que usa, capa usada) → por qué no se debe
    map_intro: str                            # primera explicación del mapa
    tutor_notes: str = ""                     # se añade a las instrucciones del tutor
    ignored_dirs: frozenset[str] = frozenset()  # además de las comunes (.git, .venv...)
    listed_suffixes: tuple[str, ...] | None = None  # qué archivos se listan (None = todos)
    layout_rules: str = ""                    # dónde van los archivos nuevos (se añade en modo Editar)
    misplaced: Callable[[str], str | None] = lambda path: None  # aviso si un archivo nuevo está fuera de su carpeta
    layer_folders: dict[str, str] | None = None  # palabra de capa → carpeta, para deducir rutas que el modelo no dice


def _words_layer(path: str, words: dict[str, tuple[str, ...]], default: str) -> str:
    """Capa según el nombre de las carpetas o el final del nombre del archivo."""
    p = PurePosixPath(path.lower())
    for layer, names in words.items():
        if any(part in names for part in p.parts[:-1]):
            return layer
    for layer, names in words.items():  # p. ej. AgendaController.java, UsuarioView.py
        if any(p.stem.endswith(n) for n in names if len(n) > 3):
            return layer
    return default


# --- Aplicaciones con MVC (Python / Java) ---

MODEL, CONTROLLER, VIEW, OTHER = "Modelo", "Controlador", "Vista", "Otros"
MVC_WORDS = {
    MODEL: ("model", "models", "modelo", "modelos", "domain", "entity", "entities"),
    CONTROLLER: ("controller", "controllers", "controlador", "controladores"),
    VIEW: ("view", "views", "vista", "vistas", "ui", "gui"),
}


def _mvc_misplaced(path: str) -> str | None:
    """Si el nombre dice una capa (p. ej. doc_controlador.py) pero la carpeta no, devuelve un aviso."""
    p = PurePosixPath(path.lower())
    by_name = next((layer for layer, names in MVC_WORDS.items()
                    if any(p.stem.endswith(n) for n in names if len(n) > 3)), None)
    if by_name is None:
        return None
    folders_ok = any(part in MVC_WORDS[by_name] for part in p.parts[:-1])
    folder = {MODEL: "models/", CONTROLLER: "controllers/", VIEW: "views/"}[by_name]
    return None if folders_ok else f"`{path}` parece del {by_name} pero no está en su carpeta (por ejemplo `{folder}`)."


MVC = ProjectProfile(
    id="mvc", name="Aplicación MVC (Python/Java)",
    source_suffixes=(".py", ".java"),
    layers=(MODEL, CONTROLLER, VIEW, OTHER),
    classify=lambda path, code: _words_layer(path, MVC_WORDS, OTHER),
    forbidden={
        (MODEL, CONTROLLER): "el Modelo no debería depender del Controlador",
        (MODEL, VIEW): "el Modelo no debería depender de la Vista",
        (CONTROLLER, VIEW): "el Controlador no debería depender de la Vista",
    },
    map_intro="Las dependencias deben ir en un solo sentido: **Vista → Controlador → Modelo**.",
    layout_rules=("Archivos nuevos: cada uno en la carpeta de su capa: Modelo en models/, Controlador en controllers/, "
                  "Vista en views/ (o en las carpetas equivalentes que ya use el proyecto según el mapa). "
                  "Un archivo por clase principal; nunca mezcles capas en un mismo archivo."),
    misplaced=_mvc_misplaced,
    layer_folders={"modelo": "models", "model": "models", "controlador": "controllers",
                   "controller": "controllers", "vista": "views", "view": "views"},
)


# --- Videojuegos con Unity (C#) ---

COMPONENT, DATA, LOGIC, UI, EDITOR = "Componentes", "Datos", "Lógica", "Interfaz", "Editor"
UNITY_UI_WORDS = ("ui", "hud", "menu", "menus", "interfaz")


def _classify_unity(path: str, code: str) -> str:
    parts = [p.lower() for p in PurePosixPath(path).parts[:-1]]
    if "editor" in parts or re.search(r":\s*(Editor|EditorWindow|PropertyDrawer)\b", code):
        return EDITOR
    if any(p in UNITY_UI_WORDS for p in parts):
        return UI
    if re.search(r":\s*ScriptableObject\b", code):
        return DATA
    if re.search(r":\s*MonoBehaviour\b", code):
        return COMPONENT
    return LOGIC  # C# puro: reglas del juego sin depender de la escena


UNITY = ProjectProfile(
    id="unity", name="Videojuego Unity (C#)",
    source_suffixes=(".cs",),
    layers=(COMPONENT, DATA, LOGIC, UI, EDITOR),
    classify=_classify_unity,
    forbidden={
        **{(layer, EDITOR): "el código del juego no puede usar scripts de Editor (el juego no compilaría al exportarlo)"
           for layer in (COMPONENT, DATA, LOGIC, UI)},
        (DATA, UI): "los datos no deberían conocer la interfaz",
        (LOGIC, UI): "la lógica del juego no debería conocer la interfaz",
    },
    map_intro=("Arquitectura por componentes: **Componentes** (`MonoBehaviour` en la escena), "
               "**Datos** (`ScriptableObject`), **Lógica** (C# puro), **Interfaz** y **Editor** "
               "(herramientas que no van en el juego)."),
    tutor_notes=(
        "Proyecto Unity (C#). Arquitectura por componentes: MonoBehaviour para comportamiento en escena, "
        "ScriptableObject para datos y configuración, C# puro para lógica testeable, eventos para desacoplar. "
        "MVC/MVP solo para la interfaz. Buenas prácticas: [SerializeField] private en vez de campos públicos, "
        "cachear GetComponent en Awake, nada de Find/GetComponent en Update, respetar el ciclo de vida "
        "(Awake, OnEnable, Start, Update, FixedUpdate para física). Si no estás seguro de una API de Unity, dilo."
    ),
    ignored_dirs=frozenset({"Library", "Temp", "Obj", "obj", "Logs", "UserSettings", "Build", "Builds",
                            "MemoryCaptures", "Recordings"}),
    listed_suffixes=(".cs", ".asmdef", ".json", ".shader", ".hlsl", ".uxml", ".uss", ".txt", ".md"),
    layout_rules=("Archivos nuevos dentro de Assets/Scripts/: datos (ScriptableObject) en Data/, interfaz en UI/; "
                  "herramientas de editor en Assets/Editor/. Un archivo .cs por clase, con el mismo nombre que la clase."),
)

# --- Análisis de datos (Python, SQL, R) ---

REUSABLE, ANALYSIS, DATA_TESTS = "Código reutilizable", "Scripts y análisis", "Tests"
REUSABLE_FOLDERS = ("src", "lib", "utils", "pipeline", "pipelines", "features", "etl", "transform", "transformaciones")


def _classify_data(path: str, code: str) -> str:
    p = PurePosixPath(path.lower())
    if "tests" in p.parts[:-1] or p.name.startswith("test_"):
        return DATA_TESTS
    return REUSABLE if any(part in REUSABLE_FOLDERS for part in p.parts[:-1]) else ANALYSIS


DATOS = ProjectProfile(
    id="datos", name="Análisis de datos (Python, SQL, R)",
    source_suffixes=(".py",),  # ponytail: el mapa solo analiza Python; los .sql, .R y notebooks se listan y se leen
    layers=(REUSABLE, ANALYSIS, DATA_TESTS),
    classify=_classify_data,
    forbidden={(REUSABLE, ANALYSIS): "el código reutilizable no debería depender de un script o análisis suelto"},
    map_intro=("Los notebooks y scripts **exploran y analizan**; lo que se repite (cargar, limpiar, calcular) va en "
               "**código reutilizable** con sus **tests**. Las dependencias van de los análisis al código reutilizable."),
    tutor_notes=("Proyecto de análisis de datos. La persona analiza; ayúdale con el criterio teórico y el código. "
                 "Estructura recomendada: notebooks para explorar, funciones reutilizables en módulos .py (src/) con "
                 "tests, datos originales en data/raw sin modificar nunca y resultados en data/processed. "
                 "Semilla fija (random_state) para que los resultados se puedan repetir."),
    ignored_dirs=frozenset({".ipynb_checkpoints", "mlruns", "wandb"}),
)
DATA_SUFFIXES = (".ipynb", ".r", ".rmd", ".qmd")
DATA_LIBRARIES = re.compile(r"\b(pandas|polars|scikit-learn|sklearn|statsmodels|scipy)\b", re.I)

PROFILES = (MVC, UNITY, DATOS)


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
    # sin "models": en datos también existe (src/models/ con los modelos estadísticos, como en cookiecutter-data-science)
    mvc_folders = any((root / d).is_dir() or (root / "src" / d).is_dir()
                      for d in ("controllers", "views", "controladores", "vistas"))
    if not mvc_folders and _looks_like_data(root):  # una aplicación MVC que usa pandas sigue siendo MVC
        return DATOS
    return MVC
