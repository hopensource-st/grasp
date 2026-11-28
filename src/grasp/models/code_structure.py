"""Análisis de la estructura del código SIN IA: qué clases hay, quién usa a quién y a qué capa MVC pertenece cada archivo.

Al ser cálculo y no opinión del modelo, siempre es exacto: es la base fiable del mapa de arquitectura.
"""
import ast
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from grasp.models.workspace import Workspace, WorkspaceError

MODEL, CONTROLLER, VIEW, OTHER = "Modelo", "Controlador", "Vista", "Otros"
LAYERS = (MODEL, CONTROLLER, VIEW, OTHER)

# Nombres de carpeta (o partes del nombre del archivo) que indican la capa
LAYER_WORDS = {
    MODEL: ("model", "models", "modelo", "modelos", "domain", "entity", "entities"),
    CONTROLLER: ("controller", "controllers", "controlador", "controladores"),
    VIEW: ("view", "views", "vista", "vistas", "ui", "gui"),
}
# Qué capa NO puede usar a cuál: las dependencias solo van Vista → Controlador → Modelo
FORBIDDEN = {MODEL: (CONTROLLER, VIEW), CONTROLLER: (VIEW,)}

SOURCE_SUFFIXES = (".py", ".java")  # ponytail: Python y Java (los lenguajes del tutor); añadir más cuando haga falta


@dataclass
class FileInfo:
    path: str
    layer: str
    classes: list[str] = field(default_factory=list)
    functions: list[str] = field(default_factory=list)
    uses: set[str] = field(default_factory=set)  # rutas de otros archivos del proyecto que este importa


@dataclass
class Violation:
    source: FileInfo
    target: FileInfo

    def __str__(self) -> str:
        de = "de la" if self.target.layer == VIEW else "del"
        return (f"`{self.source.path}` ({self.source.layer}) usa `{self.target.path}` ({self.target.layer}): "
                f"el {self.source.layer} no debería depender {de} {self.target.layer}")


def detect_layer(path: str) -> str:
    p = PurePosixPath(path.lower())
    for layer, words in LAYER_WORDS.items():
        if any(part in words for part in p.parts[:-1]):
            return layer
    stem = p.stem
    for layer, words in LAYER_WORDS.items():  # p. ej. AgendaController.java, UsuarioView.py
        if any(stem.endswith(w) for w in words if len(w) > 3):
            return layer
    return OTHER


def analyze(workspace: Workspace) -> list[FileInfo]:
    """Analiza los archivos .py y .java de la carpeta abierta."""
    sources = {}
    for path in workspace.list_files():
        if path.endswith(SOURCE_SUFFIXES):
            try:
                text = workspace.read(path)
            except WorkspaceError:
                continue
            if path.endswith("__init__.py") and not text.strip():
                continue  # los __init__.py vacíos no aportan nada al mapa
            sources[path] = text
    infos = {p: FileInfo(p, detect_layer(p)) for p in sources}
    _analyze_python({p: t for p, t in sources.items() if p.endswith(".py")}, infos)
    _analyze_java({p: t for p, t in sources.items() if p.endswith(".java")}, infos)
    return list(infos.values())


def source_signature(workspace: Workspace) -> tuple:
    """Huella barata del código: ruta, fecha de modificación y tamaño de cada .py/.java.
    Si cambia (archivo nuevo, borrado o editado), hay que actualizar el mapa."""
    signature = []
    for path in workspace.list_files():
        if path.endswith(SOURCE_SUFFIXES):
            try:
                st = (workspace.root / path).stat()
            except OSError:  # borrado justo ahora
                continue
            signature.append((path, st.st_mtime_ns, st.st_size))
    return tuple(signature)


def find_violations(files: list[FileInfo]) -> list[Violation]:
    by_path = {f.path: f for f in files}
    return [Violation(f, by_path[u]) for f in files for u in sorted(f.uses)
            if u in by_path and by_path[u].layer in FORBIDDEN.get(f.layer, ())]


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

JAVA_PACKAGE = re.compile(r"^\s*package\s+([\w.]+)\s*;", re.M)
JAVA_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+?)(\.\*)?\s*;", re.M)
JAVA_TYPE = re.compile(r"\b(?:class|interface|enum|record)\s+(\w+)")


def _analyze_java(sources: dict[str, str], infos: dict[str, FileInfo]) -> None:
    packages, by_fqcn = {}, {}
    for path, text in sources.items():
        m = JAVA_PACKAGE.search(text)
        packages[path] = m.group(1) if m else ""
        stem = PurePosixPath(path).stem
        by_fqcn[f"{packages[path]}.{stem}".lstrip(".")] = path
        infos[path].classes = JAVA_TYPE.findall(text)
    for path, text in sources.items():
        info = infos[path]
        for name, wildcard in JAVA_IMPORT.findall(text):
            if wildcard:  # import com.app.model.*;
                info.uses.update(p for fq, p in by_fqcn.items() if fq.rsplit(".", 1)[0] == name)
            elif name in by_fqcn:
                info.uses.add(by_fqcn[name])
        # las clases del mismo paquete se usan sin import: buscar su nombre en el código
        for other, pkg in packages.items():
            stem = PurePosixPath(other).stem
            if other != path and pkg == packages[path] and re.search(rf"\b{re.escape(stem)}\b", text):
                info.uses.add(other)
        info.uses.discard(path)
