from grasp.controllers.chat_controller import ChatController
from grasp.models.conversation_store import ConversationStore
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
