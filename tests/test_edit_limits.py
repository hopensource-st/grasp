"""El límite del modo Editar (logic/edit_limits.py): documentos, tests y arreglos de hasta 10 líneas."""
from grasp.domain.file_change import FileChange
from grasp.domain.project_profile import MVC, ROLES
from grasp.logic.edit_limits import MAX_LINES, changed_lines, is_test, split_by_limit
from grasp.logic.tutor_context import Situation, mode_instructions

OLD = "".join(f"x{i} = {i}\n" for i in range(40))


def changed(n: int) -> str:
    lines = OLD.splitlines(keepends=True)
    return "".join(f"x{i} = {i + 100}\n" if i < n else line for i, line in enumerate(lines))


def test_contar_lineas():
    assert changed_lines(OLD, changed(3)) == 3
    assert changed_lines(OLD, OLD + "y = 1\n") == 1
    assert changed_lines(OLD, "") == 40          # borrar todo cuenta lo borrado
    assert changed_lines(OLD, None) == 40        # borrar el archivo, también


def test_un_cambio_de_30_lineas_no_se_aplica_y_se_ofrece_escribirlo():
    big, small = FileChange("models/datos.py", OLD, changed(30)), FileChange("models/otro.py", OLD, changed(MAX_LINES))
    allowed, blocked = split_by_limit([big, small], MVC)
    assert allowed == [small]
    assert "30 líneas" in blocked[0] and "`models/datos.py`" in blocked[0] and "«Revisar mi intento»" in blocked[0]


def test_documentos_y_tests_sin_limite_y_nada_de_codigo_nuevo():
    doc = FileChange("DISEÑO.md", OLD, changed(30))
    test = FileChange("tests/test_datos.py", None, OLD)
    new_code = FileChange("models/nuevo.py", None, "x = 1\n")
    allowed, blocked = split_by_limit([doc, test, new_code], MVC)
    assert allowed == [doc, test] and "archivo de código nuevo" in blocked[0]
    assert is_test("src/test_algo.py") and is_test("app/src/test/java/ContactoTest.java") and not is_test("models/testigo.py")


def test_el_modelo_conoce_el_limite():
    text = mode_instructions(Situation(profile=ROLES, mode="edit", has_workspace=True))
    assert f"hasta {MAX_LINES} líneas" in text and "NO crees archivos de código nuevos" in text
