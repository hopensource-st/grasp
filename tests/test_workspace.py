import pytest

from grasp.app.services import build_services
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.workspace import MAX_FILE_BYTES, Workspace, WorkspaceError


@pytest.fixture
def project(tmp_path):
    """Un proyecto pequeño con código, una carpeta ignorada y un secreto fuera del proyecto."""
    root = tmp_path / "proyecto"
    (root / "src" / "modelo").mkdir(parents=True)
    (root / "src" / "modelo" / "usuario.py").write_text("class Usuario:\n    pass\n", encoding="utf-8")
    (root / "Main.java").write_text("public class Main {}", encoding="utf-8")
    (root / ".venv" / "lib").mkdir(parents=True)
    (root / ".venv" / "lib" / "paquete.py").write_text("x = 1", encoding="utf-8")
    (root / "node_modules").mkdir()
    (root / "node_modules" / "lib.js").write_text("x", encoding="utf-8")
    (root / "imagen.bin").write_bytes(b"\xff\xfe\x00\x81")
    (root / "enorme.txt").write_text("a" * (MAX_FILE_BYTES + 1), encoding="utf-8")
    (tmp_path / "secreto.txt").write_text("contraseña", encoding="utf-8")
    return root


def test_lista_archivos_sin_carpetas_ignoradas_ni_enormes(project):
    files = Workspace(project).list_files()
    assert "src/modelo/usuario.py" in files and "Main.java" in files
    assert not any(f.startswith((".venv", "node_modules")) for f in files)
    assert "enorme.txt" not in files


def test_lee_archivos_de_texto(project):
    assert Workspace(project).read("src/modelo/usuario.py").startswith("class Usuario")


@pytest.mark.parametrize("ruta", ["../secreto.txt", "src/../../secreto.txt"])
def test_no_deja_salir_de_la_carpeta(project, ruta):
    with pytest.raises(WorkspaceError, match="fuera del proyecto"):
        Workspace(project).read(ruta)


def test_no_deja_leer_rutas_absolutas(project, tmp_path):
    with pytest.raises(WorkspaceError, match="fuera del proyecto"):
        Workspace(project).read(str(tmp_path / "secreto.txt"))


def test_rechaza_binarios_inexistentes_y_enormes(project):
    ws = Workspace(project)
    for ruta, mensaje in [("imagen.bin", "texto"), ("no_existe.py", "No existe"), ("enorme.txt", "grande")]:
        with pytest.raises(WorkspaceError, match=mensaje):
            ws.read(ruta)


def test_carpeta_inexistente(tmp_path):
    with pytest.raises(WorkspaceError):
        Workspace(tmp_path / "no_existe")


class FakeClient:
    model = "fake:7b"

    def __init__(self):
        self.received = None

    def stream_chat(self, messages):
        self.received = messages
        yield "vale"


def make_controller(tmp_path, context_tokens=8192):
    client = FakeClient()
    controller = build_services(client, ConversationStore(tmp_path / "t.db", "tutor"), context_tokens)
    return controller, client


def test_el_modelo_recibe_el_contenido_de_los_archivos(project, tmp_path):
    controller, client = make_controller(tmp_path)
    controller.project.open_workspace(str(project))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "¿Esto respeta MVC?", ["src/modelo/usuario.py"]))
    files_msg = client.received[1]
    assert files_msg.role == "system" and "class Usuario" in files_msg.content and "src/modelo/usuario.py" in files_msg.content
    # en el historial solo se guarda la pregunta, no el contenido del archivo
    assert controller.store.get(conv.id).messages[0].content == "¿Esto respeta MVC?"


def test_archivo_fuera_del_proyecto_no_llega_al_modelo(project, tmp_path):
    controller, client = make_controller(tmp_path)
    controller.project.open_workspace(str(project))
    conv = controller.store.create()
    out = "".join(controller.chat.send(conv.id, "lee esto", ["../secreto.txt"]))
    assert "fuera del proyecto" in out
    assert client.received is None and controller.store.get(conv.id).messages == []


def test_archivos_sin_carpeta_abierta(tmp_path):
    controller, client = make_controller(tmp_path)
    out = "".join(controller.chat.send(controller.store.create().id, "hola", ["a.py"]))
    assert "No hay ninguna carpeta" in out and client.received is None


def test_archivos_demasiado_grandes_para_el_contexto(project, tmp_path):
    controller, client = make_controller(tmp_path, context_tokens=100)
    controller.project.open_workspace(str(project))
    out = "".join(controller.chat.send(controller.store.create().id, "hola", ["src/modelo/usuario.py", "Main.java"]))
    assert "demasiado grandes" in out and client.received is None
