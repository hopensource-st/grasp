from grasp.logic.error_trace import Frame, excerpt, find_trace

from test_study_plan import _controller

PROJECT = ["main.py", "models/cuenta.py", "grasp/__init__.py", "src/models/Cuenta.java", "Assets/Scripts/Player.cs"]

PYTHON = r"""Traceback (most recent call last):
  File "C:\Users\ana\agenda\main.py", line 8, in <module>
    cuenta.retirar(50)
  File "C:\Users\ana\agenda\models\cuenta.py", line 12, in retirar
    self.saldo = self.saldo / divisor
  File "C:\Python313\Lib\json\__init__.py", line 3, in loads
ZeroDivisionError: division by zero
"""

JAVA = """Exception in thread "main" java.lang.NullPointerException: Cannot invoke "String.length()"
\tat models.Cuenta.validar(Cuenta.java:21)
\tat Main.main(Main.java:5)
"""

UNITY = """NullReferenceException: Object reference not set to an instance of an object
Player.Update () (at Assets/Scripts/Player.cs:34)
"""


def test_python_el_sitio_mas_cercano_primero_y_sin_librerias():
    trace = find_trace(PYTHON, PROJECT)
    assert trace.error == "ZeroDivisionError: division by zero"
    assert trace.frames == [Frame("models/cuenta.py", 12), Frame("main.py", 8)]  # __init__.py de Python no cuenta


def test_java_solo_trae_el_nombre_del_archivo():
    trace = find_trace(JAVA, PROJECT)
    assert trace.error.startswith("java.lang.NullPointerException")
    assert trace.frames == [Frame("src/models/Cuenta.java", 21)]  # Main.java no está en el proyecto


def test_unity():
    trace = find_trace(UNITY, PROJECT)
    assert trace.error.startswith("NullReferenceException") and trace.frames == [Frame("Assets/Scripts/Player.cs", 34)]


def test_un_mensaje_normal_no_es_un_error():
    assert find_trace("¿Qué es un ValueError y cuándo se usa?", PROJECT) is None


def test_fragmento_numerado_con_la_linea_marcada():
    code = "\n".join(f"linea_{n}" for n in range(1, 31))
    lines = excerpt(code, 12).splitlines()
    assert lines[0].strip().startswith("4 |") and lines[-1].strip().startswith("20 |")
    assert [l for l in lines if l.startswith(">>")] == [">>   12 | linea_12"]


def test_el_tutor_recibe_donde_falla_y_el_guion(tmp_path):
    controller, client, project = _controller(tmp_path)
    error = f'Traceback (most recent call last):\n  File "{project / "contacto.py"}", line 2, in <module>\nNameError: name \'x\' is not defined\n'
    conv = controller.store.create()
    reply = "".join(controller.chat.send(conv.id, "Me sale esto:\n" + error))
    assert "Error detectado" in reply and "`contacto.py` (línea 2)" in reply
    system = [m.content for m in client.received if m.role == "system"]
    assert "MODO ERROR" in system[-1]
    assert any(">>    2 |     pass" in s for s in system)
    assert "Error detectado" in controller.store.get(conv.id).messages[-1].content  # queda en el historial
