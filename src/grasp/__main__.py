"""Punto de entrada: `python -m grasp` (o Grasp.exe) comprueba Ollama, arranca el servidor y abre el navegador."""
import socket
import threading
import time
import webbrowser

import uvicorn

from grasp import config, ollama_setup
from grasp.models.llm_client import OllamaClient

URL = f"http://{config.HOST}:{config.PORT}"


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


def ensure_ollama(client: OllamaClient) -> list[str] | None:
    """Devuelve los modelos instalados, instalando y arrancando Ollama si hace falta."""
    try:
        return client.installed_models()
    except OSError:
        pass
    exe = ollama_setup.find_ollama()
    if not exe:
        answer = input("Grasp necesita Ollama (gratuito, open source) y no está instalado. ¿Instalarlo ahora? [S/n] ")
        if answer.strip().lower() not in ("", "s", "si", "sí", "y", "yes"):
            return None
        print("Instalando Ollama con winget...")
        exe = ollama_setup.find_ollama() if ollama_setup.install() else None
        if not exe:
            print("No se pudo instalar automáticamente. Descárgalo desde https://ollama.com y vuelve a abrir Grasp.")
            return None
    print("Arrancando Ollama...")
    ollama_setup.start(exe)  # si el instalador ya lo arrancó, este segundo intento falla sin molestar
    models = wait_for_ollama(client)
    if models is None:
        print("Ollama no responde. Ábrelo desde el menú Inicio y vuelve a abrir Grasp.")
    return models


def ensure_model(client: OllamaClient) -> bool:
    models = ensure_ollama(client)
    if models is None:
        return False
    if config.MODEL not in models:
        print(f"Descargando el modelo {config.MODEL} (solo la primera vez, puede tardar)...")
        try:
            for status in client.pull():
                print(f"\r{status:<60}", end="", flush=True)
            print()
        except OSError as e:
            print(f"\nNo se pudo descargar el modelo: {e}")
            return False
    return True


def main():
    if already_running():  # doble clic con Grasp ya abierto: solo abrir el navegador
        webbrowser.open(URL)
        return
    if not ensure_model(OllamaClient(config.OLLAMA_URL, config.MODEL)):
        input("Pulsa Enter para cerrar.")
        return
    from grasp.views.web import app  # import directo (no "grasp.views.web:app") para que funcione dentro del .exe

    print(f"Grasp en {URL}  (modelo: {config.MODEL})")
    print("Cierra esta ventana para apagar Grasp.")
    threading.Timer(1.5, webbrowser.open, [URL]).start()
    uvicorn.run(app, host=config.HOST, port=config.PORT, log_level="warning")


if __name__ == "__main__":
    main()
