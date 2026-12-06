import pytest

from grasp.logic.code_checks import added_lines, check, check_change

from test_study_plan import _controller


@pytest.mark.parametrize("code, kind", [
    ('PASSWORD = "1234"\n', "secret"),
    ('api_key: str = "abc"\n', "secret"),
    ('cur.execute(f"SELECT * FROM t WHERE id = {x}")\n', "sql"),
    ('cur.execute("SELECT * FROM t WHERE n = \'" + n + "\'")\n', "sql"),
    ('cur.execute("SELECT * FROM t WHERE id = %s" % x)\n', "sql"),
    ("eval(texto)\n", "eval"),
    ("import pickle\npickle.load(f)\n", "pickle"),
    ("import os\nos.system('ls ' + carpeta)\n", "shell"),
    ("subprocess.run(cmd, shell=True)\n", "shell"),
    ("try:\n    x()\nexcept:\n    pass\n", "bare_except"),
    ("try:\n    x()\nexcept Exception:\n    pass\n", "bare_except"),
    ("def f(lista=[]):\n    return lista\n", "mutable_default"),
    ("def f():\n" + "    x = 1\n" * 45, "long_function"),
])
def test_detecta_problemas_en_python(code, kind):
    assert [f.kind for f in check("app.py", code)] == [kind]


@pytest.mark.parametrize("code", [
    'cur.execute("SELECT * FROM t WHERE id = ?", (x,))\n',  # parámetros: bien
    'password = os.environ["DB_PASSWORD"]\n',
    'password = ""\n',
    "try:\n    x()\nexcept ValueError as e:\n    log(e)\n",
    "def f(lista=None):\n    return lista or []\n",
    "print('hola')\n",  # fuera del Modelo, print está bien
    "def a(:\n",  # a medio escribir: no se analiza
])
def test_codigo_correcto_no_da_avisos(code):
    assert check("app.py", code) == []


def test_print_en_el_modelo_es_problema_de_diseno():
    assert [f.kind for f in check("models/contacto.py", "print('guardado')\n")] == ["io_in_model"]


@pytest.mark.parametrize("code, kind", [
    ('String password = "1234";', "secret"),
    ('String q = "SELECT * FROM t WHERE id = " + id;', "sql"),
    ("try { x(); } catch (Exception e) { }", "empty_catch"),
])
def test_java_y_csharp(code, kind):
    assert [f.kind for f in check("App.java", code)] == [kind]
    assert [f.kind for f in check("App.cs", code)] == [kind]


def test_solo_mira_las_lineas_nuevas():
    old = 'PASSWORD = "viejo"\n'
    new = old + "eval(x)\n"
    assert added_lines(old, new) == {2}
    assert [f.kind for f in check_change("app.py", old, new)] == ["eval"]  # el secreto ya estaba


def test_revisar_ensena_los_avisos_y_se_los_pasa_al_modelo(tmp_path):
    controller, client, project = _controller(tmp_path)
    (project / "contacto.py").write_text('class Contacto:\n    pass\n\nCLAVE = "1234"\n', encoding="utf-8")
    conv = controller.store.create()
    reply = "".join(controller.chat.send(conv.id, "Revisa", review=True))
    assert "Avisos automáticos" in reply and "contacto.py:4" in reply
    assert "contacto.py:4" in [m for m in client.received if m.role == "system"][-1].content
    assert "Avisos automáticos" in controller.store.get(conv.id).messages[-1].content  # queda en el historial
