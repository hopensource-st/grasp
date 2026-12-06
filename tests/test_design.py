"""domain/design.py: DISEÑO.md como tipos, de ida y vuelta."""
from pathlib import Path

import pytest

from grasp.domain.design import Card, Design, DesignError, Relation, multiplicity_problem

ROOT = Path(__file__).parent.parent
DOCS = [p for p in ROOT.glob("**/*.md") if not {".venv", "referencias", "node_modules", "dist", "build"} & set(p.parts)]

SMALL = """# Agenda

Texto de introducción.

## Fichas de clase

### Agenda
- Rol: modelo
- Responsabilidad: guarda los contactos.
- Atributos: contactos (lista de Contacto)
- Métodos: añadir(c: Contacto), buscar(texto): lista, falla si el texto está vacío
- Colabora con: Contacto

### Contacto
- Responsabilidad: los datos de una persona.
Una nota escrita a mano.

```python
### esto no es una ficha
```

## Relaciones

| Desde | Relación | Hacia | Multiplicidad |
|---|---|---|---|
| Agenda | contiene | Contacto | 1 a * |

## Otra sección
Sin tocar.
"""


def read(path: Path) -> str:
    with open(path, encoding="utf-8", newline="") as f:  # newline="": los \r\n se quedan como están
        return f.read()


@pytest.mark.parametrize("path", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_leer_y_volver_a_escribir_deja_el_documento_igual(path):
    text = read(path)
    assert Design.parse(text).render() == text


@pytest.mark.parametrize("text", [SMALL, SMALL.replace("\n", "\r\n"), SMALL.rstrip("\n"), "", "### Solo\n- Responsabilidad: x"])
def test_ida_y_vuelta_con_casos_raros(text):
    assert Design.parse(text).render() == text


def test_lee_las_fichas_de_grasp():
    design = Design.parse(read(ROOT / "DISEÑO.md"))
    card = design.card("Design")
    assert card.role == "dominio"
    assert card.methods[:3] == ("parse(texto): Design", "render(): texto", "with_card(ficha, nombre_anterior)")
    assert card.methods[-1] == "problems(): avisos de lo escrito a mano"
    assert card.collaborators == ()
    assert "nombre único" in card.invariants
    assert design.card("Session").collaborators == ("Workspace", "ProjectProfile", "DocsStore", "Snapshots")
    assert "API local" not in [c.name for c in design.cards]  # un ### sin responsabilidad no es una ficha


def test_lee_campos_listas_relaciones_y_notas():
    design = Design.parse(SMALL)
    assert [c.name for c in design.cards] == ["Agenda", "Contacto"]
    agenda = design.card("agenda")  # sin distinguir mayúsculas
    assert agenda.methods == ("añadir(c: Contacto)", "buscar(texto): lista, falla si el texto está vacío")
    assert design.card("Contacto").notes == "Una nota escrita a mano."
    assert design.relations == (Relation("Agenda", "contiene", "Contacto", "1 a *"),)


def test_encuentra_los_diagramas_y_su_seccion():
    kinds = {(d.section, d.kind) for d in Design.parse(read(ROOT / "DISEÑO.md")).diagrams}
    assert ("Datos", "erDiagram") in kinds
    assert ("Arquitectura de alto nivel", "flowchart") in kinds


def test_cambiar_una_ficha_solo_reescribe_esa_ficha():
    design = Design.parse(SMALL)
    contacto = design.card("Contacto")
    changed = design.with_card(Card("Contacto", responsibility="los datos de una persona.",
                                    attributes=("nombre", "teléfono"), notes=contacto.notes)).render()
    assert changed.replace("- Atributos: nombre, teléfono\n- Colabora con: nadie\n- Notas: Una nota escrita a mano.\n",
                           "Una nota escrita a mano.\n") == SMALL
    assert Design.parse(changed).card("Contacto").attributes == ("nombre", "teléfono")


def test_una_ficha_nueva_va_detras_de_las_demas_y_se_vuelve_a_leer_igual():
    card = Card("Vista", "vista", "enseña los contactos.", methods=("mostrar(lista)",), collaborators=("Agenda",))
    text = Design.parse(SMALL).with_card(card).render()
    assert text.index("### Vista") < text.index("## Relaciones")
    assert Design.parse(text).card("Vista") == card


def test_sin_fichas_crea_la_seccion_y_respeta_los_saltos_de_linea():
    text = "# Proyecto\r\n\r\nNada aún.\r\n"
    out = Design.parse(text).with_card(Card("Pedido", responsibility="un pedido.")).render()
    assert out.startswith(text)
    assert "## Fichas de clase\r\n\r\n### Pedido\r\n" in out
    assert "\n" not in out.replace("\r\n", "")


def test_una_relacion_con_una_ficha_que_no_existe_da_un_error_que_lo_explica():
    with pytest.raises(DesignError, match="No hay ninguna ficha «Factura».*Crea antes su ficha"):
        Design.parse(SMALL).with_relation(Relation("Agenda", "usa", "Factura"))


@pytest.mark.parametrize("bad, expected", [
    (Relation("Agenda", "conoce", "Contacto"), "no es un tipo de relación"),
    (Relation("Agenda", "usa", "Contacto", "muchos"), "no se entiende"),
    (Relation("Agenda", "usa", "Contacto", "3..1 a 1"), "no se entiende"),
    (Relation("Agenda", "contiene", "Contacto", "1 a *"), "ya está"),
])
def test_relaciones_que_no_valen(bad, expected):
    with pytest.raises(DesignError, match=expected):
        Design.parse(SMALL).with_relation(bad)


def test_añadir_y_quitar_relaciones():
    design = Design.parse(SMALL).with_relation(Relation("Contacto", "Usa", "Agenda", "0..1 a 1"))
    assert Relation("Contacto", "usa", "Agenda", "0..1 a 1") in Design.parse(design.render()).relations
    back = design.without_relation(Relation("Contacto", "usa", "Agenda", "0..1 a 1"))
    assert back.relations == Design.parse(SMALL).relations


def test_la_primera_relacion_crea_su_tabla():
    design = Design.parse("### A\n- Responsabilidad: a\n").with_card(Card("B", responsibility="b"))
    text = design.with_relation(Relation("A", "hereda de", "B")).render()
    assert "## Relaciones\n\n| Desde | Relación | Hacia | Multiplicidad |\n|---|---|---|---|\n| A | hereda de | B |  |\n" in text


def test_renombrar_una_ficha_arrastra_sus_relaciones():
    design = Design.parse(SMALL)
    renamed = design.with_card(Card("Persona", responsibility="los datos de una persona."), old_name="Contacto")
    assert renamed.relations == (Relation("Agenda", "contiene", "Persona", "1 a *"),)
    with pytest.raises(DesignError, match="nombre único"):
        design.with_card(Card("Agenda", responsibility="x"), old_name="Contacto")


def test_no_se_borra_una_ficha_que_esta_en_relaciones():
    design = Design.parse(SMALL)
    with pytest.raises(DesignError, match="aparece en 1 relación"):
        design.without_card("Contacto")
    assert design.without_relation(design.relations[0]).without_card("Contacto").card("Contacto") is None


def test_una_ficha_necesita_nombre_y_responsabilidad():
    with pytest.raises(DesignError, match="responsabilidad"):
        Design.parse(SMALL).with_card(Card("Vista"))


def test_lo_escrito_a_mano_que_no_cumple_las_reglas_sale_en_problems():
    text = SMALL.replace("| Agenda | contiene | Contacto | 1 a * |", "| Agenda | contiene | Factura | 1 a muchos |")
    problems = Design.parse(text).problems()
    assert len(problems) == 1 and "Factura" in problems[0]


@pytest.mark.parametrize("text, ok", [("", True), ("1 a *", True), ("0..1 a 1..*", True), ("2..5 a 1", True),
                                      ("*", False), ("1 a muchos", False), ("5..2 a 1", False)])
def test_multiplicidad(text, ok):
    assert (multiplicity_problem(text) is None) is ok
