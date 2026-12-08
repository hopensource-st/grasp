"""B1 y B6 con Ollama (effects/ai/ollama.py): lo que gasta cada respuesta y un tiempo máximo de espera."""
import io
import json

import pytest

from grasp.domain.conversation import Message
from grasp.effects.ai import ollama
from grasp.effects.ai.ollama import OllamaClient


def lines(*parts: dict) -> io.BytesIO:
    return io.BytesIO(b"".join(json.dumps(p).encode() + b"\n" for p in parts))


def test_lee_tokens_y_tiempos_del_ultimo_trozo(monkeypatch):
    end = {"done": True, "message": {"content": ""}, "prompt_eval_count": 11800, "eval_count": 320,
           "load_duration": 2_400_000_000, "prompt_eval_duration": 8_150_000_000, "eval_duration": 14_060_000_000}
    monkeypatch.setattr(ollama.urllib.request, "urlopen",
                        lambda req, timeout=None: lines({"message": {"content": "Ho"}}, {"message": {"content": "la"}}, end))
    client = OllamaClient("http://x", "m")
    assert "".join(client.stream_chat([Message("user", "hola")])) == "Hola"
    assert client.last_usage == {"entrada": 11800, "salida": 320, "carga_s": 2.4, "leer_s": 8.2, "escribir_s": 14.1}


def test_sin_final_no_hay_cifras_viejas(monkeypatch):
    client = OllamaClient("http://x", "m")
    client.last_usage = {"entrada": 1}
    monkeypatch.setattr(ollama.urllib.request, "urlopen", lambda req, timeout=None: lines({"message": {"content": "a"}}))
    assert "".join(client.stream_chat([])) == "a" and client.last_usage is None


def test_b6_si_ollama_no_responde_falla_con_un_mensaje_claro(monkeypatch):
    waits = []

    def hangs(req, timeout=None):
        waits.append(timeout)
        raise TimeoutError("timed out")

    monkeypatch.setattr(ollama.urllib.request, "urlopen", hangs)
    with pytest.raises(OSError, match="no ha respondido en 2 minutos"):
        "".join(OllamaClient("http://x", "m").stream_chat([]))
    assert waits == [ollama.WAIT_SECONDS]
