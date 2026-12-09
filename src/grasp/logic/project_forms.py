"""Los formularios de las partes de «Desarrollo nuevo», como la calculadora de escala (las piezas, en
logic/part_forms.py).

Cada formulario escribe su sección con el mismo formato que piden los guiones del tutor (PART_TEXTS en
prompts/process_scripts.py), porque el resto de Grasp la lee: la línea «- Alcance:» de Aclarar decide si Escala se
aligera, las fichas y las relaciones se dibujan, el «erDiagram» de Datos se revisa y las casillas del plan son los
pasos. Algunas partes tienen una versión corta para los proyectos locales de una persona (`LIGHT`).

Lógica pura: recibe respuestas y devuelve textos.
"""
import re

from grasp.domain.design import RELATION_KINDS, RELATIONS_COLUMNS, multiplicity_problem
from grasp.domain.design_process import plain
from grasp.domain.scale import Load, ScaleError, estimate
from grasp.logic.design_checks import two_jobs
from grasp.logic.part_forms import (AREA, CARDS, CHOICE, RISKS, SEQUENCE, STATE_LINE, Answers, Field, Form, Group,
                                    _cards_hints, _ident, _lines, _risks, _risks_hints, _rows,
                                    _sentence, _table, _text)
from grasp.logic.part_forms import STEPS as FEATURE_STEPS

LOCAL, NETWORK = "local, una persona", "en red, varias personas"
GUIDE_QUESTIONS = ("¿Para quién es?", "¿Dónde funcionará: en el ordenador o el móvil de una persona, o en red para varias?",
                   "¿Cuántas personas la usarán a la vez?", "¿Qué tiene que recordar entre usos?",
                   "¿Qué es lo que más miedo te da que salga mal?")
EXPLORE = re.compile(r"^explorar:?\s*", re.I)  # «Explorar:» ya escrito por la persona: no se repite
VAGUE_BECAUSE = ("mejor", "experiencia", "más fácil", "más cómodo")


def _vague(because: str) -> bool:
    because = because.lower()
    return bool(because) and (len(because.split()) < 4 or any(w in because for w in VAGUE_BECAUSE))


# --- 1. Aclarar ---

QUESTIONS = Group("preguntas", "Preguntas que cambian el diseño (responde al menos 3)", """\
Qué hacer: responde al menos 3. En cada una, escribe tu respuesta y qué decides por ella (p. ej. «para mí sola» → \
«sin usuarios ni contraseñas»). La que no aplique, quítala con «Quitar» o déjala en blanco: no se guarda. Si no \
sabes una, escribe «no lo sé» y el tutor te dará una pista. Puedes añadir las tuyas.""", (
    Field("pregunta", "Pregunta"),
    Field("respuesta", "Tu respuesta", required=False, note=" (al menos en 3 preguntas)"),
    Field("cambia", "Qué decides por esa respuesta", "Una decisión de diseño, no un adjetivo: «sin servidor», no "
          "«sencilla».", required=False, note=" (recomendado)"),
), add="Añadir otra pregunta", item="Pregunta")
USERS = Group("usuarios", "Usuarios", "Un tipo de usuario por fila.", (
    Field("tipo", "Tipo de usuario", "P. ej. «la persona que lleva la agenda»."),
    Field("necesita", "Qué necesita hacer", "Con sus palabras, sin pensar aún en pantallas."),
), add="Añadir otro tipo de usuario")


def _answered(a: Answers) -> list[dict]:
    return [r for r in _rows(a, QUESTIONS) if r["respuesta"]]


def _aclarar(a: Answers) -> str:
    rows = [[r["pregunta"], r["respuesta"], r["cambia"]] for r in _answered(a)]
    return (f"{_text(a.get('problema'))}\n\n{_table(('Pregunta', 'Respuesta', 'Qué cambia'), rows)}"
            f"- Alcance: {_text(a.get('alcance')) or LOCAL}\n\n## Objetivo\n{_text(a.get('objetivo'))}\n\n## Usuarios\n"
            + "".join(f"- {r['tipo']}: {r['necesita']}\n" for r in _rows(a, USERS)))


def _aclarar_checks(a: Answers) -> list[str]:
    n = len(_answered(a))
    return [] if n >= 3 else [f"Responde al menos 3 preguntas (llevas {n}): son las que deciden el diseño."]


def _aclarar_hints(a: Answers) -> list[str]:
    out = [f"«{r['pregunta']}»: falta «Qué cambia». ¿Qué decides de diseño a partir de «{r['respuesta']}»?"
           for r in _answered(a) if not r["cambia"] and plain(r["respuesta"]) not in ("no lo se", "no se")]
    pending = [r["pregunta"] for r in _rows(a, QUESTIONS) if not r["respuesta"]]
    if pending:
        out.append(f"Sin responder: {', '.join(f'«{p}»' for p in pending[:3])}. No se guardan; si no sabes, escribe "
                   "«no lo sé».")
    return out


ACLARAR = Form("aclarar", "Aclarar", """\
Antes de diseñar nada, se **entiende el problema**: decirlo con tus palabras y hacerte las preguntas que cambian el \
diseño. No es un trámite: «¿una persona o muchas a la vez?» decide si hay servidor, usuarios y base de datos \
compartida. Quien responde estas preguntas es quien aprende a pensar la aplicación.

Si la aplicación es para ti, ya sabes casi todas las respuestas, y aun así conviene escribirlas: es la costumbre de \
pensar antes de programar, y dentro de unos meses te recordará por qué decidiste lo que decidiste.""", (
    Field("problema", "El problema, con tus palabras", "Qué pasa hoy que quieres resolver, en una o dos frases.",
          kind=AREA),
    QUESTIONS,
    Field("alcance", "Alcance", "Grasp lo usa para saber cuánto pesa cada parte: en local, Escala, Arquitectura y "
          "Cuellos de botella se resuelven en una línea.", kind=CHOICE, options=(LOCAL, NETWORK)),
    Field("objetivo", "Objetivo", "Qué problema resuelve y para quién, en una frase."),
    USERS,
), _aclarar, _aclarar_hints, checks=_aclarar_checks,
    initial={"preguntas": [{"pregunta": q} for q in GUIDE_QUESTIONS]})


# --- 2. Requisitos ---

FUNCTIONAL = Group("funcionales", "Requisitos funcionales", "Uno por fila, como frase completa.", (
    Field("cuando", "Cuando...", "La situación: «la persona añade un contacto»."),
    Field("hace", "la aplicación...", "Lo que hace, visto desde fuera: «comprueba que el teléfono es válido»."),
    Field("porque", "porque...", "El dolor concreto que quita, nunca «mejorar la experiencia»."),
), add="Añadir otro requisito")
NON_FUNCTIONAL = Group("no_funcionales", "Requisitos no funcionales",
                       "De 2 a 4, medibles: cuánto puede tardar, cuántos datos, dónde funciona.", (
    Field("requisito", "Requisito", "Con una cifra: «buscar tarda menos de 1 segundo con 10.000 contactos»."),
    Field("porque", "Por qué", "Qué pasaría si no se cumple."),
), add="Añadir otro")
SECURITY = Group("seguridad", "Seguridad", """\
Un riesgo por fila, de los que apliquen: contraseñas con hash y cada usuario ve solo lo suyo; consultas con \
parámetros; validar lo que escribe el usuario; claves fuera del código; solo los datos personales necesarios; errores \
sin detalles internos. En local también hay riesgos: copias automáticas a la nube, el móvil perdido o compartido, \
poder exportar y borrar los datos.""", (
    Field("riesgo", "Riesgo y qué se hace", "P. ej. «el móvil se pierde: los datos van cifrados»."),
    Field("porque", "Por qué importa aquí"),
), add="Añadir otro riesgo")


def _requisitos(a: Answers) -> str:
    functional = "".join(f"- La persona necesita que, cuando {_sentence(r['cuando'])}, la aplicación "
                         f"{_sentence(r['hace'])}, porque {_sentence(r['porque'])}.\n" for r in _rows(a, FUNCTIONAL))
    return (functional + "\n## Requisitos no funcionales\n"
            + "".join(f"- {r['requisito']}: {r['porque']}\n" for r in _rows(a, NON_FUNCTIONAL))
            + f"\n## Compromisos\n{str(a.get('compromisos') or '').strip()}\n\n## Seguridad\n"
            + "".join(f"- {r['riesgo']}: {r['porque']}\n" for r in _rows(a, SECURITY))
            + f"\n## Fuera de alcance\n{str(a.get('fuera') or '').strip() or 'Nada por ahora.'}\n")


def _requisitos_hints(a: Answers) -> list[str]:
    out = [f"«{r['hace']}» parece hacer dos cosas («... y ...»). ¿Son dos requisitos?"
           for r in _rows(a, FUNCTIONAL) if two_jobs(r["hace"])]
    out += [f"El porqué de «{r['hace']}» es vago. ¿Qué le pasa hoy a la persona sin esto?"
            for r in _rows(a, FUNCTIONAL) if _vague(r["porque"])]
    out += [f"«{r['requisito']}» no tiene cifra. ¿Cómo sabrías que se cumple?"
            for r in _rows(a, NON_FUNCTIONAL) if not re.search(r"\d", r["requisito"])]
    return out


REQUISITOS = Form("requisitos", "Requisitos funcionales", """\
Los **requisitos funcionales** dicen qué hace la aplicación, cada uno con su porqué. Los **no funcionales**, cómo de \
bien: si no tienen una cifra, no se pueden comprobar. Los **compromisos** dicen qué se elige frente a qué, porque \
todo no se puede. Y la **seguridad** se piensa ahora, no al final: después cuesta mucho más.""", (
    FUNCTIONAL, NON_FUNCTIONAL,
    Field("compromisos", "Compromisos", "Qué eliges frente a qué y por qué: «sencillez frente a rendimiento: SQLite, "
          "sin servidor».", kind=AREA),
    SECURITY,
    Field("fuera", "Fuera de alcance", "Lo que se deja para otra versión y por qué.", kind=AREA, required=False),
), _requisitos, _requisitos_hints)


# --- 3. Escala: las cuentas son las de la calculadora (domain/scale.py) ---

UNITS = {"bytes": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9}


def _load(a: Answers) -> Load:
    number = lambda key, default: float(str(a.get(key) or default).replace(",", "."))  # noqa: E731
    return Load(number("usuarios", 0), number("acciones", 0), number("lecturas", 80),
                number("tamano", 0) * UNITS.get(_text(a.get("unidad")), 1e3), number("anos", 5), number("pico", 10))


def _estimate(a: Answers):
    try:
        return estimate(_load(a)), None
    except ValueError as e:  # ScaleError, o un número mal escrito
        return None, str(e) if isinstance(e, ScaleError) else "Escribe solo números, p. ej. 1000 o 2,5."


def _escala(a: Answers) -> str:
    result, problem = _estimate(a)
    return result.section.split("\n", 1)[1] if result else f"*{problem}*\n"


ESCALA = Form("escala", "Escala", """\
La escala se **calcula**, no se adivina: cuántos usuarios, cuántas acciones al día, cuánto ocupa cada dato. De ahí \
salen las peticiones por segundo y los datos al año, y de esas cifras, qué se rompe primero. Son cuentas de \
servilleta: lo que importa es el orden de magnitud (¿diez, mil o un millón?), no el decimal.""", (
    Field("usuarios", "Usuarios activos al día", "Los que la usan un día normal, no todos los registrados."),
    Field("acciones", "Acciones de cada uno al día", "Cada vez que pide o guarda algo: abrir una lista, buscar, añadir."),
    Field("lecturas", "Lecturas (%)", "Qué parte de las acciones solo consultan. En casi todas, la mayoría. Si no lo "
          "sabes, 80.", required=False),
    Field("tamano", "Lo que ocupa cada dato guardado", "Una ficha de texto, unos pocos KB; una foto, unos MB."),
    Field("unidad", "Unidad", kind=CHOICE, options=tuple(UNITS)),
    Field("anos", "Años que se guardan los datos", "Si no lo sabes, 5.", required=False),
    Field("pico", "Pico (veces la media)", "El momento de más uso. Si no lo sabes, 10.", required=False),
), _escala, lambda a: _estimate(a)[0].meaning if _estimate(a)[0] else [],
    checks=lambda a: [p] if (p := _estimate(a)[1]) else [],
    initial={"lecturas": "80", "unidad": "KB", "anos": "5", "pico": "10"})

ESCALA_LOCAL = Form("escala", "Escala", """\
En un proyecto **local de una persona**, la escala casi nunca condiciona el diseño: basta una línea. Pero piensa si \
hay alguna cifra que sí importe, como cuántos registros llegará a guardar en unos años.""", (
    Field("linea", "Una línea", "«Una persona en su ordenador: la escala no condiciona el diseño», o la cifra que sí "
          "importe."),
), lambda a: _text(a.get("linea")) + "\n")


# --- 4. Contratos ---

OPERATIONS = Group("operaciones", "Operaciones", "Una por fila. En una aplicación web, cada operación es un endpoint.", (
    Field("operacion", "Operación o endpoint", "añadir_contacto o POST /contactos."),
    Field("entra", "Qué entra", "Los datos que necesita."),
    Field("sale", "Qué sale", "Lo que devuelve."),
    Field("errores", "Errores", "Cuándo falla y cómo se entera quien llama.", required=False),
), add="Añadir otra operación")

CONTRATOS = Form("contratos", "Contratos", """\
Un **contrato** es lo que la aplicación promete a quien la usa: qué operaciones ofrece, qué necesita cada una, qué \
devuelve y cuándo falla. Se decide **antes** que el interior: así el interior se puede cambiar sin romper a nadie. \
Un contrato sin errores está incompleto.""", (OPERATIONS,),
    lambda a: _table(("Operación", "Qué entra", "Qué sale", "Errores"),
                     [[r["operacion"], r["entra"], r["sale"], r["errores"]] for r in _rows(a, OPERATIONS)]),
    lambda a: [f"«{r['operacion']}» no dice cuándo falla." for r in _rows(a, OPERATIONS) if not r["errores"]])


# --- 5. Arquitectura ---

LINKS = Group("conexiones", "Piezas y conexiones", "Una conexión por fila: de qué pieza a cuál y cómo se hablan.", (
    Field("desde", "Desde", "P. ej. Interfaz web."),
    Field("hacia", "Hacia", "P. ej. Servidor."),
    Field("como", "Cómo se hablan", "HTTP, una llamada, SQL...", required=False),
), add="Añadir otra conexión")
STACK = Group("stack", "Stack", """\
Una elección por fila. Piensa en cada capa: el lenguaje; la interfaz o el framework (consola, web, móvil...); dónde \
se guardan los datos; las librerías principales (las que usarás tú directamente, no las que traen otras); con qué \
se escriben los tests; y, si las hay, herramientas para empaquetar o publicar. En Android, también: Kotlin o Java, y \
XML o Compose. Lo que escribas aquí es lo que el tutor usará después al ayudarte a programar.""", (
    Field("que", "Qué", "P. ej. Python, FastAPI, SQLite, pytest."),
    Field("porque", "Por qué para esta aplicación"),
    Field("version", "Versión", "P. ej. 3.12, o «la última». Evita ejemplos de código que no funcionan con la "
          "tuya.", required=False),
    Field("pieza", "Para qué pieza", "Dónde se usa, si no es evidente: «la interfaz», «los tests».",
          required=False),
    Field("alternativa", "Una alternativa", "La que descartas, para que se vea que hubo elección.", required=False),
), add="Añadir otra elección")
# «Cómo se programa»: las costumbres del proyecto, para que todo el código salga igual lo escriba la persona o
# ayude el tutor. Nada es obligatorio, pero cada línea escrita es algo que la IA no tiene que adivinar luego.
CODING = (
    Field("carpetas", "Carpetas", "Dónde va cada cosa: «src/agenda/ con dominio/, logica/, web/; "
          "tests/ aparte».", kind=AREA, required=False),
    Field("arrancar", "Cómo se arranca", "El comando: «python -m agenda».", required=False),
    Field("tests", "Cómo se pasan los tests", "El comando: «pytest».", required=False),
    Field("convenciones", "Convenciones", "Idioma de los nombres, estilo, formato... «Nombres en español, "
          "funciones en snake_case, ruff para el formato».", kind=AREA, required=False),
    Field("evitar", "Lo que no se usa", "Librerías o prácticas que descartas: «nada de ORM: SQL a mano para "
          "aprender», «sin dependencias que no estén en el stack».", kind=AREA, required=False),
)
LANGUAGES = ("python", "java", "kotlin", "javascript", "typescript", "c#", "csharp", "go", "golang", "rust", "php",
             "ruby", "swift", "dart", "c++", "c", "r", "scala", "elixir", "lua", "gdscript")
TEST_TOOLS = ("test", "tests", "pytest", "junit", "jest", "vitest", "mocha", "espresso", "nunit", "xunit", "rspec",
              "phpunit", "testthat", "kotest", "mockk")


def _stack(a: Answers) -> str:
    def line(r: dict) -> str:
        extra = [f"versión {r['version']}" if r["version"] else "", f"para {_sentence(r['pieza'])}" if r["pieza"] else ""]
        extra = ", ".join(e for e in extra if e)
        return (f"- {r['que']}" + (f" ({extra})" if extra else "") + f": {r['porque']}"
                + (f" (alternativa: {r['alternativa']})" if r["alternativa"] else "") + "\n")
    return "\n### Stack\n" + "".join(line(r) for r in _rows(a, STACK)) + _coding(a)


def _coding(a: Answers) -> str:
    """«### Cómo se programa»: solo lo que se ha escrito; nada si está vacío."""
    lines = []
    for f in CODING:
        items = [i for i in (_lines(a.get(f.key)) if f.kind == AREA else [_text(a.get(f.key))]) if i]
        if len(items) == 1:
            lines.append(f"- {f.label}: {items[0]}\n")
        elif items:
            lines.append(f"- {f.label}:\n" + "".join(f"  - {i}\n" for i in items))
    return "\n### Cómo se programa\n" + "".join(lines) if lines else ""


def _arquitectura(a: Answers) -> str:
    lines = [f"    {_ident(r['desde'])}[{r['desde']}] -->" + (f"|{r['como']}|" if r["como"] else "")
             + f" {_ident(r['hacia'])}[{r['hacia']}]" for r in _rows(a, LINKS)]
    return "```mermaid\nflowchart LR\n" + "\n".join(lines) + "\n```\n" + _stack(a)


def _mentions(rows: list[dict], names: tuple[str, ...]) -> bool:
    said = {w for r in rows for w in re.findall(r"[\w#+]+", plain(f"{r['que']} {r['pieza']}"))}
    return any(n in said for n in names)


def _stack_hints(a: Answers) -> list[str]:
    rows = _rows(a, STACK)
    out = [f"«{r['que']}» no tiene alternativa. Nombrar la que descartas obliga a pensar por qué eliges esta."
           for r in rows if not r["alternativa"]]
    if rows and not _mentions(rows, LANGUAGES):
        out.append("No veo el lenguaje de programación. Ponlo en una fila: es lo primero que necesita saber "
                   "quien te ayude con el código.")
    if rows and not _mentions(rows, TEST_TOOLS) and not _text(a.get("tests")):
        out.append("No dices con qué se escriben los tests (pytest, JUnit, Jest...). Cada paso del plan empieza por "
                   "un test: mejor decidirlo ahora.")
    if rows and not any(r["version"] for r in rows):
        out.append("Ninguna elección tiene versión. Con la del lenguaje basta para que los ejemplos que te dé el "
                   "tutor funcionen en tu ordenador.")
    if rows and not any(_text(a.get(f.key)) or _lines(a.get(f.key)) for f in CODING):
        out.append("«Cómo se programa» está vacío. No es obligatorio, pero con las carpetas y el comando de los "
                   "tests el tutor te ayudará con código que encaje en tu proyecto.")
    return out


CODING_PURPOSE = """

Debajo del stack, **cómo se programa**: las carpetas, los comandos y las costumbres del proyecto. Nada es \
obligatorio, pero cuanto más concreto, mejor encaja después el código que te proponga el tutor: lo que escribas aquí \
es lo que lee cuando te ayuda con cada paso del plan."""

ARQUITECTURA = Form("arquitectura", "Arquitectura de alto nivel", """\
La **arquitectura** son las piezas grandes (interfaz, lógica, datos, servicios de fuera) y cómo se conectan. Cada \
elección de tecnología se justifica **para esta aplicación**, no porque esté de moda, y tiene una alternativa: si no \
la hay, no ha habido elección.""" + CODING_PURPOSE, (LINKS, STACK) + CODING, _arquitectura, _stack_hints)

ARQUITECTURA_LOCAL = Form("arquitectura", "Arquitectura de alto nivel", """\
En un proyecto **local de una persona**, la arquitectura cabe en una línea: las piezas, en orden. Lo que sí merece \
pensarse es con qué se hace cada una y por qué.""" + CODING_PURPOSE, (
    Field("piezas", "Las piezas, en una línea", "P. ej. «Interfaz de consola → lógica → SQLite, en un solo programa»."),
    STACK,
) + CODING, lambda a: _text(a.get("piezas")) + "\n" + _stack(a), _stack_hints)


# --- 6. Datos ---

TABLES = Group("tablas", "Tablas", "Una por fila. Nombres sin tildes (el diagrama no las admite).", (
    Field("tabla", "Tabla", "P. ej. contacto."),
    Field("columnas", "Columnas", "Una por línea: nombre, tipo y claves. «id int PK», «agenda_id int FK», «telefono "
          "text NOT NULL, índice».", kind=AREA),
), add="Añadir otra tabla", required=False)
CARDINALITIES = {"uno a muchos": "||--o{", "uno a uno": "||--||", "muchos a muchos": "}o--o{"}
TABLE_LINKS = Group("enlaces", "Relaciones entre tablas", "Una por fila.", (
    Field("desde", "Desde", "P. ej. agenda."),
    Field("cuantos", "Cuántos", kind=CHOICE, options=tuple(CARDINALITIES)),
    Field("hacia", "Hacia", "P. ej. contacto."),
    Field("verbo", "Qué significa", "P. ej. contiene.", required=False),
), add="Añadir otra relación", required=False)
QUERIES = Group("consultas", "Consultas", "Las que hará la aplicación a menudo, y el índice que necesita cada una.", (
    Field("consulta", "Consulta", "P. ej. buscar contactos por nombre."),
    Field("indice", "Índice", "P. ej. contacto(nombre). Si no necesita, di por qué.", required=False),
), add="Añadir otra consulta", required=False)
KEYS = {"PK", "FK", "UK"}


def _name(text: str) -> str:
    return re.sub(r"\W+", "_", plain(text)).strip("_") or "x"


def _column(line: str) -> str:
    words = line.replace(",", " , ").split()
    name, rest = _name(words[0]), words[1:]
    kind = _name(rest.pop(0)) if rest and rest[0].upper() not in KEYS and rest[0] != "," else "text"
    keys = [w.upper() for w in rest if w.upper() in KEYS]
    comment = " ".join(w for w in rest if w.upper() not in KEYS).strip(" ,").replace('"', "'").replace(" ,", ",")
    return f"        {kind} {name}" + (" " + ", ".join(keys) if keys else "") + (f' "{comment}"' if comment else "")


def _datos(a: Answers) -> str:
    out = f"{_text(a.get('tipo')).capitalize()}: {_text(a.get('porque'))}\n"
    tables, links = _rows(a, TABLES), _rows(a, TABLE_LINKS)
    if tables or links:
        lines = ["erDiagram"]
        for t in tables:
            lines += [f"    {_name(t['tabla'])} {{", *(_column(c) for c in _lines(t["columnas"])), "    }"]
        lines += [f"    {_name(r['desde'])} {CARDINALITIES.get(r['cuantos'], '||--o{')} {_name(r['hacia'])} : "
                  f"{_name(r['verbo'] or 'tiene')}" for r in links]
        out += "\n```mermaid\n" + "\n".join(lines) + "\n```\n"
    queries = _rows(a, QUERIES)
    return out + ("\n### Consultas\n" + "".join(f"- {r['consulta']}: {r['indice'] or 'sin índice'}\n"
                                                for r in queries) if queries else "")


def _datos_checks(a: Answers) -> list[str]:
    return ["Añade al menos una tabla: es una base de datos relacional."] \
        if _text(a.get("tipo")) == "relacional" and not _rows(a, TABLES) else []


def _datos_hints(a: Answers) -> list[str]:
    out = []
    for t in _rows(a, TABLES):
        if not any("PK" in c.upper().split() for c in _lines(t["columnas"])):
            out.append(f"La tabla «{t['tabla']}» no tiene clave primaria (PK): ¿cómo distingues una fila de otra?")
    out += [f"«{r['consulta']}» no tiene índice. Con muchos datos, ¿recorrerá la tabla entera?"
            for r in _rows(a, QUERIES) if not r["indice"]]
    return out


DATOS = Form("datos", "Datos", """\
Qué tiene que **recordar** la aplicación y cómo. Primero, relacional (tablas con relaciones y reglas que la base de \
datos hace cumplir) o no relacional (documentos más libres), y por qué. Después, cada tabla con su **clave primaria** \
y sus **claves foráneas**, y las consultas que habrá: cada consulta frecuente necesita su índice.""", (
    Field("tipo", "¿Relacional o no relacional?", kind=CHOICE, options=("relacional", "no relacional")),
    Field("porque", "Por qué", "P. ej. «los contactos pertenecen a una agenda y no puede haber dos iguales»."),
    TABLES, TABLE_LINKS, QUERIES,
), _datos, _datos_hints, skip_help="Si la aplicación no guarda ningún dato entre usos.", checks=_datos_checks)


# --- 7. Inmersión: fichas, relaciones, secuencia, estados, blindar y recursos XML ---

PROJECT_CARDS = Group(CARDS.key, CARDS.label, "Una por clase.", tuple(f for f in CARDS.fields if f.key != "cambio"),
                      CARDS.add)


def _fichas(a: Answers) -> str:
    out = []
    for r in _rows(a, PROJECT_CARDS):
        lines = [f"### {r['nombre']}"]
        for label, value in (("Rol", r["rol"]), ("Responsabilidad", r["responsabilidad"]),
                             ("Atributos", ", ".join(_lines(r["atributos"]))),
                             ("Métodos", ", ".join(_lines(r["metodos"]))),
                             ("Colabora con", r["colabora"] or "nadie"), ("Invariantes", r["invariantes"])):
            if value:
                lines.append(f"- {label}: {value}")
        out.append("\n".join(lines))
    return "\n\n".join(out) + "\n"


FICHAS = Form("fichas", "Fichas de clase", """\
Cada clase tiene una **ficha**: su único trabajo (responsabilidad), lo que sabe (atributos), lo que hace (métodos) y \
con quién colabora. Las clases salen de los **sustantivos** de los requisitos y los contratos. Cada una tiene un \
**rol**, y las flechas van siempre hacia el dominio. Si una ficha tiene dos trabajos, son dos fichas.""",
    (PROJECT_CARDS,), _fichas, _cards_hints)

RELATIONS = Group("relaciones", "Relaciones", "Una por fila.", (
    Field("desde", "Desde", "La ficha que necesita a la otra."),
    Field("relacion", "Relación", "Usa: la necesita. Tiene: forma parte pero puede vivir sola. Contiene: no existe sin "
          "ella. Hereda de: es un tipo de. Implementa: cumple su contrato.", kind=CHOICE, options=RELATION_KINDS),
    Field("hacia", "Hacia", "La ficha necesitada."),
    Field("multiplicidad", "Multiplicidad", "Los dos extremos: «1 a *» es uno a muchos; «0..1 a 1».", required=False),
), add="Añadir otra relación")

RELACIONES = Form("relaciones", "Relaciones", """\
Las **relaciones** dicen quién necesita a quién y cómo de fuerte: no es lo mismo usar algo que contenerlo (si se \
borra la agenda, se borran sus contactos). Las flechas entre roles van **hacia dentro**: frontera y efectos usan \
lógica y dominio, nunca al revés.""", (RELATIONS,),
    lambda a: RELATIONS_COLUMNS + "".join(f"| {r['desde']} | {r['relacion']} | {r['hacia']} | {r['multiplicidad']} |\n"
                                          for r in _rows(a, RELATIONS)),
    lambda a: [f"«{r['desde']} {r['relacion']} {r['hacia']}»: {p}" for r in _rows(a, RELATIONS)
               if (p := multiplicity_problem(r["multiplicidad"]))])

ERROR_PATH = Group("error", "Camino de error", "Lo que pasa cuando algo falla (el bloque «alt»).", SEQUENCE.fields,
                   add="Añadir otro mensaje", required=False)
MARKS = Group("marcas", "Puntos marcados", "SEGURIDAD donde se valida o protege algo; COSTE lo que puede ir lento "
              "(red, base de datos, recorrer muchos elementos) y cómo evitarlo.", (
    Field("tipo", "Tipo", kind=CHOICE, options=("SEGURIDAD", "COSTE")),
    Field("texto", "Dónde y qué", "P. ej. «Agenda.añadir valida el teléfono antes de guardar»."),
), add="Añadir otro punto", required=False)


def _messages(rows: list[dict], indent: str = "    ") -> list[str]:
    return [f"{indent}{_ident(r['desde'])}->>{_ident(r['hacia'])}: {r['mensaje'].replace(';', ',')}" for r in rows]


def _secuencia(a: Answers) -> str:
    lines = ["sequenceDiagram", *_messages(_rows(a, SEQUENCE))]
    errors = _rows(a, ERROR_PATH)
    if errors:
        lines += [f"    alt {_text(a.get('condicion')) or 'si falla'}", *_messages(errors, "        "), "    end"]
    return ("```mermaid\n" + "\n".join(lines) + "\n```\n"
            + "".join(f"- {r['tipo']}: {r['texto']}\n" for r in _rows(a, MARKS)))


SECUENCIA = Form("secuencia", "Secuencia", """\
La **secuencia** sigue el caso de uso más importante mensaje a mensaje, desde que la persona empieza hasta que ve el \
resultado. Si un mensaje no tiene a quién ir, falta una ficha o un método. Marcar dónde se valida (SEGURIDAD) y qué \
puede ir lento (COSTE) es pensar la seguridad y la eficiencia desde el diseño.""", (
    Group(SEQUENCE.key, SEQUENCE.label, SEQUENCE.help, SEQUENCE.fields, SEQUENCE.add),
    Field("condicion", "Cuándo se va por el camino de error", "P. ej. «el teléfono no es válido».", required=False),
    ERROR_PATH, MARKS,
), _secuencia, lambda a: [] if _rows(a, MARKS) else ["No hay ningún punto marcado. ¿Dónde se valida lo que llega de "
                                                     "fuera? ¿Hay algo que pueda ir lento?"])

STATE_MACHINES = Group("maquinas", "Clases con etapas", "Una fila por clase que pasa por etapas.", (
    Field("clase", "Clase", "P. ej. Pedido."),
    Field("transiciones", "Transiciones", "Una por línea: «Borrador -> Enviado: al pulsar Enviar».", kind=AREA),
), add="Añadir otra clase")


def _estados(a: Answers) -> str:
    out = []
    for r in _rows(a, STATE_MACHINES):
        lines = [f"    {_ident(m['a'])} --> {_ident(m['b'])}" + (f": {m['why']}" if m["why"] else "")
                 for m in (STATE_LINE.match(line) for line in _lines(r["transiciones"])) if m]
        out.append(f"### {r['clase']}\n\n```mermaid\nstateDiagram-v2\n" + "\n".join(lines) + "\n```\n")
    return "\n".join(out)


ESTADOS = Form("estados", "Estados", """\
Algunos objetos pasan por **etapas**: un pedido es borrador, después enviado, después pagado. Dibujarlas enseña qué \
lo hace cambiar y, sobre todo, qué transiciones **no deberían poder pasar** (pagar un borrador): esas son reglas que \
la clase tiene que hacer cumplir.""", (STATE_MACHINES,), _estados,
    lambda a: [f"«{r['clase']}»: no entiendo «{line}». Escríbela así: «Borrador -> Enviado: al pulsar Enviar»."
               for r in _rows(a, STATE_MACHINES) for line in _lines(r["transiciones"]) if not STATE_LINE.match(line)],
    skip_help="Si ninguna clase pasa por etapas: todas son iguales durante toda su vida.")

BLINDAR = Form("blindar", "Blindar", """\
**Blindar** es que lo que no debe pasar **no pueda pasar**: validar lo que llega de fuera en la frontera, \
invariantes en el dominio (el constructor no deja crear un objeto imposible) y fallar alto y claro en vez de seguir \
con datos malos. Cada protección, con su test.""", (RISKS,), _risks, _risks_hints)

XML_FILES = Group("archivos", "Archivos XML", "Uno por fila.", (
    Field("archivo", "Archivo", "P. ej. activity_main.xml."),
    Field("donde", "Dónde", "P. ej. app/src/main/res/layout/."),
    Field("para", "Para qué", "P. ej. la lista de contactos."),
    Field("cuando", "Cuándo (paso)", "En qué paso del plan se crea."),
), add="Añadir otro archivo")
PERMISSIONS = Group("permisos", "Permisos", "Solo los imprescindibles, cada uno con su porqué.", (
    Field("permiso", "Permiso", "P. ej. POST_NOTIFICATIONS."),
    Field("porque", "Por qué"),
), add="Añadir otro permiso", required=False)

RECURSOS_XML = Form("recursos_xml", "Recursos XML", """\
En Android, sin su archivo XML una pantalla **no existe**, y sin declararla en el manifiesto, no arranca. Por eso se \
piensan ahora: qué archivo, dónde va y en qué paso se crea. Los permisos, solo los imprescindibles: cada uno es algo \
que la persona tiene que aceptar.""", (XML_FILES, PERMISSIONS),
    lambda a: _table(("Archivo", "Dónde", "Para qué", "Cuándo (paso)"),
                     [[r["archivo"], r["donde"], r["para"], r["cuando"]] for r in _rows(a, XML_FILES)])
    + ("\nPermisos:\n" + "".join(f"- {r['permiso']}: {r['porque']}\n" for r in _rows(a, PERMISSIONS))
       if _rows(a, PERMISSIONS) else "\nSin permisos especiales.\n"))


# --- 8. Cuellos de botella y evaluación ---

BOTTLENECKS = Group("riesgos", "Qué se rompe con 10 veces más", "Una fila por riesgo.", (
    Field("riesgo", "Qué se rompe", "P. ej. buscar contactos."),
    Field("porque", "Por qué", "P. ej. recorre la lista entera."),
    Field("haria", "Qué se haría", "P. ej. un índice por nombre."),
), add="Añadir otro riesgo")
EVALUATION = (
    Field("acoplamiento", "Acoplamiento", "Las clases con más colaboradores: ¿alguna depende de demasiadas?", kind=AREA),
    Field("cohesion", "Cohesión", "¿Alguna clase hace cosas sin relación entre sí?", kind=AREA),
    Field("integridad", "Integridad", "¿Todo el diseño sigue las mismas reglas (roles, flechas, nombres)?", kind=AREA),
)


def _evaluation(a: Answers) -> str:
    return "\n### Evaluación\n" + "".join(f"- {f.label}: {_text(a.get(f.key))}\n" for f in EVALUATION)


CUELLOS = Form("cuellos", "Cuellos de botella", """\
Con el diseño hecho, se mira qué se **rompe primero** si hubiera 10 veces más usuarios o datos, y se evalúa el \
conjunto: **acoplamiento** (cuánto depende cada clase de las demás), **cohesión** (si cada una hace cosas que van \
juntas) e **integridad** (si todo sigue las mismas reglas).""", (BOTTLENECKS, *EVALUATION),
    lambda a: "".join(f"- {r['riesgo']}: {r['porque']}. Se haría: {r['haria']}\n" for r in _rows(a, BOTTLENECKS))
    + _evaluation(a))

CUELLOS_LOCAL = Form("cuellos", "Cuellos de botella", """\
En un proyecto **local de una persona**, lo que crece son los datos: una línea con lo que pasaría con muchos. Y la \
evaluación del diseño importa igual: **acoplamiento**, **cohesión** e **integridad**.""", (
    Field("linea", "Lo que crecería", "P. ej. «con miles de contactos, buscar recorre la lista: un índice por nombre»."),
    *EVALUATION,
), lambda a: _text(a.get("linea")) + "\n" + _evaluation(a))


# --- 9. Plan ---

PLAN_STEPS = Group(FEATURE_STEPS.key, FEATURE_STEPS.label, "Pequeños (unos 30 minutos), en el orden en que se "
                   "construyen. Los riesgos de Seguridad y Blindar también son comprobaciones, en su paso.", (
    Field("tipo", "Tipo", "«Explorar» es un paso para probar algo que no has usado nunca (una librería, la base de "
          "datos): sin comprobaciones.", kind=CHOICE, options=("construir", "explorar")),
    *(Field(f.key, f.label, f.help, required=False) if f.key != "paso" else f for f in FEATURE_STEPS.fields),
), add="Añadir otro paso")


def _plan(a: Answers) -> str:
    out = []
    for r in _rows(a, PLAN_STEPS):
        if r["tipo"] == "explorar":
            out.append(f"- [ ] Explorar: {EXPLORE.sub('', r['paso'])}\n")
        else:
            out.append(f"- [ ] {r['paso']}\n  - Comprueba: dado {_sentence(r['dado'])}, cuando "
                       f"{_sentence(r['cuando'])}, entonces {_sentence(r['entonces'])}\n")
    return "".join(out)


def _plan_checks(a: Answers) -> list[str]:
    return [f"«{r['paso']}» necesita su «Comprueba: dado ..., cuando ..., entonces ...» (o márcalo como explorar)."
            for r in _rows(a, PLAN_STEPS) if r["tipo"] != "explorar" and not (r["dado"] and r["cuando"] and r["entonces"])]


PLAN = Form("plan", "Plan de implementación", """\
El diseño se convierte en **pasos pequeños**, en el orden en que se construyen. Cada uno lleva su **«Comprueba: dado \
..., cuando ..., entonces ...»**: es el test que dirá que está hecho, y se escribe antes que el código. Si un paso usa \
algo que no has usado nunca, antes va un paso de **explorar**, para probarlo sin presión.""", (PLAN_STEPS,), _plan,
    lambda a: [f"«{r['paso']}» parece más de un paso. Un paso, una cosa que comprobar."
               for r in _rows(a, PLAN_STEPS) if len(r["paso"].split()) > 14 or two_jobs(r["paso"])],
    checks=_plan_checks)


PROJECT_FORMS = {f.part: f for f in (ACLARAR, REQUISITOS, ESCALA, CONTRATOS, ARQUITECTURA, DATOS, FICHAS, RELACIONES,
                                     SECUENCIA, ESTADOS, BLINDAR, RECURSOS_XML, CUELLOS, PLAN)}
LIGHT = {f.part: f for f in (ESCALA_LOCAL, ARQUITECTURA_LOCAL, CUELLOS_LOCAL)}  # proyectos locales de una persona


def project_form(key: str, local: bool = False) -> Form:
    """El formulario de esa parte (la versión corta si el proyecto es local y la tiene). Lanza KeyError si no hay."""
    return LIGHT[key] if local and key in LIGHT else PROJECT_FORMS[key]
