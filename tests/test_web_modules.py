"""Los módulos de JavaScript de la página (web/static/js/) encajan entre sí. Sin navegador: se leen como texto.

No sustituye a abrir la página, pero atrapa los fallos típicos de partir un script en módulos.
"""
import re
from pathlib import Path

JS = Path(__file__).parent.parent / "src" / "grasp" / "web" / "static" / "js"
EXPORT = re.compile(r"^export\s+(?:async\s+)?(?:function\s+([\w$]+)|const\s+(.*))", re.M)
IMPORT = re.compile(r'^import\s*\{([^}]*)\}\s*from\s*"\./([\w.]+)"', re.M)


def exports(source: str) -> set[str]:
    names = set()
    for function, consts in EXPORT.findall(source):
        names |= {function} if function else set(re.findall(r"(?:^|,)\s*([\w$]+)\s*=", consts))
    return names


def test_lo_que_se_importa_existe_y_se_exporta():
    modules = {p.name: p.read_text(encoding="utf-8") for p in JS.glob("*.js")}
    wrong = [f"{name} importa {n} de {source}" for name, text in modules.items()
             for names, source in IMPORT.findall(text) for n in (x.strip() for x in names.split(","))
             if source not in modules or n not in exports(modules[source])]
    assert wrong == []


def test_export_va_delante_de_async():
    """«async export function» no es JavaScript válido: la página entera deja de funcionar."""
    assert [p.name for p in JS.glob("*.js") if "async export" in p.read_text(encoding="utf-8")] == []


def test_el_estado_compartido_se_usa_siempre_desde_state():
    """selected y currentId viven en state.js: un nombre suelto sería una variable que no existe."""
    loose = [f"{p.name}: {m}" for p in JS.glob("*.js") if p.name != "state.js"
             # (?<!-): «aria-selected» es un atributo HTML, no la variable
             for m in re.findall(r"(?<!state\.)(?<!-)\b(?:selected|currentId)\b", p.read_text(encoding="utf-8"))]
    assert loose == []


def test_la_pagina_carga_el_modulo_principal():
    html = (JS.parent / "index.html").read_text(encoding="utf-8")
    assert '<script type="module" src="/static/js/main.js"></script>' in html
