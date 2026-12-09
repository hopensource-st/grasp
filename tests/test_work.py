"""Funcionalidades y reestructuraciones en su archivo de cambios/ (domain/work_item.py), sus formularios
(logic/part_forms.py), la integración en DISEÑO.md (logic/work_integration.py) y el servicio (app/work.py)."""
import pytest

from grasp.app.services import build_services
from grasp.domain.design import Design
from grasp.domain.design_process import FEATURE, RESTRUCTURE
from grasp.domain.work_item import FICHAS, PARTS, WorkError, WorkItem, new_document, slug
from grasp.effects.conversation_store import ConversationStore
from grasp.logic.part_forms import FORMS, SKIP, check, form_for, missing, saved_answers, section, without_answers
from grasp.logic.study_plan import parse_steps

FRASE = {"cuando": "quiere llevarse la agenda a una reunión", "hace": "La exporta a un PDF",
         "porque": "hoy copia los contactos a mano y se equivoca", "hecho": "el PDF tiene todos los contactos"}
CARD = {"nombre": "Exportador", "cambio": "nueva", "rol": "lógica", "responsabilidad": "convierte una agenda en PDF.",
        "metodos": "exportar(agenda): bytes", "colabora": "Agenda", "atributos": "", "invariantes": ""}
STEP = {"paso": "Crear Exportador", "dado": "una agenda vacía", "cuando": "se exporta", "entonces": "falla con AgendaVacía"}


def test_el_nombre_del_archivo():
    assert slug("Exportar a PDF") == "exportar-a-pdf"
    assert slug("  Añadir búsqueda (rápida)!  ") == "anadir-busqueda-rapida"
    with pytest.raises(WorkError):
        slug("¿¡!?")


def test_un_cambio_nuevo_empieza_por_su_primera_parte():
    item = WorkItem.parse("exportar-a-pdf", new_document("Exportar a PDF", FEATURE))
    assert (item.name, item.kind, item.status) == ("Exportar a PDF", FEATURE, "en curso")
    assert item.current.key == "frase" and item.as_dict()["number"] == 1
    assert WorkItem.parse("x", "# Notas\nsin tipo\n") is None  # no es un cambio
    with pytest.raises(WorkError):
        new_document("X", "otra cosa")


def test_cada_parte_tiene_su_formulario_y_las_que_se_saltan_coinciden():
    for kind, parts in PARTS.items():
        assert [p.key for p in parts] == list(FORMS[kind])
        assert [p.skippable for p in parts] == [FORMS[kind][p.key].skippable for p in parts]


def test_la_frase_se_monta_sola_y_avisa_sin_ia():
    form = form_for(FEATURE, "frase")
    result = check(form, FRASE)
    assert result["markdown"].startswith("## Frase\n\nLa persona necesita que, cuando quiere llevarse la agenda a una "
                                         "reunión, la aplicación la exporta a un PDF, porque hoy copia")
    assert result["missing"] == [] and result["hints"] == []
    vague = check(form, {**FRASE, "hace": "la exporta y la envía por correo", "porque": "es mejor", "hecho": ""})
    assert len(vague["hints"]) == 3  # dos trabajos, porqué vago y sin «sabremos que está hecha»
    assert missing(form, {"cuando": "x"}) == ["Falta «la aplicación...».", "Falta «porque...»."]


def test_saltar_una_parte_pide_el_motivo():
    form = form_for(FEATURE, "contratos")
    assert missing(form, {SKIP: ""}) == ["Escribe por qué no hace falta esta parte."]
    text = section(form, {SKIP: "no hay operaciones públicas nuevas"})
    assert text.startswith("## Contratos que cambian\n\nNo hace falta: no hay operaciones públicas nuevas.\n")
    with pytest.raises(WorkError):  # la frase no se puede saltar
        form_for(FEATURE, "nada")


def test_lo_escrito_se_guarda_oculto_y_vuelve_al_formulario():
    form = form_for(FEATURE, "fichas")
    answers = {"fichas": [CARD, {"nombre": ""}]}  # la fila vacía no cuenta
    text = section(form, answers)
    assert "### Exportador\n- Cambio: nueva\n- Rol: lógica" in text
    assert saved_answers(text.split("\n", 2)[2]) == answers
    assert "grasp-formulario" not in without_answers(text)
    tricky = section(form_for(FEATURE, "evaluar"), {"demasiado": "a -- b", "dependencias": "no", "sencillo": "x"})
    only_choice = {"fichas": [{"cambio": "nueva", "rol": "dominio"}]}  # solo los desplegables: la fila está vacía
    assert missing(form, only_choice) == ["Añade al menos una fila en «Fichas»."]
    assert "a -- b" not in tricky.split("<!--")[1].split("-->")[0]  # «--» cerraría el comentario antes de tiempo
    assert saved_answers(tricky)["demasiado"] == "a -- b"


def test_avisos_de_fichas_comportamiento_blindar_y_pasos():
    domain = {**CARD, "nombre": "Agenda", "rol": "dominio", "colabora": "BaseDeDatos"}
    hints = check(form_for(FEATURE, "fichas"), {"fichas": [domain]})["hints"]
    assert any("regla de la flecha" in h for h in hints) and any("invariantes" in h for h in hints)
    behaviour = check(form_for(FEATURE, "comportamiento"), {
        "secuencia": [{"desde": "Vista Agenda", "hacia": "Exportador", "mensaje": "exportar(agenda)"}],
        "estados": "Pendiente -> Hecho: al terminar\nesto no vale"})
    assert "VistaAgenda->>Exportador: exportar(agenda)" in behaviour["markdown"].replace("Vista_Agenda", "VistaAgenda")
    assert "Pendiente --> Hecho: al terminar" in behaviour["markdown"]
    assert any("esto no vale" in h for h in behaviour["hints"])
    risks = check(form_for(FEATURE, "blindar"), {"riesgos": [{"riesgo": "agenda vacía", "quien": "Exportador",
                                                              "como": "lo ignora", "test": ""}]})
    assert len(risks["hints"]) == 2  # sin test y en silencio
    steps = check(form_for(FEATURE, "pasos"), {"pasos": [STEP]})
    assert "- [ ] Crear Exportador\n  - Comprueba: dado una agenda vacía, cuando se exporta, entonces falla" in steps["markdown"]


def _services(tmp_path, design="# Diseño\n\n## Fichas de clase\n\n### Agenda\n- Rol: dominio\n"
                                "- Responsabilidad: guarda los contactos.\n\n## Plan de implementación\n- [x] Agenda\n"):
    project = tmp_path / "proyecto"
    project.mkdir()
    (project / "DISEÑO.md").write_text(design, encoding="utf-8")
    services = build_services(None, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    services.project.open_workspace(str(project))
    return services, project


def _fill_feature(services, work_slug):
    for part, answers in (("frase", FRASE), ("contratos", {SKIP: "no hay endpoints"}), ("fichas", {"fichas": [CARD]}),
                          ("comportamiento", {SKIP: "una sola ficha lo hace todo"}),
                          ("blindar", {"riesgos": [{"riesgo": "agenda vacía", "quien": "Exportador",
                                                    "como": "falla con AgendaVacía", "test": STEP["dado"]}]}),
                          ("evaluar", {"demasiado": "no", "dependencias": "no", "sencillo": "solo texto"}),
                          ("pasos", {"pasos": [STEP]})):
        data = services.work.save(work_slug, part, answers)
    return data


def test_crear_rellenar_e_integrar_una_funcionalidad(tmp_path):
    services, project = _services(tmp_path)
    data = services.work.create("Exportar a PDF", FEATURE)
    assert data["slug"] == "exportar-a-pdf" and data["form"]["part"] == "frase" and data["answers"] == {}
    assert (project / "cambios" / "exportar-a-pdf.md").is_file()
    with pytest.raises(WorkError, match="Ya hay un cambio"):
        services.work.create("Exportar a PDF", FEATURE)
    with pytest.raises(WorkError, match="Falta"):
        services.work.save("exportar-a-pdf", "frase", {"cuando": "x"})
    with pytest.raises(WorkError, match="Aún falta la parte «Frase»"):
        services.work.integrate("exportar-a-pdf")

    data = _fill_feature(services, "exportar-a-pdf")
    assert data["current"] is None and data["parts"][1]["skipped"]
    assert services.work.get("exportar-a-pdf", "frase")["answers"] == FRASE  # se vuelve a abrir relleno
    assert services.work.list()[0]["name"] == "Exportar a PDF"
    assert "- Estado: en curso\n\n## Frase\n" in (project / "cambios" / "exportar-a-pdf.md").read_text(encoding="utf-8")

    services.work.integrate("exportar-a-pdf")
    design = (project / "DISEÑO.md").read_text(encoding="utf-8")
    cards = {c.name: c for c in Design.parse(design).cards}
    assert set(cards) == {"Agenda", "Exportador"} and "Cambio" not in cards["Exportador"].notes
    assert "### Funcionalidad: Exportar a PDF\n\n- [ ] Crear Exportador" in design
    assert [s.text for s in parse_steps(design)] == ["Agenda", "Crear Exportador"]  # «Paso del plan» lo sigue
    assert "## Contratos" not in design  # se saltó: no hay nada que pasar
    assert "## Historial de cambios\n\n- [Exportar a PDF](cambios/exportar-a-pdf.md), funcionalidad, integrado el" in design
    assert "grasp-formulario" not in design
    item = services.work.get("exportar-a-pdf")
    assert item["status"] == "integrado"
    with pytest.raises(WorkError, match="ya está integrado"):
        services.work.integrate("exportar-a-pdf")


def test_una_ficha_que_cambia_se_sustituye_y_los_contratos_van_a_su_seccion(tmp_path):
    services, project = _services(tmp_path, "# Diseño\n\n## Contratos\n\n| a | b |\n\n## Fichas de clase\n\n"
                                            "### Agenda\n- Responsabilidad: guarda los contactos.\n")
    services.work.create("Ordenar", FEATURE)
    _fill_feature(services, "ordenar")
    services.work.save("ordenar", "contratos", {"operaciones": [{"operacion": "ordenar()", "cambio": "nueva",
                                                                  "entra": "nada", "sale": "la lista", "falla": ""}]})
    services.work.save("ordenar", "fichas", {"fichas": [{**CARD, "nombre": "Agenda", "cambio": "cambia",
                                                          "responsabilidad": "guarda los contactos ordenados."}]})
    services.work.integrate("ordenar")
    design = (project / "DISEÑO.md").read_text(encoding="utf-8")
    assert "guarda los contactos ordenados." in design and design.count("### Agenda") == 1
    assert "| a | b |\n\n### Funcionalidad: Ordenar\n\n| Operación |" in design
    assert "\n## Plan de implementación\n\n### Funcionalidad: Ordenar" in design  # no había plan: se crea


def test_una_reestructuracion_tiene_sus_propias_partes(tmp_path):
    services, _ = _services(tmp_path)
    data = services.work.create("Separar almacén", RESTRUCTURE)
    assert [p["key"] for p in data["parts"]] == ["duele", "ahora", "fichas", "red", "pasos"]
    hints = services.work.preview("separar-almacen", "red", {"red": [{"comportamiento": "exporta CSV", "test":
                                                                       "test_csv", "existe": "hay que escribirlo"}]})
    assert "antes de mover nada" in hints["hints"][0]
    with pytest.raises(WorkError):
        services.work.get("separar-almacen", "frase")  # una reestructuración no tiene frase


def test_guardar_se_deshace(tmp_path):
    services, project = _services(tmp_path)
    services.work.create("Uno", FEATURE)
    services.work.save("uno", "frase", FRASE)
    services.work.undo()
    assert "## Frase" not in (project / "cambios" / "uno.md").read_text(encoding="utf-8")


def test_nombres_que_no_valen(tmp_path):
    services, _ = _services(tmp_path)
    for bad in ("../DISEÑO", "a/b", "no-existe"):
        with pytest.raises(WorkError):
            services.work.read(bad)


class FakeClient:
    model = "fake:7b"

    def __init__(self):
        self.received = []

    def stream_chat(self, messages):
        self.received = messages
        yield "Vale."


def test_el_tutor_recibe_el_archivo_del_cambio_y_su_parte(tmp_path):
    project = tmp_path / "proyecto"
    project.mkdir()
    (project / "DISEÑO.md").write_text("# Diseño\n\n## Plan de implementación\n- [ ] Uno\n", encoding="utf-8")
    client = FakeClient()
    services = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    services.project.open_workspace(str(project))
    services.work.create("Exportar a PDF", FEATURE)
    services.work.save("exportar-a-pdf", "frase", FRASE)
    services.work.save("exportar-a-pdf", "contratos", {SKIP: "no hay endpoints"})
    "".join(services.chat.send(services.store.create().id, "Revisa", cycle=FEATURE, work="exportar-a-pdf"))
    system = [m.content for m in client.received if m.role == "system"]
    doc = next(s for s in system if "(cambios/exportar-a-pdf.md)" in s)
    assert "## Frase" in doc and "grasp-formulario" not in doc  # sin las respuestas ocultas: no gastan tokens
    assert "Parte 3 de 7: Fichas" in system[-1] and "Contratos que cambian (no hace falta: no hay endpoints)" in system[-1]
    assert FICHAS.heading in system[-1]
