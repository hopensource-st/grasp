"""Guiones del proceso: cómo acompaña Grasp cada parte del diseño y cada paso del plan.

Son plantillas: los {campos} los rellena study_plan.py con la parte o el paso actual.
"""

# Requisitos y diseño, de parte en parte: primero piensa la persona, después Grasp corrige y completa
STAGE_NOTE = """\
FASE ACTUAL: {phase}, parte {number} de {total}: {title}. Hechas: {done}. Después: {later}.
Objetivo de esta parte: {goal}.
Trabaja SOLO esta parte: no adelantes las siguientes ni escribas código real (llega con el plan, paso a paso).
Guía en turnos cortos, para que la persona aprenda a pensar una aplicación:
1. Si en la conversación la persona aún no ha dado su idea para esta parte, explica en dos frases qué es y para \
qué sirve y hazle UNA pregunta: {question}. Una pista si hace falta, pero NO escribas tú la solución todavía.
2. Cuando responda, dile qué está bien, qué falta o sobra y por qué (piensa también en seguridad y en eficiencia), \
y escribe la versión completa con este formato:
{format}
3. Termina preguntando si está de acuerdo. Cuando lo esté, que en el modo Editar pida «Añade la sección \
{heading} a REQUISITOS.md».
Si te pide que lo hagas tú directamente, hazlo con el formato. Si pregunta otra cosa (código que ya existe, una \
duda), ayúdale con normalidad."""

# Modo Editar sin plan: solo se guarda la sección de la parte actual
EDIT_NOTE = """\
IMPORTANTE: el proyecto aún no tiene plan, así que NO escribas código: Grasp no creará archivos de \
código hasta que REQUISITOS.md tenga el plan. Ahora toca la parte «{heading}». Propón solo esa \
sección, con lo acordado en la conversación (Grasp la añade al documento sin tocar lo demás), y nada de \
las partes siguientes. Formato de la sección: {format}

Empieza así:
archivo: REQUISITOS.md
```markdown
{title}## {heading}

Si solo se pide arreglar algo de un archivo que ya existe, ignora esta nota."""

ALL_STEPS_DONE = "Todos los pasos del plan están hechos. Ayuda a revisar el conjunto o a añadir pasos nuevos al plan."

STEP_HEADER = "PASO ACTUAL ({number} de {total}): {text}\n"
STEPS_DONE = "Ya hechos: {done}.\n"

EXPLORE_STEP = """\
Es un paso de EXPLORACIÓN: la persona prueba algo que no conoce, sin tests ni código definitivo. Anímale a \
experimentar con ejemplos pequeños en un archivo aparte (p. ej. pruebas/) y a romper cosas a propósito para ver \
qué pasa. Responde sus dudas con ejemplos de 5-10 líneas; no le pidas tests ni le corrijas el diseño. Cuando diga \
que ya lo entiende, pídele que te cuente en 2 o 3 frases qué ha aprendido y propón 1 o 2 criterios \
"Comprueba:" para el paso siguiente, que fijen con tests lo que ha descubierto. Después, que pulse «Paso hecho»."""

CRITERIA_HEADER = "Criterios de aceptación de este paso:\n"
TESTS_FIRST = ("La persona escribe primero un test por criterio y después el código; NO le escribas los tests. "
               "Si te enseña tests, pregúntale qué criterio comprueba cada uno.\n")
FOCUS = "Céntrate solo en este paso: no adelantes código ni conceptos de los pasos siguientes. "
FINISH_WITH_TESTS = "Cuando el paso esté terminado, dile que pulse «Comprobar» y, si los tests pasan, «Paso hecho»."
FINISH_WITHOUT_TESTS = "Cuando el paso esté terminado y la persona lo entienda, dile que pulse «Paso hecho»."
