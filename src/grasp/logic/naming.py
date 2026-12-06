"""Convenciones de nombre de archivo de cada lenguaje (Python, Java, Kotlin, C#, recursos de Android)."""
import re
from pathlib import PurePosixPath


def naming_problem(path: str) -> str | None:
    """Aviso si el nombre de un archivo nuevo no sigue la convención de su lenguaje."""
    p = PurePosixPath(path)
    if p.suffix == ".py":
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", p.stem):
            return (f"`{path}`: en Python los módulos van en minúsculas con guion bajo (snake_case), "
                    "sin guiones ni mayúsculas; con un guion no se puede importar.")
        layer = p.parent.name.lower()
        if layer and any(p.stem.endswith("_" + w) for w in {layer, layer.removesuffix("s")}):
            return f"`{path}`: sobra el final `_{layer.removesuffix('s')}`; la carpeta `{p.parent.name}/` ya indica la capa."
    elif p.suffix in (".java", ".kt", ".cs") and not re.fullmatch(r"[A-Z][A-Za-z0-9]*", p.stem):
        lang = {".java": "Java", ".kt": "Kotlin", ".cs": "C#"}[p.suffix]
        return f"`{path}`: en {lang} el archivo se llama igual que su clase principal, en PascalCase."
    elif "res" in p.parts[:-1] and not re.fullmatch(r"[a-z][a-z0-9_]*", p.stem):
        return (f"`{path}`: en Android los recursos de `res/` van en minúsculas, números y guion bajo "
                "(activity_main.xml); con mayúsculas o guiones la app no compila.")
    return None
