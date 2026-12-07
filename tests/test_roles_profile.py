"""El perfil «por roles», el test de las flechas que Grasp ofrece crear y los avisos del manual en el código."""
import importlib.util
from pathlib import Path

import pytest

from grasp.app.services import build_services
from grasp.domain.project_profile import MVC, ROLES
from grasp.domain.roles import allowed
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.profile_detection import detect_profile
from grasp.effects.workspace import Workspace, WorkspaceError
from grasp.logic.arrow_test import PATH, arrow_test
from grasp.logic.code_checks import check, check_change
from grasp.logic.code_structure import analyze, find_violations

ROOT = Path(__file__).parent.parent

FILES = {
    "src/agenda/__init__.py": "",
    "src/agenda/domain/contacto.py": "from dataclasses import dataclass\n\n@dataclass\nclass Contacto:\n    nombre: str\n",
    "src/agenda/logic/reglas.py": "from agenda.effects.repo import guardar\nfrom ..domain.contacto import Contacto\n",
    "src/agenda/effects/repo.py": "import sqlite3\nfrom agenda.domain.contacto import Contacto\n\ndef guardar(c): pass\n",
    "src/agenda/app/servicio.py": "from agenda.logic import reglas\nfrom agenda.effects import repo\n",
    "src/agenda/web/rutas.py": "from agenda.app import servicio\nimport requests.adapters\n",
}


def project(tmp_path, files=FILES):
    for path, text in files.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text, encoding="utf-8")
    return tmp_path


def test_la_regla_de_las_flechas():
    assert allowed("coordinacion", "efectos") and allowed("frontera", "coordinacion")
    assert not allowed("dominio", "efectos") and not allowed("logica", "efectos") and not allowed("frontera", "efectos")
    assert allowed("", "efectos")  # un rol que no es del manual no se comprueba


def test_se_detecta_por_las_carpetas(tmp_path):
    assert detect_profile(project(tmp_path)) is ROLES
    assert detect_profile(ROOT) is ROLES  # el propio Grasp
    mvc = tmp_path / "otro"
    (mvc / "domain").mkdir(parents=True)
    (mvc / "ui").mkdir()
    assert detect_profile(mvc) is MVC  # con dos roles puede ser casualidad


def test_el_mapa_agrupa_por_rol_y_marca_las_flechas_al_reves(tmp_path):
    infos = analyze(FILES, ROLES)
    layers = {i.path: i.layer for i in infos}
    assert layers["src/agenda/domain/contacto.py"] == "Dominio" and layers["src/agenda/web/rutas.py"] == "Frontera"
    wrong = [str(v) for v in find_violations(infos, ROLES)]
    assert len(wrong) == 1 and "`src/agenda/logic/reglas.py` (Lógica) usa `src/agenda/effects/repo.py` (Efectos)" in wrong[0]


def test_el_test_de_las_flechas_encuentra_los_imports_al_reves(tmp_path):
    root = project(tmp_path)
    text = arrow_test(Workspace(root).list_files())
    assert '"domain": "dominio"' in text and '"web": "frontera"' in text
    (root / PATH).parent.mkdir(exist_ok=True)
    (root / PATH).write_text(text, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("test_flechas", root / PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.wrong_imports() == ["src/agenda/logic/reglas.py:1 (logica) importa agenda.effects.repo (efectos)"]
    (root / "src/agenda/logic/reglas.py").write_text("from ..domain.contacto import Contacto\n", encoding="utf-8")
    module.test_las_flechas_van_hacia_el_dominio()  # arreglado: pasa


def test_sin_python_en_carpetas_de_rol_no_hay_test():
    assert arrow_test(["src/domain/Contacto.java", "README.md"]) is None


def test_se_propone_como_un_cambio_que_hay_que_aprobar(tmp_path):
    services = build_services(None, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    root = project(tmp_path / "p")
    services.project.open_workspace(str(root))
    assert services.project.arrow_test_offer()
    services.proposals.offer(7, [services.project.arrow_test_change()], ["Léelo antes de aprobarlo."])
    proposal = services.proposals.get(7)
    assert proposal["changes"][0]["path"] == PATH and proposal["changes"][0]["new_file"]
    assert not (root / PATH).exists()  # nada escrito sin permiso
    services.proposals.apply(7)
    assert (root / PATH).exists() and not services.project.arrow_test_offer()
    with pytest.raises(WorkspaceError):
        services.project.arrow_test_change()  # ya existe


# --- avisos del manual en el código ---

def kinds(path, code):
    return [f.kind for f in check(path, code)]


def test_el_dominio_no_toca_el_mundo():
    code = "import sqlite3\nfrom urllib.request import urlopen\n\ndef leer(r):\n    print(r)\n    return open(r).read()\n"
    assert kinds("src/app/domain/x.py", code) == ["world_in_core", "world_in_core", "io_in_model", "world_in_core"]
    assert kinds("src/app/logica/x.py", code).count("world_in_core") == 3
    assert "world_in_core" not in kinds("src/app/effects/x.py", code)  # en efectos es su trabajo


def test_errores_escondidos_y_nombres_vagos():
    code = ("class ContactoManager:\n    def a(self):\n        try:\n            return 1\n        except ValueError:\n"
            "            return None\n    def b(self):\n        try:\n            return 1\n        except ValueError:\n"
            "            return -1\n    def c(self):\n        try:\n            return 1\n        except ValueError:\n"
            "            raise\n")
    assert kinds("x.py", code) == ["vague_name", "hidden_error", "hidden_error"]
    assert kinds("x.py", "class Metadata:\n    pass\n") == []  # «data» dentro de una palabra no cuenta


def test_textos_magicos_repetidos_solo_en_lo_nuevo():
    old = 'def f(e):\n    if e == "activo": return 1\n    if e == "activo": return 2\n'
    new = old + '    return e != "activo"\n'
    assert [f.kind for f in check_change("x.py", old, new)] == ["magic_string"]  # el aviso, en la línea nueva
    assert check_change("x.py", None, old) == []  # dos veces aún no


def test_avisos_del_manual_en_java():
    java = ('import java.io.File;\npublic class PedidoHelper {\n  int estado(String s) {\n'
            '    if (s.equals("pagado")) return 1;\n    if ("pagado".equals(s)) return 2;\n'
            '    switch (s) { case "pagado": return 3; }\n    try { return 1; } catch (Exception e) { return null; }\n'
            '    System.out.println("x");\n  }\n}\n')
    assert kinds("src/main/java/x/domain/Pedido.java", java) == [
        "world_in_core", "vague_name", "magic_string", "hidden_error", "io_in_model"]
    assert kinds("src/main/java/x/ui/Pedido.java", java) == ["vague_name", "magic_string", "hidden_error"]
    assert kinds("x/domain/Pedido.kt", java) == []  # Kotlin, por ahora, sin los avisos del manual
