import pytest

from grasp.app.services import build_services
from grasp.logic.code_checks import check
from grasp.logic.naming import naming_problem
from grasp.effects.project_files import read_sources
from grasp.logic.code_structure import analyze, find_violations
from grasp.effects.conversation_store import ConversationStore
from grasp.logic.error_trace import find_trace
from grasp.effects.profile_detection import detect_profile
from grasp.domain.project_profile import (ANDROID, DATA_LAYER, OTHER, RESOURCES, SCREEN, VIEWMODEL, MVC)
from grasp.effects.workspace import Workspace

PKG = "app/src/main/java/com/ejemplo/agenda"
RES = "app/src/main/res"


def write(root, files):
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


@pytest.fixture
def android_root(tmp_path):
    return write(tmp_path / "Agenda", {
        "settings.gradle.kts": 'include(":app")\n',
        "local.properties": "sdk.dir=C:/Android\nMAPS_KEY=secreta\n",
        "app/src/main/AndroidManifest.xml":
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '  <application android:label="@string/app_name">\n'
            '    <activity android:name=".ui.MainActivity" android:exported="true" />\n'
            '  </application>\n</manifest>\n',
        f"{PKG}/ui/MainActivity.kt":
            "package com.ejemplo.agenda.ui\n\nimport androidx.appcompat.app.AppCompatActivity\n\n"
            "class MainActivity : AppCompatActivity() {\n"
            "    private lateinit var binding: ActivityMainBinding\n"
            "    private val viewModel: ContactosViewModel by viewModels()\n}\n",
        f"{PKG}/ui/ContactosViewModel.kt":
            "package com.ejemplo.agenda.ui\n\nimport androidx.lifecycle.ViewModel\n"
            "import com.ejemplo.agenda.data.ContactoRepository\n\n"
            "class ContactosViewModel(private val repo: ContactoRepository) : ViewModel()\n",
        f"{PKG}/data/ContactoRepository.kt":
            "package com.ejemplo.agenda.data\n\nclass ContactoRepository(private val dao: ContactoDao)\n",
        f"{PKG}/data/ContactoDao.kt":
            "package com.ejemplo.agenda.data\n\n@Dao\ninterface ContactoDao\n",
        f"{PKG}/data/Atajo.java":  # infracción: los datos no deben conocer las pantallas
            "package com.ejemplo.agenda.data;\n\nimport com.ejemplo.agenda.ui.MainActivity;\n\n"
            "public class Atajo { MainActivity pantalla; }\n",
        f"{PKG}/Utilidades.kt": "package com.ejemplo.agenda\n\nfun formatear(t: String) = t.trim()\n",
        f"{RES}/layout/activity_main.xml":
            '<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '  <include layout="@layout/item_contacto" />\n</LinearLayout>\n',
        f"{RES}/layout/item_contacto.xml": "<TextView />\n",
        f"{RES}/values/strings.xml": '<resources><string name="app_name">Agenda</string></resources>\n',
        f"{RES}/drawable/ic_launcher_background.xml": "<vector />\n",
        "app/build/intermediates/R.txt": "basura",
    })


def _workspace(root):
    return Workspace(root, ANDROID.ignored_dirs, ANDROID.listed_suffixes)


def test_detecta_android(android_root, tmp_path):
    assert detect_profile(android_root) is ANDROID
    assert detect_profile(write(tmp_path / "solo", {"src/main/AndroidManifest.xml": "<manifest />"})) is ANDROID
    assert detect_profile(tmp_path / "solo" / "src") is MVC


def test_lista_codigo_y_xml_sin_iconos_ni_claves(android_root):
    files = _workspace(android_root).list_files()
    assert "app/src/main/AndroidManifest.xml" in files and f"{RES}/layout/activity_main.xml" in files
    assert "settings.gradle.kts" in files
    assert not any("drawable" in f or "build/" in f or f == "local.properties" for f in files)


def test_capas_de_android(android_root):
    layers = {f.path.rsplit("/", 1)[-1]: f.layer for f in analyze(read_sources(_workspace(android_root), ANDROID), ANDROID)}
    assert layers == {"MainActivity.kt": SCREEN, "ContactosViewModel.kt": VIEWMODEL, "ContactoRepository.kt": DATA_LAYER,
                      "ContactoDao.kt": DATA_LAYER, "Atajo.java": DATA_LAYER, "Utilidades.kt": OTHER,
                      "AndroidManifest.xml": RESOURCES, "activity_main.xml": RESOURCES, "item_contacto.xml": RESOURCES,
                      "strings.xml": RESOURCES}


def test_conexiones_entre_codigo_y_xml(android_root):
    files = analyze(read_sources(_workspace(android_root), ANDROID), ANDROID)
    uses = {f.path.rsplit("/", 1)[-1]: {u.rsplit("/", 1)[-1] for u in f.uses} for f in files}
    assert uses["MainActivity.kt"] == {"activity_main.xml", "ContactosViewModel.kt"}  # View Binding y mismo paquete
    assert uses["ContactosViewModel.kt"] == {"ContactoRepository.kt"}  # import de Kotlin, sin ";"
    assert uses["ContactoRepository.kt"] == {"ContactoDao.kt"}
    assert uses["AndroidManifest.xml"] == {"MainActivity.kt"}  # android:name=".ui.MainActivity"
    assert uses["activity_main.xml"] == {"item_contacto.xml"}  # <include layout="@layout/...">
    violations = find_violations(files, ANDROID)
    assert [(v.source.path.rsplit("/", 1)[-1], v.target.path.rsplit("/", 1)[-1]) for v in violations] == \
           [("Atajo.java", "MainActivity.kt")]


def test_el_tutor_recibe_las_notas_de_android_y_la_parte_xml(android_root, tmp_path):
    class Client:
        model = "fake:7b"
        received = []

        def stream_chat(self, messages):
            Client.received = messages
            yield "ok"

    # proceso antiguo (Clases, Pseudocódigo...) más lo que el nuevo añade: la siguiente parte son los recursos XML
    (android_root / "REQUISITOS.md").write_text("# Agenda\n## Objetivo\nx\n## Requisitos funcionales\nx\n"
                                                "## Escala\nx\n## Contratos\nx\n## Datos\nx\n## Relaciones\nx\n"
                                                "## Estados\nx\n## Blindar\nx\n"
                                                "## Casos de uso\nx\n## Seguridad\nx\n## Clases\nx\n## Arquitectura\nx\n## Pseudocódigo\nx\n"
                                                "## Stack tecnológico\nKotlin y Views\n", encoding="utf-8")
    controller = build_services(Client(), ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(android_root))
    assert controller.session.profile is ANDROID
    "".join(controller.chat.send(controller.store.create().id, "¿Qué sigue?"))
    system = [m.content for m in Client.received if m.role == "system"]
    assert any("Proyecto Android" in s for s in system)
    assert any("RECURSOS XML" in s for s in system)


def test_avisos_de_seguridad_en_kotlin_y_xml():
    kinds = lambda path, code: [f.kind for f in check(path, code)]
    assert kinds("Api.kt", 'const val API_KEY = "abc123"\n') == ["secret"]
    assert kinds("Dao.kt", 'db.rawQuery("SELECT * FROM c WHERE id = $id", null)\n') == ["sql"]
    manifest = '<application android:usesCleartextTraffic="true" android:debuggable="true">\n'
    assert sorted(kinds("AndroidManifest.xml", manifest)) == ["cleartext", "debuggable"]
    assert kinds("activity_main.xml", '<TextView android:text="Hola" />\n') == ["hardcoded_text"]
    assert kinds("activity_main.xml", '<TextView android:text="@string/hola" />\n') == []


def test_nombres_de_kotlin_y_de_recursos():
    assert "PascalCase" in naming_problem("app/src/main/java/com/x/main_activity.kt")
    assert naming_problem("app/src/main/java/com/x/MainActivity.kt") is None
    assert "minúsculas" in naming_problem("app/src/main/res/layout/ActivityMain.xml")
    assert naming_problem("app/src/main/res/layout/activity_main.xml") is None
    assert naming_problem("app/src/main/AndroidManifest.xml") is None
    assert "res/layout" in ANDROID.misplaced("app/src/main/res/values/activity_main.xml")
    assert ANDROID.misplaced("app/src/main/res/layout-land/activity_main.xml") is None


def test_traza_de_kotlin(android_root):
    files = _workspace(android_root).list_files()
    trace = find_trace("java.lang.NullPointerException: x\n"
                       "    at com.ejemplo.agenda.ui.MainActivity.onCreate(MainActivity.kt:5)\n", files)
    assert trace and trace.frames[0].path == f"{PKG}/ui/MainActivity.kt" and trace.frames[0].line == 5
