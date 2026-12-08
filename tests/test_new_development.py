"""«Desarrollo nuevo» (app/new_development.py): las nueve partes también sin carpeta, con el borrador en la
conversación, «Parte hecha» y «Guardar en esta carpeta»."""
import pytest

from grasp.app.new_development import DevelopmentError
from grasp.app.services import build_services
from grasp.domain.design_process import FREE, NEW
from grasp.domain.project_profile import MVC
from grasp.effects.conversation_store import ConversationStore
from grasp.logic.merging import add_sections, reply_sections
from grasp.logic.tutor_context import Situation, wants_phase

ACLARAR = """Bien: una app local para tus viajes.

## Aclarar
Guardar mis viajes y lo que gasto en cada uno.
| Pregunta | Respuesta | Qué cambia |
|---|---|---|
| ¿Cuántas personas la usan? | Una *(supongo)* | Sin usuarios ni servidor |
- Alcance: local, una persona

## Objetivo
Recordar viajes y gastos.

¿Estás de acuerdo? Si lo estás, pulsa «Parte hecha».
"""


class Echo:
    """Un modelo falso que contesta siempre lo mismo."""
    model = "falso:7b"

    def __init__(self, reply: str):
        self.reply, self.received = reply, []

    def stream_chat(self, messages):
        self.received = messages
        yield self.reply


def services(tmp_path, reply=ACLARAR):
    return build_services(Echo(reply), ConversationStore(tmp_path / "c.db", "tutor"), 8192)


def test_las_secciones_de_la_respuesta_sin_el_cierre():
    sections = reply_sections(ACLARAR)
    assert sections.startswith("## Aclarar") and "Recordar viajes y gastos." in sections
    assert "Parte hecha" not in sections and "Bien:" not in sections
    doc = add_sections("# App\n\n## Aclarar\nviejo\n\n## Otra\nx\n", sections, "# App\n")
    assert "viejo" not in doc and doc.index("## Otra") < doc.index("## Objetivo")


def test_sin_carpeta_la_fase_solo_en_desarrollo_nuevo():
    assert wants_phase(Situation(profile=MVC, cycle=NEW))
    assert not wants_phase(Situation(profile=MVC))
    assert not wants_phase(Situation(profile=MVC, has_workspace=True, cycle=FREE))


def test_sin_carpeta_el_borrador_lleva_de_parte_en_parte(tmp_path):
    s = services(tmp_path)
    conv = s.store.create()
    assert s.development.status(conv.id)["part"]["name"] == "Aclarar"
    "".join(s.chat.send(conv.id, "Quiero una app para mis viajes", cycle=NEW))
    assert any("parte 1 de 9: ACLARAR" in m.content for m in s.chat.client.received)
    done = s.development.part_done(conv.id)
    assert done["where"] == "borrador" and done["part"]["name"] == "Requisitos" and done["draft"]
    assert "## Objetivo" in s.store.draft(conv.id)["REQUISITOS.md"]
    "".join(s.chat.send(conv.id, "Sigamos", cycle=NEW))
    assert any("parte 2 de 9: REQUISITOS" in m.content for m in s.chat.client.received)
    with pytest.raises(DevelopmentError):  # la última respuesta trae Aclarar, no los requisitos
        s.development.part_done(conv.id)


def test_guardar_el_borrador_en_la_carpeta(tmp_path):
    s = services(tmp_path)
    conv = s.store.create()
    "".join(s.chat.send(conv.id, "Quiero una app para mis viajes", cycle=NEW))
    s.development.part_done(conv.id)
    (tmp_path / "viajes").mkdir()
    s.project.open_workspace(str(tmp_path / "viajes"))
    assert s.development.status(conv.id)["can_save"]
    saved = s.development.save_draft(conv.id)
    assert saved["saved"] == ["REQUISITOS.md"] and not saved["draft"] and saved["part"]["name"] == "Requisitos"
    assert "## Aclarar" in (tmp_path / "viajes" / "REQUISITOS.md").read_text(encoding="utf-8")


def test_con_carpeta_parte_hecha_escribe_el_documento(tmp_path):
    s = services(tmp_path)
    (tmp_path / "viajes").mkdir()
    s.project.open_workspace(str(tmp_path / "viajes"))
    conv = s.store.create()
    "".join(s.chat.send(conv.id, "Quiero una app para mis viajes", cycle=NEW))
    assert s.development.part_done(conv.id)["where"] == "REQUISITOS.md"
    assert (tmp_path / "viajes" / "REQUISITOS.md").read_text(encoding="utf-8").startswith("# ")


def test_c1_2_parte_hecha_salta_las_respuestas_sin_la_seccion(tmp_path):
    # visto usando Grasp: tras la sección llegó la corrección de la pregunta antes de aplicar, y «Parte hecha» fallaba
    s = services(tmp_path)
    conv = s.store.create()
    "".join(s.chat.send(conv.id, "Quiero una app para mis viajes", cycle=NEW))
    s.store.add_message(conv.id, "user", "Mi respuesta: aclarar los requisitos. ¿Es correcta?")
    s.store.add_message(conv.id, "assistant", "Casi: además del alcance, aclarar es entender el problema.")
    assert s.development.part_done(conv.id)["saved"] == "Aclarar"
    with pytest.raises(DevelopmentError, match="Escribe la sección Requisitos funcionales completa"):
        s.development.part_done(conv.id)


def test_c1_6_sin_codigo_android_sale_de_lo_que_cuenta(tmp_path):
    # visto usando Grasp: con la carpeta vacía, el tutor daba clases de Python para una app Android
    from grasp.domain.project_profile import ANDROID, MVC, ROLES, for_new_project
    assert for_new_project(MVC, False, None, "Quiero una aplicación android de calendario") is ANDROID
    assert for_new_project(None, False, "## Aclarar\nUna app Android local") is ANDROID  # sin carpeta
    assert for_new_project(MVC, True, None, "android") is MVC  # con código manda la carpeta
    assert for_new_project(ROLES, False, None, "android") is ROLES
    assert for_new_project(MVC, False, None, "Una web para recetas") is MVC
    s = services(tmp_path)
    (tmp_path / "vacia").mkdir()
    s.project.open_workspace(str(tmp_path / "vacia"))
    conv = s.store.create()
    "".join(s.chat.send(conv.id, "Quiero una aplicación Android de calendario", cycle=NEW))
    received = "\n".join(m.content for m in s.chat.client.received)
    assert "Proyecto Android. Arquitectura recomendada" in received  # las notas del perfil Android
