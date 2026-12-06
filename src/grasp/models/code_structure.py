"""Análisis de la estructura del código SIN IA: qué clases hay, quién usa a quién y en qué capa está cada archivo.

Al ser cálculo y no opinión del modelo, siempre es exacto: es la base fiable del mapa de arquitectura.
Las capas y las reglas las pone el perfil del proyecto (project_profile.py).
"""
import ast
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from grasp.models.project_profile import ProjectProfile
from grasp.models.workspace import Workspace, WorkspaceError


@dataclass
class FileInfo:
    path: str
    layer: str
    classes: list[str] = field(default_factory=list)
    functions: list[str] = field(default_factory=list)
    uses: set[str] = field(default_factory=set)  # rutas de otros archivos del proyecto que este usa


@dataclass
class Violation:
    source: FileInfo
    target: FileInfo
    reason: str

    def __str__(self) -> str:
        return (f"`{self.source.path}` ({self.source.layer}) usa `{self.target.path}` ({self.target.layer}): "
                f"{self.reason}")


def analyze(workspace: Workspace, profile: ProjectProfile) -> list[FileInfo]:
    """Analiza los archivos de código de la carpeta abierta según su perfil."""
    sources = {}
    for path in workspace.list_files():
        if path.endswith(profile.source_suffixes):
            try:
                text = workspace.read(path)
            except WorkspaceError:
                continue
            if path.endswith("__init__.py") and not text.strip():
                continue  # los __init__.py vacíos no aportan nada al mapa
            sources[path] = text
    infos = {p: FileInfo(p, profile.classify(p, text)) for p, text in sources.items()}
    _analyze_python({p: t for p, t in sources.items() if p.endswith(".py")}, infos)
    _analyze_java({p: t for p, t in sources.items() if p.endswith((".java", ".kt"))}, infos)
    _analyze_csharp({p: t for p, t in sources.items() if p.endswith(".cs")}, infos)
    if any(p.endswith(".xml") for p in sources):  # solo Android mete los XML en el mapa
        _analyze_android_xml(sources, infos)
    return list(infos.values())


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


def find_violations(files: list[FileInfo], profile: ProjectProfile) -> list[Violation]:
    by_path = {f.path: f for f in files}
    return [Violation(f, by_path[u], profile.forbidden[(f.layer, by_path[u].layer)])
            for f in files for u in sorted(f.uses)
            if u in by_path and (f.layer, by_path[u].layer) in profile.forbidden]


# --- Python: módulo ast (incluido en Python) ---

def _python_modules(paths) -> dict[str, str]:
    """Nombre de módulo → ruta. Se registran varias formas para soportar la carpeta src/:
    src/grasp/models/x.py → "src.grasp.models.x", "grasp.models.x", "models.x"."""
    index = {}
    for path in paths:
        parts = list(PurePosixPath(path).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        top = 1 if parts[:1] == ["src"] else 0  # dónde empieza el nombre "real" del módulo
        for start in range(len(parts)):
            long_enough = len(parts) - start >= 2  # "models.x" sí; "x" suelto solo si está arriba del todo
            if long_enough or start <= top:
                index.setdefault(".".join(parts[start:]), path)
    return index


def _analyze_python(sources: dict[str, str], infos: dict[str, FileInfo]) -> None:
    modules = _python_modules(sources)
    for path, text in sources.items():
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        info = infos[path]
        info.classes = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
        info.functions = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        package = list(PurePosixPath(path).parent.parts)
        for node in ast.walk(tree):
            candidates = []
            if isinstance(node, ast.Import):
                candidates = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:  # import relativo: from .x import y
                    up = package[:len(package) - node.level + 1] if node.level > 1 else package
                    base = ".".join(up + ([base] if base else []))
                candidates = [f"{base}.{a.name}" if base else a.name for a in node.names] + [base]
            for name in candidates:
                target = modules.get(name)
                if target and target != path:
                    info.uses.add(target)
                    break


# --- Java: expresiones regulares (suficiente para package, import y clases) ---
# ponytail: regex en vez de un analizador completo (tree-sitter); fallará con código muy rebuscado

# Kotlin se analiza igual: mismo package e import (sin el ";"), y los dos lenguajes se usan entre sí en Android.
JVM_PACKAGE = re.compile(r"^\s*package\s+([\w.]+)", re.M)
JVM_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+?)(\.\*)?(?:\s+as\s+\w+)?\s*;?[ \t]*$", re.M)
JAVA_TYPE = re.compile(r"\b(?:class|interface|enum|record)\s+(\w+)")
KOTLIN_TYPE = re.compile(r"\b(?:class|interface|object)\s+(\w+)")  # data class, enum class, object, fun interface


def _jvm_names(path: str, classes: list[str]) -> list[str]:
    """Nombres por los que otros archivos usan este. Java: el archivo se llama como su clase pública.
    Kotlin: un archivo puede tener varias clases (o ninguna, solo funciones)."""
    return classes if path.endswith(".kt") else [PurePosixPath(path).stem]


def _analyze_java(sources: dict[str, str], infos: dict[str, FileInfo]) -> None:
    """Java y Kotlin juntos."""
    packages, by_fqcn = {}, {}
    for path, text in sources.items():
        m = JVM_PACKAGE.search(text)
        packages[path] = m.group(1) if m else ""
        infos[path].classes = (KOTLIN_TYPE if path.endswith(".kt") else JAVA_TYPE).findall(text)
        for name in _jvm_names(path, infos[path].classes):
            by_fqcn.setdefault(f"{packages[path]}.{name}".lstrip("."), path)
    for path, text in sources.items():
        info = infos[path]
        for name, wildcard in JVM_IMPORT.findall(text):
            if wildcard:  # import com.app.model.*;
                info.uses.update(p for fq, p in by_fqcn.items() if fq.rsplit(".", 1)[0] == name)
            elif name in by_fqcn:
                info.uses.add(by_fqcn[name])
        # las clases del mismo paquete se usan sin import: buscar su nombre en el código
        for other, pkg in packages.items():
            if other != path and pkg == packages[path] and any(
                    re.search(rf"\b{re.escape(n)}\b", text) for n in _jvm_names(other, infos[other].classes)):
                info.uses.add(other)
        info.uses.discard(path)


# --- Recursos XML de Android ---
# Código → XML: R.layout.activity_main o ActivityMainBinding (View Binding) usan res/layout/activity_main.xml.
# XML → XML: @layout/..., @menu/..., @navigation/... (include, menús, navegación).
# XML → código: android:name=".MainActivity" (manifiesto, navegación) y vistas propias (<com.app.MiVista ...>).

R_REFERENCE = re.compile(r"\bR\.(layout|menu|navigation|xml)\.(\w+)")
BINDING = re.compile(r"\b([A-Z]\w*?)Binding\b")
XML_REFERENCE = re.compile(r"@(layout|menu|navigation|xml)/(\w+)")
XML_CLASS = re.compile(r'\b(?:android:name|class)="([\w.$]+)"|<([a-z]\w*(?:\.\w+)+)[\s/>]')


def _analyze_android_xml(sources: dict[str, str], infos: dict[str, FileInfo]) -> None:
    resources = {}  # ("layout", "activity_main") → ruta. layout-land/ cuenta como layout/
    for path in sources:
        p = PurePosixPath(path)
        if p.suffix == ".xml" and len(p.parts) >= 3 and p.parts[-3] == "res":
            resources.setdefault((p.parent.name.split("-")[0], p.stem), path)
    owner = {}  # nombre de clase → archivo
    for path, info in infos.items():
        if path.endswith((".kt", ".java")):
            for name in _jvm_names(path, info.classes):
                owner.setdefault(name, path)
    for path, text in sources.items():
        info = infos[path]
        if path.endswith(".xml"):
            refs = XML_REFERENCE.findall(text)
            names = [re.split(r"[.$]", a or b)[-1] for a, b in XML_CLASS.findall(text)]
            info.uses.update(owner[n] for n in names if n in owner)
        else:
            snake = lambda name: re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name).lower()  # ActivityMain → activity_main
            refs = R_REFERENCE.findall(text) + [("layout", snake(b)) for b in BINDING.findall(text)]
        info.uses.update(resources[r] for r in refs if r in resources)
        info.uses.discard(path)


# --- C#: expresiones regulares ---
# En C#, "using" apunta a un namespace, no a un archivo: las dependencias se detectan
# buscando en el código los nombres de las clases de los demás archivos.
# ponytail: no ignora comentarios ni cadenas de texto; usar un analizador real si da falsos positivos

CS_TYPE = re.compile(r"\b(?:class|interface|struct|enum|record)\s+(\w+)")


def _analyze_csharp(sources: dict[str, str], infos: dict[str, FileInfo]) -> None:
    owner = {}  # nombre de clase → archivo donde está
    for path, text in sources.items():
        infos[path].classes = CS_TYPE.findall(text)
        for name in infos[path].classes:
            owner.setdefault(name, path)
    if not owner:
        return
    any_class = re.compile(r"\b(" + "|".join(map(re.escape, sorted(owner, key=len, reverse=True))) + r")\b")
    for path, text in sources.items():
        infos[path].uses = {owner[name] for name in any_class.findall(text) if owner[name] != path}
