from grasp.logic import python_merge
from grasp.app.proposals import plan_changes
from grasp.domain.file_change import FileEdit
from grasp.effects.workspace import Workspace

ORIGINAL = '''\
import json


class Banco:
    """Gestiona cuentas."""

    comision = 1

    def __init__(self):
        self.cuentas = {}

    def abrir(self, nombre):
        self.cuentas[nombre] = 0

    def ingresar(self, nombre, cantidad):
        self.cuentas[nombre] += cantidad


def exportar(banco):
    return json.dumps(banco.cuentas)
'''


def test_cambiar_un_metodo_conserva_el_resto():
    snippet = ("class Banco:\n    def ingresar(self, nombre, cantidad):\n        if cantidad <= 0:\n"
               "            raise ValueError('cantidad no válida')\n        self.cuentas[nombre] += cantidad\n")
    merged = python_merge.merge(ORIGINAL, snippet)
    assert "raise ValueError" in merged
    assert "def abrir(self, nombre):" in merged and "def exportar(banco):" in merged and "comision = 1" in merged
    assert merged.count("def ingresar") == 1


def test_metodo_nuevo_se_anade_al_final_de_la_clase():
    snippet = "class Banco:\n    def cerrar(self, nombre):\n        del self.cuentas[nombre]\n"
    merged = python_merge.merge(ORIGINAL, snippet)
    assert merged.index("def cerrar") < merged.index("def exportar")  # dentro de la clase, antes de la función
    assert "def ingresar" in merged


def test_docstring_atributo_import_y_funcion():
    snippet = ('import csv\n\nclass Banco:\n    """Gestiona las cuentas del banco."""\n    comision = 2\n\n'
               'def exportar(banco):\n    return json.dumps(banco.cuentas, indent=2)\n')
    merged = python_merge.merge(ORIGINAL, snippet)
    assert merged.startswith("import json\nimport csv\n")
    assert '"""Gestiona las cuentas del banco."""' in merged and "Gestiona cuentas." not in merged
    assert "comision = 2" in merged and "comision = 1" not in merged
    assert "indent=2" in merged and "def abrir" in merged


def test_metodos_de_relleno_no_borran_el_codigo_real():
    snippet = "class Banco:\n    def abrir(self, nombre):\n        ...\n\n    def ingresar(self, nombre, cantidad):\n        pass\n"
    assert python_merge.merge(ORIGINAL, snippet) is None  # solo huecos: nada que encajar


def test_decoradores_se_conservan_y_sustituyen():
    original = "class A:\n    @property\n    def x(self):\n        return 1\n\n    def y(self):\n        return 2\n"
    merged = python_merge.merge(original, "class A:\n    @property\n    def x(self):\n        return 10\n")
    assert merged.count("@property") == 1 and "return 10" in merged and "def y" in merged


def test_fragmento_o_archivo_completo():
    assert python_merge.is_partial(ORIGINAL, "class Banco:\n    def abrir(self, n):\n        pass\n")
    assert not python_merge.is_partial(ORIGINAL, ORIGINAL.replace("+= cantidad", "+= cantidad * 1"))
    assert not python_merge.is_partial(ORIGINAL, "esto no es python (")


def test_plan_changes_encaja_fragmentos_y_lo_marca(tmp_path):
    (tmp_path / "banco.py").write_text(ORIGINAL, encoding="utf-8")
    snippet = "class Banco:\n    def abrir(self, nombre):\n        self.cuentas.setdefault(nombre, 0)\n"
    changes, errors = plan_changes(Workspace(tmp_path), [FileEdit("banco.py", snippet)])
    assert errors == [] and changes[0].merged
    assert "setdefault" in changes[0].new and "def exportar" in changes[0].new


def test_puntos_suspensivos_entre_metodos_se_aceptan_y_dentro_de_un_metodo_no(tmp_path):
    (tmp_path / "banco.py").write_text(ORIGINAL, encoding="utf-8")
    ws = Workspace(tmp_path)
    entre = "class Banco:\n    # ... resto de métodos igual\n\n    def abrir(self, nombre):\n        self.cuentas.setdefault(nombre, 0)\n"
    changes, errors = plan_changes(ws, [FileEdit("banco.py", entre)])
    assert errors == [] and "setdefault" in changes[0].new and "def ingresar" in changes[0].new
    dentro = "class Banco:\n    def ingresar(self, nombre, cantidad):\n        # ... código existente\n        print('hola')\n"
    changes, errors = plan_changes(ws, [FileEdit("banco.py", dentro)])
    assert changes == [] and "abreviado" in errors[0]


def test_resumen_de_cambios_por_nombre():
    nuevo = ORIGINAL.replace("self.cuentas[nombre] += cantidad", "self.cuentas[nombre] += abs(cantidad)")
    nuevo = nuevo.replace("def exportar(banco):\n    return json.dumps(banco.cuentas)\n", "")
    nuevo += "\n\ndef importar(texto):\n    return json.loads(texto)\n"
    summary = python_merge.describe_changes(ORIGINAL, nuevo)
    assert summary == ["Nuevo: `importar`", "Modificado: `Banco.ingresar`", "Eliminado: `exportar`"]
    assert python_merge.describe_changes(None, "class A:\n    pass\n") == ["Nuevo: `A`"]
    assert python_merge.describe_changes(ORIGINAL, "no es python (") == []


def test_la_propuesta_trae_resumen_contadores_y_aviso_de_eliminado(tmp_path):
    from grasp.app.services import build_services
    from grasp.effects.conversation_store import ConversationStore

    class Fake:
        model = "fake:7b"
        def stream_chat(self, messages):
            yield "archivo: banco.py\n```python\n" + ORIGINAL.replace("def exportar(banco):\n    return json.dumps(banco.cuentas)\n", "") + "```\n"

    (tmp_path / "banco.py").write_text(ORIGINAL, encoding="utf-8")
    controller = build_services(Fake(), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(tmp_path))
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "quita exportar", ["banco.py"], edit=True))
    change = controller.proposals.get(conv.id)["changes"][0]
    assert change["summary"] == ["Eliminado: `exportar`"] and change["removed"] >= 2 and change["added"] == 0
    assert any("Se elimina código entero" in w for w in controller.proposals.get(conv.id)["warnings"])


def test_archivo_completo_con_una_funcion_quitada_no_es_fragmento():
    sin_exportar = ORIGINAL.replace("def exportar(banco):\n    return json.dumps(banco.cuentas)\n", "")
    assert not python_merge.is_partial(ORIGINAL, sin_exportar)


def test_funcion_suelta_que_es_un_metodo_existente():
    snippet = "def ingresar(self, nombre, cantidad):\n    if cantidad <= 0:\n        raise ValueError('no')\n    self.cuentas[nombre] += cantidad\n"
    merged = python_merge.merge(ORIGINAL, snippet)
    assert "        if cantidad <= 0:" in merged       # dentro de la clase, con su sangría
    assert merged.count("def ingresar") == 1 and "\ndef ingresar" not in merged
    assert python_merge.describe_changes(ORIGINAL, merged) == ["Modificado: `Banco.ingresar`"]
