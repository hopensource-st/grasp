import pytest

from grasp.app.services import build_services
from grasp.effects.conversation_store import ConversationStore
from grasp.app.file_selector import FileSelector, match_paths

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
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), context_tokens,
                                selector=FileSelector(client))
    controller.project.open_workspace(str(project))
    return controller


def test_elige_lee_y_avisa_de_los_archivos(project, tmp_path):
    client = ScriptedClient("models/cuenta.py", "La clase Cuenta guarda el saldo.")
    controller = make(project, tmp_path, client)
    conv = controller.store.create()
    out = "".join(controller.chat.send(conv.id, "¿Qué guarda Cuenta?", auto_files=True))
    assert out.startswith("*Archivos consultados: `models/cuenta.py`*")
    answer_context = client.calls[1]
    assert any("class Cuenta" in m.content for m in answer_context)
    assert not any("class Cliente" in m.content for m in answer_context)
    # en el historial se guarda la respuesta, no el aviso
    assert controller.store.get(conv.id).messages[-1].content == "La clase Cuenta guarda el saldo."


def test_pregunta_general_no_lee_archivos(project, tmp_path):
    client = ScriptedClient("ninguno", "La encapsulación oculta los datos.")
    controller = make(project, tmp_path, client)
    out = "".join(controller.chat.send(controller.store.create().id, "¿Qué es la encapsulación?", auto_files=True))
    assert "Archivos consultados" not in out
    assert not any("class " in m.content for m in client.calls[1])


def test_si_el_usuario_marca_archivos_no_se_elige_nada(project, tmp_path):
    client = ScriptedClient("Respuesta.")
    controller = make(project, tmp_path, client)
    "".join(controller.chat.send(controller.store.create().id, "Revisa esto", ["models/cliente.py"], auto_files=True))
    assert len(client.calls) == 1  # sin consulta de elección


def test_sin_auto_files_no_se_elige_nada(project, tmp_path):
    client = ScriptedClient("Respuesta.")
    controller = make(project, tmp_path, client)
    "".join(controller.chat.send(controller.store.create().id, "¿Qué guarda Cuenta?"))
    assert len(client.calls) == 1


def test_solo_entran_los_que_caben_en_la_memoria(project, tmp_path):
    (project / "models" / "cliente.py").write_text("x = 1\n" * 2000, encoding="utf-8")  # enorme
    client = ScriptedClient("models/cliente.py\nmodels/cuenta.py", "ok")
    controller = make(project, tmp_path, client, context_tokens=2500)  # cuenta.py cabe; cliente.py (~3000) no
    out = "".join(controller.chat.send(controller.store.create().id, "¿Qué hay?", auto_files=True))
    consulted, warning = out.split("\n\n")[:2]
    assert "`models/cuenta.py`" in consulted and "cliente.py" not in consulted
    assert "No caben" in warning and "`models/cliente.py`" in warning  # se avisa, no se descarta en silencio
    assert not any("x = 1" in m.content for m in client.calls[1])     # y no se envía al modelo


def test_la_eleccion_tiene_en_cuenta_la_pregunta_anterior(project, tmp_path):
    client = ScriptedClient("models/cuenta.py", "Guarda el saldo.", "models/cuenta.py", "Hecho.")
    controller = make(project, tmp_path, client)
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "¿Qué hace Cuenta?", auto_files=True))
    "".join(controller.chat.send(conv.id, "Y ahora añade un método retirar", auto_files=True))
    selection_request = client.calls[2][1].content
    assert "¿Qué hace Cuenta?" in selection_request and "retirar" in selection_request


SUMMARY = """\
- `models/cuenta.py`: Guarda el saldo y valida ingresos y retiradas.
- `models/cliente.py`: Datos personales del cliente.
- `controllers/banco_controller.py`: Coordina transferencias entre cuentas.
"""


def test_palabras_en_comun_con_la_linea_del_mapa():
    from grasp.app.file_selector import keyword_match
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


def test_reparto_de_memoria():
    from grasp.domain.conversation import MemoryPlan
    tutor = MemoryPlan(16384, fixed_tokens=1500)
    assert tutor.reply_tokens(4000) == 4096                  # un cuarto para responder
    edit = MemoryPlan(16384, fixed_tokens=1500, edit=True)
    assert edit.reply_tokens(4000) == 4512                   # reescribe el archivo: al menos lo mismo
    assert tutor.fits(4000) and edit.fits(4000)              # Fabula: archivo de ~3800 + mapa caben con 16k
    assert not MemoryPlan(8192, fixed_tokens=1500, edit=True).fits(4000)  # con 8k no cabía
    limit = edit.max_files_tokens()
    assert edit.fits(limit) and not edit.fits(limit + 1)


def test_en_modo_editar_ninguno_no_impide_buscar_por_palabras():
    client = ScriptedClient("ninguno", "ninguno")
    sel = FileSelector(client)
    assert sel.select("Valida las retiradas del saldo", SUMMARY, PATHS) == []
    assert sel.select("Valida las retiradas del saldo", SUMMARY, PATHS, about_project=True) == ["models/cuenta.py"]


def test_camelcase_coincide_con_guion_bajo():
    from grasp.app.file_selector import keyword_match
    summary = "- `src/fabula/controllers/chat_controller.py`: Coordina la vista con los modelos.\n- `src/fabula/models/story.py`: Guarda historias."
    paths = ["src/fabula/controllers/chat_controller.py", "src/fabula/models/story.py"]
    assert keyword_match("Añade type hints a los métodos de ChatController", summary, paths) == paths[0]


def test_sin_mapa_el_selector_ve_clases_y_metodos(project, tmp_path):
    client = ScriptedClient("models/cuenta.py", "ok")
    controller = make(project, tmp_path, client)
    "".join(controller.chat.send(controller.store.create().id, "¿Qué guarda Cuenta?", auto_files=True))
    selection_prompt = client.calls[0][1].content
    assert "- `models/cuenta.py`: Cuenta" in selection_prompt and "- `models/cliente.py`: Cliente" in selection_prompt
