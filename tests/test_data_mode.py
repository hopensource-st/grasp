from grasp.app.services import build_services
from grasp.effects.conversation_store import ConversationStore
from grasp.logic.data_question import is_data_question
from grasp.effects.profile_detection import detect_profile
from grasp.domain.project_profile import DATOS, MVC


def test_reconoce_preguntas_de_datos():
    assert is_data_question("¿Uso una prueba t o Mann-Whitney para comparar dos tiendas?")
    assert is_data_question("Cómo calculo la MEDIANA por grupo en un DataFrame")
    assert is_data_question("en R, ¿cómo hago una regresión logística?")
    assert not is_data_question("¿Cómo separo el controlador de la vista?")
    assert not is_data_question("Guardar los contactos en una base de datos SQLite")
    assert not is_data_question("multimedia y remedia")  # "media" solo como palabra


def test_detecta_proyectos_de_datos(tmp_path):
    notebooks = tmp_path / "analisis"
    (notebooks / "notebooks").mkdir(parents=True)
    (notebooks / "notebooks" / "eda.ipynb").write_text("{}", encoding="utf-8")
    assert detect_profile(notebooks) is DATOS

    cookiecutter = tmp_path / "cc"  # src/models/ son modelos estadísticos, no la capa Modelo de MVC
    (cookiecutter / "src" / "models").mkdir(parents=True)
    (cookiecutter / "requirements.txt").write_text("pandas\nscikit-learn\n", encoding="utf-8")
    assert detect_profile(cookiecutter) is DATOS

    app = tmp_path / "app"  # aplicación MVC que usa pandas: sigue siendo MVC
    (app / "views").mkdir(parents=True)
    (app / "requirements.txt").write_text("pandas\n", encoding="utf-8")
    assert detect_profile(app) is MVC


class FakeClient:
    model = "fake:7b"

    def __init__(self):
        self.received = []

    def stream_chat(self, messages):
        self.received = messages
        yield "Respuesta."


def _system(client) -> list[str]:
    return [m.content for m in client.received if m.role == "system"]


def test_pregunta_de_datos_lleva_su_guion_sin_carpeta(tmp_path):
    client = FakeClient()
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    conv = controller.store.create()
    "".join(controller.chat.send(conv.id, "¿Qué prueba uso para ver si la media de dos grupos difiere?"))
    assert "MODO DATOS" in _system(client)[-1]  # al final, como los demás guiones
    "".join(controller.chat.send(conv.id, "¿Cómo separo el controlador de la vista?"))
    assert not any("MODO DATOS" in s for s in _system(client))


def test_proyecto_de_datos_sin_requisitos_no_empuja_el_proceso(tmp_path):
    project = tmp_path / "analisis"
    project.mkdir()
    (project / "eda.ipynb").write_text("{}", encoding="utf-8")
    client = FakeClient()
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192)
    controller.project.open_workspace(str(project))
    "".join(controller.chat.send(controller.store.create().id, "¿Cómo comparo estos dos grupos?"))
    system = _system(client)
    assert "MODO DATOS" in system[-1]  # en un proyecto de datos, aunque no diga palabras de datos
    assert not any("FASE ACTUAL: REQUISITOS" in s for s in system)
    assert any("Proyecto de análisis de datos" in s for s in system)
