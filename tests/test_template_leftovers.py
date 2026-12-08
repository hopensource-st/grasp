"""C1.5 (logic/template_leftovers.py): restos de la plantilla en lo que se guarda, sin IA."""
from grasp.domain.design_process import NEW
from grasp.logic.template_leftovers import leftovers
from test_new_development import ACLARAR, services

# lo que guardó Grasp en la conversación real del calendario
COPIED = """# Nombre de la aplicación
## Aclarar
El problema con sus palabras, en una o dos frases. Después, de 3 a 5 preguntas que cambian el diseño, con su respuesta:
| Pregunta | Respuesta | Qué cambia |
|---|---|---|
| ¿Cuántas personas la usan a la vez? | Una | Sin usuarios ni servidor: basta con SQLite |
- Alcance: local, una persona
## Objetivo
<qué problema resuelve y para quién, en una o dos frases>
"""


def test_reconoce_frases_de_la_plantilla_y_huecos_sin_rellenar():
    found = leftovers(COPIED)
    assert found[0] == "# Nombre de la aplicación" and found[1].startswith("El problema con sus palabras")
    assert found[2].startswith("<qué problema") and len(found) == 3  # la tabla y el alcance son contenido


def test_no_confunde_contenido_ni_codigo():
    assert leftovers(ACLARAR) == []
    assert leftovers("Se reconoce por `g.node#classId-<Nombre>-<n>` o en <https://ollama.com>.") == []


def test_parte_hecha_guarda_pero_avisa(tmp_path):
    s = services(tmp_path, reply=COPIED)
    conv = s.store.create()
    "".join(s.chat.send(conv.id, "Quiero un calendario", cycle=NEW))
    done = s.development.part_done(conv.id)
    assert done["saved"] == "Aclarar" and "«El problema con sus palabras" in done["warning"]
    s2 = services(tmp_path / "b")  # y sin restos, sin aviso
    conv2 = s2.store.create()
    "".join(s2.chat.send(conv2.id, "Quiero una app para mis viajes", cycle=NEW))
    assert s2.development.part_done(conv2.id)["warning"] is None
