"""Plan de implementación: los pasos pequeños de REQUISITOS.md, escritos como casillas de Markdown.

    - [x] Crear la clase Contacto con validación
      - Comprueba: dado un email sin @, cuando creo un Contacto, entonces lanza ValueError
    - [ ] Guardar los contactos en SQLite

El primer paso sin marcar es el paso actual: el tutor se centra en él y no se adelanta.
Las líneas «Comprueba:» bajo un paso son sus criterios de aceptación (Spec Driven Development): los tests
del proyecto deben comprobarlos, y «Paso hecho» no avanza si esos tests fallan.

Antes del plan, requisitos y diseño se hacen por partes (STAGES): objetivo, requisitos funcionales, casos de uso,
seguridad, fichas de clase, arquitectura, pseudocódigo, stack, recursos XML (solo Android) y plan. Cada parte queda hecha cuando REQUISITOS.md tiene su sección,
así que Grasp sabe en cuál estáis sin preguntar al modelo.
"""
import re
import unicodedata
from dataclasses import dataclass

from grasp.prompts.process import (ALL_STEPS_DONE, CRITERIA_HEADER, EDIT_NOTE, EXPLORE_STEP, FINISH_WITH_TESTS,
                                   FINISH_WITHOUT_TESTS, FOCUS, STAGE_NOTE, STEP_HEADER, STEPS_DONE, TESTS_FIRST)

REQUIREMENTS_FILE = "REQUISITOS.md"  # el documento de requisitos y plan del proyecto de la persona

CHECKBOX = re.compile(r"^[ \t]*[-*][ \t]+\[(?P<mark>[ xX])\][ \t]+(?P<text>.+?)[ \t]*$", re.M)
CRITERION = re.compile(r"^[ \t]+[-*][ \t]+Comprueba:[ \t]*(?P<text>.+?)[ \t]*$", re.M | re.I)  # con sangría


@dataclass(frozen=True)
class Step:
    text: str
    done: bool
    criteria: tuple[str, ...] = ()


def parse_steps(document: str) -> list[Step]:
    boxes = list(CHECKBOX.finditer(document))
    ends = [b.start() for b in boxes[1:]] + [len(document)]  # los criterios de un paso van hasta el siguiente paso
    return [Step(b["text"], b["mark"] != " ", tuple(c["text"] for c in CRITERION.finditer(document, b.end(), end)))
            for b, end in zip(boxes, ends)]


def current_index(steps: list[Step]) -> int | None:
    """Posición del primer paso sin hacer, o None si están todos hechos (o no hay pasos)."""
    return next((i for i, s in enumerate(steps) if not s.done), None)


def mark_done(document: str, index: int) -> str:
    """El documento con la casilla número `index` marcada. El resto queda igual, letra por letra."""
    m = list(CHECKBOX.finditer(document))[index]
    return document[:m.start("mark")] + "x" + document[m.end("mark"):]


@dataclass(frozen=True)
class Stage:
    heading: str   # la sección de REQUISITOS.md que la deja hecha
    goal: str      # qué se decide y por qué importa
    question: str  # lo que la persona piensa primero, antes de ver la propuesta del tutor
    format: str    # cómo queda escrita en REQUISITOS.md
    phase: str = "DISEÑO"
    key: str = ""  # cómo empieza el título de la sección (sin tildes); vacío: su primera palabra

    def done_in(self, headings: set[str]) -> bool:
        key = self.key or _plain(self.heading.split()[0])  # «## Stack» vale por «## Stack tecnológico»
        return any(h.startswith(key) for h in headings)


# --- Requisitos: qué necesita la aplicación ---

GOAL = Stage(
    "Objetivo",
    "qué problema resuelve la aplicación y para quién: todo lo demás se decide mirando esto",
    "qué quiere que haga la aplicación, con sus palabras, y quién la va a usar",
    """Dos secciones, así:
## Objetivo
Una o dos frases: qué problema resuelve y para quién.
## Usuarios
- Tipo de usuario: qué necesita hacer con la aplicación.""",
    phase="REQUISITOS")

FUNCTIONAL = Stage(
    "Requisitos funcionales",
    "lo que la aplicación tiene que poder hacer, y lo que se deja para más adelante",
    "qué tiene que poder hacer cada usuario con la aplicación",
    """Un requisito por línea, cada uno con su porqué concreto para esta aplicación (qué pasaría si faltara; nunca \
"mejorar la experiencia"), así:
- Buscar libros por título. *Por qué:* con cientos de libros, encontrar uno a mano obliga a recorrer la lista entera.
Lo que añadas tú a su lista (porque las aplicaciones así suelen necesitarlo), márcalo con *(sugerencia)*. Después, \
una sección «## Fuera de alcance» con lo que se deja para otra versión y por qué.""",
    phase="REQUISITOS", key="requisitos funcionales")

USE_CASES = Stage(
    "Casos de uso",
    "los recorridos principales de un usuario por la aplicación: de ellos saldrán las clases y el pseudocódigo",
    "qué es lo más importante que hará un usuario y qué pasos sigue para hacerlo",
    """De 2 a 4 casos de uso, así:
### Añadir un contacto
- Quién: la persona dueña de la agenda.
- Pasos: 1. escribe nombre y email; 2. pulsa Guardar; 3. ve el contacto en la lista.
- Si algo falla: con un email sin @ se le dice qué corregir y no se guarda.""",
    phase="REQUISITOS")

SECURITY = Stage(
    "Seguridad",
    "qué hay que proteger y cómo, y qué más tiene que cumplir la aplicación (dónde funciona, cuánto puede tardar)",
    "qué datos guarda la aplicación y quién no debería poder verlos ni cambiarlos",
    """Un riesgo por línea con su porqué. Repasa uno a uno estos y pon cada uno que aplique a lo que hace la \
aplicación (si se suben fotos o archivos, el de archivos subidos):
- usuarios y contraseñas: guardarlas con hash (bcrypt o argon2), nunca tal cual; cada usuario ve solo lo suyo.
- base de datos: consultas con parámetros, nunca pegando texto (inyección SQL).
- datos que escribe el usuario (formularios, consola, URL): validarlos; en web, escaparlos al mostrarlos (XSS).
- claves de servicios y contraseñas de la base de datos: fuera del código (variables de entorno).
- archivos subidos o rutas: comprobar tipo, tamaño y que no salen de su carpeta.
- datos personales: guardar solo los necesarios. Errores: no enseñar detalles internos al usuario.
Después, una sección «## Requisitos no funcionales» con 2 a 4 puntos (dónde funciona, cuánto puede tardar, cuántos \
datos maneja), cada uno con su porqué.""",
    phase="REQUISITOS")

# --- Diseño: cómo se construye ---

CLASSES = Stage(
    "Clases",
    "las piezas de la aplicación: cada clase con UNA responsabilidad, sus datos, lo que sabe hacer y con quién colabora",
    "qué «cosas» (sustantivos) aparecen en sus requisitos y casos de uso, y qué tiene que saber y hacer cada una",
    """Una ficha (tarjeta de clase UML) por clase, exactamente así (Grasp dibuja el diagrama a partir de ellas):
### Contacto
- Responsabilidad: guarda los datos de una persona y comprueba que son válidos.
- Atributos: nombre (texto), email (texto)
- Métodos: validar(): falla si el email no tiene @
- Colabora con: nadie
Si una clase tiene dos responsabilidades, sepárala en dos. Di qué clase valida los datos que llegan de fuera.""")

ARCHITECTURE = Stage(
    "Arquitectura",
    "en qué capa va cada ficha y quién usa a quién; las dependencias van en un solo sentido",
    "en qué capa pondría cada clase y cuál llama a cuál",
    """Una línea por capa con sus clases, así: "- Modelo: Contacto, Agenda". Debajo, en qué capa se validan los \
datos de entrada y dónde se guardan los datos sensibles. Sin diagrama: Grasp lo dibuja con las fichas y las capas.""")

PSEUDOCODE = Stage(
    "Pseudocódigo",
    "cómo colaboran las clases en cada caso de uso, en palabras y antes de pensar en un lenguaje",
    "que cuente paso a paso qué pasa desde que el usuario empieza el caso de uso principal hasta que ve el "
    "resultado, y qué clase hace cada paso",
    """Por cada caso de uso importante (2 o 3 como mucho), un título "### Caso de uso" y debajo un bloque de \
código "text" con los pasos, así:
ContactoView: pide nombre y email y llama a controlador.añadir(nombre, email)
ContactoController.añadir(nombre, email):
    contacto <- nuevo Contacto(nombre, email)   // SEGURIDAD: Contacto valida el email
    repositorio.guardar(contacto)              // SEGURIDAD: consulta con parámetros
    si falla: avisar a la vista sin enseñar detalles internos
Marca con // SEGURIDAD cada punto de control y con // COSTE lo que puede ir lento (red, base de datos, \
recorrer muchos elementos) y cómo evitarlo.""")

STACK = Stage(
    "Stack tecnológico",
    "con qué se construye: lenguaje, librerías y dónde se guardan los datos",
    "qué lenguaje y qué forma de guardar los datos cree que le encajan, y por qué",
    "Una línea por elección: qué, por qué para esta aplicación y una alternativa.")

XML_RESOURCES = Stage(
    "Recursos XML",
    "qué archivos XML necesita la app, dónde van y en qué paso se crean: sin ellos, una pantalla o un permiso no existe",
    "qué pantallas va a tener la app y qué se ve en cada una",
    """Una tabla, así:
| Archivo | Dónde | Para qué | Cuándo (paso) |
|---|---|---|---|
| activity_main.xml | app/src/main/res/layout/ | la lista de contactos | al crear la pantalla principal |
| item_contacto.xml | app/src/main/res/layout/ | una fila de la lista | en el mismo paso, con el adaptador |
| strings.xml | app/src/main/res/values/ | todos los textos que se ven | en cada paso que añade textos |
| AndroidManifest.xml | app/src/main/ | declarar cada Activity y los permisos | al crear cada Activity |
Debajo, los permisos que pide el manifiesto, cada uno con su porqué (solo los imprescindibles). Con Compose no \
hay layouts: dilo y deja el manifiesto y los recursos de values/.""")

PLAN_STAGE = Stage(
    "Plan de implementación",
    "el orden de construcción: pasos pequeños (unos 30 minutos) que siguen el diseño",
    "por qué parte empezaría y por qué",
    """Cada paso en una línea "- [ ] paso". Debajo de cada paso, con sangría, de 1 a 3 criterios que un test pueda \
comprobar: "  - Comprueba: dado ..., cuando ..., entonces ...". Los requisitos de Seguridad también son criterios, \
en el paso donde se programan (p. ej. "dado un usuario nuevo, cuando se guarda, entonces la contraseña no está tal \
cual en la base de datos"). Si un paso usa algo que la persona no ha usado nunca (una librería, la base de datos, \
el DOM...), justo antes va un paso "- [ ] Explorar: ..." para probarlo libremente: es UNA casilla más del plan y \
NO lleva líneas "Comprueba:".""")

STAGES = (GOAL, FUNCTIONAL, USE_CASES, SECURITY, CLASSES, ARCHITECTURE, PSEUDOCODE, STACK, XML_RESOURCES, PLAN_STAGE)
ANDROID_STACK = " En Android, además: Kotlin o Java, y pantallas con XML (Views) o con Compose, con su porqué."
ANDROID_PLAN = " En Android, cada paso que crea una pantalla dice qué archivos XML crea o cambia (según la tabla de Recursos XML)."


def _plain(text: str) -> str:
    """Minúsculas y sin tildes: «## Pseudocodigo» cuenta como «## Pseudocódigo»."""
    return unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()


def headings(document: str) -> set[str]:
    """Títulos de sección (## y ###) del documento, en minúsculas y sin tildes."""
    return {_plain(h) for h in re.findall(r"^#{2,3}[ \t]*(.+?)[ \t]*$", document, re.M)}


def all_stages(xml: bool = False) -> list[Stage]:
    """Las partes de requisitos y diseño de este proyecto. xml=True (Android): con la de los recursos XML."""
    return [s for s in STAGES if xml or s is not XML_RESOURCES]


def current_stage(requirements: str | None, xml: bool = False) -> Stage:
    """La primera parte cuya sección aún no está en REQUISITOS.md (el plan, si están todas)."""
    found = headings(requirements or "")
    stages = all_stages(xml)
    return next((s for s in stages[:-1] if not s.done_in(found)), stages[-1])


def _stage_format(stage: Stage, xml: bool) -> str:
    return stage.format + (ANDROID_STACK if xml and stage is STACK else ANDROID_PLAN if xml and stage is PLAN_STAGE else "")


def stage_note(requirements: str | None, xml: bool = False) -> str:
    """Mensaje para el modelo en requisitos y diseño: solo la parte actual, para que no lo suelte todo de golpe."""
    stage = current_stage(requirements, xml)
    stages = [s for s in all_stages(xml) if s.phase == stage.phase]
    k = stages.index(stage)
    done = ", ".join(s.heading for s in stages[:k]) or "ninguna"
    later = ", ".join(s.heading for s in stages[k + 1:]) or ("el diseño" if stage.phase == "REQUISITOS" else "ninguna")
    return STAGE_NOTE.format(phase=stage.phase, number=k + 1, total=len(stages), title=stage.heading.upper(),
                             done=done, later=later, goal=stage.goal, question=stage.question,
                             format=_stage_format(stage, xml), heading=stage.heading)


def edit_note(requirements: str | None, xml: bool = False) -> str:
    """Modo Editar sin plan: qué se puede escribir ahora en REQUISITOS.md (Grasp bloquea el código nuevo
    hasta que haya plan, en controllers/chat.py). Se guarda de parte en parte, como se ha hablado."""
    stage = current_stage(requirements, xml)
    title = "" if requirements is not None else "# Nombre de la aplicación\n"  # documento nuevo: con su título
    return EDIT_NOTE.format(heading=stage.heading, format=_stage_format(stage, xml), title=title)


def is_exploration(step: Step) -> bool:
    return step.text.lower().startswith("explorar")


def phase_note(requirements: str | None, xml: bool = False) -> str:
    """Mensaje para el modelo: en qué fase o paso estáis. requirements=None: no hay REQUISITOS.md.
    xml=True: proyecto Android, cuyo diseño incluye los recursos XML."""
    steps = parse_steps(requirements or "")
    if not steps:
        return stage_note(requirements, xml)
    i = current_index(steps)
    if i is None:
        return ALL_STEPS_DONE
    done = [s.text for s in steps if s.done]
    criteria = steps[i].criteria
    header = (STEP_HEADER.format(number=i + 1, total=len(steps), text=steps[i].text)
              + (STEPS_DONE.format(done="; ".join(done)) if done else ""))
    if is_exploration(steps[i]) and not criteria:
        return header + EXPLORE_STEP
    return (header
            + (CRITERIA_HEADER + "".join(f"- {c}\n" for c in criteria) + TESTS_FIRST if criteria else "")
            + FOCUS + (FINISH_WITH_TESTS if criteria else FINISH_WITHOUT_TESTS))
