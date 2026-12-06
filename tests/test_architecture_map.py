import pytest

from grasp.app.services import build_services
from grasp.app.describer import FileDescriber
from grasp.domain.documents import MAP_FILE
from grasp.effects.architecture_map import write_map
from grasp.logic.map_render import render_map
from grasp.effects.project_files import read_sources
from grasp.logic.code_structure import analyze, find_violations
from grasp.domain.project_profile import CONTROLLER, MODEL, MVC, OTHER, VIEW
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.workspace import Workspace, WorkspaceError


def write(root, files: dict[str, str]):
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return Workspace(root)


@pytest.fixture
def python_project(tmp_path):
    """Proyecto con carpeta src/ y una infracción: el modelo `factura` importa la vista."""
    return write(tmp_path / "py", {
        "src/app/__init__.py": "",
        "src/app/models/usuario.py": "class Usuario:\n    pass\n",
        "src/app/models/factura.py": "from app.views.pantalla import Pantalla\nclass Factura: ...\n",
        "src/app/controllers/usuario_controller.py": "from app.models.usuario import Usuario\nclass UsuarioController: ...\n",
        "src/app/views/pantalla.py": "from ..controllers import usuario_controller\nclass Pantalla: ...\n",
        "src/app/main.py": "from app.views import pantalla\ndef main(): ...\n",
    })


@pytest.fixture
def java_project(tmp_path):
    return write(tmp_path / "java", {
        "src/com/agenda/model/Contacto.java": "package com.agenda.model;\npublic class Contacto {}\n",
        "src/com/agenda/model/Repositorio.java": "package com.agenda.model;\nimport java.util.List;\n"
                                                 "public class Repositorio { List<Contacto> todos; }\n",
        "src/com/agenda/controller/AgendaController.java": "package com.agenda.controller;\n"
                                                           "import com.agenda.model.*;\npublic class AgendaController {}\n",
        "src/com/agenda/view/Ventana.java": "package com.agenda.view;\nimport com.agenda.controller.AgendaController;\n"
                                            "public class Ventana {}\n",
    })


def by_name(files):
    return {f.path.rsplit("/", 1)[-1]: f for f in files}


@pytest.mark.parametrize("path, layer", [
    ("src/app/models/usuario.py", MODEL), ("app/controllers/x.py", CONTROLLER), ("ui/ventana.py", VIEW),
    ("AgendaController.java", CONTROLLER), ("UsuarioView.py", VIEW), ("main.py", OTHER),
])
def test_detecta_la_capa(path, layer):
    assert MVC.classify(path, "") == layer


def test_python_clases_e_imports(python_project):
    files = by_name(analyze(read_sources(python_project, MVC), MVC))
    assert "__init__.py" not in files  # vacío: no aporta nada
    assert files["usuario.py"].classes == ["Usuario"]
    assert files["usuario_controller.py"].uses == {"src/app/models/usuario.py"}
    assert files["pantalla.py"].uses == {"src/app/controllers/usuario_controller.py"}  # import relativo
    assert files["main.py"].functions == ["main"] and files["main.py"].uses == {"src/app/views/pantalla.py"}


def test_java_imports_comodin_y_mismo_paquete(java_project):
    files = by_name(analyze(read_sources(java_project, MVC), MVC))
    assert files["AgendaController.java"].uses == {"src/com/agenda/model/Contacto.java",
                                                   "src/com/agenda/model/Repositorio.java"}
    assert files["Repositorio.java"].uses == {"src/com/agenda/model/Contacto.java"}  # mismo paquete, sin import
    assert files["Ventana.java"].uses == {"src/com/agenda/controller/AgendaController.java"}


def test_detecta_infracciones_mvc(python_project, java_project):
    violations = find_violations(analyze(read_sources(python_project, MVC), MVC), MVC)
    assert [(v.source.path, v.target.path) for v in violations] == [("src/app/models/factura.py", "src/app/views/pantalla.py")]
    assert "no debería depender de la Vista" in str(violations[0])
    assert find_violations(analyze(read_sources(java_project, MVC), MVC), MVC) == []


def test_render_map(python_project):
    files = analyze(read_sources(python_project, MVC), MVC)
    md = render_map("py", MVC, files, {f.path: "hace cosas" for f in files}, find_violations(files, MVC))
    assert md.startswith("<!-- Generado por Grasp.")
    assert "## Modelo" in md and "## Vista" in md and "```mermaid" in md
    assert "no permitido" in md and "linkStyle" in md and "**Incumple:**" in md


class FakeClient:
    model = "fake:7b"

    def __init__(self):
        self.calls = 0

    def stream_chat(self, messages):
        self.calls += 1
        yield "Gestiona algo importante."


def test_descripciones_se_reutilizan_si_el_archivo_no_cambia(java_project, tmp_path):
    client = FakeClient()
    describer = FileDescriber(client, tmp_path / "d.db")
    path = "src/com/agenda/model/Contacto.java"
    assert describer.describe(java_project, path) == "Gestiona algo importante."
    describer.describe(java_project, path)
    assert client.calls == 1
    (java_project.root / path).write_text("package com.agenda.model;\npublic class Contacto { String n; }\n")
    describer.describe(java_project, path)
    assert client.calls == 2


def test_no_sobrescribe_un_mapa_escrito_a_mano(java_project):
    (java_project.root / MAP_FILE).write_text("# Mi mapa\n", encoding="utf-8")
    with pytest.raises(WorkspaceError, match="escrito a mano"):
        write_map(java_project, "<!-- Generado por Grasp. -->")


def make_controller(project, tmp_path):
    client = FakeClient()
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192,
                                FileDescriber(client, tmp_path / "c.db"))
    controller.project.open_workspace(str(project.root))
    return controller, client


def test_sin_permiso_no_se_crea_el_mapa_automaticamente(java_project, tmp_path):
    controller, client = make_controller(java_project, tmp_path)
    assert controller.project.map_status() == "none"
    assert not controller.project.refresh_map_if_changed()
    assert controller.session.read_map() is None and client.calls == 0


def test_mapa_aprobado_se_actualiza_tras_cada_cambio(java_project, tmp_path):
    controller, client = make_controller(java_project, tmp_path)
    "".join(controller.project.generate_map())  # primera vez: el usuario lo aprueba
    assert controller.project.map_status() == "generated"
    assert not controller.project.refresh_map_if_changed()  # nada cambió

    new = java_project.root / "src/com/agenda/model/Grupo.java"
    new.write_text("package com.agenda.model;\npublic class Grupo {}\n", encoding="utf-8")
    calls = client.calls
    assert controller.project.refresh_map_if_changed()
    assert "Grupo.java" in controller.session.read_map()
    assert client.calls == calls + 1  # solo se describe el archivo nuevo

    new.unlink()
    assert controller.project.refresh_map_if_changed()
    assert "Grupo.java" not in controller.session.read_map()


def test_mapa_escrito_a_mano_nunca_se_toca(java_project, tmp_path):
    (java_project.root / MAP_FILE).write_text("# Mi mapa\n", encoding="utf-8")
    controller, _ = make_controller(java_project, tmp_path)
    assert controller.project.map_status() == "manual"
    (java_project.root / "src/com/agenda/model/Contacto.java").write_text("package com.agenda.model;\nclass Contacto {int x;}")
    assert not controller.project.refresh_map_if_changed()
    assert controller.session.read_map() == "# Mi mapa\n"


def test_generar_mapa_y_usarlo_como_contexto(java_project, tmp_path):
    client = FakeClient()
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192,
                                FileDescriber(client, tmp_path / "c.db"))
    controller.project.open_workspace(str(java_project.root))
    progress = "".join(controller.project.generate_map())
    assert "(4/4)" in progress
    assert "Contacto.java" in controller.session.read_map()

    received = []

    def capture(messages):
        received.extend(messages)
        yield "ok"

    client.stream_chat = capture
    "".join(controller.chat.send(controller.store.create().id, "¿Qué hace el controlador?"))
    assert received[1].role == "system" and "Mapa de arquitectura" in received[1].content
