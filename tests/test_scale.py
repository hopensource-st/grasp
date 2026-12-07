"""La calculadora de escala (domain/scale.py y DesignService.scale): cuentas a la vista y la sección «## Escala»."""
import pytest

from grasp.app.services import build_services
from grasp.domain.design_process import ESCALA
from grasp.domain.scale import Load, ScaleError, estimate, number, size, with_scale_section
from grasp.effects.conversation_store import ConversationStore


def test_cifras_a_la_española():
    assert [number(x) for x in (12345, 2.345, 0.0463, 0, 7)] == ["12.345", "2,3", "0,046", "0", "7"]
    assert [size(x) for x in (500, 1000, 4e6, 7.3e9)] == ["500 bytes", "1 KB", "4 MB", "7,3 GB"]


def test_las_cuentas_con_su_explicacion():
    e = estimate(Load(users=1000, actions=20, reads=80, item_bytes=1000))
    figures = {f.label: f for f in e.figures}
    assert figures["Peticiones por segundo (media)"].value == "0,23"
    assert "86.400" in figures["Peticiones por segundo (media)"].how
    assert figures["Peticiones por segundo (pico)"].value == "2,3"
    assert figures["Datos al día"].value == "4 MB" and "4.000 escrituras" in figures["Datos al día"].how
    assert figures["Datos en 5 años"].value == "7,3 GB"
    assert "SQLite sobra" in e.meaning[0]
    assert e.section.startswith("## Escala\n- Usuarios: 1.000 activos al día")


def test_lo_que_quiere_decir_cambia_con_la_carga():
    big = estimate(Load(users=50_000_000, actions=40, reads=95, item_bytes=2000))
    assert "particionar" in big.meaning[0]
    assert any("caché" in m for m in big.meaning)  # casi todo lecturas
    writes = estimate(Load(users=100, actions=10, reads=20, item_bytes=100))
    assert any("escrituras" in m for m in writes.meaning)


def test_datos_que_no_valen():
    for load in (Load(0, 10, 80, 1), Load(10, 10, 120, 1), Load(10, 10, 80, 1, peak=0.5)):
        with pytest.raises(ScaleError):
            estimate(load)


def test_la_seccion_va_en_su_sitio():
    doc = "# App\n## Requisitos funcionales\n- uno\n\n## Contratos\nx\n"
    placed = with_scale_section(doc, "## Escala\n- a\n")
    assert placed == "# App\n## Requisitos funcionales\n- uno\n\n## Escala\n- a\n\n## Contratos\nx\n"
    assert with_scale_section(placed, "## Escala\n- b\n") == placed.replace("- a", "- b")  # se sustituye
    assert with_scale_section("# App\nTexto.\n", "## Escala\n- a\n") == "# App\nTexto.\n\n## Escala\n- a\n"
    assert with_scale_section(None, "## Escala\n- a\n") == "## Escala\n- a\n"


def test_guardar_completa_la_parte_de_escala_y_se_deshace(tmp_path):
    services = build_services(None, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    folder = tmp_path / "p"
    folder.mkdir()
    (folder / "REQUISITOS.md").write_text("# App\n## Requisitos funcionales\n- uno\n", encoding="utf-8")
    services.project.open_workspace(str(folder))
    load = {"users": 1000, "actions": 20, "reads": 80, "item_bytes": 1000}
    assert "estimate" in services.design.scale(load) and "## Escala" not in (folder / "REQUISITOS.md").read_text(encoding="utf-8")
    data = services.design.scale(load, save=True)
    text = (folder / "REQUISITOS.md").read_text(encoding="utf-8")
    assert "## Escala\n- Usuarios: 1.000" in text and ESCALA.done_in({"escala"})
    assert "0,23" in next(v for v in data["views"] if v["key"] == "escala")["body"] and data["can_undo"]
    services.design.undo()
    assert "## Escala" not in (folder / "REQUISITOS.md").read_text(encoding="utf-8")
