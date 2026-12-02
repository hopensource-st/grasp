"""«Comprobar»: ejecuta los tests del proyecto con pytest. Sin IA: o pasan o no pasan.

Es lo único de Grasp que ejecuta código, y solo cuando la persona pulsa el botón (nunca porque lo pida el modelo).
Se usa el Python del proyecto, no el de Grasp: dentro de Grasp.exe, sys.executable es el propio exe.
"""
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

PASSED, FAILED, NO_TESTS, NO_PYTEST, NO_PYTHON = "verde", "rojo", "sin_tests", "sin_pytest", "sin_python"
TIMEOUT_SECONDS = 60
MAX_OUTPUT = 6000  # caracteres: se queda el final, donde pytest pone los fallos y el resumen
VENV_PYTHONS = (".venv/Scripts/python.exe", "venv/Scripts/python.exe", "env/Scripts/python.exe",
                ".venv/bin/python", "venv/bin/python", "env/bin/python")
# --tb=native: trazas con el formato normal de Python, que error_trace.py ya sabe leer
# -p no:cacheprovider: no dejar una carpeta .pytest_cache en el proyecto de la persona
PYTEST_ARGS = ("-m", "pytest", "-q", "--tb=native", "--no-header", "-p", "no:cacheprovider")


@dataclass(frozen=True)
class TestResult:
    __test__ = False  # que pytest no la confunda con una clase de tests
    status: str
    output: str = ""


def find_python(root: Path) -> str | None:
    """El Python del entorno virtual del proyecto o, si no tiene, el del sistema."""
    for rel in VENV_PYTHONS:
        if (root / rel).is_file():
            return str(root / rel)
    return shutil.which("python") or shutil.which("python3")


def run_tests(root: Path) -> TestResult:
    python = find_python(root)
    if python is None:
        return TestResult(NO_PYTHON)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}  # sin __pycache__ nuevos
    try:
        done = subprocess.run([python, *PYTEST_ARGS], cwd=root, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=TIMEOUT_SECONDS,
                              stdin=subprocess.DEVNULL,  # un input() falla en vez de quedarse esperando
                              creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    except subprocess.TimeoutExpired:
        return TestResult(FAILED, f"Los tests tardaron más de {TIMEOUT_SECONDS} s y se han parado. "
                                  "¿Hay un bucle infinito o algo que espera a que escribas?")
    except OSError as e:  # el ejecutable no arranca
        return TestResult(NO_PYTHON, str(e))
    output = (done.stdout + done.stderr).strip()[-MAX_OUTPUT:]
    if done.returncode == 0:
        return TestResult(PASSED, output)
    if done.returncode == 5:  # código de pytest: no ha encontrado ningún test
        return TestResult(NO_TESTS, output)
    if done.returncode == 9009:  # Windows: el "python" falso que solo ofrece instalarlo desde la Microsoft Store
        return TestResult(NO_PYTHON, output)
    if "No module named pytest" in output:
        return TestResult(NO_PYTEST, output)
    return TestResult(FAILED, output)  # tests que fallan, o código que ni se puede importar
