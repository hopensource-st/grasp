"""Qué se envía al modelo según la situación (logic/tutor_context.py). Lógica pura: sin carpetas ni IA."""
import pytest

from grasp.logic.tutor_context import EDIT, REVIEW, Situation, build
from grasp.models.code_checks import Finding
from grasp.models.conversation import Message
from grasp.models.project_profile import DATOS, MVC

PLAN = "# Agenda\n\n## Plan de implementación\n- [x] Clase Contacto\n- [ ] Guardar en SQLite\n"
DESIGN = PLAN + "\n## Clases\n\n### Contacto\n- Responsabilidad: guarda un nombre y un teléfono.\n"


def texts(messages):
    return [m.content for m in messages]


def test_el_orden_deja_la_fase_y_las_instrucciones_al_final():
    tutor = build(Situation(MVC, mode=EDIT, has_workspace=True, requirements=PLAN, project_map="mapa"))
    material = tutor.extra([Message("system", "ARCHIVOS")])
    contents = texts(material)
    assert contents.index("ARCHIVOS") < len(contents) - 2  # después solo van la fase y las instrucciones
    assert "PASO ACTUAL" in contents[-2]
    assert contents[-1].startswith("MODO EDITAR")
    assert texts(tutor.fixed("Eres Grasp"))[0] == "Eres Grasp"


def test_sin_carpeta_no_hay_mapa_ni_fase():
    tutor = build(Situation(MVC, question="¿qué es la herencia?"))
    assert tutor.context == () and tutor.phase is None and tutor.instructions is None


def test_el_mapa_y_los_requisitos_van_siempre_que_existan():
    tutor = build(Situation(MVC, has_workspace=True, requirements=PLAN, project_map="- models/contacto.py"))
    joined = "\n".join(texts(tutor.context))
    assert "Mapa de arquitectura" in joined and "REQUISITOS.md" in joined and "Guardar en SQLite" in joined


def test_editar_sin_plan_guarda_la_parte_actual_y_no_anade_fase():
    tutor = build(Situation(MVC, mode=EDIT, has_workspace=True, requirements=None))
    assert tutor.phase is None  # la nota de Editar ya dice en qué parte estáis
    assert "aún no tiene plan" in tutor.instructions.content


def test_editar_con_diseno_lee_el_diseno_antes_de_proponer():
    with_design = build(Situation(MVC, mode=EDIT, has_workspace=True, requirements=DESIGN))
    without = build(Situation(MVC, mode=EDIT, has_workspace=True, requirements=PLAN))
    assert "ANTES DE PROPONER" in with_design.instructions.content
    assert "ANTES DE PROPONER" not in without.instructions.content


def test_un_modelo_grande_edita_con_buscar_y_reemplazar():
    tutor = build(Situation(MVC, mode=EDIT, has_workspace=True, requirements=PLAN, precise=True))
    assert "BUSCAR" in tutor.instructions.content


def test_revisar_empieza_por_los_avisos_automaticos():
    finding = Finding("models/agenda.py", 3, "sql")
    tutor = build(Situation(MVC, mode=REVIEW, has_workspace=True, requirements=PLAN, findings=(finding,)))
    assert "MODO REVISAR" in tutor.instructions.content
    assert "models/agenda.py:3" in tutor.instructions.content


def test_un_error_pegado_usa_el_guion_de_depuracion():
    tutor = build(Situation(MVC, has_workspace=True, debugging=True))
    assert tutor.instructions.content.startswith("MODO ERROR")


def test_datos_sin_requisitos_da_consejo_sin_empujar_el_proceso():
    tutor = build(Situation(DATOS, has_workspace=True, requirements=None, question="¿media o mediana?"))
    assert tutor.phase is None
    assert tutor.instructions is not None  # guion de datos


def test_un_modo_desconocido_falla_al_crearse():
    with pytest.raises(ValueError):
        Situation(MVC, mode="escribir")
