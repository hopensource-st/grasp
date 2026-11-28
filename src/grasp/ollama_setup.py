"""Encuentra, arranca o instala Ollama en Windows.

ponytail: instala con winget (incluido en Windows 10/11), que descarga el instalador oficial
y comprueba su firma; empaquetar OllamaSetup.exe dentro de Grasp solo si hace falta instalar sin internet.
"""
import os
import shutil
import subprocess
from pathlib import Path

WINGET_ID = "Ollama.Ollama"


def find_ollama() -> str | None:
    """Ruta a ollama.exe, o None si no está instalado. Recién instalado aún no está en el PATH, por eso se mira la ruta por defecto."""
    default = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
    return shutil.which("ollama") or (str(default) if default.is_file() else None)


def start(exe: str) -> None:
    """Arranca el servidor de Ollama en segundo plano, sin ventana. Sigue vivo aunque se cierre Grasp."""
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    subprocess.Popen([exe, "serve"], creationflags=flags,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def pull(exe: str, model: str) -> bool:
    """Descarga el modelo con `ollama pull`, que abre su propia ventana con barra de progreso."""
    return subprocess.run([exe, "pull", model]).returncode == 0


def install() -> bool:
    """Instala Ollama con winget. Devuelve False si winget no existe o la instalación falla."""
    if not shutil.which("winget"):
        return False
    result = subprocess.run(["winget", "install", "--id", WINGET_ID, "-e",
                             "--accept-source-agreements", "--accept-package-agreements"])
    return result.returncode == 0
