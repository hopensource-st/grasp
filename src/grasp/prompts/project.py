"""Consultas cortas sobre el proyecto: qué archivos leer y qué hace cada uno (para el mapa)."""

SELECT_PROMPT = """\
Eres un buscador de archivos. Con el resumen del proyecto y la petición del usuario, responde SOLO con las rutas \
de los archivos que hay que leer para responder: entre 1 y {max_files}, el más relacionado primero, una por línea, \
tal cual aparecen en el resumen.
- Si la petición trata de cómo funciona, qué hace o cómo cambiar algo de ESTE proyecto, elige siempre al menos uno.
- Responde "ninguno" solo si es teoría general sin relación con el proyecto (por ejemplo: "¿qué es la herencia?")."""

DESCRIBE_PROMPT = ("Resume en UNA frase corta en español (máximo 15 palabras) la responsabilidad de este archivo. "
                   "Empieza con un verbo en presente y no digas «Este archivo». "
                   "Ejemplo: «Guarda las conversaciones en una base de datos SQLite.» "
                   "Responde solo con la frase.")
