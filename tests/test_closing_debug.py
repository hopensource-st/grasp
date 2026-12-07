"""El checklist de cierre (logic/closing_checklist.py) y la depuración en seis pasos (domain/debugging.py y el guion
del tutor en logic/tutor_context.py)."""
import pytest

from grasp.domain.debugging import STEPS
from grasp.domain.project_profile import ROLES
from grasp.logic.closing_checklist import ERRORS, IMPORT_TEST, NAMES, OK, TESTS, WARNING, closing_checklist
from grasp.logic.tutor_context import Situation, mode_instructions

CLEAN = {"src/app/domain/contacto.py": "class Contacto:\n    def __init__(self, nombre):\n        self.nombre = nombre\n"}


def by_text(items):
    return {i.text: i for i in items}


def test_lo_que_grasp_comprueba_sale_marcado_y_lo_demas_lo_juzga_la_persona():
    items = closing_checklist(CLEAN, ROLES, "verde")
    found = by_text(items)
    assert len(items) == 12 and items[0].text == TESTS
    assert all(found[t].auto == OK for t in (TESTS, IMPORT_TEST, ERRORS, NAMES))
    assert sum(i.auto is None for i in items) == 8  # el resto: solo la persona


def test_avisos_con_donde_estan():
    sources = {
        "src/app/domain/contacto.py": "from app.effects.repo import guardar\n\nclass Contacto:\n    pass\n",
        "src/app/effects/repo.py": "def guardar(c):\n    try:\n        return open('x').read()\n    except:\n        pass\n",
        "src/app/logic/helper.py": "class ContactoManager:\n    pass\n",
    }
    found = by_text(closing_checklist(sources, ROLES, "rojo"))
    assert found[TESTS].auto == WARNING
    assert found[IMPORT_TEST].auto == WARNING and "(Dominio) usa" in found[IMPORT_TEST].details[0]
    assert found[ERRORS].auto == WARNING and "`src/app/effects/repo.py`, línea 4" in found[ERRORS].details
    assert found[NAMES].auto == WARNING


def test_sin_comprobar_no_se_sabe():
    found = by_text(closing_checklist(CLEAN, ROLES, None))
    assert found[TESTS].auto is None and "«Comprobar»" in found[TESTS].details[0]


def test_el_tutor_ayuda_solo_en_el_paso_actual():
    assert len(STEPS) == 6 and STEPS[0].title == "Lee el error de verdad" and STEPS[-1].title == "Limpia"
    text = mode_instructions(Situation(profile=ROLES, debug_step=4, debugging=True))
    assert "paso 4 de 6" in text and STEPS[3].title in text and "sin adelantar los siguientes" in text
    assert "MODO ERROR" not in text  # el guion del paso manda sobre el de la traza
    with pytest.raises(ValueError):
        Situation(profile=ROLES, debug_step=7)


def test_el_servicio_da_el_checklist_y_recuerda_el_ultimo_comprobar(tmp_path, monkeypatch):
    from grasp.app.services import build_services
    from grasp.effects.conversation_store import ConversationStore
    from grasp.effects.test_runner import TestResult
    import grasp.app.project as project

    services = build_services(None, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "contacto.py").write_text("class Contacto:\n    pass\n", encoding="utf-8")
    services.project.open_workspace(str(tmp_path / "p"))
    assert services.project.closing()[0]["auto"] is None
    monkeypatch.setattr(project, "run_tests", lambda root: TestResult("verde", ""))
    services.project.run_checks()
    assert services.project.closing()[0]["auto"] == OK
    (tmp_path / "p" / "contacto.py").write_text("class Contacto:\n    x = 1\n", encoding="utf-8")
    assert services.project.closing()[0]["auto"] is None  # el código ha cambiado: hay que volver a comprobar
