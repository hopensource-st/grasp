import pytest

from grasp.controllers.chat_controller import ChatController
from grasp.models.conversation_store import ConversationStore
from grasp.models.file_selector import FileSelector, match_paths

PATHS = ["models/cuenta.py", "models/cliente.py", "views/cuenta.py", "controllers/banco_controller.py"]


@pytest.mark.parametrize("reply, expected", [
    ("controllers/banco_controller.py\nmodels/cuenta.py", ["controllers/banco_controller.py", "models/cuenta.py"]),
    ("- `models/cliente.py`", ["models/cliente.py"]),
    ("banco_controller.py", ["controllers/banco_controller.py"]),  # solo el nombre, si no hay dos iguales
    ("cuenta.py", []),                                               # ambiguo: models/ o views/
    ("models/inventado.py\nninguno", []),                            # lo inventado se descarta
    ("ninguno", []),
])
def test_solo_rutas_que_existen(reply, expected):
    assert match_paths(reply, PATHS) == expected


class ScriptedClient:
    """Responde por turnos: la primera llamada es la elección de archivos, la segunda la respuesta."""
    model = "fake:7b"

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def stream_chat(self, messages):
        self.calls.append(messages)
        yield self.replies.pop(0)


def test_maximo_de_archivos():
    client = ScriptedClient("\n".join(PATHS))
    assert len(FileSelector(client, max_files=2).select("¿?", "resumen", PATHS)) == 2


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "banco"
    (root / "models").mkdir(parents=True)
    (root / "models" / "cuenta.py").write_text("class Cuenta:\n    saldo = 0\n", encoding="utf-8")
    (root / "models" / "cliente.py").write_text("class Cliente:\n    pass\n", encoding="utf-8")
    return root


def make(project, tmp_path, client, context_tokens=8192):
    controller = ChatController(client, ConversationStore(tmp_path / "c.db", "tutor"), context_tokens,
                                selector=FileSelector(client))
    controller.open_workspace(str(project))
    return controller


def test_elige_lee_y_avisa_de_los_archivos(project, tmp_path):
    client = ScriptedClient("models/cuenta.py", "La clase Cuenta guarda el saldo.")
    controller = make(project, tmp_path, client)
    conv = controller.create()
    out = "".join(controller.send(conv.id, "¿Qué guarda Cuenta?", auto_files=True))
    assert out.startswith("*Archivos consultados: `models/cuenta.py`*")
    answer_context = client.calls[1]
    assert any("class Cuenta" in m.content for m in answer_context)
    assert not any("class Cliente" in m.content for m in answer_context)
    # en el historial se guarda la respuesta, no el aviso
    assert controller.get(conv.id).messages[-1].content == "La clase Cuenta guarda el saldo."


def test_pregunta_general_no_lee_archivos(project, tmp_path):
    client = ScriptedClient("ninguno", "La encapsulación oculta los datos.")
    controller = make(project, tmp_path, client)
    out = "".join(controller.send(controller.create().id, "¿Qué es la encapsulación?", auto_files=True))
    assert "Archivos consultados" not in out
    assert not any("class " in m.content for m in client.calls[1])


def test_si_el_usuario_marca_archivos_no_se_elige_nada(project, tmp_path):
    client = ScriptedClient("Respuesta.")
    controller = make(project, tmp_path, client)
    "".join(controller.send(controller.create().id, "Revisa esto", ["models/cliente.py"], auto_files=True))
    assert len(client.calls) == 1  # sin consulta de elección


def test_sin_auto_files_no_se_elige_nada(project, tmp_path):
    client = ScriptedClient("Respuesta.")
    controller = make(project, tmp_path, client)
    "".join(controller.send(controller.create().id, "¿Qué guarda Cuenta?"))
    assert len(client.calls) == 1


def test_solo_entran_los_que_caben_en_la_memoria(project, tmp_path):
    (project / "models" / "cliente.py").write_text("x = 1\n" * 2000, encoding="utf-8")  # enorme
    client = ScriptedClient("models/cliente.py\nmodels/cuenta.py", "ok")
    controller = make(project, tmp_path, client, context_tokens=2000)
    out = "".join(controller.send(controller.create().id, "¿Qué hay?", auto_files=True))
    assert "`models/cuenta.py`" in out and "cliente.py" not in out


def test_la_eleccion_tiene_en_cuenta_la_pregunta_anterior(project, tmp_path):
    client = ScriptedClient("models/cuenta.py", "Guarda el saldo.", "models/cuenta.py", "Hecho.")
    controller = make(project, tmp_path, client)
    conv = controller.create()
    "".join(controller.send(conv.id, "¿Qué hace Cuenta?", auto_files=True))
    "".join(controller.send(conv.id, "Y ahora añade un método retirar", auto_files=True))
    selection_request = client.calls[2][1].content
    assert "¿Qué hace Cuenta?" in selection_request and "retirar" in selection_request


SUMMARY = """\
- `models/cuenta.py`: Guarda el saldo y valida ingresos y retiradas.
- `models/cliente.py`: Datos personales del cliente.
- `controllers/banco_controller.py`: Coordina transferencias entre cuentas.
"""


def test_palabras_en_comun_con_la_linea_del_mapa():
    from grasp.models.file_selector import keyword_match
    assert keyword_match("¿Dónde se validan las retiradas del saldo?", SUMMARY, PATHS) == "models/cuenta.py"
    assert keyword_match("¿Cómo funcionan las transferencias?", SUMMARY, PATHS) is None  # 1 palabra no basta
    assert keyword_match("¿Qué es la herencia?", SUMMARY, PATHS) is None


def test_el_refuerzo_por_palabras_se_suma_a_lo_que_elige_el_modelo():
    client = ScriptedClient("models/cliente.py")
    chosen = FileSelector(client).select("¿Dónde se validan las retiradas del saldo?", SUMMARY, PATHS)
    assert chosen == ["models/cliente.py", "models/cuenta.py"]


def test_si_el_modelo_dice_ninguno_no_se_fuerza_nada():
    client = ScriptedClient("ninguno")
    assert FileSelector(client).select("¿Qué es validar el saldo y las retiradas?", SUMMARY, PATHS) == []
