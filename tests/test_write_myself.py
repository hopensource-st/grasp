"""«Lo escribo yo» (logic/write_myself.py): sin el interruptor, Editar escribe código; con él, solo documentos y tests."""
from grasp.domain.file_change import FileChange
from grasp.domain.project_profile import MVC, ROLES
from grasp.logic.tutor_context import Situation, mode_instructions
from grasp.logic.write_myself import is_test, split_own_code

OLD = "".join(f"x{i} = {i}\n" for i in range(40))
NEW = "".join(f"x{i} = {i + 100}\n" for i in range(40))


def test_con_lo_escribo_yo_el_codigo_no_se_toca_y_se_ofrece_escribirlo():
    doc = FileChange("DISEÑO.md", OLD, NEW)
    test = FileChange("tests/test_datos.py", None, OLD)
    small = FileChange("models/datos.py", OLD, OLD.replace("x0 = 0", "x0 = 1"))
    new_code = FileChange("models/nuevo.py", None, "x = 1\n")
    allowed, blocked = split_own_code([doc, test, small, new_code], MVC)
    assert allowed == [doc, test]
    assert len(blocked) == 2 and "`models/datos.py`" in blocked[0] and "«Revisar mi intento»" in blocked[0]


def test_que_es_un_test():
    assert is_test("src/test_algo.py") and is_test("app/src/test/java/ContactoTest.java") and not is_test("models/testigo.py")


def test_el_modelo_solo_recibe_la_regla_con_el_interruptor():
    normal = mode_instructions(Situation(profile=ROLES, mode="edit", has_workspace=True))
    mine = mode_instructions(Situation(profile=ROLES, mode="edit", has_workspace=True, write_myself=True))
    assert "LO ESCRIBO YO" not in normal and "LÍMITE" not in normal  # sin interruptor, ni límite ni regla
    assert "LO ESCRIBO YO" in mine and "«Revisar mi intento»" in mine
