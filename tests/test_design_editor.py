"""El editor de diseño (app/design.py): guarda sobre el documento recién leído, pasa las fichas del proceso antiguo
a DISEÑO.md sin perder su texto y deshace el último cambio."""
import pytest

from grasp.app.design import MOVED_TEXT
from grasp.app.services import build_services
from grasp.domain.design import Design, DesignError, Relation
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.workspace import WorkspaceError

AGENDA = {"type": "ficha", "name": "Agenda", "role": "dominio", "responsibility": "guarda los contactos.",
          "methods": ["añadir(c)"], "collaborators": ["Contacto"]}
CONTACTO = {"type": "ficha", "name": "Contacto", "responsibility": "los datos de una persona."}
CONTAINS = {"type": "relacion", "origin": "Agenda", "kind": "contiene", "target": "Contacto", "multiplicity": "1 a *"}


@pytest.fixture
def project(tmp_path):
    services = build_services(None, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    folder = tmp_path / "p"
    folder.mkdir()
    services.project.open_workspace(str(folder))
    return services.design, folder


def _read(folder, name="DISEÑO.md"):
    return (folder / name).read_text(encoding="utf-8")


def test_sin_carpeta_no_hay_editor(tmp_path):
    services = build_services(None, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    with pytest.raises(WorkspaceError):
        services.design.save(AGENDA)


def test_crea_el_documento_y_respeta_lo_escrito_a_mano(project):
    design, folder = project
    design.save(CONTACTO)
    assert _read(folder).startswith("## Fichas de clase\n\n### Contacto\n")
    # la persona escribe a mano mientras el editor está abierto: se conserva
    (folder / "DISEÑO.md").write_text("# Mi diseño\nUna idea mía.\n\n" + _read(folder), encoding="utf-8")
    data = design.save(AGENDA)
    text = _read(folder)
    assert "Una idea mía." in text and "### Agenda\n- Rol: dominio" in text
    assert data["can_undo"] and data["error"] is None
    assert "class Agenda" in next(v for v in data["views"] if v["key"] == "clases")["body"]


def test_conserva_los_saltos_de_linea_de_windows(project):
    design, folder = project
    (folder / "DISEÑO.md").write_bytes("# Diseño\r\n\r\nTexto.\r\n".encode("utf-8"))
    design.save(CONTACTO)
    raw = (folder / "DISEÑO.md").read_bytes()
    assert b"\r\r" not in raw and raw.count(b"\n") == raw.count(b"\r\n")


def test_un_error_no_escribe_nada(project):
    design, folder = project
    design.save(CONTACTO)
    before = _read(folder)
    with pytest.raises(DesignError):
        design.save(CONTAINS)  # no hay ficha Agenda
    assert _read(folder) == before
    preview = design.preview(CONTAINS)
    assert "Agenda" in preview["error"]


def test_la_vista_previa_no_guarda(project):
    design, folder = project
    data = design.preview(CONTACTO)
    assert "class Contacto" in next(v for v in data["views"] if v["key"] == "clases")["body"]
    assert not (folder / "DISEÑO.md").exists()


def test_relaciones_y_quitar(project):
    design, folder = project
    for op in (CONTACTO, AGENDA, CONTAINS):
        design.save(op)
    assert "| Agenda | contiene | Contacto | 1 a * |" in _read(folder)
    with pytest.raises(DesignError):
        design.save(CONTACTO, remove=True)  # aún está en una relación
    design.save(CONTAINS, remove=True)
    design.save(CONTACTO, remove=True)
    assert "### Contacto" not in _read(folder)


def test_deshacer_el_ultimo_cambio(project):
    design, folder = project
    design.save(CONTACTO)
    design.undo()
    assert not (folder / "DISEÑO.md").exists()  # no existía: deshacer lo quita
    with pytest.raises(WorkspaceError):
        design.undo()  # solo el último
    design.save(CONTACTO)
    design.save(AGENDA)
    (folder / "DISEÑO.md").write_text(_read(folder) + "\nAñadido a mano.\n", encoding="utf-8")
    with pytest.raises(WorkspaceError):
        design.undo()  # se perdería lo escrito a mano
    assert "Añadido a mano." in _read(folder)


def test_las_fichas_del_proceso_antiguo_pasan_a_diseño(project):
    design, folder = project
    old_card = "### Contacto\n- Responsabilidad: los datos de una persona.\n- Métodos:\n  - validar()\n"
    (folder / "REQUISITOS.md").write_text("# App\n## Objetivo\nUna agenda.\n\n## Clases\n\n" + old_card
                                          + "\n## Pseudocódigo\nnada\n", encoding="utf-8")
    design.save(AGENDA)
    requirements, new = _read(folder, "REQUISITOS.md"), _read(folder)
    assert "### Contacto" not in requirements and MOVED_TEXT in requirements
    assert "## Clases" in requirements and "## Pseudocódigo\nnada" in requirements  # el resto, intacto
    assert old_card in new  # con su texto tal cual, aunque el editor la escribiría de otra forma
    assert new.index("### Contacto") < new.index("### Agenda")
    design.undo()  # deshacer devuelve los dos documentos como estaban
    assert "### Contacto" in _read(folder, "REQUISITOS.md") and not (folder / "DISEÑO.md").exists()


def test_mover_no_repite_relaciones():
    origin = Design.parse("### A\n- Responsabilidad: x\n### B\n- Responsabilidad: y\n\n"
                          "| Desde | Relación | Hacia | Multiplicidad |\n|---|---|---|---|\n| A | usa | B |  |\n")
    rest, cards, relations = origin.taking_cards("Movidas.")
    assert rest.render().strip() == "Movidas."  # (la línea en blanco que había entre medias se queda)
    target = Design.parse("| Desde | Relación | Hacia | Multiplicidad |\n|---|---|---|---|\n| A | usa | B |  |\n")
    moved = target.with_moved(cards, relations)
    assert moved.relations == (Relation("A", "usa", "B"),) and [c.name for c in moved.cards] == ["A", "B"]
