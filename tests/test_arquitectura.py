"""La regla de la flecha de Grasp: los imports apuntan hacia dentro (DISEÑO.md, «Roles y carpetas»).

    web/ → app/ → logic/ → domain/
                → effects/ → domain/
    logic/ también puede usar prompts/ (textos), y prompts/ no usa nada.

Si un test falla, no lo cambies sin pensar: o la pieza está en la carpeta equivocada, o hay que partirla.
"""
import ast
import sqlite3
import sys
from pathlib import Path

SRC = Path(__file__).parent.parent / "src" / "grasp"
STDLIB = sys.stdlib_module_names

# de qué carpetas de Grasp puede importar cada una (además de sí misma)
ALLOWED = {
    "domain": set(),
    "prompts": set(),
    "logic": {"domain", "prompts"},
    "effects": {"domain"},
    "app": {"domain", "logic", "effects", "prompts"},
    "web": {"app", "domain", "effects"},  # effects: solo para traducir sus errores (WorkspaceError) a HTTP
}
# lo que logic/ no puede usar de la librería estándar: tocaría el mundo (base de datos, procesos, red)
WORLD = {"sqlite3", "subprocess", "urllib", "socket", "shutil", "http"}


def imports(path: Path) -> list[str]:
    names = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.append(node.module)
    return names


def layer_of(module: str) -> str | None:
    """'grasp.effects.ai.ollama' → 'effects'. None si no es una carpeta por rol (config, __init__...)."""
    parts = module.split(".")
    return parts[1] if len(parts) > 1 and parts[0] == "grasp" and parts[1] in ALLOWED else None


def wrong_imports(folder: str) -> list[str]:
    wrong = []
    for path in (SRC / folder).rglob("*.py"):
        for name in imports(path):
            target = layer_of(name)
            if name.startswith("grasp") and target != folder and target not in ALLOWED[folder]:
                wrong.append(f"{path.relative_to(SRC)} importa {name}")
            if folder in ("domain", "prompts") and not name.startswith("grasp") and name.split(".")[0] not in STDLIB:
                wrong.append(f"{path.relative_to(SRC)} importa {name} (solo librería estándar)")
            if folder == "logic" and name.split(".")[0] in WORLD:
                wrong.append(f"{path.relative_to(SRC)} importa {name} (eso toca el mundo: va en effects/)")
    return wrong


def test_el_dominio_solo_usa_la_libreria_estandar():
    assert wrong_imports("domain") == []


def test_prompts_no_usa_nada():
    assert wrong_imports("prompts") == []


def test_la_logica_no_conoce_los_efectos_ni_las_capas_de_fuera():
    assert wrong_imports("logic") == []


def test_los_efectos_solo_conocen_el_dominio():
    assert wrong_imports("effects") == []


def test_app_no_conoce_la_web():
    assert wrong_imports("app") == []


def test_la_web_no_decide_ni_toca_el_mundo_directamente():
    assert wrong_imports("web") == []


def test_solo_el_montaje_lo_conoce_todo():
    """Nadie importa assembly.py ni __main__.py: son la raíz que crea y conecta las piezas."""
    users = [f"{p.relative_to(SRC)}" for p in SRC.rglob("*.py") if p.name not in ("__main__.py", "assembly.py")
             for name in imports(p) if name in ("grasp.assembly", "grasp.__main__")]
    assert users == []


def test_las_conversaciones_se_buscan_por_indice(tmp_path):
    """El fallo que el diseño de Grasp encontró en Grasp: clave foránea sin índice (DISEÑO.md, «Datos»)."""
    from grasp.effects.conversation_store import ConversationStore
    ConversationStore(tmp_path / "c.db", "tutor")
    with sqlite3.connect(tmp_path / "c.db") as db:
        plan = db.execute("EXPLAIN QUERY PLAN SELECT * FROM messages WHERE conversation_id = 1").fetchall()
    assert any("messages_by_conversation" in row[-1] for row in plan)
