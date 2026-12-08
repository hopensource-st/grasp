"""C1.3 y C1.4 (logic/process_hints.py): en «Desarrollo nuevo», Grasp dice qué botón pulsar, sin IA."""
from grasp.domain.design_process import ACLARAR, CONTRATOS, NEW
from grasp.logic.process_hints import agrees, hint, wants_saved
from test_new_development import services


def test_reconoce_la_conformidad_corta():
    assert agrees("Estoy de acuerdo") and agrees("Vale, sigamos") and agrees("Vamos con la siguiente parte")
    assert not agrees("¿Y si usamos Room?")
    assert not agrees("De acuerdo en lo de SQLite, pero los resúmenes anuales tienen que guardar también "
                      "el número de ciclos y la duración media de cada uno")  # largo: está corrigiendo


def test_reconoce_que_pide_guardar():
    assert wants_saved("Incluye los contratos en el documento de requisitos")
    assert wants_saved("pero escríbelo tú en el md, que no está aún incluido")
    assert wants_saved("pero en el documento correspondiente para guardarlo en la carpeta")
    assert not wants_saved("¿Contratos y arquitectura es lo mismo?")


def test_el_aviso_nombra_la_seccion_y_su_documento():
    assert "«Contratos» en DISEÑO.md" in hint("Inclúyelo en el documento de requisitos", CONTRATOS)
    assert "«Aclarar» en REQUISITOS.md" in hint("Estoy de acuerdo", ACLARAR)
    assert hint("¿Qué es un contrato?", CONTRATOS) is None


def test_se_ensena_pero_no_se_guarda(tmp_path):
    s = services(tmp_path)
    conv = s.store.create()
    reply = "".join(s.chat.send(conv.id, "Estoy de acuerdo", cycle=NEW))
    assert reply.startswith("*Si estás de acuerdo, pulsa «Parte hecha»")
    saved = s.store.get(conv.id).messages[-1].content
    assert "pulsa «Parte hecha»: es lo que guarda" not in saved  # el modelo no lo verá en el historial
    loose = "".join(s.chat.send(s.store.create().id, "Estoy de acuerdo"))  # pregunta suelta: sin aviso
    assert not loose.startswith("*Si estás de acuerdo")
