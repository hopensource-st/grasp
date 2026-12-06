import pytest

from grasp.app.services import build_services
from grasp.app.describer import FileDescriber
from grasp.logic.map_render import render_map
from grasp.effects.project_files import read_sources
from grasp.logic.code_structure import analyze, find_violations
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.profile_detection import detect_profile
from grasp.domain.project_profile import (COMPONENT, DATA, EDITOR, LOGIC, MVC, UI, UNITY)
from grasp.effects.workspace import Workspace


def write(root, files):
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content) if isinstance(content, bytes) else path.write_text(content, encoding="utf-8")
    return root


@pytest.fixture
def unity_root(tmp_path):
    return write(tmp_path / "MiJuego", {
        "ProjectSettings/ProjectVersion.txt": "m_EditorVersion: 2022.3.0f1",
        "Assets/Scripts/Player.cs": "using UnityEngine;\npublic class Player : MonoBehaviour {\n"
                                    "  [SerializeField] private PlayerData data;\n  Health health = new Health(100);\n}\n",
        "Assets/Scripts/Player.cs.meta": "guid: 123",
        "Assets/Scripts/Data/PlayerData.cs": "using UnityEngine;\npublic class PlayerData : ScriptableObject { public float speed; }\n",
        "Assets/Scripts/Health.cs": "public class Health { public Health(int max) {} }\n",
        "Assets/Scripts/UI/HealthBar.cs": "using UnityEngine;\npublic class HealthBar : MonoBehaviour { Health target; }\n",
        "Assets/Editor/PlayerEditor.cs": "using UnityEditor;\n[CustomEditor(typeof(Player))]\n"
                                        "public class PlayerEditor : Editor {}\n",
        "Assets/Scripts/Cheats.cs": "public class Cheats { void Run() { PlayerEditor.Reset(); } }\n",  # infracción
        "Assets/Textures/hero.png": b"\x89PNG\r\n",
        "Library/ScriptAssemblies/Assembly-CSharp.dll": b"MZ",
        "Temp/cache.cs": "class Basura {}",
    })


def test_detecta_unity_y_mvc(unity_root, tmp_path):
    assert detect_profile(unity_root) is UNITY
    assert detect_profile(tmp_path) is MVC


def test_lista_solo_codigo_y_textos_utiles(unity_root):
    ws = Workspace(unity_root, UNITY.ignored_dirs, UNITY.listed_suffixes)
    files = ws.list_files()
    assert "Assets/Scripts/Player.cs" in files and "ProjectSettings/ProjectVersion.txt" in files
    assert not any(f.endswith((".meta", ".png", ".dll")) or f.startswith(("Library", "Temp")) for f in files)


def test_capas_de_unity(unity_root):
    ws = Workspace(unity_root, UNITY.ignored_dirs, UNITY.listed_suffixes)
    layers = {f.path.rsplit("/", 1)[-1]: f.layer for f in analyze(read_sources(ws, UNITY), UNITY)}
    assert layers == {"Player.cs": COMPONENT, "PlayerData.cs": DATA, "Health.cs": LOGIC,
                      "HealthBar.cs": UI, "PlayerEditor.cs": EDITOR, "Cheats.cs": LOGIC}


def test_dependencias_por_nombre_de_clase(unity_root):
    ws = Workspace(unity_root, UNITY.ignored_dirs, UNITY.listed_suffixes)
    uses = {f.path.rsplit("/", 1)[-1]: {u.rsplit("/", 1)[-1] for u in f.uses} for f in analyze(read_sources(ws, UNITY), UNITY)}
    assert uses["Player.cs"] == {"PlayerData.cs", "Health.cs"}
    assert uses["HealthBar.cs"] == {"Health.cs"}
    assert uses["PlayerEditor.cs"] == {"Player.cs"}  # el Editor sí puede usar el juego
    assert uses["Health.cs"] == set()


def test_el_juego_no_puede_usar_scripts_de_editor(unity_root):
    ws = Workspace(unity_root, UNITY.ignored_dirs, UNITY.listed_suffixes)
    files = analyze(read_sources(ws, UNITY), UNITY)
    violations = find_violations(files, UNITY)
    assert [(v.source.path, v.target.path) for v in violations] == [("Assets/Scripts/Cheats.cs", "Assets/Editor/PlayerEditor.cs")]
    assert "no compilaría" in str(violations[0])
    md = render_map("MiJuego", UNITY, files, {}, violations)
    assert "Videojuego Unity" in md and "## Componentes" in md and "## Editor" in md and "no permitido" in md


class FakeClient:
    model = "fake:7b"

    def __init__(self):
        self.received = []

    def stream_chat(self, messages):
        self.received = messages
        yield "Gestiona algo."


def test_el_tutor_recibe_las_buenas_practicas_de_unity(unity_root, tmp_path):
    client = FakeClient()
    controller = build_services(client, ConversationStore(tmp_path / "c.db", "tutor"), 8192,
                                FileDescriber(client, tmp_path / "c.db"))
    controller.project.open_workspace(str(unity_root))
    assert controller.session.profile is UNITY
    "".join(controller.chat.send(controller.store.create().id, "¿Cómo muevo al jugador?"))
    assert any("MonoBehaviour" in m.content and m.role == "system" for m in client.received[1:])

    "".join(controller.project.generate_map())
    assert "## Datos" in controller.session.read_map()
