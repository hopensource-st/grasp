"""Los formularios de las partes de un cambio (funcionalidad o reestructuración), como la calculadora de escala.

Cada parte tiene:
- «Para qué sirve»: unas líneas que enseñan la idea (es parte de la formación, sacada del manual);
- sus campos, cada uno con su ayuda debajo; algunos se repiten (una fila por ficha, por paso, por riesgo...);
- cómo se convierte lo escrito en la sección del archivo, y los avisos que se pueden dar sin IA.

Primero piensa la persona: rellena el formulario, ve al momento cómo queda la sección y los avisos, la guarda y,
si quiere, pide a Grasp que la revise. Lo escrito se guarda también, oculto, al final de la sección
(<!-- grasp-formulario: {...} -->), para que el formulario se pueda volver a abrir relleno.

Lógica pura: recibe respuestas y devuelve textos.
"""
import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from grasp.domain.design_process import FEATURE, RESTRUCTURE, plain
from grasp.domain.work_item import SKIP_PREFIX, WorkError
from grasp.logic.design_checks import two_jobs

TEXT, AREA, CHOICE = "texto", "area", "opcion"
ROLES = ("dominio", "lógica", "coordinación", "frontera", "efectos")
SKIP = "_no_hace_falta"  # en las respuestas: el motivo, si la parte se salta
ANSWERS = re.compile(r"<!-- grasp-formulario: (?P<json>.*?) -->", re.S)
SECTION = re.compile(r"^##[ \t]+(?P<heading>.+?)[ \t]*\r?\n(?P<body>.*?)(?=^##[ \t]|\Z)", re.M | re.S)


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    help: str = ""
    kind: str = TEXT
    options: tuple[str, ...] = ()
    required: bool = True
    note: str | None = None  # lo que va tras la etiqueta; sin él, «(opcional)» en los que no son obligatorios

    def as_dict(self) -> dict:
        return {"key": self.key, "label": self.label, "help": self.help, "kind": self.kind,
                "options": list(self.options), "required": self.required, "note": self.note}


# Cómo se llama cada fila de un grupo («Tabla 1», «Mensaje 2»), por la clave del grupo
ITEM_NAMES = {"operaciones": "Operación", "fichas": "Ficha", "secuencia": "Mensaje", "error": "Mensaje",
              "riesgos": "Riesgo", "pasos": "Paso", "red": "Comportamiento", "usuarios": "Usuario",
              "funcionales": "Requisito", "no_funcionales": "Requisito", "seguridad": "Punto", "conexiones": "Conexión",
              "stack": "Elección", "tablas": "Tabla", "enlaces": "Relación", "consultas": "Consulta",
              "relaciones": "Relación", "marcas": "Marca", "maquinas": "Clase", "archivos": "Archivo",
              "permisos": "Permiso"}


@dataclass(frozen=True)
class Group:
    """Campos que se repiten: una fila por ficha, por paso, por riesgo..."""
    key: str
    label: str
    help: str
    fields: tuple[Field, ...]
    add: str  # el texto del botón que añade otra fila
    required: bool = True  # al menos una fila
    item: str = ""  # cómo se llama cada fila («Pregunta 1»); sin él, el título del grupo

    def as_dict(self) -> dict:
        return {"key": self.key, "label": self.label, "help": self.help, "group": True, "add": self.add,
                "item": self.item or ITEM_NAMES.get(self.key, ""),
                "required": self.required, "fields": [f.as_dict() for f in self.fields]}


Answers = dict  # clave → texto, o lista de filas (clave → texto) en los grupos


@dataclass(frozen=True)
class Form:
    part: str
    heading: str
    purpose: str            # «Para qué sirve», en Markdown
    items: tuple[Field | Group, ...]
    render: Callable[[Answers], str]  # el cuerpo de la sección (sin el título)
    hints: Callable[[Answers], list[str]] = lambda a: []
    skip_help: str = ""     # si se puede saltar: cuándo tiene sentido
    checks: Callable[[Answers], list[str]] = lambda a: []  # lo obligatorio que no se ve campo a campo
    initial: Answers | None = None  # cómo empieza el formulario si no hay nada guardado (p. ej. preguntas guía)

    @property
    def skippable(self) -> bool:
        return bool(self.skip_help)

    def as_dict(self) -> dict:
        return {"part": self.part, "heading": self.heading, "purpose": self.purpose, "skippable": self.skippable,
                "skip_help": self.skip_help, "items": [i.as_dict() for i in self.items], "initial": self.initial}


# --- leer las respuestas ---

def _text(value) -> str:
    return " ".join(str(value or "").split()) if not isinstance(value, list) else ""


def _lines(value) -> list[str]:
    """Un texto de varias líneas como lista (una por línea, sin viñetas ni vacías)."""
    return [s for s in (re.sub(r"^[-*•]\s*", "", line).strip() for line in str(value or "").splitlines()) if s]


def _rows(answers: Answers, group: Group) -> list[dict]:
    """Las filas del grupo que tienen algo escrito, con cada campo limpio."""
    rows = answers.get(group.key) if isinstance(answers.get(group.key), list) else []
    clean = [{f.key: (str(r.get(f.key) or "").strip() if f.kind == AREA else _text(r.get(f.key))) for f in group.fields}
             for r in rows if isinstance(r, dict)]
    # un desplegable siempre tiene valor: la fila cuenta como escrita solo si hay algo en los demás campos
    return [r for r in clean if any(r[f.key] for f in group.fields if f.kind != CHOICE)]


def missing(form: Form, answers: Answers) -> list[str]:
    """Lo obligatorio que falta, escrito para la persona. Vacío si se puede guardar."""
    if form.skippable and SKIP in answers:
        return [] if _text(answers[SKIP]) else ["Escribe por qué no hace falta esta parte."]
    out = []
    for item in form.items:
        if isinstance(item, Field):
            if item.required and not _text(answers.get(item.key)):
                out.append(f"Falta «{item.label}».")
            continue
        rows = _rows(answers, item)
        if item.required and not rows:
            out.append(f"Añade al menos una fila en «{item.label}».")
        for n, row in enumerate(rows, 1):
            out += [f"«{item.label}», fila {n}: falta «{f.label}»." for f in item.fields if f.required and not row[f.key]]
    return out + form.checks(answers)


def section(form: Form, answers: Answers) -> str:
    """La sección entera, con su título y las respuestas guardadas al final (ocultas al leerla). Si el formulario
    escribe varias secciones (Aclarar escribe también «## Objetivo» y «## Usuarios»), las respuestas van al final de
    la primera: es la que se busca al volver a abrirlo."""
    body = (f"{SKIP_PREFIX} {_text(answers[SKIP]).rstrip('.')}." if form.skippable and SKIP in answers
            else form.render(answers).strip())
    first, more, rest = body.partition("\n## ")
    saved = json.dumps(answers, ensure_ascii=False).replace("--", "-\\u002d")  # «--» cerraría el comentario
    return (f"## {form.heading}\n\n{first.strip()}\n\n<!-- grasp-formulario: {saved} -->\n"
            + (f"\n## {rest.strip()}\n" if more else ""))


def section_body(document: str | None, heading: str) -> str | None:
    """El texto de la sección con ese título (sin el título), o None si el documento no la tiene."""
    for m in SECTION.finditer(document or ""):
        if plain(m["heading"]) == plain(heading):
            return m["body"].strip("\n")
    return None


def saved_answers(body: str | None) -> Answers:
    """Las respuestas guardadas al final de una sección, o {} si no hay (escrita a mano o por el tutor)."""
    m = ANSWERS.search(body or "")
    try:
        return json.loads(m["json"]) if m else {}
    except ValueError:
        return {}


def without_answers(text: str) -> str:
    """El texto sin los comentarios de respuestas: lo que pasa a DISEÑO.md no los necesita."""
    return re.sub(r"\n*<!-- grasp-formulario: .*? -->[ \t]*", "", text, flags=re.S)


def check(form: Form, answers: Answers) -> dict:
    """Cómo queda la sección, lo que falta y los avisos: la vista en directo mientras se rellena."""
    skipped = form.skippable and SKIP in answers
    return {"markdown": without_answers(section(form, answers)).rstrip() + "\n",
            "missing": missing(form, answers), "hints": [] if skipped else form.hints(answers)}


# --- cada parte: cómo queda y qué se avisa ---

def _table(header: tuple[str, ...], rows: list[list[str]]) -> str:
    cell = lambda s: (s or "-").replace("|", "/").replace("\n", " ")  # noqa: E731
    return ("| " + " | ".join(header) + " |\n|" + "---|" * len(header) + "\n"
            + "".join("| " + " | ".join(cell(c) for c in row) + " |\n" for row in rows))


def _sentence(text: str) -> str:
    text = text.strip().rstrip(".")
    return text[:1].lower() + text[1:] if text[:2] != text[:2].upper() else text  # «La» → «la», «API» se queda


def _frase(a: Answers) -> str:
    out = (f"La persona necesita que, cuando {_sentence(_text(a.get('cuando')))}, la aplicación "
           f"{_sentence(_text(a.get('hace')))}, porque {_sentence(_text(a.get('porque')))}.\n")
    extra = [(label, _text(a.get(key))) for key, label in
             (("quien", "Para quién"), ("hecho", "Sabremos que está hecha cuando"), ("fuera", "Fuera de alcance"))]
    return out + ("\n" + "".join(f"- {label}: {value}\n" for label, value in extra if value) if any(v for _, v in extra) else "")


def _frase_hints(a: Answers) -> list[str]:
    out = []
    if two_jobs(_text(a.get("hace"))):
        out.append("«La aplicación ...» parece hacer dos cosas («... y ...»). ¿Son dos funcionalidades? Si lo son, "
                   "diseña cada una por separado: saldrán más pequeñas y más fáciles de probar.")
    because = _text(a.get("porque")).lower()
    if because and (len(because.split()) < 4 or any(w in because for w in ("mejor", "experiencia", "más fácil"))):
        out.append("El «porque» es el dolor concreto que se quita, no «es mejor» o «mejorar la experiencia». ¿Qué le "
                   "pasa hoy a la persona sin esto?")
    if not _text(a.get("hecho")):
        out.append("Sin «Sabremos que está hecha cuando...» no hay forma de saber cuándo parar. Piensa una situación "
                   "que puedas comprobar.")
    return out


CONTRACTS = Group("operaciones", "Operaciones", "Una fila por operación pública o endpoint que se añade o cambia.", (
    Field("operacion", "Operación o endpoint", "Cómo se llama, p. ej. exportar_pdf(agenda) o POST /agendas/{id}/pdf."),
    Field("cambio", "¿Nueva o cambia?", kind=CHOICE, options=("nueva", "cambia")),
    Field("entra", "Qué recibe", "Los datos que necesita."),
    Field("sale", "Qué devuelve", "Lo que obtiene quien la llama."),
    Field("falla", "Cuándo falla", "Qué errores puede dar y cómo se entera quien llama. Un contrato sin errores está "
          "incompleto.", required=False),
), add="Añadir otra operación")


def _contracts(a: Answers) -> str:
    rows = _rows(a, CONTRACTS)
    return _table(("Operación", "Nueva o cambia", "Recibe", "Devuelve", "Cuándo falla"),
                  [[r["operacion"], r["cambio"], r["entra"], r["sale"], r["falla"]] for r in rows])


def _contracts_hints(a: Answers) -> list[str]:
    return [f"«{r['operacion']}» no dice cuándo falla. ¿Qué pasa si los datos no valen o no existe lo que pide?"
            for r in _rows(a, CONTRACTS) if not r["falla"]]


CARDS = Group("fichas", "Fichas", "Una por clase nueva o que cambia.", (
    Field("nombre", "Nombre", "En singular y con mayúscula: Exportador, VistaAgenda."),
    Field("cambio", "¿Nueva o cambia?", kind=CHOICE, options=("nueva", "cambia")),
    Field("rol", "Rol", "Dominio: los conceptos y sus reglas. Lógica: decide sin tocar el exterior. Coordinación: une "
          "las piezas. Frontera: habla con la persona o con otros sistemas. Efectos: disco, red, base de datos.",
          kind=CHOICE, options=ROLES),
    Field("responsabilidad", "Responsabilidad", "Su único trabajo, en una frase."),
    Field("atributos", "Atributos", "Lo que sabe. Uno por línea.", kind=AREA, required=False),
    Field("metodos", "Métodos", "Lo que sabe hacer. Uno por línea, con paréntesis: exportar(agenda): bytes.",
          kind=AREA, required=False),
    Field("colabora", "Colabora con", "Las fichas que usa, separadas por comas. La flecha va siempre hacia el "
          "dominio: el dominio no usa a nadie.", required=False),
    Field("invariantes", "Invariantes", "Lo que siempre tiene que ser verdad. La clase se encarga de que no se rompa.",
          required=False),
), add="Añadir otra ficha")


def _cards(a: Answers) -> str:
    out = []
    for r in _rows(a, CARDS):
        lines = [f"### {r['nombre']}", f"- Cambio: {r['cambio'] or 'nueva'}"]
        for label, value in (("Rol", r["rol"]), ("Responsabilidad", r["responsabilidad"]),
                             ("Atributos", ", ".join(_lines(r["atributos"]))),
                             ("Métodos", ", ".join(_lines(r["metodos"]))),
                             ("Colabora con", r["colabora"] or "nadie"), ("Invariantes", r["invariantes"])):
            if value:
                lines.append(f"- {label}: {value}")
        out.append("\n".join(lines))
    return "\n\n".join(out) + "\n"


def _cards_hints(a: Answers) -> list[str]:
    out = []
    for r in _rows(a, CARDS):
        name = r["nombre"] or "Una ficha"
        if two_jobs(r["responsabilidad"]):
            out.append(f"«{name}» parece tener dos trabajos («... y ...»). ¿Se puede partir en dos fichas?")
        if r["rol"] == "dominio" and r["colabora"] and r["colabora"].lower() not in ("nadie", "ninguna"):
            out.append(f"«{name}» es de dominio pero colabora con «{r['colabora']}». La regla de la flecha: el dominio "
                       "no depende de nadie; son los demás los que lo usan a él.")
        if r["rol"] == "dominio" and not r["invariantes"]:
            out.append(f"«{name}» es de dominio y no tiene invariantes. ¿Qué tiene que ser siempre verdad en ella?")
    return out


SEQUENCE = Group("secuencia", "Secuencia del caso principal",
                 "Quién pide qué a quién, en orden, cuando todo va bien. Una fila por mensaje.", (
    Field("desde", "Quién pide", "La persona, o una ficha: VistaAgenda."),
    Field("hacia", "A quién", "La ficha que lo atiende: Exportador."),
    Field("mensaje", "Qué pide", "El método o lo que se pide: exportar(agenda)."),
), add="Añadir otro mensaje", required=False)
STATE_LINE = re.compile(r"^\s*(?P<a>[^-:>]+?)\s*-+>\s*(?P<b>[^:]+?)\s*(?::\s*(?P<why>.*))?$")


def _ident(name: str) -> str:
    return re.sub(r"\W+", "_", name.strip()).strip("_") or "x"


def _behaviour(a: Answers) -> str:
    out = []
    rows = _rows(a, SEQUENCE)
    if rows:
        lines = [f"    {_ident(r['desde'])}->>{_ident(r['hacia'])}: {r['mensaje'].replace(';', ',')}" for r in rows]
        out.append("### Secuencia del caso principal\n\n```mermaid\nsequenceDiagram\n" + "\n".join(lines) + "\n```\n")
    states = [m for m in (STATE_LINE.match(line) for line in _lines(a.get("estados"))) if m]
    if states:
        lines = [f"    {_ident(m['a'])} --> {_ident(m['b'])}" + (f": {m['why']}" if m["why"] else "") for m in states]
        out.append("### Estados\n\n```mermaid\nstateDiagram-v2\n" + "\n".join(lines) + "\n```\n")
    if note := _text(a.get("notas")):
        out.append(note + "\n")
    return "\n".join(out) or "Sin secuencia ni estados.\n"


def _behaviour_hints(a: Answers) -> list[str]:
    out = []
    bad = [line for line in _lines(a.get("estados")) if not STATE_LINE.match(line)]
    if bad:
        out.append(f"No entiendo esta transición: «{bad[0]}». Escríbela así: «Pendiente -> Enviado: al pulsar Enviar».")
    if not _rows(a, SEQUENCE) and not _lines(a.get("estados")):
        out.append("Rellena la secuencia, los estados o los dos. Si no hace falta ninguno, marca «Este cambio no lo "
                   "necesita» y di por qué.")
    return out


RISKS = Group("riesgos", "Qué puede ir mal", "Una fila por riesgo: datos que no valen, algo que no está, dos a la vez...", (
    Field("riesgo", "Qué puede ir mal", "P. ej. la agenda está vacía; el disco está lleno."),
    Field("quien", "Quién lo para", "La ficha que se encarga, p. ej. Exportador."),
    Field("como", "Cómo", "Valida al crear, falla con un error claro (fail loud), reintenta... Nunca en silencio."),
    Field("test", "El test que lo comprueba", "Dado ..., cuando ..., entonces ...", required=False),
), add="Añadir otro riesgo")


def _risks(a: Answers) -> str:
    return _table(("Qué puede ir mal", "Quién lo para", "Cómo", "Test"),
                  [[r["riesgo"], r["quien"], r["como"], r["test"]] for r in _rows(a, RISKS)])


def _risks_hints(a: Answers) -> list[str]:
    out = [f"«{r['riesgo']}» no tiene test. Sin test, nadie se entera si un día deja de protegerse."
           for r in _rows(a, RISKS) if not r["test"]]
    out += [f"«{r['riesgo']}»: «{r['como']}» suena a fallar en silencio. Mejor un error claro, que se vea."
            for r in _rows(a, RISKS) if re.search(r"\b(ignora|nada|silencio|no hace)\b", r["como"].lower())]
    return out


def _evaluate(a: Answers) -> str:
    return "".join(f"- {label} {_text(a.get(key))}\n" for key, label in (
        ("demasiado", "¿Alguna clase hace ahora demasiado?"), ("dependencias", "¿Alguna depende de demasiadas?"),
        ("sencillo", "¿Qué es lo más sencillo que funciona?")))


STEPS = Group("pasos", "Pasos", "Pequeños: cada uno se termina en una sesión y deja los tests en verde.", (
    Field("paso", "Paso", "Qué se hace, empezando por un verbo: «Crear Exportador con la validación»."),
    Field("dado", "Comprueba: dado...", "La situación de partida: «una agenda vacía»."),
    Field("cuando", "cuando...", "Lo que pasa: «se exporta»."),
    Field("entonces", "entonces...", "Lo que se espera: «falla con AgendaVacía»."),
), add="Añadir otro paso")


def _steps(a: Answers) -> str:
    return "".join(f"- [ ] {r['paso']}\n  - Comprueba: dado {_sentence(r['dado'])}, cuando {_sentence(r['cuando'])}, "
                   f"entonces {_sentence(r['entonces'])}\n" for r in _rows(a, STEPS))


def _steps_hints(a: Answers) -> list[str]:
    return [f"«{r['paso']}» parece más de un paso. Si se puede, pártelo: un paso, una cosa que comprobar."
            for r in _rows(a, STEPS) if len(r["paso"].split()) > 14 or two_jobs(r["paso"])]


SAFETY_NET = Group("red", "Lo que no puede cambiar", "Lo que la aplicación hace hoy y tiene que seguir haciendo igual.", (
    Field("comportamiento", "Lo que hace hoy", "P. ej. «exporta la agenda a CSV con los contactos en orden»."),
    Field("test", "El test que lo vigila", "Su nombre o «dado ..., cuando ..., entonces ...»."),
    Field("existe", "¿El test ya existe?", kind=CHOICE, options=("ya existe", "hay que escribirlo")),
), add="Añadir otro comportamiento")


def _safety_net(a: Answers) -> str:
    return _table(("Lo que hace hoy", "Test que lo vigila", "¿Existe?"),
                  [[r["comportamiento"], r["test"], r["existe"]] for r in _rows(a, SAFETY_NET)])


def _safety_net_hints(a: Answers) -> list[str]:
    if any(r["existe"] == "hay que escribirlo" for r in _rows(a, SAFETY_NET)):
        return ["Los tests que faltan van en el primer paso, antes de mover nada: son los que te avisan si al "
                "reestructurar rompes algo."]
    return []


# --- los formularios ---

FRASE_FORM = Form("frase", "Frase", """\
Antes de pensar en clases, se dice **qué** necesita la persona y **por qué**, en una frase completa: \
«La persona necesita que, **cuando** pasa algo, la aplicación **hace** algo, **porque** le quita un dolor concreto». \
Si no cabe en una frase, probablemente son dos funcionalidades. Y si no sabes el porqué, aún no sabes si hace falta.""", (
    Field("cuando", "Cuando...", "La situación que lo dispara: «quiere llevarse la agenda a una reunión»."),
    Field("hace", "la aplicación...", "Lo que hace, visto desde fuera: «la exporta a un PDF listo para imprimir»."),
    Field("porque", "porque...", "El dolor concreto que quita: «hoy copia los contactos a mano y se equivoca»."),
    Field("quien", "Para quién", "Si hay varios tipos de usuario, cuál.", required=False),
    Field("hecho", "Sabremos que está hecha cuando...", "Una situación que se pueda comprobar.", required=False),
    Field("fuera", "Fuera de alcance", "Lo que no entra ahora, para que no crezca sin control.", required=False),
), _frase, _frase_hints)

CONTRACTS_FORM = Form("contratos", "Contratos que cambian", """\
Un **contrato** es lo que una pieza promete a quien la usa: qué recibe, qué devuelve y cuándo falla. Se piensa \
**antes** que el interior, porque es lo que no se puede cambiar sin avisar a los demás. Aquí solo van las \
operaciones públicas (o endpoints) que esta funcionalidad añade o cambia.""",
    (CONTRACTS,), _contracts, _contracts_hints,
    skip_help="Si la funcionalidad no añade ni cambia ninguna operación pública ni endpoint (p. ej. solo cambia "
              "cómo se ve algo por dentro).")

FEATURE_CARDS_FORM = Form("fichas", "Fichas", """\
Cada clase tiene una **ficha**: su único trabajo (responsabilidad), lo que sabe, lo que hace y con quién colabora. \
Cada una tiene **un rol**: dominio, lógica, coordinación, frontera o efectos. Y las flechas van siempre **hacia el \
dominio**: el dominio no sabe que existen la pantalla ni el disco. Aquí van las fichas nuevas y las que cambian; \
al integrar, se actualizan en DISEÑO.md.""",
    (CARDS,), _cards, _cards_hints,
    skip_help="Si no hace falta ninguna clase nueva y ninguna cambia de responsabilidad, atributos o métodos.")

BEHAVIOUR_FORM = Form("comportamiento", "Comportamiento", """\
Las fichas dicen **quién** hay; el comportamiento dice **cómo** colaboran. La **secuencia** sigue el caso principal \
mensaje a mensaje: si un mensaje no tiene a quién ir, falta una ficha o un método. Los **estados** hacen falta \
cuando algo pasa por etapas (pendiente, enviado, cancelado): dibujarlos enseña las transiciones que no deberían \
poder pasar.""", (
    SEQUENCE,
    Field("estados", "Estados", "Solo si algo pasa por etapas. Una transición por línea: «Pendiente -> Enviado: al "
          "pulsar Enviar».", kind=AREA, required=False),
    Field("notas", "Notas", "Lo que quieras añadir.", kind=AREA, required=False),
), _behaviour, _behaviour_hints,
    skip_help="Si la funcionalidad es tan sencilla que una sola ficha lo hace todo, sin pasar por etapas.")

RISKS_FORM = Form("blindar", "Blindar", """\
**Blindar** es pensar qué puede ir mal **antes** de que pase, y decidir quién lo para. La regla: los errores se ven \
(*fail loud*): mejor un error claro en el momento que datos estropeados que nadie nota. Cada protección lleva su \
test: así, si un día deja de proteger, el test lo dice.""", (RISKS,), _risks, _risks_hints)

EVALUATE_FORM = Form("evaluar", "Evaluar", """\
Con el diseño delante, se mira con ojos críticos antes de programar. Una clase que hace demasiado o que depende de \
muchas otras es difícil de cambiar y de probar. Y la **escalera de la pereza**: ¿hace falta de verdad?, ¿lo resuelve \
algo que ya existe?, ¿cuál es la versión más sencilla que funciona?""", (
    Field("demasiado", "¿Alguna clase hace ahora demasiado?", "Mira las fichas que cambian: ¿siguen teniendo un solo "
          "trabajo?", kind=AREA),
    Field("dependencias", "¿Alguna depende de demasiadas?", "Si una clase usa a cinco o más, cualquier cambio la "
          "rompe.", kind=AREA),
    Field("sencillo", "¿Qué es lo más sencillo que funciona?", "Lo que puedes quitar o dejar para después.", kind=AREA),
), _evaluate)

STEPS_FORM = Form("pasos", "Pasos", """\
El diseño se convierte en **pasos pequeños**, cada uno con su **«Comprueba: dado ..., cuando ..., entonces ...»**. \
Esa frase es el test que dirá que el paso está hecho: se escribe primero el test y después el código. Al integrar, \
estos pasos se añaden al plan de DISEÑO.md y se siguen con «Paso del plan».""", (STEPS,), _steps, _steps_hints)

PAIN_FORM = Form("duele", "Qué duele", """\
Reestructurar es cambiar **cómo está organizado** el código sin cambiar **lo que hace**. Solo merece la pena si \
algo duele de verdad: cada cambio toca muchos archivos, una clase hace de todo, no se puede probar algo sin \
arrancar lo demás. Si no duele, no se toca.""", (
    Field("sintoma", "Qué cuesta hoy", "Lo que notas al trabajar: «para añadir un formato de exportación toco cinco "
          "archivos»."),
    Field("donde", "Dónde", "Las clases o archivos implicados."),
    Field("causa", "Por qué crees que pasa", "P. ej. «Agenda guarda en disco y también formatea»."),
), lambda a: "".join(f"- {label}: {_text(a.get(key))}\n" for key, label in (
    ("sintoma", "Qué cuesta hoy"), ("donde", "Dónde"), ("causa", "Por qué pasa"))))

NOW_FORM = Form("ahora", "Cómo es ahora", """\
Antes de mover nada, se describe **cómo está hoy**: qué hace cada pieza implicada y quién depende de quién. Muchas \
veces, al escribirlo, aparece la causa del dolor (una flecha al revés, una clase con dos trabajos).""", (
    Field("como", "Cómo está organizado hoy", "Qué hace cada clase implicada y quién usa a quién.", kind=AREA),
    Field("flechas", "Flechas al revés", "Dependencias que van contra la regla (p. ej. el dominio importa la base de "
          "datos).", kind=AREA, required=False),
), lambda a: str(a.get("como") or "").strip() + "\n"
    + (f"\nFlechas al revés:\n" + "".join(f"- {s}\n" for s in _lines(a.get("flechas"))) if _lines(a.get("flechas")) else ""))

RESTRUCTURE_CARDS_FORM = Form("fichas", "Fichas", """\
**Cómo quedarán** las fichas que cambian: cada una con un solo trabajo y las flechas hacia el dominio. Fíjate en que \
lo que hace el conjunto no cambia: solo quién hace cada cosa. Al integrar, se actualizan en DISEÑO.md.""",
    (CARDS,), _cards, _cards_hints,
    skip_help="Si solo se mueven archivos de sitio y ninguna clase cambia de responsabilidad.")

SAFETY_NET_FORM = Form("red", "Lo que no puede cambiar", """\
La regla de oro al reestructurar: **primero los tests que fijan lo que hay**, después se mueven piezas. Esos tests \
son la red: si al mover algo se rompe un comportamiento, fallan y te avisan en el momento, no semanas después.""",
    (SAFETY_NET,), _safety_net, _safety_net_hints)

RESTRUCTURE_STEPS_FORM = Form("pasos", "Pasos", """\
Pasos **muy pequeños**: tras cada uno, todos los tests siguen pasando. Si los tests de la red faltan, el primer \
paso es escribirlos. Al integrar, estos pasos se añaden al plan de DISEÑO.md.""", (STEPS,), _steps, _steps_hints)

FORMS: dict[str, dict[str, Form]] = {
    FEATURE: {f.part: f for f in (FRASE_FORM, CONTRACTS_FORM, FEATURE_CARDS_FORM, BEHAVIOUR_FORM, RISKS_FORM,
                                  EVALUATE_FORM, STEPS_FORM)},
    RESTRUCTURE: {f.part: f for f in (PAIN_FORM, NOW_FORM, RESTRUCTURE_CARDS_FORM, SAFETY_NET_FORM,
                                      RESTRUCTURE_STEPS_FORM)},
}


def form_for(kind: str, part: str) -> Form:
    """Lanza WorkError si no hay formulario para esa parte."""
    try:
        return FORMS[kind][part]
    except KeyError:
        raise WorkError(f"No hay formulario para la parte «{part}» de un cambio de tipo «{kind}».") from None
