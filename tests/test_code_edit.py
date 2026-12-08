import pytest

from grasp.app.services import build_services
from grasp.logic.reply_parser import parse_edits
from grasp.app.proposals import complete_paths, plan_changes
from grasp.effects.code_edit import apply_changes, undo_changes
from grasp.domain.file_change import FileEdit
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.workspace import Workspace, WorkspaceError

CUENTA = "class Cuenta:\n    def __init__(self):\n        self.saldo = 0\n\n    def ingresar(self, x):\n        self.saldo += x\n"
CUENTA_NUEVA = ("class Cuenta:\n    def __init__(self):\n        self._saldo = 0\n\n    def ingresar(self, cantidad):\n"
                "        if cantidad <= 0:\n            raise ValueError(\"La cantidad debe ser positiva\")\n"
                "        self._saldo += cantidad\n")

REPLY = f"""\
- Encapsulo `saldo` para que no se modifique desde fuera.
- Valido que el ingreso sea positivo.

archivo: cuenta.py
```python
{CUENTA_NUEVA}```

### `test_cuenta.py`
```python
from cuenta import Cuenta
```
"""


PLAN = "# Banco\n- [ ] Mejorar Cuenta\n"


@pytest.fixture
def ws(tmp_path):
    (tmp_path / "cuenta.py").write_text(CUENTA, encoding="utf-8")
    return Workspace(tmp_path)


def test_entiende_archivo_y_titulos_markdown():
    edits = parse_edits(REPLY)
    assert [e.path for e in edits] == ["cuenta.py", "test_cuenta.py"]
    assert edits[0].content == CUENTA_NUEVA


def test_no_confunde_titulos_normales_con_archivos():
    assert parse_edits("### Explicación\n```python\nx = 1\n```\n") == []


def test_planificar_no_escribe_nada(ws):
    changes, errors = plan_changes(ws, parse_edits(REPLY))
    assert errors == []
    assert (ws.root / "cuenta.py").read_text(encoding="utf-8") == CUENTA and not (ws.root / "test_cuenta.py").exists()
    cuenta, nuevo = changes
    assert "+        self._saldo = 0" in cuenta.diff() and "-        self.saldo = 0" in cuenta.diff()
    assert nuevo.old is None


def test_aplicar_y_deshacer(ws):
    changes, _ = plan_changes(ws, parse_edits(REPLY))
    apply_changes(ws, changes)
    assert (ws.root / "cuenta.py").read_text(encoding="utf-8") == CUENTA_NUEVA
    assert (ws.root / "test_cuenta.py").exists()
    undo_changes(ws, changes)
    assert (ws.root / "cuenta.py").read_text(encoding="utf-8") == CUENTA
    assert not (ws.root / "test_cuenta.py").exists()  # el archivo creado se borra


@pytest.mark.parametrize("abreviado", ["    # ... resto igual\n", "    # resto del código sin cambios\n", "    // ...\n"])
def test_rechaza_archivos_abreviados(ws, abreviado):
    changes, errors = plan_changes(ws, [FileEdit("cuenta.py", "class Cuenta:\n" + abreviado)])
    assert changes == [] and "omite partes" in errors[0]


def test_sin_cambios_reales_no_hay_propuesta(ws):
    assert plan_changes(ws, [FileEdit("cuenta.py", CUENTA)]) == ([], [])


def test_no_deja_editar_fuera_del_proyecto(ws):
    _, errors = plan_changes(ws, [FileEdit("../fuera.py", "x = 1\n")])
    assert "fuera del proyecto" in errors[0]


def test_si_el_archivo_cambio_despues_de_la_propuesta_no_aplica_nada(ws):
    changes, _ = plan_changes(ws, parse_edits(REPLY))
    (ws.root / "cuenta.py").write_text(CUENTA + "# editado a mano\n", encoding="utf-8")
    with pytest.raises(WorkspaceError, match="ha cambiado"):
        apply_changes(ws, changes)
    assert not (ws.root / "test_cuenta.py").exists()  # todo o nada


def test_no_deshace_si_se_edito_despues_de_aplicar(ws):
    changes, _ = plan_changes(ws, parse_edits(REPLY))
    apply_changes(ws, changes)
    (ws.root / "cuenta.py").write_text("trabajo nuevo\n", encoding="utf-8")
    with pytest.raises(WorkspaceError, match="modificado después"):
        undo_changes(ws, changes)
    assert (ws.root / "cuenta.py").read_text(encoding="utf-8") == "trabajo nuevo\n"


def test_respeta_los_saltos_de_linea_de_windows(tmp_path):
    (tmp_path / "a.py").write_bytes(b"x = 1\r\ny = 2\r\n")
    ws = Workspace(tmp_path)
    changes, _ = plan_changes(ws, [FileEdit("a.py", "x = 1\ny = 3\n")])
    apply_changes(ws, changes)
    assert (tmp_path / "a.py").read_bytes() == b"x = 1\r\ny = 3\r\n"


class FakeClient:
    model = "fake:7b"

    def __init__(self, reply):
        self.reply = reply
        self.received = []

    def stream_chat(self, messages):
        self.received = messages
        yield self.reply


def test_flujo_completo_en_el_controlador(ws, tmp_path):
    (ws.root / "REQUISITOS.md").write_text(PLAN, encoding="utf-8")  # crea test_cuenta.py: hace falta plan
    client = FakeClient(REPLY)
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    conv = controller.store.create()

    "".join(controller.chat.send(conv.id, "Mejora la clase Cuenta", ["cuenta.py"], edit=True))
    assert "MODO EDITAR" in [m for m in client.received if m.role == "system"][-1].content
    proposal = controller.proposals.get(conv.id)
    assert [c["path"] for c in proposal["changes"]] == ["cuenta.py", "test_cuenta.py"]
    assert (ws.root / "cuenta.py").read_text(encoding="utf-8") == CUENTA  # nada escrito todavía

    assert controller.proposals.apply(conv.id) == ["cuenta.py", "test_cuenta.py"]
    assert controller.proposals.get(conv.id) is None
    assert (ws.root / "cuenta.py").read_text(encoding="utf-8") == CUENTA_NUEVA

    controller.proposals.undo_last()
    assert (ws.root / "cuenta.py").read_text(encoding="utf-8") == CUENTA
    with pytest.raises(WorkspaceError, match="No hay cambios"):
        controller.proposals.undo_last()


def test_modo_tutor_no_propone_cambios(ws, tmp_path):
    controller = build_services(FakeClient(REPLY), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "Mejora la clase Cuenta", ["cuenta.py"]))
    assert controller.proposals.get(conv.id) is None


def test_editar_sin_carpeta_abierta(tmp_path):
    controller = build_services(FakeClient(REPLY), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    assert "abre la carpeta" in "".join(controller.chat.send(controller.store.create().id, "hola", edit=True))


def test_ruta_en_una_frase_con_linea_en_blanco():
    reply = "2. Contenido completo de `models/cuenta.py`:\n\n```py\nclass Cuenta: ...\n```\n"
    assert [e.path for e in parse_edits(reply)] == ["models/cuenta.py"]


def test_rechaza_propuestas_que_borrarian_medio_archivo(tmp_path):
    (tmp_path / "grande.py").write_text("".join(f"linea_{i} = {i}\n" for i in range(30)), encoding="utf-8")
    changes, errors = plan_changes(Workspace(tmp_path), [FileEdit("grande.py", "linea_0 = 0\n")])
    assert changes == [] and "más de la mitad" in errors[0]


@pytest.mark.parametrize("cabecera", ["### Archivo: models/cuenta.py", "**models/cuenta.py**", "models/cuenta.py",
                                      "archivo: `models/cuenta.py`", "#### `models/cuenta.py`:"])
def test_formas_de_indicar_el_archivo(cabecera):
    assert [e.path for e in parse_edits(cabecera + "\n```py\nx = 1\n```\n")] == ["models/cuenta.py"]


def test_un_solo_archivo_compartido_y_un_solo_bloque():
    reply = "**Afecta a:**\n- `models/cuenta.py`\n\n**Contenido completo:**\n```py\nclass Cuenta: ...\n```\n"
    assert [e.path for e in parse_edits(reply, "models/cuenta.py")] == ["models/cuenta.py"]
    dos_bloques = reply + "\nEjemplo:\n```py\nCuenta()\n```\n"
    edits = parse_edits(dos_bloques, "models/cuenta.py")  # el bloque bajo la ruta, no el ejemplo de después
    assert [(e.path, e.content) for e in edits] == [("models/cuenta.py", "class Cuenta: ...\n")]
    assert [e.path for e in parse_edits(reply)] == ["models/cuenta.py"]  # sin compartir: la ruta entre comillas


def test_bloque_sangrado_dentro_de_una_lista():
    reply = "2. **Contenido de `models/cuenta.py`:**\n   ```python\n   class Cuenta:\n       pass\n   ```\n"
    edits = parse_edits(reply)
    assert [e.path for e in edits] == ["models/cuenta.py"] and edits[0].content == "class Cuenta:\n    pass\n"


@pytest.mark.parametrize("path, warns", [
    ("doc_controlador.py", True), ("UsuarioView.java", True), ("cliente_modelo.py", True),
    ("controllers/doc_controlador.py", False), ("src/app/views/usuario_view.py", False),
    ("main.py", False), ("utils/fechas.py", False),
])
def test_aviso_si_un_archivo_nuevo_no_esta_en_la_carpeta_de_su_capa(path, warns):
    from grasp.domain.project_profile import MVC
    assert (MVC.misplaced(path) is not None) == warns


EDIT_REPLY = ("archivo: controllers/doc_controlador.py\n```python\nclass DocControlador:\n    pass\n```\n\n"
              "archivo: tests/test_doc.py\n```python\ndef test_doc():\n    assert True\n```\n")


def test_editar_escribe_codigo_con_plan(ws, tmp_path):
    (ws.root / "REQUISITOS.md").write_text(PLAN, encoding="utf-8")
    controller = build_services(FakeClient(EDIT_REPLY), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "Crea el controlador", edit=True))
    assert controller.proposals.get(conv.id)["errors"] == []
    assert sorted(controller.proposals.apply(conv.id)) == ["controllers/doc_controlador.py", "tests/test_doc.py"]


def test_con_lo_escribo_yo_editar_no_toca_el_codigo_pero_si_los_tests(ws, tmp_path):
    (ws.root / "REQUISITOS.md").write_text(PLAN, encoding="utf-8")
    controller = build_services(FakeClient(EDIT_REPLY), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "Crea el controlador", edit=True, write_myself=True))
    proposal = controller.proposals.get(conv.id)
    assert "`controllers/doc_controlador.py`" in proposal["errors"][0] and "«Revisar mi intento»" in proposal["errors"][0]
    assert controller.proposals.apply(conv.id) == ["tests/test_doc.py"]


def test_las_reglas_de_carpetas_llegan_al_modelo_en_modo_editar(ws, tmp_path):
    client = FakeClient("ok")
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    "".join(controller.chat.send(controller.store.create().id, "Crea el MVC", edit=True))
    assert any("controllers/" in m.content for m in client.received if m.role == "system")


def test_frase_con_varias_palabras_entre_comillas():
    reply = "Crea la clase `Contacto` en el archivo `models/contacto.py`:\n\n```python\nclass Contacto: ...\n```\n"
    assert [e.path for e in parse_edits(reply)] == ["models/contacto.py"]


FOLDERS = {"modelo": "models", "controlador": "controllers", "vista": "views",
           "model": "models", "controller": "controllers", "view": "views"}


def test_deduce_la_ruta_por_la_frase_y_la_clase():
    reply = ("El modelo representa un contacto.\n\n```python\nclass Contacto:\n    pass\n```\n\n"
             "El controlador comunica el modelo y la vista.\n\n```python\nclass AgendaController:\n    pass\n```\n\n"
             "El archivo principal arranca la aplicación.\n\n```python\nAgendaController().ejecutar()\n```\n")
    edits = parse_edits(reply, None, FOLDERS)
    assert [e.path for e in edits] == ["models/contacto.py", "controllers/agenda.py", "main.py"]
    assert all(e.guessed for e in edits)


def test_la_clase_manda_sobre_las_palabras_de_la_frase():
    reply = "2. **Controlador (AgendaController.py)**:\n   Usa el modelo y la vista.\n\n```python\nclass AgendaController:\n    pass\n```\n"
    assert [e.path for e in parse_edits(reply, None, FOLDERS)] == ["controllers/agenda.py"]


def test_java_conserva_el_nombre_de_la_clase():
    reply = "La vista muestra los datos.\n\n```java\npublic class ContactoView {}\n```\n"
    assert [e.path for e in parse_edits(reply, None, FOLDERS)] == ["views/ContactoView.java"]


def test_sin_capa_ni_ruta_no_se_inventa_nada():
    reply = "Un ejemplo de uso:\n\n```python\nclass Algo:\n    pass\n```\n"
    assert parse_edits(reply, None, FOLDERS) == []


def test_no_modifica_archivos_que_el_modelo_no_ha_visto(ws):
    edits = [FileEdit("cuenta.py", CUENTA_NUEVA), FileEdit("nuevo.py", "x = 1\n")]
    changes, errors = plan_changes(ws, edits, seen=[])
    assert [c.path for c in changes] == ["nuevo.py"]  # crear archivos nuevos sí
    assert "sin haberlo leído" in errors[0]
    changes, errors = plan_changes(ws, edits, seen=["cuenta.py"])
    assert errors == [] and len(changes) == 2


def test_en_modo_editar_sin_archivos_vistos_no_se_inventan_cambios(ws, tmp_path):
    reply = "archivo: cuenta.py\n```python\nclass Cuenta:\n    def __init__(self, inventado):\n        pass\n```\n"
    controller = build_services(FakeClient(reply), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "Cambia el constructor", edit=True))  # sin archivos marcados ni selector
    proposal = controller.proposals.get(conv.id)
    assert proposal["changes"] == [] and "sin haberlo leído" in proposal["errors"][0]


def test_no_crea_un_duplicado_de_un_archivo_que_existe_en_otra_carpeta(tmp_path):
    (tmp_path / "src" / "app" / "controllers").mkdir(parents=True)
    (tmp_path / "src" / "app" / "controllers" / "chat.py").write_text("class Chat: ...\n", encoding="utf-8")
    changes, errors = plan_changes(Workspace(tmp_path), [FileEdit("controllers/chat.py", "class Chat:\n    pass\n")], seen=[])
    assert changes == [] and "src/app/controllers/chat.py" in errors[0]


def test_ruta_en_la_explicacion_que_que_revisar_encima_del_codigo():
    reply = ("- Qué: `models/biblioteca.py`, método `prestar`.\n- Por qué: validar.\n- Qué revisar: lanza ValueError.\n\n"
             "```python\nclass Biblioteca:\n    def prestar(self): ...\n```\n")
    assert [e.path for e in parse_edits(reply, known_paths=["models/biblioteca.py"])] == ["models/biblioteca.py"]
    assert [e.path for e in parse_edits(reply)] == ["models/biblioteca.py"]  # entre comillas: vale aunque sea nuevo
    assert parse_edits(reply.replace("`models/biblioteca.py`", "models/biblioteca.py")) == []  # suelta y nueva: no


def test_python_no_repite_la_capa_en_el_nombre():
    reply = "La vista muestra los datos.\n\n```python\nclass ContactoView:\n    pass\n```\n"
    assert [e.path for e in parse_edits(reply, None, FOLDERS)] == ["views/contacto.py"]


@pytest.mark.parametrize("path, warns", [
    ("views/contacto-view.py", True), ("views/ContactoView.py", True), ("views/contacto_view.py", True),
    ("views/contacto.py", False), ("main.py", False), ("tests/test_contacto.py", False),
    ("views/ContactoView.java", False), ("views/contacto_view.java", True), ("Assets/Scripts/Player.cs", False),
])
def test_nombres_segun_el_lenguaje(path, warns):
    from grasp.logic.naming import naming_problem
    assert (naming_problem(path) is not None) == warns


def test_borrar_un_archivo_que_sobra_y_deshacer(ws):
    (ws.root / "viejo.py").write_text("x = 1\n", encoding="utf-8")
    edits = parse_edits("- Sobra porque lo sustituye `cuenta.py`.\n\nborrar: viejo.py\n")
    assert [(e.path, e.content) for e in edits] == [("viejo.py", None)]
    changes, errors = plan_changes(ws, edits, seen=[])  # borrar no exige haberlo leído
    assert errors == [] and "-x = 1" in changes[0].diff()
    apply_changes(ws, changes)
    assert not (ws.root / "viejo.py").exists()
    undo_changes(ws, changes)
    assert (ws.root / "viejo.py").read_text(encoding="utf-8") == "x = 1\n"


def test_no_borra_lo_que_no_existe(ws):
    changes, errors = plan_changes(ws, [FileEdit("nada.py", None)])
    assert changes == [] and "no existe" in errors[0]


def test_sin_requisitos_el_modo_editar_pide_el_plan_primero(ws, tmp_path):
    client = FakeClient("ok")
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    "".join(controller.chat.send(controller.store.create().id, "Crea una agenda", edit=True))
    assert "aún no tiene plan" in [m for m in client.received if m.role == "system"][-1].content

    (ws.root / "REQUISITOS.md").write_text("# Agenda\nGuardar contactos.\n- [ ] Clase Contacto\n", encoding="utf-8")
    "".join(controller.chat.send(controller.store.create().id, "Crea una agenda", edit=True))
    system = [m.content for m in client.received if m.role == "system"]
    assert "aún no tiene plan" not in system[-1] and any("Guardar contactos." in s for s in system)


def test_sin_plan_no_se_crea_codigo_nuevo_pero_si_el_plan(ws, tmp_path):
    reply = ("archivo: REQUISITOS.md\n```markdown\n# Agenda\n- [ ] Clase Contacto\n```\n\n"
             "archivo: models/contacto.py\n```python\nclass Contacto:\n    pass\n```\n")
    controller = build_services(FakeClient(reply), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "Crea una agenda", edit=True))
    proposal = controller.proposals.get(conv.id)
    assert [c["path"] for c in proposal["changes"]] == ["REQUISITOS.md"]
    assert "models/contacto.py" in proposal["errors"][0]


def test_arreglar_un_archivo_existente_no_necesita_plan(ws, tmp_path):
    controller = build_services(FakeClient(REPLY), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "Mejora la clase Cuenta", ["cuenta.py"], edit=True))
    assert "cuenta.py" in [c["path"] for c in controller.proposals.get(conv.id)["changes"]]


def test_ruta_dentro_del_bloque_manda_sobre_el_archivo_compartido():
    reply = "Crea la vista en `views/contacto.py`:\n\n```python\n# archivo: views/contacto.py\nclass ContactoView:\n    pass\n```\n"
    edits = parse_edits(reply, "models/contacto.py", known_paths=["models/contacto.py"])
    assert [(e.path, e.content) for e in edits] == [("views/contacto.py", "class ContactoView:\n    pass\n")]


def test_borrar_con_la_ruta_en_la_linea_anterior():
    assert [(e.path, e.content) for e in parse_edits("archivo: models/viejo.py\nborrar: ruta\n")] == [("models/viejo.py", None)]


def test_requisitos_escritos_en_el_chat_se_proponen_como_archivo(ws, tmp_path):
    reply = ("**Objetivo:** guardar contactos.\n**Usuarios:** una persona.\n**Requisitos funcionales:** añadir.\n"
             "**Casos de uso:** añadir contacto.\n\n```python\nclass Contacto: ...\n```\n")
    controller = build_services(FakeClient(reply), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "Crea una agenda", edit=True))
    proposal = controller.proposals.get(conv.id)
    assert [c["path"] for c in proposal["changes"]] == ["REQUISITOS.md"]
    assert "class Contacto" not in proposal["changes"][0]["diff"]  # el código no va al documento
    assert any("Ruta deducida" in w for w in proposal["warnings"])


def test_ruta_con_espacio_delante():
    reply = " archivo: views/contacto.py\n```python\nclass ContactoView:\n    pass\n```\n"
    assert [e.path for e in parse_edits(reply, "models/contacto.py")] == ["views/contacto.py"]


def test_el_archivo_compartido_deducido_se_marca():
    assert parse_edits("Así:\n```py\nx = 1\n```\n", "models/cuenta.py")[0].guessed


@pytest.mark.parametrize("before", [
    "Vamos a crear esta clase en el archivo `views/contacto.py`.\n\n¿Qué opinas de este código?\n\n",
    "1. **archivo: views/contacto.py**\n",
])
def test_ruta_nueva_cerca_del_bloque_gana_al_archivo_compartido(before):
    reply = before + "```python\nclass ContactoView:\n    pass\n```\n"
    edits = parse_edits(reply, "models/contacto.py", known_paths=["models/contacto.py"])
    assert [e.path for e in edits] == ["views/contacto.py"]


def test_preguntar_en_tutor_no_descarta_la_propuesta_y_hay_pregunta_de_comprension(ws, tmp_path):
    client = FakeClient(REPLY)
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(ws.root))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "Mejora la clase Cuenta", ["cuenta.py"], edit=True))
    "".join(controller.chat.send(conv.id, "Explícame esto: self._saldo"))  # «Explícame esto» va en modo Tutor
    assert controller.proposals.get(conv.id) is not None

    client.reply = "¿Por qué conviene que _saldo no se cambie desde fuera?"
    assert controller.proposals.quiz(conv.id, controller.chat.context_tokens) == client.reply
    assert "_saldo" in client.received[-1].content and client.received[0].role == "system"  # el modelo ve el diff


def test_sin_propuesta_no_hay_pregunta(tmp_path):
    controller = build_services(FakeClient("x"), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    with pytest.raises(WorkspaceError):
        controller.proposals.quiz(controller.store.create().id, 8192)


def test_ruta_sin_la_carpeta_de_arriba_se_completa_si_el_modelo_leyo_el_archivo(tmp_path):
    (tmp_path / "agenda" / "models").mkdir(parents=True)
    (tmp_path / "agenda" / "models" / "contacto.py").write_text(CUENTA, encoding="utf-8")
    ws = Workspace(tmp_path)
    edits = complete_paths(ws, [FileEdit("models/contacto.py", CUENTA_NUEVA)], seen=["agenda/models/contacto.py"])
    assert edits[0].path == "agenda/models/contacto.py" and edits[0].guessed
    changes, errors = plan_changes(ws, edits, seen=["agenda/models/contacto.py"])
    assert errors == [] and changes[0].old == CUENTA


def test_ruta_sin_la_carpeta_de_arriba_no_se_completa_si_no_lo_leyo_o_hay_dos(tmp_path):
    for top in ("agenda", "otra"):
        (tmp_path / top / "models").mkdir(parents=True)
        (tmp_path / top / "models" / "contacto.py").write_text(CUENTA, encoding="utf-8")
    ws = Workspace(tmp_path)
    no_leido = complete_paths(ws, [FileEdit("models/contacto.py", CUENTA_NUEVA)], seen=[])
    dos = complete_paths(ws, [FileEdit("models/contacto.py", CUENTA_NUEVA)],
                         seen=["agenda/models/contacto.py", "otra/models/contacto.py"])
    assert no_leido[0].path == dos[0].path == "models/contacto.py"
    _, errors = plan_changes(ws, dos, seen=[])
    assert "no existe, pero sí" in errors[0]
