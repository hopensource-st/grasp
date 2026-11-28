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

PROFILES = (MVC, UNITY)


def detect_profile(root: str | Path) -> ProjectProfile:
    root = Path(root)
    if (root / "Assets").is_dir() and (root / "ProjectSettings").is_dir():
        return UNITY
    return MVC
