"""Los formularios de «Desarrollo nuevo» (logic/project_forms.py y NewDevelopmentService): cada uno escribe su sección
con el formato que lee el resto de Grasp, y se guarda en su documento o, sin carpeta, en el borrador."""
import pytest

from grasp.app.new_development import DevelopmentError
from grasp.app.services import build_services
from grasp.domain.data_model import parse_er
from grasp.domain.design import Design, MERMAID
from grasp.domain.design_process import full_cycle, is_local
from grasp.effects.conversation_store import ConversationStore
from grasp.logic.part_forms import SKIP, check, missing, section, without_answers
from grasp.logic.project_forms import GUIDE_QUESTIONS, LIGHT, PROJECT_FORMS, project_form
from grasp.logic.study_plan import parse_steps

ACLARAR = {"problema": "Apunto los contactos en papel y los pierdo.", "alcance": "local, una persona",
           "objetivo": "Una agenda para una persona.",
           "preguntas": [{"pregunta": "¿Para quién es?", "respuesta": "para mí", "cambia": "sin usuarios"},
                         {"pregunta": "¿Dónde funcionará?", "respuesta": "en mi ordenador", "cambia": "sin servidor"},
                         {"pregunta": "¿Qué recuerda?", "respuesta": "los contactos", "cambia": "SQLite"},
                         {"pregunta": "¿Qué da miedo?", "respuesta": ""}],
           "usuarios": [{"tipo": "yo", "necesita": "encontrar un teléfono rápido"}]}


def test_hay_un_formulario_por_parte_del_proceso():
    assert {p.key for p in full_cycle(xml=True)} == set(PROJECT_FORMS)
    for part in full_cycle(xml=True):
        assert PROJECT_FORMS[part.key].heading == part.heading  # la sección que deja hecha la parte
    assert set(LIGHT) == {p.key for p in full_cycle() if p.light_when_local}


def test_aclarar_empieza_con_las_preguntas_guia_y_escribe_el_alcance():
    form = project_form("aclarar")
    assert [r["pregunta"] for r in form.initial["preguntas"]] == list(GUIDE_QUESTIONS)
    text = without_answers(section(form, ACLARAR))
    assert is_local(text) and "## Objetivo\nUna agenda para una persona." in text and "- yo: encontrar" in text
    assert "¿Qué da miedo?" not in text  # sin respuesta no se guarda
    assert check(form, ACLARAR)["hints"][-1].startswith("Sin responder: «¿Qué da miedo?»")
    few = {**ACLARAR, "preguntas": ACLARAR["preguntas"][:2]}
    assert missing(form, few)[-1].startswith("Responde al menos 3 preguntas (llevas 2)")
    respuesta = next(f for f in form.items[1].fields if f.key == "respuesta")
    assert respuesta.as_dict()["note"] == " (al menos en 3 preguntas)"  # no «(opcional)»: confundía


def test_varias_secciones_y_las_respuestas_al_final_de_la_primera():
    text = section(project_form("aclarar"), ACLARAR)
    first, _, rest = text.partition("## Objetivo")
    assert "grasp-formulario" in first and "grasp-formulario" not in rest


def test_requisitos_escribe_sus_cinco_secciones():
    answers = {"funcionales": [{"cuando": "añado un contacto", "hace": "comprueba el teléfono", "porque": "es mejor"}],
               "no_funcionales": [{"requisito": "buscar es rápido", "porque": "uso diario"}],
               "compromisos": "Sencillez frente a rendimiento.", "seguridad": [{"riesgo": "el portátil se pierde: "
                                                                                "cifrar", "porque": "datos personales"}]}
    result = check(project_form("requisitos"), answers)
    for heading in ("Requisitos funcionales", "Requisitos no funcionales", "Compromisos", "Seguridad", "Fuera de alcance"):
        assert f"## {heading}\n" in result["markdown"]
    assert "- La persona necesita que, cuando añado un contacto, la aplicación comprueba el teléfono" in result["markdown"]
    assert len(result["hints"]) == 2  # porqué vago y requisito no funcional sin cifra


def test_escala_usa_las_cuentas_de_la_calculadora():
    form = project_form("escala")
    result = check(form, {**form.initial, "usuarios": "1000", "acciones": "20", "tamano": "1"})
    assert "- Usuarios: 1.000 activos al día" in result["markdown"] and "0,23" in result["markdown"]
    assert result["hints"] and result["missing"] == []
    assert missing(form, {**form.initial, "usuarios": "mil", "acciones": "20", "tamano": "1"}) == [
        "Escribe solo números, p. ej. 1000 o 2,5."]
    assert project_form("escala", local=True).items[0].key == "linea"  # en local, una línea


def test_lo_que_escriben_lo_leen_las_fichas_las_relaciones_y_el_plan():
    cards = check(project_form("fichas"), {"fichas": [
        {"nombre": "Contacto", "rol": "dominio", "responsabilidad": "guarda los datos de una persona.",
         "atributos": "nombre (texto)\ntelefono (texto)", "invariantes": "el nombre nunca está vacío."}]})["markdown"]
    relations = check(project_form("relaciones"), {"relaciones": [
        {"desde": "Agenda", "relacion": "contiene", "hacia": "Contacto", "multiplicidad": "1 a *"}]})["markdown"]
    design = Design.parse(cards + relations)
    assert design.card("Contacto").attributes == ("nombre (texto)", "telefono (texto)")
    assert [(r.origin, r.kind, r.target) for r in design.relations] == [("Agenda", "contiene", "Contacto")]
    plan = check(project_form("plan"), {"pasos": [
        {"tipo": "explorar", "paso": "Explorar: SQLite"},
        {"tipo": "construir", "paso": "Crear Contacto", "dado": "un nombre vacío", "cuando": "se crea",
         "entonces": "falla"}]})["markdown"]
    steps = parse_steps(plan)
    assert [s.text for s in steps] == ["Explorar: SQLite", "Crear Contacto"] and steps[0].criteria == ()
    assert missing(project_form("plan"), {"pasos": [{"tipo": "construir", "paso": "Algo"}]})[0].startswith("«Algo»")


def test_la_arquitectura_escribe_el_stack_con_version_y_como_se_programa():
    form = project_form("arquitectura", local=True)
    answers = {"piezas": "Consola → lógica → SQLite",
               "stack": [{"que": "Python", "porque": "lo conozco", "version": "3.12", "pieza": "Todo",
                          "alternativa": "Java"},
                         {"que": "pytest", "porque": "tests cortos"}],
               "carpetas": "src/agenda/\ntests/", "tests": "pytest", "evitar": ""}
    result = check(form, answers)
    text = result["markdown"]
    assert "- Python (versión 3.12, para todo): lo conozco (alternativa: Java)\n" in text
    assert "- pytest: tests cortos\n" in text
    assert "### Cómo se programa\n- Carpetas:\n  - src/agenda/\n  - tests/\n- Cómo se pasan los tests: pytest\n" in text
    assert "Lo que no se usa" not in text  # lo vacío no se escribe
    assert result["missing"] == [] and result["hints"] == ["«pytest» no tiene alternativa. Nombrar la que descartas "
                                                           "obliga a pensar por qué eliges esta."]
    bare = check(form, {"piezas": "x", "stack": [{"que": "SQLite", "porque": "un archivo"}]})
    assert [h.split(".")[0] for h in bare["hints"][1:]] == [
        "No veo el lenguaje de programación", "No dices con qué se escriben los tests (pytest, JUnit, Jest",
        "Ninguna elección tiene versión", "«Cómo se programa» está vacío"]  # ayudas, no obligatorias
    assert bare["missing"] == []
    assert "### Cómo se programa" not in bare["markdown"]


def test_al_programar_el_tutor_sigue_el_stack_y_ve_la_arquitectura_entera():
    from grasp.domain.project_profile import MVC
    from grasp.logic.study_plan import phase_note
    from grasp.logic.tutor_context import Situation, build
    plan = "## Plan de implementación\n- [ ] Crear Contacto\n  - Comprueba: dado x, cuando y, entonces z\n"
    stack = "## Arquitectura de alto nivel\nConsola\n\n### Stack\n- Python (versión 3.12): lo conozco\n"
    assert "Usa el stack" in phase_note(None, "# Diseño\n" + stack + plan)
    assert "Usa el stack" not in phase_note(None, "# Diseño\n" + plan)  # sin stack escrito, nada que seguir
    design = "# Diseño\n" + stack + "## Notas\n" + "Nota larga.\n" * 3000 + plan
    tutor = build(Situation(MVC, has_workspace=True, requirements="# Agenda\n", design=design, memory_tokens=9216))
    sent = "\n".join(m.content for m in tutor.context)
    assert "Python (versión 3.12)" in sent and "## Notas (resumida)" in sent


def test_el_diagrama_de_datos_se_puede_revisar():
    markdown = check(project_form("datos"), {
        "tipo": "relacional", "porque": "los contactos pertenecen a una agenda",
        "tablas": [{"tabla": "agenda", "columnas": "id int PK\nnombre text NOT NULL"},
                   {"tabla": "contacto", "columnas": "id int PK\nagenda_id int FK\ntelefono text NOT NULL, índice"}],
        "enlaces": [{"desde": "agenda", "cuantos": "uno a muchos", "hacia": "contacto", "verbo": "contiene"}],
        "consultas": [{"consulta": "buscar por teléfono", "indice": ""}]})["markdown"]
    model = parse_er(MERMAID.search(markdown)["code"])
    contacto = next(t for t in model.tables if t.name == "contacto")
    assert [c.name for c in contacto.columns] == ["id", "agenda_id", "telefono"]
    assert next(c for c in contacto.columns if c.name == "telefono").indexed
    assert len(model.links) == 1
    form = project_form("datos")
    assert missing(form, {"tipo": "relacional", "porque": "x"}) == ["Añade al menos una tabla: es una base de datos relacional."]
    assert section(form, {SKIP: "no guarda nada entre usos"}).startswith("## Datos\n\nNo hace falta: no guarda nada")


def test_secuencia_con_camino_de_error_y_estados():
    sequence = check(project_form("secuencia"), {
        "secuencia": [{"desde": "Vista", "hacia": "Agenda", "mensaje": "añadir(c)"}], "condicion": "teléfono no válido",
        "error": [{"desde": "Agenda", "hacia": "Vista", "mensaje": "error"}]})
    assert "    alt teléfono no válido\n        Agenda->>Vista: error\n    end" in sequence["markdown"]
    assert sequence["hints"]  # sin SEGURIDAD ni COSTE
    states = check(project_form("estados"), {"maquinas": [{"clase": "Pedido", "transiciones": "Borrador -> Enviado: "
                                                           "al pulsar\nmal"}]})
    assert "### Pedido" in states["markdown"] and "Borrador --> Enviado: al pulsar" in states["markdown"]
    assert "«mal»" in states["hints"][0]


class FakeClient:
    model = "fake:7b"

    def stream_chat(self, messages):
        yield "Vale."


def _services(tmp_path, folder=True):
    services = build_services(FakeClient(), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    if folder:
        project = tmp_path / "p"
        project.mkdir()
        services.project.open_workspace(str(project))
        return services, project
    return services, None


def test_guardar_avanza_a_la_parte_siguiente_y_se_deshace(tmp_path):
    services, project = _services(tmp_path)
    data = services.development.form(None)
    assert data["form"]["part"] == "aclarar" and data["current"] == "aclarar" and data["path"] == "REQUISITOS.md"
    with pytest.raises(DevelopmentError, match="Falta"):
        services.development.save_form(None, "aclarar", {})
    data = services.development.save_form(None, "aclarar", ACLARAR)
    assert data["current"] == "requisitos" and data["answers"] == ACLARAR  # se vuelve a abrir relleno
    text = (project / "REQUISITOS.md").read_text(encoding="utf-8")
    assert text.startswith("# Requisitos\n\n## Aclarar\n")
    assert services.development.status(None)["part"]["number"] == 2
    labels = {p["key"]: p["number"] for p in data["parts"]}
    assert (labels["datos"], labels["fichas"], labels["blindar"], labels["cuellos"]) == ("6", "7.1", "7.5", "8")
    escala = services.development.form(None, "escala")["form"]  # es local: la versión corta
    assert [i["key"] for i in escala["items"]] == ["linea"]
    services.development.undo_form()
    assert not (project / "REQUISITOS.md").exists()


def test_sin_carpeta_se_guarda_en_el_borrador(tmp_path):
    services, _ = _services(tmp_path, folder=False)
    with pytest.raises(DevelopmentError, match="borrador"):
        services.development.save_form(None, "aclarar", ACLARAR)
    conversation = services.store.create().id
    data = services.development.save_form(conversation, "aclarar", ACLARAR)
    assert data["path"] == "el borrador" and data["current"] == "requisitos"
    assert "## Aclarar" in services.store.draft(conversation)["REQUISITOS.md"]


def test_cada_fila_de_un_grupo_tiene_nombre_corto():
    """«Tabla 1» y no «Tablas: 1»; «Mensaje 2» y no «Secuencia del caso principal: 2»."""
    from grasp.logic.part_forms import FORMS, Group
    from grasp.logic.project_forms import PROJECT_FORMS
    forms = list(PROJECT_FORMS.values()) + [f for kind in FORMS.values() for f in kind.values()]
    groups = {i.key: i for f in forms for i in f.items if isinstance(i, Group)}
    assert all(g.as_dict()["item"] for g in groups.values()), [k for k, g in groups.items() if not g.as_dict()["item"]]
