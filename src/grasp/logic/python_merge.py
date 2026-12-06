"""Encajar un fragmento de código Python (solo las clases/funciones que cambian) en el archivo completo.

Con archivos grandes, los modelos escriben solo lo que cambia en vez del archivo entero. En lugar de
rechazarlo, se usa `ast` para sustituir cada función, método o atributo por el del mismo nombre y
dejar el resto del archivo tal cual. Lo que no aparece en el fragmento se conserva.
ponytail: solo Python (ast viene con Python); Java y C# siguen necesitando el archivo completo.
"""
import ast
import re
import textwrap

from grasp.domain.file_change import FileChange

DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


class MergeError(Exception):
    """El fragmento no se puede encajar sin perder código. El mensaje se puede enseñar al usuario."""


def defined_names(code: str) -> set[str] | None:
    """Nombres definidos: funciones y clases de arriba del todo, y "Clase.método". None si no es Python válido."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    names = set()
    for node in tree.body:
        if isinstance(node, DEFINITIONS):
            names.add(node.name)
            if isinstance(node, ast.ClassDef):
                names |= {f"{node.name}.{m.name}" for m in node.body if isinstance(m, DEFINITIONS)}
    return names


def _definitions(code: str) -> dict[str, str] | None:
    """Nombre → código de cada función, clase (sin sus métodos) y método. None si no es Python válido."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    lines = code.splitlines(keepends=True)
    found = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found[node.name] = _source(node, lines)
        elif isinstance(node, ast.ClassDef):
            methods = [m for m in node.body if isinstance(m, DEFINITIONS)]
            body = _source(node, lines)
            for m in methods:
                found[f"{node.name}.{m.name}"] = _source(m, lines)
                body = body.replace(_source(m, lines), "")
            # la clase sin sus métodos (docstring, atributos, herencia), sin líneas en blanco: quitar un
            # método deja huecos distintos y no debe contar como "clase modificada"
            found[node.name] = "\n".join(line.rstrip() for line in body.splitlines() if line.strip())
    return found


def describe_changes(old: str | None, new: str) -> list[str]:
    """Resumen de qué se añade, cambia o elimina, por nombre de función/clase/método. [] si no es Python válido."""
    before, after = _definitions(old or ""), _definitions(new)
    if before is None or after is None:
        return []
    added = [n for n in after if n not in before]
    changed = [n for n in after if n in before and after[n] != before[n]]
    removed = [n for n in before if n not in after]
    fmt = lambda names: ", ".join(f"`{n}`" for n in names)
    return ([f"Nuevo: {fmt(added)}"] if added else []) + ([f"Modificado: {fmt(changed)}"] if changed else []) + \
           ([f"Eliminado: {fmt(removed)}"] if removed else [])


def is_partial(old: str, new: str) -> bool:
    """Es un fragmento (solo lo que cambia) y no el archivo entero: le falta algo que el original define
    Y es mucho más corto. Si es casi igual de largo, es el archivo completo con algo quitado a propósito."""
    old_names, new_names = defined_names(old), defined_names(new)
    missing = bool(old_names and new_names is not None and old_names - new_names)
    return missing and new.count("\n") < old.count("\n") * 0.6


def merge(old: str, snippet: str, omission: re.Pattern | None = None) -> str | None:
    """El archivo con el fragmento encajado, o None si no se puede (código inválido o nada que encajar).

    omission: comentarios tipo "# ... resto igual". Entre métodos no importan (lo que falta se conserva),
    pero dentro de una función que se va a sustituir borrarían código: entonces lanza MergeError."""
    try:
        old_tree, new_tree = ast.parse(old), ast.parse(snippet)
    except SyntaxError:
        return None
    if omission:
        for fn in ast.walk(new_tree):
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and omission.search(_source(fn, snippet.splitlines(keepends=True))):
                raise MergeError(f"`{fn.name}` viene abreviado (\"...\"): no se puede sustituir sin perder código.")
    old_lines, new_lines = old.splitlines(keepends=True), snippet.splitlines(keepends=True)
    ops: list[tuple[int, int, str]] = []  # (desde, hasta, texto): sustituye líneas [desde, hasta) del archivo
    old_top = {n.name: n for n in old_tree.body if isinstance(n, DEFINITIONS)}
    old_imports = [n for n in old_tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]

    for node in new_tree.body:
        text = _source(node, new_lines)
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if text.strip() not in old:
                at = old_imports[-1].end_lineno if old_imports else 0
                ops.append((at, at, text))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if _is_stub(node):
                continue
            if node.name in old_top:
                ops.append(_replace(old_top[node.name], text))
            elif len(owners := _methods_named(old_tree, node.name)) == 1:
                # "def devolver(...)" suelto pero es el método de una clase: se sustituye ese, con su sangría
                method = owners[0]
                ops.append(_replace(method, textwrap.indent(textwrap.dedent(text), " " * method.col_offset)))
            else:
                ops.append((len(old_lines), len(old_lines), "\n\n" + text))
        elif isinstance(node, ast.ClassDef):
            if node.name in old_top:
                ops += _merge_class(old_top[node.name], node, new_lines)
            else:
                ops.append((len(old_lines), len(old_lines), "\n\n" + text))
    if not ops:
        return None

    lines = list(old_lines)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    for start, end, text in sorted(ops, key=lambda op: (op[0], op[1]), reverse=True):  # de abajo arriba
        lines[start:end] = [text if text.endswith("\n") else text + "\n"]
    return "".join(lines)


def _merge_class(old_cls: ast.ClassDef, new_cls: ast.ClassDef, new_lines: list[str]) -> list[tuple[int, int, str]]:
    ops = []
    old_members = {_member_name(m): m for m in old_cls.body if _member_name(m)}
    old_doc = _docstring_node(old_cls)
    first_body_line = _start(old_cls.body[0]) - 1
    for member in new_cls.body:
        text = _source(member, new_lines)
        if member is _docstring_node(new_cls):
            ops.append(_replace(old_doc, text) if old_doc else (first_body_line, first_body_line, text))
        elif isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)) and _is_stub(member):
            continue  # "def x(self): ..." es un hueco, no un cambio
        elif (name := _member_name(member)) and name in old_members:
            ops.append(_replace(old_members[name], text))
        elif _member_name(member):
            ops.append((old_cls.end_lineno, old_cls.end_lineno, "\n" + text))
    return ops


def _methods_named(tree: ast.Module, name: str) -> list[ast.stmt]:
    """Métodos con ese nombre en las clases de arriba del todo."""
    return [m for cls in tree.body if isinstance(cls, ast.ClassDef)
            for m in cls.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name == name]


def _member_name(node: ast.stmt) -> str | None:
    if isinstance(node, DEFINITIONS):
        return node.name
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        return node.targets[0].id
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return node.target.id
    return None


def _docstring_node(node: ast.ClassDef) -> ast.Expr | None:
    first = node.body[0] if node.body else None
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        return first
    return None


def _is_stub(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Cuerpo vacío (solo `...`, `pass` o un docstring): el modelo se lo ha saltado."""
    return all(isinstance(s, ast.Pass) or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)
                                           and (s.value.value is Ellipsis or isinstance(s.value.value, str)))
               for s in fn.body)


def _start(node: ast.stmt) -> int:
    """Primera línea, contando los decoradores (@property...)."""
    decorators = getattr(node, "decorator_list", [])
    return min([node.lineno] + [d.lineno for d in decorators])


def _source(node: ast.stmt, lines: list[str]) -> str:
    return "".join(lines[_start(node) - 1:node.end_lineno])


def _replace(old_node: ast.stmt, text: str) -> tuple[int, int, str]:
    return _start(old_node) - 1, old_node.end_lineno, text


def change_summary(change: FileChange) -> list[str]:
    """Qué funciones/clases/métodos se añaden, cambian o eliminan (calculado, no lo dice el modelo)."""
    if change.new is None:
        return ["Archivo borrado"]
    return describe_changes(change.old, change.new) if change.path.endswith(".py") else []
