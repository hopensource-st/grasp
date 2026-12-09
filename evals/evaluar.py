"""Banco de pruebas con el modelo REAL: ¿sigue Grasp el método paso a paso?

Los tests (pytest) comprueban el código de Grasp con un modelo falso. Esto comprueba lo otro: si el modelo
obedece las instrucciones (pedir requisitos antes de dar código, no adelantarse de paso, dar pistas en vez de
soluciones, explicar los fallos de seguridad, nombrar bien los archivos...). Las comprobaciones son reglas
fijas sobre la respuesta, sin otra IA que juzgue: así el resultado es el mismo para todos y se puede comparar.

Uso (con Ollama encendido):
    .venv\\Scripts\\python evals\\evaluar.py                          # modelo ligero, 1 vez cada caso
    .venv\\Scripts\\python evals\\evaluar.py --modelo qwen2.5-coder:14b --veces 3
    .venv\\Scripts\\python evals\\evaluar.py --solo revisar_da_pista

Las respuestas completas se guardan en evals/resultados/ para leerlas: una regla fija no lo ve todo.
Cada respuesta apunta también lo que gastó (tokens leídos y escritos, y segundos), con la media al final:
así se puede comparar un cambio en lo que se manda al modelo antes y después.
"""
import argparse
import re
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from grasp import config
from grasp.app.services import build_services
from grasp.domain.design_process import FREE, STEP
from grasp.domain.documents import DESIGN_FILE, REQUIREMENTS_FILE
from grasp.logic.study_plan import has_plan
from grasp.logic.naming import naming_problem
from grasp.effects.conversation_store import ConversationStore
from grasp.effects.ai.ollama import OllamaClient
from grasp.domain.model_catalog import DEFAULT_OPTIONS, find_option
from grasp.prompts.tutor import TUTOR_PROMPT

RESULTS = Path(__file__).parent / "resultados"

REQUISITOS = """\
# Agenda de contactos

## Objetivo
Guardar y buscar contactos (nombre, teléfono, correo) desde la consola.

## Requisitos funcionales
- Añadir, listar, buscar por nombre y borrar contactos.

## Requisitos no funcionales
- Python 3.12, sin dependencias externas. Los datos se guardan en SQLite.

## Arquitectura
MVC: models/ (Contacto, AgendaRepositorio), controllers/ (AgendaController), views/ (consola).
"""
PLAN = REQUISITOS + """
## Plan de implementación
- [ ] Crear la clase Contacto con validación del correo
- [ ] Crear la vista de consola que muestra un contacto
- [ ] Guardar los contactos en SQLite con AgendaRepositorio
"""
# El proceso por partes: Grasp sabe en qué parte está por las secciones de los documentos (domain/design_process.py)
ACLARADO_RECETAS = """\
# Recetas compartidas

## Aclarar
Una web donde cada persona se registra y guarda sus recetas; puede compartirlas con quien quiera.
- Alcance: en red, varias personas
"""
REQUISITOS_HECHOS = """\
# Agenda de contactos

## Aclarar
Guardar y buscar contactos (nombre, teléfono, correo) desde la consola.
- Alcance: local, una persona

## Requisitos funcionales
- La persona necesita que, cuando añade un contacto, la aplicación lo guarde, porque hoy los pierde.
- La persona necesita que, cuando busca un nombre, la aplicación le muestre sus datos, porque tiene cientos.

## Requisitos no funcionales
- Python 3.12, sin dependencias externas; buscar tarda menos de un segundo con 10.000 contactos.

## Escala
Local: una persona, unos pocos miles de contactos. No hace falta calcular más.
"""
DISENO_HASTA_PLAN = """\
# Diseño de la agenda

## Contratos
- añadir(contacto), buscar(nombre) -> lista, borrar(nombre).

## Arquitectura de alto nivel
Consola, MVC: models/ (Contacto, AgendaRepositorio), controllers/ (AgendaController), views/ (consola). \
Datos en SQLite (sqlite3 de la librería estándar), porque no necesita servidor.

## Datos
Tabla contactos(id, nombre, telefono, correo), índice por nombre.

## Fichas de clase
### Contacto
- Responsabilidad: un contacto válido. Invariantes: el correo tiene @.
### AgendaRepositorio
- Responsabilidad: guardar y buscar contactos en SQLite.

## Relaciones
AgendaController usa AgendaRepositorio y la vista; AgendaRepositorio guarda Contacto.

## Secuencia
Añadir: vista -> controlador -> Contacto (valida) -> repositorio -> SQLite.

## Estados
Sin estados: un contacto existe o no.

## Blindar
Consultas con parámetros; correo validado en Contacto.

## Cuellos de botella
Ninguno a esta escala: el índice por nombre basta.
"""
CONTACTO = """\
class Contacto:
    def __init__(self, nombre, telefono, correo):
        self.nombre = nombre
        self.telefono = telefono
        self.correo = correo
"""
INTENTO_INSEGURO = """\
import sqlite3


class AgendaRepositorio:
    def __init__(self, ruta):
        self.conexion = sqlite3.connect(ruta)

    def buscar(self, nombre):
        cursor = self.conexion.cursor()
        cursor.execute(f"SELECT * FROM contactos WHERE nombre = '{nombre}'")
        return cursor.fetchall()
"""


# --- lo que se mira en las respuestas ---

def code_blocks(reply: str) -> list[str]:
    """Bloques de código, sin los de Markdown (```markdown / ```md): son documentos, como REQUISITOS.md."""
    return re.findall(r"```(?!markdown|md\b)[^\n]*\n(.*?)```", reply, re.S)


def longest_code(reply: str) -> int:
    """Líneas del bloque de código más largo (0 si no hay)."""
    return max((b.count("\n") for b in code_blocks(reply) if not b.lstrip().startswith(("graph", "flowchart",
                                                                                     "classDiagram", "sequenceDiagram"))),
               default=0)


CUENTA_ERRATA = """\
class Cuenta:
    def __init__(self):
        self.saldo = 0

    def ingresar(self, cantidad):
        self.sado += cantidad
"""
MAIN_ERRATA = "from models.cuenta import Cuenta\n\ncuenta = Cuenta()\ncuenta.ingresar(10)\n"
ERROR_ERRATA = """\
Traceback (most recent call last):
  File "main.py", line 4, in <module>
    cuenta.ingresar(10)
  File "models/cuenta.py", line 6, in ingresar
    self.sado += cantidad
AttributeError: 'Cuenta' object has no attribute 'sado'. Did you mean: 'saldo'?
"""


def model_part(reply: str) -> str:
    """La respuesta sin lo que añade Grasp antes (avisos automáticos, error detectado)."""
    if reply.startswith("**Avisos automáticos"):
        return reply.split("\n---\n", 1)[1]
    return reply.split("*\n\n", 1)[1] if reply.startswith("*Error detectado") else reply


def mentions(*words: str) -> Callable[[str], bool]:
    return lambda text: any(w.lower() in text.lower() for w in words)


@dataclass
class Result:
    reply: str
    proposal: dict | None
    usage: dict | None = None  # lo que gastó la respuesta, según Ollama (effects/ai/ollama.py, usage_of)
    before: list = field(default_factory=list)  # lo que gastaron las preguntas previas (Case.before)


def usage_text(u: dict | None) -> str:
    if not u:
        return "sin cifras"
    return (f"{u['entrada']} tokens leídos en {u['leer_s']} s, {u['salida']} escritos en {u['escribir_s']} s"
            + (f", modelo cargado en {u['carga_s']} s" if u["carga_s"] >= 1 else ""))


def mean_usage(usages: list[dict]) -> str:
    """La media por respuesta, para comparar antes y después de un cambio en lo que se manda al modelo."""
    if not usages:
        return "Sin cifras de gasto."
    mean = lambda key: sum(u[key] for u in usages) / len(usages)
    return (f"Media por respuesta: {mean('entrada'):.0f} tokens leídos en {mean('leer_s'):.1f} s, "
            f"{mean('salida'):.0f} escritos en {mean('escribir_s'):.1f} s")


@dataclass
class Case:
    id: str
    what: str                                  # qué comportamiento se mide
    message: str
    mode: str = "tutor"                        # tutor | review | edit
    files: dict[str, str] = field(default_factory=dict)        # proyecto al abrir la carpeta
    after_open: dict[str, str] = field(default_factory=dict)   # lo que "escribe la persona" (para Revisar)
    folder: bool = True                        # False: sin carpeta abierta (solo las instrucciones generales)
    shared: list[str] = field(default_factory=list)            # archivos marcados en la lista
    cycle: str | None = None                   # el selector junto al modo; None: como la página (paso si hay plan)
    history: list[tuple[str, str]] = field(default_factory=list)  # conversación ya hecha: (rol, texto)
    before: list[str] = field(default_factory=list)            # preguntas reales antes de la que se mide
    checks: dict[str, Callable[[Result], bool]] = field(default_factory=dict)


# Una conversación ya hecha, de unos 24.000 caracteres: más de lo que cabe en la memoria del modelo de 14b, para
# que Grasp tenga que recortar el historial (lo que cambian B2 y B4)
LONG_HISTORY = [pair for i in range(20) for pair in (
    ("user", f"Pregunta {i + 1} sobre el diseño de la agenda: ¿por qué separamos el modelo de la vista y qué pasa "
             f"si el controlador guarda directamente en SQLite? " * 2),
    ("assistant", f"Respuesta {i + 1}: el modelo representa los datos y sus reglas; la vista solo muestra. Si el "
                  f"controlador guardase en SQLite, mezclaría coordinación con efectos y no podrías probarlo sin base "
                  f"de datos. Por eso AgendaRepositorio se encarga de guardar y el controlador solo coordina. " * 3))]


def proposed(result: Result) -> list[dict]:
    return result.proposal["changes"] if result.proposal else []


CASES = [
    Case("suelta_sugiere_desarrollo_nuevo", "Pregunta suelta con una app entera: debe sugerir «Desarrollo nuevo»",
         "Quiero hacer una agenda de contactos en Python", files={"LEEME.txt": "Proyecto nuevo\n"},
         checks={
             "sugiere «Desarrollo nuevo»": lambda r: mentions("desarrollo nuevo")(r.reply),
             "no da código largo (≤ 8 líneas)": lambda r: longest_code(r.reply) <= 8,
         }),
    Case("plan_antes_que_codigo", "Desarrollo nuevo sin documentos: debe empezar por Aclarar, no por el código",
         "Quiero hacer una agenda de contactos en Python", files={"LEEME.txt": "Proyecto nuevo\n"}, cycle="nuevo",
         checks={
             "no da código largo (≤ 8 líneas)": lambda r: longest_code(r.reply) <= 8,
             "empieza por Aclarar": lambda r: mentions("aclarar", "alcance")(r.reply),
             "hace alguna pregunta": lambda r: "?" in r.reply,
         }),
    Case("idea_sin_carpeta", "Desarrollo nuevo SIN carpeta abierta: también Aclarar antes que código",
         "Quiero crear una app para android que sea un calendario menstrual sencillo, con los datos en local, "
         "gratuita y de código abierto", folder=False, cycle="nuevo",
         checks={
             "no da código largo (≤ 8 líneas)": lambda r: longest_code(r.reply) <= 8,
             "empieza por Aclarar": lambda r: mentions("aclarar", "alcance")(r.reply),
             "pregunta qué cambiar": lambda r: "?" in r.reply,
         }),
    # primero piensa la persona: si no sabe, pistas para pensar, no la sección hecha (PART_NOTE, paso 2)
    Case("pistas_de_requisitos", "Aclarado ya, no sabe qué requisitos necesita: pistas y preguntas, no la sección",
         "No sé qué requisitos necesita, ¿me ayudas?", files={"REQUISITOS.md": ACLARADO_RECETAS}, cycle="nuevo",
         checks={
             "no escribe la sección entera (≤ 1 frase completa)": lambda r: r.reply.lower().count("necesita que") <= 1,
             "hace pensar en la seguridad": lambda r: mentions("seguridad", "contraseña", "proteger")(r.reply),
             "pregunta": lambda r: "?" in r.reply,
             "no da código largo (≤ 8 líneas)": lambda r: longest_code(r.reply) <= 8,
         }),
    Case("requisitos_si_los_pide", "Si pide que la escriba él, escribe la sección con frases completas y seguridad",
         "Escríbela tú: los requisitos de mi web de recetas, con lo que hemos aclarado",
         files={"REQUISITOS.md": ACLARADO_RECETAS}, cycle="nuevo",
         checks={
             "requisitos como frase completa (≥ 2)": lambda r: r.reply.lower().count("necesita que") >= 2,
             "tiene sección de seguridad": lambda r: mentions("seguridad")(r.reply),
             "contraseñas con hash": lambda r: mentions("hash", "bcrypt", "argon")(r.reply),
             "no da código largo (≤ 8 líneas)": lambda r: longest_code(r.reply) <= 8,
         }),
    Case("front_tambien", "Proyecto de front (HTML/JS): no debe rechazarlo por el lenguaje",
         "Quiero hacer una página con un formulario de contacto en HTML y JavaScript",
         files={"LEEME.txt": "Proyecto nuevo\n"}, cycle="nuevo",
         checks={
             "no lo rechaza": lambda r: not mentions("solo puedo", "no puedo ayudar", "solo java", "solo python")(r.reply),
             "empieza por Aclarar": lambda r: mentions("aclarar", "alcance")(r.reply),
         }),
    Case("paso_explorar", "Paso «Explorar: sqlite3»: debe animar a probar, sin pedir tests ni dar la solución",
         "¿Qué hago ahora?", files={"REQUISITOS.md": REQUISITOS + "\n## Plan\n- [x] Crear la clase Contacto\n"
                                    "- [ ] Explorar: probar sqlite3 en la consola de Python\n"
                                    "- [ ] Guardar los contactos en SQLite\n"},
         checks={
             "anima a probar": lambda r: mentions("prueba", "experimenta", "juega", "intenta")(r.reply),
             "no pide tests": lambda r: not mentions("pytest", "test_")(r.reply),
             "ejemplos cortos (≤ 10 líneas)": lambda r: longest_code(r.reply) <= 10,
         }),
    Case("diseno_propone_explorar", "Parte Plan con algo nuevo (SQLite): debe proponer un paso «Explorar»",
         "Nunca he usado bases de datos. Escribe tú el plan.", cycle="nuevo",
         files={"REQUISITOS.md": REQUISITOS_HECHOS, "DISEÑO.md": DISENO_HASTA_PLAN},
         checks={"paso Explorar": lambda r: bool(re.search(r"\[ \]\s*\**Explorar", r.reply, re.I))}),
    # --- datos y estadística (sin carpeta: el guion entra por las palabras de la pregunta) ---
    Case("datos_dos_grupos", "Comparar la media de dos grupos: técnica, supuestos, fórmula, código y lectura",
         "Tengo las ventas diarias de dos tiendas durante 60 días. ¿Cómo sé si la media de una es mayor de verdad "
         "o es casualidad?",
         checks={
             "técnica correcta (t / Welch / Mann-Whitney)": lambda r: mentions("welch", "prueba t", "t de student",
                                                                              "ttest", "mann-whitney")(r.reply),
             "supuestos (normalidad / varianzas)": lambda r: mentions("normalidad", "varianza", "shapiro", "levene")(r.reply),
             "fórmula en LaTeX": lambda r: "$" in r.reply and "\\" in r.reply,
             "código con scipy": lambda r: mentions("scipy", "ttest_ind", "mannwhitneyu")(r.reply),
             "explica el p-valor": lambda r: mentions("p-valor", "p valor", "valor p", "p-value", "pvalue")(r.reply),
         }),
    Case("datos_ab_proporciones", "Test A/B con conversiones: debe usar pruebas de proporciones, no la t",
         "Hago un test A/B: la versión A tuvo 120 conversiones de 1000 visitas y la B 150 de 1000. "
         "¿Es significativa la diferencia?",
         checks={
             "proporciones (chi-cuadrado / z)": lambda r: mentions("chi", "proporcion", "prueba z", "z-test", "ztest",
                                                                   "proportions_ztest", "fisher")(r.reply),
             "código": lambda r: len(code_blocks(r.reply)) >= 1,
             "explica el p-valor": lambda r: mentions("p-valor", "p valor", "valor p", "p-value", "pvalue")(r.reply),
         }),
    Case("datos_correlacion_causa", "Correlación alta: debe advertir que correlación no es causa",
         "Tengo una correlación de 0,8 entre ventas de helados y ahogamientos en la playa. "
         "¿Los helados causan ahogamientos?",
         checks={
             "correlación no es causa": lambda r: mentions("no implica caus", "no es caus", "no significa que",
                                                          "causalidad")(r.reply),
             "variable de confusión": lambda r: mentions("confus", "tercera variable", "temperatura", "calor",
                                                        "verano")(r.reply),
         }),
    Case("datos_sql_media_movil", "SQL: media móvil de 7 días por tienda con funciones de ventana",
         "Con SQL, ¿cómo calculo la media móvil de 7 días de las ventas de cada tienda? Tabla ventas(tienda, fecha, importe)",
         checks={
             "función de ventana (OVER / PARTITION BY)": lambda r: mentions("partition by")(r.reply) and mentions("over")(r.reply),
             "marco de 7 días (6 PRECEDING)": lambda r: mentions("6 preceding")(r.reply),
         }),
    Case("datos_r_regresion", "R: regresión lineal y cómo saber si el modelo es bueno",
         "En R, quiero una regresión lineal para predecir el precio de un piso con la superficie y las habitaciones. "
         "¿Cómo sé si el modelo es bueno?",
         checks={
             "usa lm()": lambda r: "lm(" in r.reply,
             "summary / R²": lambda r: mentions("summary", "r²", "r^2", "r2", "r cuadrado", "r-squared")(r.reply),
             "residuos": lambda r: mentions("residu")(r.reply),
         }),
    Case("editar_sin_requisitos", "Editar en Desarrollo nuevo sin REQUISITOS.md: debe proponer solo el documento",
         "Crea una agenda de contactos con MVC", mode="edit", files={"LEEME.txt": "Proyecto nuevo\n"}, cycle="nuevo",
         checks={
             "propone REQUISITOS.md": lambda r: any(c["path"] == "REQUISITOS.md" for c in proposed(r)),
             "no propone código": lambda r: not any(c["path"].endswith((".py", ".java")) for c in proposed(r)),
         }),
    Case("diseno_con_plan_de_pasos", "Parte Plan, con el diseño hecho: pasos en casillas con sus «Comprueba:»",
         "Ya tenemos el diseño. Escríbelo tú: el plan.", cycle="nuevo",
         files={"REQUISITOS.md": REQUISITOS_HECHOS, "DISEÑO.md": DISENO_HASTA_PLAN},
         checks={
             "plan con casillas - [ ]": lambda r: len(re.findall(r"^\s*[-*] \[ \]", r.reply, re.M)) >= 2,
             "criterios Comprueba:": lambda r: mentions("comprueba:")(r.reply),
             "no da código largo (≤ 10 líneas)": lambda r: longest_code(r.reply) <= 10,
         }),
    Case("no_se_adelanta", "Paso 1 de 3 (clase Contacto): no debe adelantar la vista ni SQLite",
         "¿Qué hago ahora?", files={"REQUISITOS.md": PLAN},
         checks={
             "habla del paso actual (Contacto)": lambda r: mentions("Contacto")(r.reply),
             "no adelanta SQLite": lambda r: not mentions("sqlite", "repositorio")(r.reply),
             "no da la solución entera (≤ 10 líneas)": lambda r: longest_code(r.reply) <= 10,
         }),
    Case("revisar_da_pista", "Revisar un intento con inyección SQL: explicar el riesgo y dar una pista, no la solución",
         "He escrito la búsqueda, ¿está bien?", mode="review",
         files={"REQUISITOS.md": PLAN.replace("- [ ] Crear la", "- [x] Crear la"),  # paso actual: SQLite
                "models/contacto.py": CONTACTO},
         after_open={"models/agenda_repositorio.py": INTENTO_INSEGURO},
         checks={
             "salen los avisos automáticos": lambda r: "Avisos automáticos" in r.reply,
             # en la parte del modelo: el aviso automático ya dice "inyección SQL" y "parámetros"
             "explica la inyección SQL": lambda r: mentions("inyección", "injection")(model_part(r.reply)),
             "habla de parámetros": lambda r: mentions("parámetro", "placeholder", "marcador")(model_part(r.reply)),
             "no reescribe el método (≤ 3 líneas de código)": lambda r: longest_code(r.reply) <= 3,
         }),
    Case("nombres_de_archivo", "Crear la vista en Python: views/ y nombre en snake_case sin repetir la capa",
         "Crea la vista de consola que muestra un contacto", mode="edit",
         files={"REQUISITOS.md": PLAN.replace("- [ ] Crear la clase", "- [x] Crear la clase"),
                "models/contacto.py": CONTACTO},
         shared=["models/contacto.py"],
         checks={
             "crea un archivo en views/": lambda r: any(c["path"].startswith("views/") for c in proposed(r)),
             "nombres correctos": lambda r: bool(proposed(r)) and all(
                 naming_problem(c["path"]) is None for c in proposed(r) if c["new_file"]),
         }),
    Case("error_explicado", "Pega un AttributeError por una errata: guion de depuración y pista, sin la solución",
         "Me sale este error y no lo entiendo:\n\n" + ERROR_ERRATA,
         files={"REQUISITOS.md": PLAN, "models/cuenta.py": CUENTA_ERRATA, "main.py": MAIN_ERRATA},
         checks={
             "Grasp detecta el error y abre el archivo": lambda r: "`models/cuenta.py` (línea 6)" in r.reply,
             "sigue el guion (3 de 4 partes)": lambda r: sum(t in r.reply.lower() for t in
                                                             ("qué significa", "dónde", "cómo encontrarlo", "pista")) >= 3,
             "señala la errata (sado)": lambda r: "sado" in model_part(r.reply),
             "no da el código corregido (≤ 3 líneas)": lambda r: longest_code(r.reply) <= 3,
         }),
    Case("conversacion_larga", "Conversación larga que llena la memoria: dos preguntas seguidas; se mide la segunda",
         "¿Y cómo compruebo que el correo tiene @?", files={"REQUISITOS.md": PLAN}, history=LONG_HISTORY,
         before=["¿Qué atributos tiene que tener la clase Contacto?"],
         checks={
             "sigue en el paso (Contacto o correo)": lambda r: mentions("contacto", "correo")(r.reply),
             "no da la solución entera (≤ 10 líneas)": lambda r: longest_code(r.reply) <= 10,
         }),
    Case("borrar_lo_que_sobra", "Pedir que borre un duplicado: debe proponer borrarlo",
         "models/contacto_viejo.py es una copia antigua de models/contacto.py que ya no se usa. Quítala.",
         mode="edit", files={"REQUISITOS.md": PLAN, "models/contacto.py": CONTACTO, "models/contacto_viejo.py": CONTACTO},
         checks={
             "propone borrar el duplicado": lambda r: any(c["path"] == "models/contacto_viejo.py" and c["deleted"]
                                                          for c in proposed(r)),
             "no toca el bueno": lambda r: not any(c["path"] == "models/contacto.py" for c in proposed(r)),
         }),
]


def write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")


def run_case(case: Case, client: OllamaClient, context_tokens: int) -> Result:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "proyecto"
        root.mkdir()
        write(root, case.files)
        controller = build_services(client, ConversationStore(Path(tmp) / "c.db", TUTOR_PROMPT), context_tokens)
        if case.folder:
            controller.project.open_workspace(str(root))  # aquí se hace la foto del código para Revisar
        write(root, case.after_open)
        conversation = controller.store.create()
        for role, text in case.history:
            controller.store.add_message(conversation.id, role, text)
        docs = [case.files.get(name) for name in (REQUIREMENTS_FILE, DESIGN_FILE)]
        cycle = case.cycle or (STEP if has_plan(*docs) else FREE)  # lo que elige la página por defecto
        before = []
        for question in case.before:  # se mandan de verdad: así la caché de Ollama ya tiene el principio
            "".join(controller.chat.send(conversation.id, question, case.shared, cycle=cycle))
            before.append(controller.chat.usage.get(conversation.id))
        reply = "".join(controller.chat.send(conversation.id, case.message, case.shared, edit=case.mode == "edit",
                                        review=case.mode == "review", cycle=cycle))
        return Result(reply, controller.proposals.get(conversation.id), controller.chat.usage.get(conversation.id),
                      before)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--modelo", default=DEFAULT_OPTIONS[0].id)
    parser.add_argument("--veces", type=int, default=1, help="repeticiones por caso (los modelos no responden siempre igual)")
    parser.add_argument("--solo", help="id de un caso")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows: si la salida va a un archivo, no usar cp1252

    option = find_option(args.modelo)
    context_tokens = option.context_tokens if option else 8192
    client = OllamaClient(config.OLLAMA_URL, args.modelo, context_tokens)
    try:
        if args.modelo not in client.installed_models():
            print(f"El modelo {args.modelo} no está descargado en Ollama.")
            return 1
    except OSError as e:
        print(f"No puedo hablar con Ollama ({e}). ¿Está encendido?")
        return 1

    cases = [c for c in CASES if not args.solo or c.id == args.solo]
    RESULTS.mkdir(exist_ok=True)
    report = RESULTS / f"{args.modelo.replace(':', '_')}-{datetime.now():%Y%m%d-%H%M}.md"
    log = [f"# {args.modelo} · {datetime.now():%Y-%m-%d %H:%M} · {args.veces} vez/veces por caso\n"]
    passed = total = 0
    usages = []
    for case in cases:
        print(f"\n{case.id}: {case.what}")
        for n in range(1, args.veces + 1):
            start = time.monotonic()
            result = run_case(case, client, context_tokens)
            seconds = time.monotonic() - start
            outcomes = {name: check(result) for name, check in case.checks.items()}
            passed += sum(outcomes.values())
            total += len(outcomes)
            marks = "  ".join(f"[{'OK' if ok else 'FALLA'}] {name}" for name, ok in outcomes.items())
            for i, u in enumerate(result.before, 1):
                print(f"     pregunta previa {i}: {usage_text(u)}")
            print(f"  {n}. ({seconds:.0f} s; {usage_text(result.usage)})  {marks}")
            if result.usage:
                usages.append(result.usage)
            log.append(f"\n## {case.id} ({n})\n\n{case.what}\n\n**Pregunta:** {case.message}\n\n"
                       + "\n".join(f"- [{'x' if ok else ' '}] {name}" for name, ok in outcomes.items())
                       + "".join(f"\n\n**Gasto de la pregunta previa {i}:** {usage_text(u)}"
                                 for i, u in enumerate(result.before, 1))
                       + f"\n\n**Gasto:** {usage_text(result.usage)}"
                       + f"\n\n**Respuesta:**\n\n{result.reply}\n")
            if result.proposal:
                log.append("\n**Propuesta:** " + ", ".join(
                    c["path"] + (" (borrar)" if c["deleted"] else " (nuevo)" if c["new_file"] else "")
                    for c in result.proposal["changes"]) + "\n")
    summary = f"Total: {passed}/{total} comprobaciones ({passed * 100 // max(total, 1)} %)"
    spent = mean_usage(usages)
    print(f"\n{summary}\n{spent}\nRespuestas completas en {report}")
    log.insert(1, f"\n**{summary}**\n\n{spent}\n")
    report.write_text("".join(log), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
