import pytest

from grasp.controllers.chat_controller import ChatController
from grasp.models.conversation_store import ConversationStore
from grasp.models.workspace import WorkspaceError
from grasp.models.study_plan import DESIGN_PHASE, REQUIREMENTS_PHASE, current_index, mark_done, parse_steps, phase_note

PLAN = "# Agenda\n\n## Plan de implementación\n- [x] Clase Contacto\n- [ ] Guardar en SQLite\n* [ ] Vista de consola\n"


def test_lee_los_pasos_y_el_actual():
    steps = parse_steps(PLAN)
    assert [(s.text, s.done) for s in steps] == [("Clase Contacto", True), ("Guardar en SQLite", False),
                                                 ("Vista de consola", False)]
    assert current_index(steps) == 1
    assert "PASO ACTUAL (2 de 3): Guardar en SQLite" in phase_note(PLAN)


def test_marcar_solo_toca_esa_casilla():
    assert mark_done(PLAN, 1) == PLAN.replace("- [ ] Guardar", "- [x] Guardar")


def test_sin_plan_o_terminado():
    assert phase_note(None) == REQUIREMENTS_PHASE  # sin REQUISITOS.md
    assert phase_note("# Agenda\n") == DESIGN_PHASE  # con requisitos pero sin pasos
    assert current_index(parse_steps("- [x] a\n- [X] b\n")) is None


class FakeClient:
    model = "fake:7b"

    def __init__(self):
        self.received = []

    def stream_chat(self, messages):
        self.received = messages
        yield "Bien la validación; revisa la línea 3."


def _controller(tmp_path, plan=PLAN):
    project = tmp_path / "proyecto"
    project.mkdir()
    (project / "REQUISITOS.md").write_text(plan, encoding="utf-8")
    (project / "contacto.py").write_text("class Contacto:\n    pass\n", encoding="utf-8")
    client = FakeClient()
    controller = ChatController(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.open_workspace(str(project))
    return controller, client, project


def test_el_tutor_sabe_en_que_paso_esta(tmp_path):
    controller, client, _ = _controller(tmp_path)
    "".join(controller.send(controller.create().id, "¿Qué hago ahora?"))
    assert any("PASO ACTUAL (2 de 3)" in m.content for m in client.received if m.role == "system")


def test_paso_hecho_marca_la_casilla_y_avanza(tmp_path):
    controller, _, project = _controller(tmp_path)
    assert controller.progress()["current"] == 1
    assert controller.complete_step()["current"] == 2
    assert "- [x] Guardar en SQLite" in (project / "REQUISITOS.md").read_text(encoding="utf-8")


def test_revisar_sin_cambios_no_llama_al_modelo(tmp_path):
    controller, client, _ = _controller(tmp_path)
    reply = "".join(controller.send(controller.create().id, "Revisa", review=True))
    assert "No veo cambios" in reply and client.received == []


def test_revisar_envia_solo_lo_escrito_desde_el_paso(tmp_path):
    controller, client, project = _controller(tmp_path)
    (project / "contacto.py").write_text("class Contacto:\n    def __init__(self, nombre):\n        self.nombre = nombre\n",
                                         encoding="utf-8")
    conv = controller.create()
    "".join(controller.send(conv.id, "Revisa mi clase", ["contacto.py"], review=True))
    system = [m.content for m in client.received if m.role == "system"]
    assert "MODO REVISAR" in system[-1]  # las instrucciones, lo último
    assert any("+        self.nombre = nombre" in s for s in system)
    assert controller.get_proposal(conv.id) is None  # revisar nunca propone cambios

    controller.complete_step()  # paso nuevo: lo anterior ya no se revisa
    assert "No veo cambios" in "".join(controller.send(conv.id, "Revisa", review=True))


SDD_PLAN = ("- [x] Clase Contacto\n"
            "- [ ] Validar el email\n"
            "  - Comprueba: dado un email sin @, cuando creo un Contacto, entonces lanza ValueError\n"
            "  * comprueba: dado un email válido, entonces se guarda\n"
            "- [ ] Guardar en SQLite\n")


def test_lee_los_criterios_de_cada_paso():
    steps = parse_steps(SDD_PLAN)
    assert steps[0].criteria == () and steps[2].criteria == ()
    assert steps[1].criteria == ("dado un email sin @, cuando creo un Contacto, entonces lanza ValueError",
                                 "dado un email válido, entonces se guarda")
    note = phase_note(SDD_PLAN)
    assert "lanza ValueError" in note and "«Comprobar»" in note


def _sdd_project(tmp_path, monkeypatch, test_code):
    import sys
    monkeypatch.setattr("grasp.models.test_runner.find_python", lambda root: sys.executable)
    controller, _, project = _controller(tmp_path, SDD_PLAN)
    if test_code:
        (project / "test_contacto.py").write_text(test_code, encoding="utf-8")
    return controller, project


def test_paso_hecho_bloquea_con_tests_en_rojo(tmp_path, monkeypatch):
    controller, project = _sdd_project(tmp_path, monkeypatch, "def test_email():\n    assert 1 == 2\n")
    result = controller.run_checks()
    assert result.status == "rojo" and 'test_contacto.py", line 2' in result.output  # traza que error_trace entiende
    with pytest.raises(WorkspaceError, match="no pasan"):
        controller.complete_step()
    assert "- [ ] Validar" in (project / "REQUISITOS.md").read_text(encoding="utf-8")
    assert not (project / ".pytest_cache").exists()


def test_paso_hecho_bloquea_sin_tests_y_avanza_en_verde(tmp_path, monkeypatch):
    controller, project = _sdd_project(tmp_path, monkeypatch, None)
    with pytest.raises(WorkspaceError, match="no tiene tests"):
        controller.complete_step()
    (project / "test_contacto.py").write_text("def test_email():\n    assert True\n", encoding="utf-8")
    assert controller.run_checks().status == "verde"
    assert controller.complete_step()["current"] == 2


def test_la_foto_del_paso_sobrevive_a_cerrar_grasp(tmp_path):
    controller, _, project = _controller(tmp_path)
    controller.snapshots_dir = tmp_path / "fotos"
    controller.open_workspace(str(project))  # primera vez: hace la foto y la guarda
    (project / "contacto.py").write_text("class Contacto:\n    nombre = ''\n", encoding="utf-8")
    reopened = ChatController(FakeClient(), ConversationStore(tmp_path / "c.db", "tutor"), 8192,
                              snapshots_dir=tmp_path / "fotos")
    reopened.open_workspace(str(project))
    assert reopened.baseline["contacto.py"] == "class Contacto:\n    pass\n"  # la foto de antes, no la de ahora


def test_paso_de_explorar_sin_tests():
    plan = "- [x] Clase Contacto\n- [ ] Explorar: probar sqlite3 en la consola\n- [ ] Guardar en SQLite\n"
    note = phase_note(plan)
    assert "EXPLORACIÓN" in note and "Comprobar" not in note
    con_criterios = plan.replace("consola\n", "consola\n  - Comprueba: se crea la tabla\n")
    assert "EXPLORACIÓN" not in phase_note(con_criterios)  # si lleva criterios, es un paso normal
