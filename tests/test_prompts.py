"""Los textos para el modelo viven solo en prompts/ (decisión del proyecto, en DISEÑO.md)."""
import ast
import re
from pathlib import Path

SRC = Path(__file__).parent.parent / "src" / "grasp"
PROMPT_NAME = re.compile(r"(INSTRUCTIONS|PROMPT|_NOTE|_HEADER|_STEP)$")  # cómo se llaman los textos para el modelo


def test_los_textos_para_el_modelo_solo_estan_en_prompts():
    outside = []
    for path in SRC.rglob("*.py"):
        if "prompts" in path.parts:
            continue
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) \
                    and PROMPT_NAME.search(node.targets[0].id) and isinstance(node.value, (ast.Constant, ast.JoinedStr)):
                outside.append(f"{path.relative_to(SRC)}: {node.targets[0].id}")
    assert outside == [], "Muévelos a prompts/: " + ", ".join(outside)


def test_prompts_no_importa_nada():
    """prompts/ son solo textos: si importara lógica, cambiar un texto podría romper otra cosa."""
    for path in (SRC / "prompts").glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert not [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))], path.name
