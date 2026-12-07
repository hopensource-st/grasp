"""El test de las flechas que Grasp ofrece crear en un proyecto organizado por roles (tests/test_flechas.py).

Lee los imports de cada archivo de Python y falla si alguno va contra la regla de las flechas (domain/roles.py).
Así la regla se comprueba sola cada vez que se pasan los tests, sin depender de que alguien se acuerde. Solo usa la
librería estándar y viene comentado para quien lo lea por primera vez.
"""
from pathlib import PurePosixPath

from grasp.domain.roles import ALLOWED, ROLES, role_of_folder

PATH = "tests/test_flechas.py"

TEMPLATE = '''"""Test de las flechas: cada archivo solo importa de los roles que le tocan.

Lo creó Grasp. Las flechas van hacia dentro, hacia el dominio: lo que más cambia (pantallas, disco, red) no
arrastra a lo que menos cambia (las reglas del problema). Si este test falla, un import va al revés: en vez de
quitar la regla, piensa quién debería usar a quién (o define una interfaz en el rol de dentro).

Se pasa con el resto de tests: python -m pytest
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # la carpeta del proyecto (este archivo está en tests/)

# Carpeta → rol. Si creas otra carpeta de un rol, añádela aquí.
ROLE_FOLDERS = {role_folders}

# De quién puede depender cada rol (el propio rol siempre vale)
ALLOWED = {allowed}

IGNORED = {{"tests", "test", "venv", ".venv", "env", "node_modules", "build", "dist", "__pycache__"}}

# Los módulos del propio proyecto: los imports de librerías de fuera (requests, sqlite3...) no se comprueban
LOCAL = {{p.stem for base in (ROOT, ROOT / "src") if base.is_dir() for p in base.iterdir()
         if p.is_dir() or p.suffix == ".py"}}


def role_of(parts):
    """El rol de la carpeta de rol más cercana: ("src", "app", "domain", "x") → "dominio"."""
    for part in reversed(parts):
        if part in ROLE_FOLDERS:
            return ROLE_FOLDERS[part]
    return None


def imports(path):
    """(línea, partes del módulo importado) de cada import del proyecto que hay en el archivo."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in LOCAL:
                    yield node.lineno, alias.name.split(".")
        elif isinstance(node, ast.ImportFrom):
            module = node.module.split(".") if node.module else []
            if node.level:  # relativo: «from ..domain import x» sube un nivel por cada punto de más
                base = list(path.relative_to(ROOT).parent.parts)
                yield node.lineno, base[:len(base) - node.level + 1] + module
            elif module and module[0] in LOCAL:
                yield node.lineno, module


def wrong_imports():
    out = []
    for path in sorted(ROOT.rglob("*.py")):
        rel = path.relative_to(ROOT)
        if any(part in IGNORED or part.startswith(".") for part in rel.parts[:-1]):
            continue
        mine = role_of(rel.parts[:-1])
        if mine is None:
            continue
        for line, parts in imports(path):
            theirs = role_of(parts)
            if theirs and theirs != mine and theirs not in ALLOWED[mine]:
                out.append(f"{{rel.as_posix()}}:{{line}} ({{mine}}) importa {{'.'.join(parts)}} ({{theirs}})")
    return out


def test_las_flechas_van_hacia_el_dominio():
    wrong = wrong_imports()
    assert wrong == [], "Imports que van al revés:\\n" + "\\n".join(wrong)
'''


def role_folders(files: list[str]) -> dict[str, str]:
    """Las carpetas con nombre de rol que tienen archivos de Python, con su rol."""
    found = {}
    for path in files:
        if not path.endswith(".py"):
            continue
        for part in PurePosixPath(path).parts[:-1]:
            if (role := role_of_folder(part)) and part.lower() not in ("tests", "test"):
                found[part] = role
    return dict(sorted(found.items()))


def arrow_test(files: list[str]) -> str | None:
    """El texto del test para este proyecto, o None si no tiene código Python en carpetas de rol."""
    folders = role_folders(files)
    if not folders:
        return None
    used = sorted(set(folders.values()), key=ROLES.index)
    allowed = "{\n" + "".join(f'    "{r}": {sorted(ALLOWED[r] - {r}, key=ROLES.index)},\n' for r in used) + "}"
    mapping = "{\n" + "".join(f'    "{folder}": "{role}",\n' for folder, role in folders.items()) + "}"
    return TEMPLATE.format(role_folders=mapping, allowed=allowed.replace("'", '"'))
