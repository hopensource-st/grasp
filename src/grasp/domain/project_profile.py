"""Perfiles de proyecto: cada tipo de proyecto tiene su arquitectura, sus archivos y sus reglas.

- "mvc": aplicaciones Python/Java con Modelo-Vista-Controlador.
- "unity": videojuegos en Unity (C#), con arquitectura por componentes.
- "datos": análisis de datos (Python, SQL, R).
- "android": aplicaciones Android (Kotlin/Java), con sus XML (layouts, manifiesto, recursos).
- "roles": proyectos organizados por los roles del manual (dominio, lógica, efectos, coordinación, frontera).
Grasp elige el perfil solo, mirando la carpeta (detect_profile).
"""
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath

from grasp.domain import roles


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

# --- Aplicaciones Android (Kotlin/Java + XML) ---
# Arquitectura recomendada por Android: Pantallas → ViewModel → (Dominio) → Datos. Los XML son parte del diseño:
# sin su layout una pantalla no se ve, y sin declararla en el manifiesto no se puede abrir.

SCREEN, VIEWMODEL, DOMAIN, DATA_LAYER, RESOURCES = "Pantallas", "ViewModel", "Dominio", "Datos", "Recursos XML"
ANDROID_WORDS = {  # las pantallas y los ViewModel se reconocen por el código: en ui/ también hay estados y temas
    DOMAIN: ("domain", "dominio", "usecase", "usecases"),
    DATA_LAYER: ("data", "datos", "repository", "repositories", "db", "database", "dao", "local", "remote",
                 "network", "api"),
}
ANDROID_SCREEN = re.compile(r"(?::|\bextends)\s*[\w.]*(?:Activity|Fragment|Adapter)\b|@Composable\b")
ANDROID_VIEWMODEL = re.compile(r"(?::|\bextends)\s*(?:Android)?ViewModel\b")
ANDROID_DATA = re.compile(r"@(?:Entity|Dao|Database)\b")
LAYOUT_PREFIXES = ("activity_", "fragment_", "item_", "dialog_")


def _classify_android(path: str, code: str) -> str:
    if path.endswith(".xml"):
        return RESOURCES
    if ANDROID_SCREEN.search(code):
        return SCREEN
    if ANDROID_VIEWMODEL.search(code) or PurePosixPath(path).stem.endswith("ViewModel"):
        return VIEWMODEL
    if ANDROID_DATA.search(code):
        return DATA_LAYER
    return _words_layer(path, ANDROID_WORDS, OTHER)


def _android_misplaced(path: str) -> str | None:
    p = PurePosixPath(path)
    if p.suffix == ".xml" and p.name.startswith(LAYOUT_PREFIXES) and p.parent.name.split("-")[0] != "layout":
        return f"`{path}` parece un layout, pero los layouts van en `app/src/main/res/layout/`; si no, Android no lo encuentra."
    if p.suffix in (".kt", ".java") and "res" in p.parts:
        return f"`{path}` es código, pero está dentro de `res/`, que es solo para recursos (XML, imágenes)."
    return None


ANDROID = ProjectProfile(
    id="android", name="Aplicación Android (Kotlin/Java + XML)",
    source_suffixes=(".kt", ".java", ".xml"),
    layers=(SCREEN, VIEWMODEL, DOMAIN, DATA_LAYER, RESOURCES, OTHER),
    classify=_classify_android,
    forbidden={
        (VIEWMODEL, SCREEN): "el ViewModel no debe conocer las pantallas: vive más que la Activity (al girar el móvil "
                             "se crea otra) y, si la guarda, la deja en memoria (fuga de memoria)",
        (DATA_LAYER, SCREEN): "los datos no deberían conocer las pantallas",
        (DATA_LAYER, VIEWMODEL): "los datos no deberían depender del ViewModel: el sentido es Pantalla → ViewModel → Datos",
        (DOMAIN, SCREEN): "el dominio no debería conocer las pantallas",
        (DOMAIN, VIEWMODEL): "el dominio no debería depender del ViewModel",
    },
    map_intro=("Arquitectura recomendada en Android: **Pantallas** (Activity, Fragment o Compose) → **ViewModel** "
               "(el estado de la pantalla; sobrevive al girar el móvil) → **Dominio** (opcional: casos de uso) → "
               "**Datos** (repositorios, Room, red). Los **Recursos XML** dicen cómo se ve cada pantalla (layouts), "
               "los textos (strings.xml) y qué tiene la app (AndroidManifest.xml)."),
    tutor_notes=(
        "Proyecto Android. Arquitectura recomendada: pantallas (Activity/Fragment con layouts XML, o Compose) + "
        "ViewModel con el estado (StateFlow o LiveData), que sobrevive a girar el móvil; repositorios que esconden de "
        "dónde vienen los datos (Room, red); dominio solo si hay lógica que compartir. El ViewModel nunca guarda una "
        "Activity, una View ni un Context. Nada de red ni base de datos en el hilo principal (corrutinas). "
        "XML: cada pantalla con Views tiene su layout en res/layout/ (activity_x.xml, fragment_x.xml, item_x.xml para "
        "las filas de una lista); los textos van en res/values/strings.xml, nunca escritos en el layout; cada Activity "
        "se declara en AndroidManifest.xml; los permisos, solo los necesarios, en el manifiesto, y los peligrosos "
        "(cámara, ubicación, contactos...) se piden también al usarlos. Con Compose no hay layouts, pero el manifiesto "
        "y strings.xml siguen. Cuando hables de un XML, di dónde va (ruta) y en qué paso se crea o cambia (cuándo). "
        "Seguridad: ninguna clave en el código ni en BuildConfig (van dentro del APK), solo HTTPS, android:exported "
        "explícito y en false salvo la pantalla de inicio, datos sensibles cifrados y nada personal en Log. "
        "Si no estás seguro de una API de Android, dilo."
    ),
    # drawable y mipmap: iconos y fondos; no dicen nada de la arquitectura y llenarían el mapa
    # ponytail: por nombre de carpeta; los drawable con calificadores raros (drawable-night-v31) sí se listan
    ignored_dirs=frozenset({".kotlin", ".cxx", "captures", "drawable", "drawable-v24", "drawable-night",
                            "mipmap-anydpi", "mipmap-anydpi-v26"}),
    # sin .properties: local.properties suele guardar claves y la ruta del SDK
    listed_suffixes=(".kt", ".kts", ".gradle", ".java", ".xml", ".toml", ".md", ".json", ".pro"),
    layout_rules=("Archivos nuevos en app/src/main/: el código en java/<paquete>/ (o kotlin/<paquete>/) por capas "
                  "(ui/, data/, domain/); cada pantalla con su Activity o Fragment y su ViewModel. Layouts en res/layout/, "
                  "en minúsculas con guion bajo y empezando por el tipo (activity_main.xml, fragment_detalle.xml, "
                  "item_contacto.xml); los textos nuevos, en res/values/strings.xml. Si creas una Activity, declárala "
                  "en AndroidManifest.xml en el mismo cambio. Un archivo .kt o .java por clase principal, con su nombre."),
    misplaced=_android_misplaced,
)


# --- Proyectos organizados por roles (dominio, lógica, efectos, coordinación, frontera) ---

OTHER_ROLE = "Otros"


def _classify_roles(path: str, code: str) -> str:
    """El rol de la carpeta más cercana al archivo que tenga nombre de rol: src/app/web/static/x.js → Frontera."""
    for part in reversed(PurePosixPath(path).parts[:-1]):
        if role := roles.role_of_folder(part):
            return roles.NAMES[role]
    return OTHER_ROLE


ROLES = ProjectProfile(
    id="roles", name="Proyecto por roles (dominio, lógica, efectos, coordinación, frontera)",
    source_suffixes=(".py", ".java", ".kt"),
    layers=tuple(roles.NAMES[r] for r in roles.ROLES) + (OTHER_ROLE,),
    classify=_classify_roles,
    forbidden={(roles.NAMES[a], roles.NAMES[b]): f"{roles.NAMES[a]} no debería depender de {roles.NAMES[b]}: {roles.WHY}"
               for a in roles.ROLES for b in roles.ROLES if not roles.allowed(a, b)},
    map_intro=("Cada carpeta es un **rol**: **Dominio** (los conceptos y sus reglas), **Lógica** (decide), **Efectos** "
               "(disco, red, base de datos), **Coordinación** (une las piezas en cada caso de uso) y **Frontera** "
               "(pantallas, rutas, mensajes). Las flechas van hacia dentro: Frontera → Coordinación → Lógica y "
               "Efectos → Dominio."),
    tutor_notes=("Proyecto organizado por roles: dominio (conceptos y reglas, sin dependencias), lógica (decide, sin "
                 "tocar el mundo), efectos (disco, red, base de datos), coordinación (une las piezas en cada caso de "
                 "uso) y frontera (pantallas, rutas, mensajes). Las dependencias van hacia el dominio: el dominio no "
                 "importa nada del proyecto; la lógica y los efectos, solo el dominio; la coordinación, todo menos la "
                 "frontera; la frontera, la coordinación y el dominio. Si algo necesita ir al revés, propón una "
                 "interfaz en el rol de dentro que implemente el de fuera."),
    layout_rules=("Archivos nuevos: cada uno en la carpeta de su rol (la que ya use el proyecto según el mapa: "
                  "dominio, lógica, efectos, coordinación o frontera). Un archivo por concepto; nunca mezcles roles en "
                  "un mismo archivo."),
)


PROFILES = (MVC, UNITY, DATOS, ANDROID, ROLES)


ANDROID_WORD = re.compile(r"(?<!\w)android(?!\w)", re.I)


def for_new_project(detected: ProjectProfile | None, has_code: bool, *descriptions: str | None) -> ProjectProfile | None:
    """El perfil de un proyecto que aún no tiene código. Sin código, la carpeta no dice nada (sale MVC, o None sin
    carpeta), pero los documentos o el primer mensaje sí: «una aplicación Android…». Visto usando Grasp: con la carpeta
    vacía, el tutor daba clases de Python para una app Android. Con código, manda lo que se detecta en la carpeta."""
    if has_code or detected not in (MVC, None):
        return detected
    return ANDROID if any(ANDROID_WORD.search(d or "") for d in descriptions) else detected
