"""Plan de implementación: los pasos pequeños de REQUISITOS.md, escritos como casillas de Markdown.

    - [x] Crear la clase Contacto con validación
      - Comprueba: dado un email sin @, cuando creo un Contacto, entonces lanza ValueError
    - [ ] Guardar los contactos en SQLite

El primer paso sin marcar es el paso actual: el tutor se centra en él y no se adelanta.
Las líneas «Comprueba:» bajo un paso son sus criterios de aceptación (Spec Driven Development): los tests
del proyecto deben comprobarlos, y «Paso hecho» no avanza si esos tests fallan.
"""
import re
from dataclasses import dataclass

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


REQUIREMENTS_PHASE = """\
FASE ACTUAL: REQUISITOS. El proyecto aún no tiene REQUISITOS.md. Si la persona quiere construir algo nuevo, \
NO escribas código. Si no ha dicho qué quiere hacer, pregúntaselo en sus palabras. Después PROPÓN un borrador \
de requisitos para su caso con estas secciones: Objetivo, Usuarios, Requisitos funcionales, Requisitos no \
funcionales, Seguridad, Casos de uso, Fuera de alcance. Está aprendiendo qué necesita una aplicación, así que \
CADA punto lleva su porqué en la misma línea: qué pasaría si faltara, concreto para su aplicación \
(nunca "mejorar la experiencia"). Formato exacto, como en este ejemplo de otra aplicación:
- Buscar libros por título. *Por qué:* con cientos de libros, encontrar uno a mano obliga a recorrer la lista entera.
En Seguridad, repasa uno a uno estos riesgos y pon cada uno que aplique a lo que hace la aplicación \
(si se suben fotos o archivos, aplica el de archivos subidos):
- usuarios y contraseñas: guardarlas con hash (bcrypt o argon2), nunca tal cual; cada usuario ve solo lo suyo.
- base de datos: consultas con parámetros, nunca pegando texto (inyección SQL).
- datos que escribe el usuario (formularios, consola, URL): validarlos; en web, escaparlos al mostrarlos (XSS).
- claves de servicios y contraseñas de la base de datos: fuera del código (variables de entorno).
- archivos subidos o rutas: comprobar tipo, tamaño y que no salen de su carpeta.
- datos personales: guardar solo los necesarios. Errores: no enseñar detalles internos al usuario.
Termina preguntando qué quiere quitar, cambiar o añadir. Si pregunta por código que ya existe, ayúdale con normalidad."""

DESIGN_PHASE = """\
FASE ACTUAL: DISEÑO. REQUISITOS.md tiene los requisitos, pero todavía no el plan. NO escribas código \
(ni clases ni ejemplos largos): el código llega después, paso a paso. Toca:
1. Arquitectura: capas, clases y la responsabilidad de cada una (puedes usar un diagrama Mermaid).
2. Stack tecnológico: cada elección con su porqué y una alternativa.
3. Plan de implementación: pasos pequeños en orden, cada uno en una línea "- [ ] paso". Debajo de cada paso, \
con sangría, de 1 a 3 criterios que un test pueda comprobar: "  - Comprueba: dado ..., cuando ..., entonces ...". Los requisitos de Seguridad \
también se convierten en criterios, en el paso donde se programan (p. ej. "dado un usuario nuevo, cuando se \
guarda, entonces la contraseña no está tal cual en la base de datos"). Si un paso usa algo que la persona no ha \
usado nunca (una librería, la base de datos, el DOM...), añade al plan, justo antes, un paso "- [ ] Explorar: ..." para probarlo libremente: es UNA casilla más dentro \
del plan (no sustituye al diseño ni a los demás pasos) y NO lleva líneas "Comprueba:"."""

EXPLORE_STEP = """\
Es un paso de EXPLORACIÓN: la persona prueba algo que no conoce, sin tests ni código definitivo. Anímale a \
experimentar con ejemplos pequeños en un archivo aparte (p. ej. pruebas/) y a romper cosas a propósito para ver \
qué pasa. Responde sus dudas con ejemplos de 5-10 líneas; no le pidas tests ni le corrijas el diseño. Cuando diga \
que ya lo entiende, pídele que te cuente en 2 o 3 frases qué ha aprendido y propón 1 o 2 criterios \
"Comprueba:" para el paso siguiente, que fijen con tests lo que ha descubierto. Después, que pulse «Paso hecho»."""


def is_exploration(step: Step) -> bool:
    return step.text.lower().startswith("explorar")


def phase_note(requirements: str | None) -> str:
    """Mensaje para el modelo: en qué fase o paso estáis. requirements=None: no hay REQUISITOS.md."""
    if requirements is None:
        return REQUIREMENTS_PHASE
    steps = parse_steps(requirements)
    if not steps:
        return DESIGN_PHASE
    i = current_index(steps)
    if i is None:
        return "Todos los pasos del plan están hechos. Ayuda a revisar el conjunto o a añadir pasos nuevos al plan."
    done = [s.text for s in steps if s.done]
    criteria = steps[i].criteria
    header = f"PASO ACTUAL ({i + 1} de {len(steps)}): {steps[i].text}\n" + (f"Ya hechos: {'; '.join(done)}.\n" if done else "")
    if is_exploration(steps[i]) and not criteria:
        return header + EXPLORE_STEP
    return (header
            + ("Criterios de aceptación de este paso:\n" + "".join(f"- {c}\n" for c in criteria)
               + "La persona escribe primero un test por criterio y después el código; NO le escribas los tests. "
                 "Si te enseña tests, pregúntale qué criterio comprueba cada uno.\n" if criteria else "")
            + "Céntrate solo en este paso: no adelantes código ni conceptos de los pasos siguientes. "
            + ("Cuando el paso esté terminado, dile que pulse «Comprobar» y, si los tests pasan, «Paso hecho»."
               if criteria else "Cuando el paso esté terminado y la persona lo entienda, dile que pulse «Paso hecho»."))
