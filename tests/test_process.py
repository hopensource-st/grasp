"""El proceso de diseño: nueve partes en dos niveles, ciclo completo o corto, y el plan en DISEÑO.md."""
import pytest

from grasp.app.services import build_services
from grasp.domain.design_process import (ACLARAR, CONTRATOS, CUELLOS, ESCALA, FICHAS, PLAN, RECURSOS_XML, RELACIONES,
                                  REQUISITOS, current_part, full_cycle, is_local)
from grasp.domain.project_profile import MVC
from grasp.effects.conversation_store import ConversationStore
from grasp.logic.study_plan import edit_note, has_plan, phase_note, plan_document
from grasp.logic.tutor_context import Situation

REQS = "# Agenda\n## Aclarar\nx\n- Alcance: en red, varias personas\n## Requisitos funcionales\nx\n## Escala\nx\n"
DESIGN_UP_TO_DATA = "# Diseño\n## Contratos\nx\n## Arquitectura de alto nivel\nx\n## Datos\nx\n"
OBJECTS_DONE = "## Fichas de clase\nx\n## Relaciones\nx\n## Secuencia\nx\n## Estados\nx\n## Blindar\nx\n"


def test_sin_documentos_empieza_por_aclarar_en_requisitos():
    assert current_part(None, None) is ACLARAR
    note = phase_note(None, None)
    assert "PROCESO DE DISEÑO, parte 1 de 9: ACLARAR" in note and "Hechas: ninguna" in note
    assert "- Alcance: local, una persona" in note  # la línea que Grasp leerá después
    assert "«Parte hecha» (Grasp guarda la sección Aclarar en REQUISITOS.md)" in note
    assert "NO escribas tú la solución todavía" in note


def test_cada_seccion_hecha_pasa_a_la_siguiente_parte_y_a_su_documento():
    assert current_part("## Aclarar\nx\n", None) is REQUISITOS
    assert current_part("## Aclarar\n## Requisitos no funcionales\n", None) is REQUISITOS  # «no funcionales» no vale
    assert current_part(REQS, None) is CONTRATOS
    note = phase_note(REQS, None)
    assert "parte 4 de 9: CONTRATOS" in note and "Hechas: Aclarar, Requisitos, Escala" in note
    assert "en DISEÑO.md)" in note and "| Operación | Qué entra |" in note


def test_la_inmersion_baja_al_nivel_de_objetos():
    assert current_part(REQS, DESIGN_UP_TO_DATA) is FICHAS
    note = phase_note(REQS, DESIGN_UP_TO_DATA)
    assert "parte 7 de 9: INMERSIÓN, diseño de objetos (1 de 5): FICHAS DE CLASE" in note
    assert "Nivel: objetos" in note and "- Rol: dominio" in note and "- Invariantes:" in note
    design = DESIGN_UP_TO_DATA + "## Fichas de clase\n### Contacto\n- Responsabilidad: x\n"
    assert current_part(REQS, design) is RELACIONES
    assert "(de la inmersión: Fichas de clase)" in phase_note(REQS, design)
    assert "| Desde | Relación | Hacia | Multiplicidad |" in phase_note(REQS, design)


def test_despues_de_los_objetos_cuellos_de_botella_y_plan():
    design = DESIGN_UP_TO_DATA + OBJECTS_DONE
    assert current_part(REQS, design) is CUELLOS
    assert "parte 8 de 9: CUELLOS DE BOTELLA" in phase_note(REQS, design)
    assert current_part(REQS, design + "## Cuellos de botella\nx\n") is PLAN
    assert "Comprueba: dado" in phase_note(REQS, design + "## Cuellos de botella\nx\n")


def test_android_añade_los_recursos_xml_a_la_inmersion():
    assert RECURSOS_XML in full_cycle(xml=True) and RECURSOS_XML not in full_cycle()
    design = DESIGN_UP_TO_DATA + OBJECTS_DONE
    assert current_part(REQS, design, xml=True) is RECURSOS_XML
    note = phase_note(REQS, design, xml=True)
    assert "(6 de 6): RECURSOS XML" in note and "AndroidManifest.xml" in note
    assert "Kotlin o Java" in phase_note(REQS, "## Contratos\nx\n", xml=True)  # en la arquitectura


def test_en_un_proyecto_local_la_escala_se_pide_en_una_sola_linea():
    local = "## Aclarar\nx\n- **Alcance:** Local, una persona\n## Requisitos funcionales\nx\n"
    assert is_local(local) and current_part(local, None) is ESCALA
    note = phase_note(local, None)
    assert "Una sola línea" in note and "proyecto local de una persona" in note
    assert "Peticiones:" not in note
    in_network = local.replace("Local, una persona", "en red, varias personas")
    assert not is_local(in_network) and "Peticiones:" in phase_note(in_network, None)
    assert not is_local("## Aclarar\nsin la línea\n")  # sin decirlo, se piensa la escala entera


def test_un_proyecto_del_proceso_antiguo_sigue_desde_lo_que_le_falta():
    old = ("# Agenda\n## Objetivo\nx\n## Requisitos funcionales\nx\n## Casos de uso\nx\n## Seguridad\nx\n"
           "## Clases\nx\n## Arquitectura\nx\n## Pseudocodigo\nx\n## Stack\nx\n")
    assert current_part(old, None) is ESCALA  # Objetivo cuenta como Aclarar; no había escala
    with_scale = old + "## Escala\nx\n"
    assert current_part(with_scale, None) is CONTRATOS
    assert current_part(with_scale + "## Contratos\nx\n## Datos\nx\n", None) is RELACIONES  # Clases = fichas


def test_el_plan_esta_en_diseño_y_si_no_en_requisitos():
    plan = "## Plan de implementación\n- [ ] Clase Contacto\n"
    assert plan_document(REQS, plan) == ("DISEÑO.md", plan)
    assert plan_document(REQS + plan, None) == ("REQUISITOS.md", REQS + plan)  # proceso antiguo
    assert plan_document(REQS, None) == ("DISEÑO.md", None)
    assert has_plan(None, plan) and not has_plan(REQS, DESIGN_UP_TO_DATA)


def test_con_plan_la_persona_elige_el_ciclo():
    plan = "## Plan de implementación\n- [ ] Clase Contacto\n"
    assert "PASO ACTUAL (1 de 1)" in phase_note(REQS, plan)
    feature = phase_note(REQS, plan, cycle="funcionalidad")  # sin archivo aún: que lo cree (tests/test_work.py)
    assert "FUNCIONALIDAD NUEVA" in feature and "Aún no hay archivo" in feature and "cambios/" in feature
    assert "REESTRUCTURAR" in phase_note(REQS, plan, cycle="reestructurar")
    bugfix = phase_note(REQS, plan, cycle="arreglo")
    assert "ARREGLAR UN FALLO" in bugfix and "test que reproduzca el fallo" in bugfix
    change = phase_note(REQS, plan, cycle="cambio")
    assert "CAMBIO PEQUEÑO" in change and "Fichas afectadas" in change and "Blindar" in change
    assert "PROCESO DE DISEÑO" in phase_note(REQS, None, cycle="funcionalidad")  # sin plan, el ciclo completo
    with pytest.raises(ValueError, match="Ciclo desconocido"):
        Situation(MVC, cycle="todo")


def test_modo_editar_sin_plan_guarda_la_parte_en_su_documento():
    first = edit_note(None, None)
    assert "archivo: REQUISITOS.md" in first and "# Requisitos\n## Aclarar" in first
    contracts = edit_note(REQS, None)
    assert "archivo: DISEÑO.md" in contracts and "# Diseño\n## Contratos" in contracts
    assert "```markdown\n## Fichas de clase" in edit_note(REQS, DESIGN_UP_TO_DATA)  # DISEÑO.md ya existe: sin título


class FakeClient:
    model = "fake:7b"

    def __init__(self):
        self.received = []

    def stream_chat(self, messages):
        self.received = messages
        yield "Vale."


def _project(tmp_path, design):
    project = tmp_path / "proyecto"
    project.mkdir()
    (project / "REQUISITOS.md").write_text(REQS, encoding="utf-8")
    (project / "DISEÑO.md").write_text(design, encoding="utf-8")
    client = FakeClient()
    services = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    services.project.open_workspace(str(project))
    return services, client, project


def test_paso_hecho_marca_la_casilla_en_diseño(tmp_path):
    services, _, project = _project(tmp_path, DESIGN_UP_TO_DATA + "## Plan de implementación\n- [ ] Uno\n- [ ] Dos\n")
    assert services.project.progress()["current"] == 0
    assert services.project.complete_step()["current"] == 1
    assert "- [x] Uno" in (project / "DISEÑO.md").read_text(encoding="utf-8")


def test_el_tutor_recibe_los_dos_documentos_y_el_ciclo(tmp_path):
    services, client, _ = _project(tmp_path, DESIGN_UP_TO_DATA + "## Plan de implementación\n- [ ] Uno\n")
    "".join(services.chat.send(services.store.create().id, "Quiero exportar a CSV", cycle="funcionalidad"))
    system = [m.content for m in client.received if m.role == "system"]
    assert any("(REQUISITOS.md)" in s for s in system) and any("(DISEÑO.md)" in s for s in system)
    assert "FUNCIONALIDAD NUEVA" in system[-1]


def test_c1_1_alcance_sin_guion_tambien_cuenta():
    # visto usando Grasp: el modelo escribió la línea sin «- » y Escala no se aligeró
    assert is_local("## Aclarar\nx\n\nAlcance: local, una persona\n")
    assert not is_local("## Aclarar\nEl alcance: local no se decide aún\n")  # en mitad de una frase, no


def test_c2_escala_sin_cuentas_y_seguridad_tambien_en_local():
    # visto usando Grasp: el tutor hacía las cuentas de escala (mal) y escribía «no hay riesgos en una app local»
    in_network = "## Aclarar\nx\n- Alcance: en red, varias personas\n## Requisitos funcionales\nx\n"
    assert "NO hagas tú las cuentas" in phase_note(in_network, None)
    requirements = phase_note("## Aclarar\nx\n- Alcance: local, una persona\n", None)
    assert "allowBackup" in requirements and "NUNCA escribas que una aplicación local no tiene riesgos" in requirements
