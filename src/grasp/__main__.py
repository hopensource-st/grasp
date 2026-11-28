"""Punto de entrada: `python -m grasp` (o Grasp.exe).

Prepara Ollama, arranca el servidor en segundo plano y abre Grasp en su propia ventana.
Al cerrar la ventana se apaga todo. Sin consola: los avisos se muestran como ventanas de Windows.
"""
import ctypes
import socket
import sys
import threading
import time

import uvicorn
import webview

from grasp import config, ollama_setup
from grasp.models.llm_client import OllamaClient

URL = f"http://{config.HOST}:{config.PORT}"


# ponytail: avisos con MessageBox de Windows (solo Windows); usar tkinter.messagebox si algún día hay Mac/Linux
def message(text: str, flags: int = 0x40) -> int:  # 0x40 = icono de información
    return ctypes.windll.user32.MessageBoxW(0, text, "Grasp", flags)


def ask(text: str) -> bool:
    return message(text, 0x04 | 0x20) == 6  # botones Sí/No + icono de pregunta; 6 = "Sí"


def error(text: str) -> None:
    message(text, 0x10)  # icono de error


class DesktopApi:
    """Funciones de Python que la página puede llamar desde JavaScript (window.pywebview.api.*)."""

    def pick_folder(self) -> str | None:
        result = webview.windows[0].create_file_dialog(webview.FileDialog.FOLDER)
        return result[0] if result else None


def already_running() -> bool:
    with socket.socket() as s:
        return s.connect_ex((config.HOST, config.PORT)) == 0


def wait_for_ollama(client: OllamaClient, seconds: int = 60) -> list[str] | None:
    for _ in range(seconds):
        try:
            return client.installed_models()
        except OSError:
            time.sleep(1)
    return None


def ensure_ready(client: OllamaClient) -> bool:
    """Deja Ollama encendido y con el modelo descargado. Instala lo que falte, preguntando antes."""
    exe = ollama_setup.find_ollama()
    try:
        models = client.installed_models()
    except OSError:
        if not exe:
            if not ask("Grasp necesita Ollama (gratuito y open source) y no está instalado.\n\n¿Instalarlo ahora?"):
                return False
            exe = ollama_setup.find_ollama() if ollama_setup.install() else None
            if not exe:
                error("No se pudo instalar Ollama.\nDescárgalo desde https://ollama.com y vuelve a abrir Grasp.")
                return False
        ollama_setup.start(exe)
        models = wait_for_ollama(client)
        if models is None:
            error("Ollama no responde.\nÁbrelo desde el menú Inicio y vuelve a abrir Grasp.")
            return False
    if config.MODEL not in models:
        if not exe:
            error(f"Falta el modelo {config.MODEL}.\nEjecuta en una terminal: ollama pull {config.MODEL}")
            return False
        message(f"Grasp va a descargar el modelo {config.MODEL} (unos 5 GB, solo la primera vez).\n\n"
                "Se abrirá una ventana con el progreso.")
        if not ollama_setup.pull(exe, config.MODEL):
            error("No se pudo descargar el modelo. Revisa la conexión y vuelve a abrir Grasp.")
            return False
    return True


def main():
    if sys.stdout is None:  # .exe sin consola: los mensajes técnicos van a un archivo para poder diagnosticar
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        log = config.DATA_DIR / "grasp.log"
        sys.stdout = sys.stderr = open(log, "a", encoding="utf-8", buffering=1)

    if already_running():
        message("Grasp ya está abierto.")
        return
    if not ensure_ready(OllamaClient(config.OLLAMA_URL, config.MODEL)):
        return

    from grasp.views.web import app  # import directo (no "grasp.views.web:app") para que funcione dentro del .exe

    server = uvicorn.Server(uvicorn.Config(app, host=config.HOST, port=config.PORT, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(200):  # hasta 10 s
        if server.started:
            break
        time.sleep(0.05)
    else:
        error(f"No se pudo arrancar Grasp en {URL}. ¿Otro programa usa el puerto {config.PORT}?")
        return

    webview.create_window("Grasp", URL, width=1100, height=760, min_size=(420, 500), js_api=DesktopApi())
    webview.start()  # bloquea hasta que se cierra la ventana
    server.should_exit = True


if __name__ == "__main__":
    main()
