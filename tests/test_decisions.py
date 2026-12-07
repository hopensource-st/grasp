"""Las decisiones del proyecto (domain/decisions.py), aceptar avisos con un motivo y los avisos sin IA de las
propuestas (logic/proposal_checks.py)."""
from pathlib import Path

import pytest

from grasp.app.services import build_services
from grasp.domain.decisions import (ACCEPTED, Decision, DecisionError, accepted_checks, parse_decisions,
                                    with_decision, without_decision)
from grasp.domain.file_change import FileChange
from grasp.domain.project_profile import MVC, ROLES
from grasp.effects.conversation_store import ConversationStore
from grasp.logic.diagrams import design_views
from grasp.logic.proposal_checks import classes_without_card, new_violations

ROOT = Path(__file__).parent.parent
DOC = """# Diseño

## Decisiones del proyecto

- **SQLite:** una sola persona. Motivo: no hay que instalar nada. Cuesta: cambiarla si hay varias personas.
- **Errores:** el código lanza errores con nombre y motivo;
  la frontera los convierte en respuestas HTTP.
Texto suelto que se conserva.

## Plan de implementación
- [ ] Uno
"""


def test_se_leen_con_motivo_y_coste_y_lineas_de_continuacion():
    sqlite, errors = parse_decisions(DOC)
    assert (sqlite.title, sqlite.text, sqlite.reason, sqlite.cost) == (
        "SQLite", "una sola persona.", "no hay que instalar nada.", "cambiarla si hay varias personas.")
    assert errors.text.endswith("la frontera los convierte en respuestas HTTP.")
    assert len(parse_decisions(open(ROOT / "DISEÑO.md", encoding="utf-8").read())) >= 10


def test_añadir_cambiar_y_quitar_sin_tocar_lo_demas():
    added = with_decision(DOC, Decision("Nombres", "el código en inglés", cost="dos idiomas en el proyecto"))
    assert "- **Nombres:** el código en inglés. Cuesta: dos idiomas en el proyecto\n" in added
    assert added.index("**Nombres:**") > added.index("la frontera") and "Texto suelto que se conserva." in added
    changed = with_decision(added, Decision("Nombres", "todo en español"), old=("Nombres", "el código en inglés."))
    assert "- **Nombres:** todo en español\n" in changed and "en inglés" not in changed
    assert without_decision(changed, "Nombres", "todo en español") == DOC
    with pytest.raises(DecisionError):
        with_decision(DOC, Decision("", "sin título"))
    with pytest.raises(DecisionError):
        with_decision(DOC, Decision("SQLite", "una sola persona."))  # ya está
    with pytest.raises(DecisionError):
        without_decision(DOC, "No", "existe")


def test_sin_seccion_se_crea_delante_del_plan():
    doc = "# D\n\n## Plan de implementación\n- [ ] x\n"
    assert with_decision(doc, Decision("SQLite", "una persona")) == (
        "# D\n\n## Decisiones del proyecto\n\n- **SQLite:** una persona\n\n## Plan de implementación\n- [ ] x\n")
    assert with_decision(None, Decision("A", "b")) == "## Decisiones del proyecto\n\n- **A:** b\n"


DESIGN = """## Fichas de clase

### Contacto
- Rol: dominio
- Responsabilidad: lee los datos y los guarda.
- Invariantes: el nombre nunca está vacío.
"""


def test_un_aviso_aceptado_deja_de_salir_y_se_ve_aparte():
    views = {v.key: v for v in design_views(None, DESIGN)}
    check = next(c for c in views["fichas"].checks if "dos trabajos" in c.what)
    accepted = with_decision(DESIGN, Decision(ACCEPTED, check.what, "leer y guardar es el mismo trabajo"))
    assert len(accepted_checks(accepted)) == 1
    views = {v.key: v for v in design_views(None, accepted)}
    assert check not in views["fichas"].checks and check in views["fichas"].accepted
    assert check in views["clases"].accepted
    assert "Aviso aceptado" in views["decisiones"].body and "*Motivo:* leer y guardar" in views["decisiones"].body


def test_el_servicio_acepta_avisos_y_edita_decisiones(tmp_path):
    services = build_services(None, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "DISEÑO.md").write_text(DESIGN, encoding="utf-8")
    services.project.open_workspace(str(tmp_path / "p"))
    what = next(c["what"] for c in services.design.view()["views"][0]["checks"])
    data = services.design.save({"type": "decision", "title": ACCEPTED, "text": what, "reason": "es un solo trabajo"})
    assert data["views"][0]["checks"] == [] and data["views"][0]["accepted"][0]["what"] == what
    assert data["decisions"][0]["accepted"] and data["can_undo"]
    services.design.save({"type": "decision", "title": ACCEPTED, "text": what}, remove=True)  # volver a avisar
    assert services.design.view()["views"][0]["checks"][0]["what"] == what
    services.design.save({"type": "decision", "title": "SQLite", "text": "una persona", "cost": "cambiarla si crece"})
    assert "- **SQLite:** una persona. Cuesta: cambiarla si crece\n" in (tmp_path / "p" / "DISEÑO.md").read_text(encoding="utf-8")


# --- avisos sin IA en las propuestas ---

def test_clase_nueva_sin_ficha():
    changes = [FileChange("models/agenda.py", None, "class Agenda:\n    pass\n\nclass Etiqueta:\n    pass\n"),
               FileChange("tests/test_agenda.py", None, "class TestAgenda:\n    pass\n")]
    found = classes_without_card(changes, ["Agenda"], MVC)
    assert len(found) == 1 and "«Etiqueta»" in found[0]
    assert classes_without_card(changes, [], MVC) == []  # sin fichas no hay diseño con el que comparar
    same = [FileChange("models/agenda.py", "class Etiqueta:\n    pass\n", "class Etiqueta:\n    x = 1\n")]
    assert classes_without_card(same, ["Agenda"], MVC) == []  # ya existía


def test_dependencia_nueva_al_reves():
    sources = {"src/app/domain/contacto.py": "class Contacto:\n    pass\n",
               "src/app/effects/repo.py": "from app.domain.contacto import Contacto\n"}
    change = FileChange("src/app/domain/contacto.py", sources["src/app/domain/contacto.py"],
                        "from app.effects.repo import guardar\n\nclass Contacto:\n    pass\n")
    found = new_violations(sources, [change], ROLES)
    assert len(found) == 1 and "(Dominio) usa `src/app/effects/repo.py` (Efectos)" in found[0]
    assert new_violations(sources, [], ROLES) == []
