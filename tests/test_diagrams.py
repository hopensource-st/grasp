"""«Ver diseño» (logic/diagrams.py y app/design.py): nueve vistas, cada una con su «cómo se lee»."""
from pathlib import Path

import pytest

from grasp.app.services import build_services
from grasp.domain.design import Card, Relation
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.workspace import WorkspaceError
from grasp.logic.diagrams import class_diagram, design_views

ROOT = Path(__file__).parent.parent
KEYS = ["fichas", "clases", "secuencia", "estados", "datos", "sistema", "api", "escala", "decisiones"]

AGENDA = Card("Agenda", "dominio", "guarda los contactos.", ("contactos (lista)",),
              ("añadir(c): falla si ya existe", "buscar(texto): lista"), ("Contacto",))
CONTACTO = Card("Contacto", "Dominio", "los datos de una persona.", ("nombre (texto)",), ("validar()",))
VISTA = Card("VistaAgenda", "frontera", "enseña la lista.", collaborators=("Agenda", "Nadie"))
REPO = Card("Repositorio", "efectos", "guarda en SQLite.")
IREPO = Card("Almacén", "", "dónde se guarda.")


def test_el_diagrama_de_clases_sale_de_fichas_y_relaciones():
    text = class_diagram((AGENDA, CONTACTO, VISTA, REPO, IREPO),
                         (Relation("Agenda", "contiene", "Contacto", "1 a *"), Relation("Repositorio", "implementa", "Almacén")))
    assert text.startswith("```mermaid\nclassDiagram")
    assert "  namespace Dominio {\n    class Agenda {\n      contactos: lista\n      añadir(c)\n      buscar(texto)\n    }" in text
    assert "    class Contacto {" in text  # «Dominio» con mayúscula también es el rol dominio
    assert "  namespace Frontera {\n    class VistaAgenda\n  }" in text
    assert "  class Almacén" in text  # sin rol, fuera de los grupos (las tildes valen en clases)
    assert '  Agenda "1" *-- "*" Contacto : contiene' in text  # rombo negro en el lado del todo
    assert "  Almacén <|.. Repositorio" in text  # el triángulo apunta a la interfaz
    assert "  VistaAgenda --> Agenda : usa" in text  # «Colabora con» sin relación en la tabla
    assert text.count("Agenda --> Contacto") == 0  # ya están unidas por «contiene»: no se repite


def test_los_simbolos_que_mermaid_interpreta_se_quitan():
    card = Card("Mi Clase", responsibility="x", attributes=('datos {"a"}',), methods=("ver<T>(): ~algo",))
    text = class_diagram((card,), ())
    assert "class Mi_Clase {" in text and 'datos a' in text and "verT()" in text and "~" not in text


def test_nueve_vistas_y_las_vacias_dicen_cuando_llegan():
    views = design_views(None, None)
    assert [v.key for v in views] == KEYS
    assert all(not v.body and v.empty and "Cómo se lee" in v.how for v in views)
    assert "parte 6" in views[4].empty  # el modelo de datos llega en la parte de Datos


def test_las_vistas_del_diseño_de_grasp():
    with open(ROOT / "DISEÑO.md", encoding="utf-8") as f:
        views = {v.key: v for v in design_views(None, f.read())}
    assert "### Design (dominio)" in views["fichas"].body and "**Invariantes**" in views["fichas"].body
    assert "class ChatService" in views["clases"].body
    assert "erDiagram" in views["datos"].body and "**Datos**" in views["datos"].body
    assert "flowchart" in views["sistema"].body
    assert "| Grupo | Operaciones |" in views["api"].body
    assert not views["estados"].body


def test_un_proyecto_antiguo_enseña_su_pseudocodigo_como_secuencia():
    old = "## Clases\n### A\n- Responsabilidad: x\n## Pseudocódigo\n```text\nA.hacer()\n```\n"
    views = {v.key: v for v in design_views(old, None)}
    assert "**Pseudocódigo**" in views["secuencia"].body and "A.hacer()" in views["secuencia"].body
    assert "class A" in views["clases"].body


def test_el_servicio_da_las_vistas_y_los_avisos(tmp_path):
    services = build_services(None, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    with pytest.raises(WorkspaceError):
        services.design.view()
    project = tmp_path / "p"
    project.mkdir()
    (project / "DISEÑO.md").write_text("## Fichas de clase\n### A\n- Responsabilidad: x\n\n## Relaciones\n\n"
                                       "| Desde | Relación | Hacia | Multiplicidad |\n|---|---|---|---|\n| A | usa | B |  |\n",
                                       encoding="utf-8")
    services.project.open_workspace(str(project))
    data = services.design.view()
    assert [v["key"] for v in data["views"]] == KEYS
    assert len(data["problems"]) == 1 and "«B»" in data["problems"][0]
