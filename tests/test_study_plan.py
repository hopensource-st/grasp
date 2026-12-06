import pytest

from grasp.app.services import build_services
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.workspace import WorkspaceError
from grasp.logic.study_plan import (CLASSES, FUNCTIONAL, GOAL, PLAN_STAGE, PSEUDOCODE, SECURITY, STACK, USE_CASES,
                                     XML_RESOURCES,
                                     current_index, current_stage, edit_note, mark_done, parse_steps, phase_note)

PLAN = "# Agenda\n\n## Plan de implementación\n- [x] Clase Contacto\n- [ ] Guardar en SQLite\n* [ ] Vista de consola\n"


def test_lee_los_pasos_y_el_actual():
    steps = parse_steps(PLAN)
    assert [(s.text, s.done) for s in steps] == [("Clase Contacto", True), ("Guardar en SQLite", False),
                                                 ("Vista de consola", False)]
    assert current_index(steps) == 1
    assert "PASO ACTUAL (2 de 3): Guardar en SQLite" in phase_note(PLAN)


def test_marcar_solo_toca_esa_casilla():
    assert mark_done(PLAN, 1) == PLAN.replace("- [ ] Guardar", "- [x] Guardar")


REQS = "# Agenda\n## Objetivo\nx\n## Usuarios\nx\n## Requisitos funcionales\nx\n## Casos de uso\nx\n## Seguridad\nx\n"


def test_sin_plan_o_terminado():
    assert "FASE ACTUAL: REQUISITOS, parte 1 de 4: OBJETIVO" in phase_note(None)  # sin REQUISITOS.md
    assert "FASE ACTUAL: DISEÑO, parte 1 de 5: CLASES" in phase_note(REQS)  # requisitos sin pasos
    assert current_index(parse_steps("- [x] a\n- [X] b\n")) is None


def test_los_requisitos_van_por_partes():
    assert current_stage(None) is GOAL and current_stage("# Agenda\n## Objetivo\nx\n") is FUNCTIONAL
    doc = "# Agenda\n## Objetivo\nx\n## Requisitos no funcionales\nx\n"
    assert current_stage(doc) is FUNCTIONAL  # «no funcionales» no cuenta como «funcionales»
    doc += "## Requisitos funcionales\nx\n"
    assert current_stage(doc) is USE_CASES
    assert current_stage(doc + "## Casos de uso\nx\n") is SECURITY
    note = phase_note(doc)
    assert "REQUISITOS, parte 3 de 4: CASOS DE USO" in note and "Hechas: Objetivo, Requisitos funcionales" in note
    assert "NO escribas tú la solución todavía" in note


def test_el_diseno_va_por_partes_segun_las_secciones():
    doc = REQS
    assert current_stage(doc) is CLASSES
    doc += "## Clases\n### Contacto\n- Responsabilidad: x\n## Arquitectura\nMVC\n"
    assert current_stage(doc) is PSEUDOCODE
    doc += "## Pseudocodigo\nsin tilde también vale\n## Stack\nPython\n"
    assert current_stage(doc) is PLAN_STAGE
    assert current_stage(doc, xml=True) is XML_RESOURCES  # Android: antes del plan, los XML
    note = phase_note(doc, xml=True)
    assert "parte 5 de 6: RECURSOS XML" in note and "AndroidManifest.xml" in note
    assert "Hechas: Clases, Arquitectura, Pseudocódigo, Stack tecnológico" in note


def test_cada_parte_pregunta_antes_de_proponer():
    note = phase_note(REQS)
    assert "UNA pregunta" in note and "NO escribas tú la solución todavía" in note
    assert "Responsabilidad:" in note and "Colabora con:" in note  # el formato de la ficha
    assert "Recursos XML" not in note  # sin Android, no hay parte de XML
    design = REQS + "## Clases\n## Arquitectura\n## Pseudocódigo\n"
    assert "Kotlin o Java" in phase_note(design, xml=True)
    assert current_stage(design) is STACK


def test_modo_editar_sin_plan_guarda_solo_la_parte_actual():
    first = edit_note(None)
    assert "# Nombre de la aplicación\n## Objetivo" in first and "## Seguridad" not in first
    note = edit_note(REQS + "## Clases\nx\n")
    assert "aún no tiene plan" in note and "«Arquitectura»" in note and "```markdown\n## Arquitectura" in note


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
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(project))
    return controller, client, project


def test_el_tutor_sabe_en_que_paso_esta(tmp_path):
    controller, client, _ = _controller(tmp_path)
    "".join(controller.chat.send(controller.store.create().id, "¿Qué hago ahora?"))
    assert any("PASO ACTUAL (2 de 3)" in m.content for m in client.received if m.role == "system")


def test_paso_hecho_marca_la_casilla_y_avanza(tmp_path):
    controller, _, project = _controller(tmp_path)
    assert controller.project.progress()["current"] == 1
    assert controller.project.complete_step()["current"] == 2
    assert "- [x] Guardar en SQLite" in (project / "REQUISITOS.md").read_text(encoding="utf-8")


def test_revisar_sin_cambios_no_llama_al_modelo(tmp_path):
    controller, client, _ = _controller(tmp_path)
    reply = "".join(controller.chat.send(controller.store.create().id, "Revisa", review=True))
    assert "No veo cambios" in reply and client.received == []


def test_revisar_envia_solo_lo_escrito_desde_el_paso(tmp_path):
    controller, client, project = _controller(tmp_path)
    (project / "contacto.py").write_text("class Contacto:\n    def __init__(self, nombre):\n        self.nombre = nombre\n",
                                         encoding="utf-8")
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "Revisa mi clase", ["contacto.py"], review=True))
    system = [m.content for m in client.received if m.role == "system"]
    assert "MODO REVISAR" in system[-1]  # las instrucciones, lo último
    assert any("+        self.nombre = nombre" in s for s in system)
    assert controller.proposals.get(conv.id) is None  # revisar nunca propone cambios

    controller.project.complete_step()  # paso nuevo: lo anterior ya no se revisa
    assert "No veo cambios" in "".join(controller.chat.send(conv.id, "Revisa", review=True))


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
    monkeypatch.setattr("grasp.effects.test_runner.find_python", lambda root: sys.executable)
    controller, _, project = _controller(tmp_path, SDD_PLAN)
    if test_code:
        (project / "test_contacto.py").write_text(test_code, encoding="utf-8")
    return controller, project


def test_paso_hecho_bloquea_con_tests_en_rojo(tmp_path, monkeypatch):
    controller, project = _sdd_project(tmp_path, monkeypatch, "def test_email():\n    assert 1 == 2\n")
    result = controller.project.run_checks()
    assert result.status == "rojo" and 'test_contacto.py", line 2' in result.output  # traza que error_trace entiende
    with pytest.raises(WorkspaceError, match="no pasan"):
        controller.project.complete_step()
    assert "- [ ] Validar" in (project / "REQUISITOS.md").read_text(encoding="utf-8")
    assert not (project / ".pytest_cache").exists()


def test_paso_hecho_bloquea_sin_tests_y_avanza_en_verde(tmp_path, monkeypatch):
    controller, project = _sdd_project(tmp_path, monkeypatch, None)
    with pytest.raises(WorkspaceError, match="no tiene tests"):
        controller.project.complete_step()
    (project / "test_contacto.py").write_text("def test_email():\n    assert True\n", encoding="utf-8")
    assert controller.project.run_checks().status == "verde"
    assert controller.project.complete_step()["current"] == 2


def test_la_foto_del_paso_sobrevive_a_cerrar_grasp(tmp_path):
    controller, _, project = _controller(tmp_path)
    controller.session.snapshots_dir = tmp_path / "fotos"
    controller.project.open_workspace(str(project))  # primera vez: hace la foto y la guarda
    (project / "contacto.py").write_text("class Contacto:\n    nombre = ''\n", encoding="utf-8")
    reopened = build_services(FakeClient(), ConversationStore(tmp_path / "c.db", "tutor"), 8192,
                              snapshots_dir=tmp_path / "fotos")
    reopened.project.open_workspace(str(project))
    assert reopened.session.baseline["contacto.py"] == "class Contacto:\n    pass\n"  # la foto de antes, no la de ahora


def test_paso_de_explorar_sin_tests():
    plan = "- [x] Clase Contacto\n- [ ] Explorar: probar sqlite3 en la consola\n- [ ] Guardar en SQLite\n"
    note = phase_note(plan)
    assert "EXPLORACIÓN" in note and "Comprobar" not in note
    con_criterios = plan.replace("consola\n", "consola\n  - Comprueba: se crea la tabla\n")
    assert "EXPLORACIÓN" not in phase_note(con_criterios)  # si lleva criterios, es un paso normal
