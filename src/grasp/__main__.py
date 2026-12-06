"""Punto de entrada: `python -m grasp` (o Grasp.exe).

Prepara Ollama, arranca el servidor en segundo plano y abre Grasp en su propia ventana.
Al cerrar la ventana se apaga todo. Sin consola: los avisos se muestran como ventanas de Windows.
"""
import ctypes
import socket
import sys
import threading
import time
from datetime import date
from pathlib import Path

import uvicorn
import webview

from grasp import __version__, config
from grasp.effects.ai import ollama_setup
from grasp.effects.ai.ollama import OllamaClient
from grasp.effects.settings import Settings

URL = f"http://{config.HOST}:{config.PORT}"


def window_title() -> str:
    """"Grasp 0.2.0", y en el .exe también el día en que se compiló: así se ve si es una versión vieja."""
    if getattr(sys, "frozen", False):  # dentro de Grasp.exe (PyInstaller)
        built = date.fromtimestamp(Path(sys.executable).stat().st_mtime)
        return f"Grasp {__version__} · compilado el {built:%d-%m-%Y}"
    return f"Grasp {__version__}"


# ponytail: avisos con MessageBox de Windows (solo Windows); usar tkinter.messagebox si algún día hay Mac/Linux
def message(text: str, flags: int = 0x40) -> int:  # 0x40 = icono de información
    return ctypes.windll.user32.MessageBoxW(0, text, "Grasp", flags)


def ask(text: str) -> bool:
    return message(text, 0x04 | 0x20) == 6  # botones Sí/No + icono de pregunta; 6 = "Sí"


def error(text: str) -> None:
    message(text, 0x10)  # icono de error


class DesktopApi:
    """Funciones de Python que la página puede llamar desde JavaScript (window.pywebview.api.*)."""

    def __init__(self, settings: Settings):
        self.settings = settings  # preferencias de la ventana (window.json, aparte de settings.json)

    def get_on_top(self) -> bool:
        return bool(self.settings.get("on_top", False))

    def set_on_top(self, on: bool) -> None:
        """«Siempre visible»: la ventana se queda encima del editor aunque se pulse en otra."""
        self.settings.set("on_top", bool(on))
        # En otro hilo: cambiarlo dentro de esta llamada de JavaScript bloquea la ventana, que espera la respuesta
        threading.Thread(target=setattr, args=(webview.windows[0], "on_top", bool(on)), daemon=True).start()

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


def ensure_ollama(client: OllamaClient) -> bool:
    """Deja Ollama instalado y encendido, preguntando antes de instalar.
    El modelo se elige y descarga después, dentro de la ventana de Grasp."""
    try:
        client.installed_models()
        return True
    except OSError:
        pass
    exe = ollama_setup.find_ollama()
    if not exe:
        if not ask("Grasp necesita Ollama (gratuito y open source) y no está instalado.\n\n¿Instalarlo ahora?"):
            return False
        exe = ollama_setup.find_ollama() if ollama_setup.install() else None
        if not exe:
            error("No se pudo instalar Ollama.\nDescárgalo desde https://ollama.com y vuelve a abrir Grasp.")
            return False
    ollama_setup.start(exe)
    if wait_for_ollama(client) is None:
        error("Ollama no responde.\nÁbrelo desde el menú Inicio y vuelve a abrir Grasp.")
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
    if not ensure_ollama(OllamaClient(config.OLLAMA_URL, None)):
        return

    from grasp.assembly import create_app  # import directo (no "grasp.assembly:create_app") para que funcione en el .exe

    app = create_app()

    server = uvicorn.Server(uvicorn.Config(app, host=config.HOST, port=config.PORT, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(200):  # hasta 10 s
        if server.started:
            break
        time.sleep(0.05)
    else:
        error(f"No se pudo arrancar Grasp en {URL}. ¿Otro programa usa el puerto {config.PORT}?")
        return

    # text_select=True: pywebview bloquea por defecto seleccionar texto con el ratón (y por tanto Ctrl+C)
    desktop = DesktopApi(Settings(config.DATA_DIR / "window.json"))
    webview.create_window(window_title(), URL, width=1100, height=760, min_size=(420, 500), js_api=desktop,
                          text_select=True, on_top=desktop.get_on_top())
    webview.start()  # bloquea hasta que se cierra la ventana
    server.should_exit = True


if __name__ == "__main__":
    main()
