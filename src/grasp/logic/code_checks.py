"""Revisión de seguridad y limpieza SIN IA: fallos típicos que un modelo pequeño pasa por alto.

Cada aviso dice qué pasa, por qué importa y qué concepto aprender. Solo se mira el código nuevo
(added_lines): no tiene sentido corregir en cada paso lo que ya estaba.
ponytail: reglas sencillas (ast en Python, expresiones regulares en Java, Kotlin, C# y XML de Android); habrá falsos positivos raros
y fallos que no ve. Si se queda corto, usar bandit/ruff, que ya hacen esto a fondo.
"""
import ast
import difflib
import re
from dataclasses import dataclass
from pathlib import PurePosixPath

from grasp.prompts.context import FINDINGS_HEADER

SECURITY, CLEAN, DESIGN = "Seguridad", "Limpieza", "Diseño"
SECRET_NAME = re.compile(r"(passw|contrase|clave|secret|token|api_?key)", re.I)
MODEL_FOLDERS = {"model", "models", "modelo", "modelos", "domain"}
MAX_FUNCTION_LINES = 40

MESSAGES = {
    "secret": (SECURITY, "contraseña o clave escrita en el código: cualquiera que lea el código (o el repositorio) "
                         "la ve. Léela de una variable de entorno (en Python, `os.environ`) o de un archivo que no se suba a Git."),
    "sql": (SECURITY, "consulta SQL montada pegando texto: si el dato viene del usuario, puede cambiar la consulta "
                      "(inyección SQL). Usa parámetros: `execute(\"... WHERE id = ?\", (id,))`."),
    "eval": (SECURITY, "`eval`/`exec` ejecutan texto como código: con datos del usuario, puede ejecutar cualquier cosa. "
                       "Casi siempre hay una alternativa (un diccionario, `int()`, `json.loads`)."),
    "pickle": (SECURITY, "`pickle` puede ejecutar código al cargar: nunca con archivos que no hayas creado tú. "
                         "Para guardar datos, usa `json`."),
    "shell": (SECURITY, "ejecutar comandos a través del shell con texto montado permite inyectar comandos. "
                        "Usa `subprocess.run([\"programa\", arg])` sin `shell=True`."),
    "bare_except": (CLEAN, "`except` que lo atrapa todo (o lo silencia con `pass`): esconde los errores y luego no sabes "
                           "qué falló. Captura la excepción concreta (`except ValueError:`) y haz algo con ella."),
    "empty_catch": (CLEAN, "`catch` vacío: el error desaparece sin dejar rastro. Captura la excepción concreta y "
                           "trátala o regístrala."),
    "mutable_default": (CLEAN, "valor por defecto mutable (`[]`, `{}`): se crea una sola vez y se comparte entre llamadas. "
                               "Usa `None` y créalo dentro: `if x is None: x = []`."),
    "long_function": (CLEAN, f"función de más de {MAX_FUNCTION_LINES} líneas: seguramente hace varias cosas. "
                             "Divídela en funciones con un nombre que diga qué hace cada una."),
    "cleartext": (SECURITY, "`usesCleartextTraffic=\"true\"` deja que la app use HTTP sin cifrar: quien esté en la misma "
                            "wifi puede leer o cambiar lo que envía. Usa solo HTTPS; si un servidor concreto no lo tiene, "
                            "permítelo solo para él en `res/xml/network_security_config.xml`."),
    "debuggable": (SECURITY, "`android:debuggable=\"true\"` deja depurar la app ya instalada y leer sus datos. Quítalo: "
                             "Android Studio ya lo activa solo en las versiones de prueba."),
    "hardcoded_text": (CLEAN, "texto escrito directamente en el XML: va en `res/values/strings.xml` y se usa con "
                              "`@string/nombre`. Así cada texto está en un solo sitio y la app se puede traducir."),
    "io_in_model": (DESIGN, "`print`/`input` en el Modelo: hablar con el usuario es trabajo de la Vista. "
                            "El Modelo devuelve datos o lanza excepciones; la Vista los muestra."),
}


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str

    def text(self) -> str:
        category, message = MESSAGES[self.kind]
        return f"{category} · {self.path}:{self.line}: {message}"


def added_lines(old: str | None, new: str) -> set[int]:
    """Números de línea (desde 1) de `new` que son nuevos o han cambiado respecto a `old`."""
    matcher = difflib.SequenceMatcher(None, (old or "").splitlines(), new.splitlines(), autojunk=False)
    return {j + 1 for tag, _, _, j1, j2 in matcher.get_opcodes() if tag in ("replace", "insert") for j in range(j1, j2)}


def check(path: str, code: str, lines: set[int] | None = None) -> list[Finding]:
    """Problemas encontrados en `code`. lines: si se da, solo los que empiezan en esas líneas."""
    suffix = PurePosixPath(path).suffix
    found = (_check_python(path, code) if suffix == ".py"
             else _check_patterns(path, code, C_LIKE) if suffix in (".java", ".kt", ".cs")
             else _check_patterns(path, code, ANDROID_XML) if suffix == ".xml" else [])
    return sorted({f for f in found if lines is None or f.line in lines}, key=lambda f: f.line)


def check_change(path: str, old: str | None, new: str) -> list[Finding]:
    """Solo lo que trae el cambio de `old` a `new`."""
    return check(path, new, added_lines(old, new))


def _name(node) -> str:
    """'cursor.execute' → 'execute'; 'eval' → 'eval'."""
    return node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""


def _is_built_text(node) -> bool:
    """f-string, "..." + x, "..." % x o "...".format(x)."""
    return (isinstance(node, ast.JoinedStr) and any(isinstance(v, ast.FormattedValue) for v in node.values)
            or isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod))
            or isinstance(node, ast.Call) and _name(node.func) == "format")


def _check_python(path: str, code: str) -> list[Finding]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []  # código a medio escribir: de eso ya se encarga el modelo
    in_model = bool(MODEL_FOLDERS & {p.lower() for p in PurePosixPath(path).parts[:-1]})
    found = []
    add = lambda node, kind: found.append(Finding(path, node.lineno, kind))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str) and node.value.value:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(SECRET_NAME.search(_name(t)) for t in targets):
                add(node, "secret")
        elif isinstance(node, ast.Call):
            name = _name(node.func)
            if name in ("execute", "executemany", "executescript") and node.args and _is_built_text(node.args[0]):
                add(node, "sql")
            elif name in ("eval", "exec") and isinstance(node.func, ast.Name):
                add(node, "eval")
            elif name in ("load", "loads") and isinstance(node.func, ast.Attribute) and _name(node.func.value) == "pickle":
                add(node, "pickle")
            elif name == "system" and _name(getattr(node.func, "value", None)) == "os" \
                    or any(k.arg == "shell" and getattr(k.value, "value", False) is True for k in node.keywords):
                add(node, "shell")
            elif in_model and name in ("print", "input") and isinstance(node.func, ast.Name):
                add(node, "io_in_model")
        elif isinstance(node, ast.ExceptHandler):
            silenced = len(node.body) == 1 and isinstance(node.body[0], ast.Pass)
            if node.type is None or silenced and _name(node.type) in ("Exception", "BaseException"):
                add(node, "bare_except")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(isinstance(d, (ast.List, ast.Dict, ast.Set)) for d in node.args.defaults + node.args.kw_defaults):
                add(node, "mutable_default")
            if node.end_lineno - node.lineno + 1 > MAX_FUNCTION_LINES:
                add(node, "long_function")
    return found


C_LIKE = {  # Java, Kotlin y C#
    "secret": re.compile(r"\b\w*(?:passw|contrase|clave|secret|token|api_?key)\w*\s*=\s*\"[^\"]+\"", re.I),
    # "..." + id (Java, C#) o "...$id" / "...${id}" (plantillas de Kotlin)
    "sql": re.compile(r"\"[^\"\n]*\b(?:select|insert|update|delete)\b[^\"\n]*(?:\"\s*\+|\$\{?\w)", re.I),
    "empty_catch": re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*\}"),
}

ANDROID_XML = {  # manifiesto y layouts
    "cleartext": re.compile(r'android:usesCleartextTraffic\s*=\s*"true"'),
    "debuggable": re.compile(r'android:debuggable\s*=\s*"true"'),
    "hardcoded_text": re.compile(r'android:(?:text|hint|contentDescription)\s*=\s*"(?!@)[^"]+"'),
}


def _check_patterns(path: str, code: str, patterns: dict[str, re.Pattern]) -> list[Finding]:
    return [Finding(path, code.count("\n", 0, m.start()) + 1, kind)
            for kind, pattern in patterns.items() for m in pattern.finditer(code)]


def review_note(findings: list[Finding]) -> str:
    """Mensaje para el modelo en el modo Revisar."""
    lines = "\n".join(f"- {f.path}:{f.line}: {MESSAGES[f.kind][1]}" for f in findings)
    return FINDINGS_HEADER + lines
