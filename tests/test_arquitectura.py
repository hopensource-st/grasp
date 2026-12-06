"""La regla de la flecha de Grasp: los imports apuntan hacia dentro (DISEÑO.md, «Roles y carpetas»).

De momento se comprueba logic/; cuando estén domain/ y effects/, se añaden sus reglas aquí.
"""
import ast
from pathlib import Path

SRC = Path(__file__).parent.parent / "src" / "grasp"

# lo que logic/ no puede usar: las capas de fuera y lo que toca el mundo (disco, red, IA, procesos)
FORBIDDEN_IN_LOGIC = ("grasp.app", "grasp.controllers", "grasp.views", "grasp.models.workspace",
                      "grasp.models.llm_client", "grasp.models.api_client", "grasp.models.conversation_store",
                      "grasp.models.test_runner", "grasp.models.settings", "grasp.models.code_edit",
                      "grasp.models.architecture_map", "grasp.models.attempt", "grasp.models.file_selector",
                      "sqlite3", "subprocess", "urllib", "socket", "shutil")


def imports(path: Path) -> list[str]:
    names = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def test_logic_no_conoce_las_capas_de_fuera_ni_el_exterior():
    wrong = [f"{path.name} importa {name}" for path in (SRC / "logic").glob("*.py") for name in imports(path)
             if any(name == f or name.startswith(f + ".") for f in FORBIDDEN_IN_LOGIC)]
    assert wrong == [], "logic/ tiene que ser lógica pura: " + "; ".join(wrong)
