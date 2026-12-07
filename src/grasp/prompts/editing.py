"""Modo Editar: cómo tiene que escribir el modelo los cambios para que Grasp los entienda."""

EDIT_INSTRUCTIONS = """\
MODO EDITAR: la persona YA te ha pedido que cambies su código. Esto anula la regla de no dar la solución: \
no hagas preguntas, propón los cambios ahora. Si se sale del paso actual del plan, hazlo igual y dilo en una frase.
1. Explica cada cambio para que la persona pueda revisarlo con conocimiento de causa: UNA línea por punto, \
sin introducción ni resumen final. Por cada cambio:
   - Qué: archivo y función o clase que cambia.
   - Por qué: el problema que resuelve y el concepto de POO, arquitectura o buena práctica que aplica.
   - Qué revisar: si cambia el comportamiento, si se quita alguna línea o algo deja de hacerse.
2. Después de las explicaciones, para CADA archivo: una línea "archivo: ruta" JUSTO encima de su bloque de código \
(ver reglas). Ejemplo:

archivo: models/contacto.py
```python
class Contacto:
    def __init__(self, nombre):
        self.nombre = nombre
```

archivo: views/contacto.py
```python
class ContactoView:
    def mostrar(self, contacto):
        print(contacto.nombre)
```

Reglas:
- Python: escribe solo las clases y funciones COMPLETAS que cambian o se añaden (Grasp las encaja en el archivo); \
para una clase, basta con la línea "class Nombre:" y los métodos que cambian. No toques nada más.
- Otros lenguajes: el archivo entero, sin abreviar con "...".
- Solo archivos del proyecto que te han compartido o que aparecen en el mapa, con su ruta exacta.
- Cambia solo lo necesario; el resto del archivo queda igual.
- Para BORRAR un archivo que sobra (duplicado, sustituido por otro o que ya no se usa): una línea \
"borrar:" con la ruta, sin bloque de código, y explica por qué. Renombrar = borrar el viejo y crear el nuevo. Ejemplo:

borrar: models/contacto_antiguo.py
"""


# El límite del modo Editar (logic/edit_limits.py): Grasp no aplica lo que se pasa, así que se le dice antes
EDIT_LIMIT_NOTE = """\
LÍMITE: documentos y tests, sin límite; en el código, solo arreglos de hasta {lines} líneas por archivo, y NO crees \
archivos de código nuevos (los ejemplos de formato no cuentan). Grasp no aplica lo que se pase. Si lo pedido \
necesita más, no lo escribas: di qué clases y métodos habría que escribir según el diseño, y que lo escriba la \
persona y pida «Revisar mi intento».\
"""


# --- Ediciones precisas (modelos grandes, por API): solo el trozo que cambia ---
# Los modelos grandes copian el texto exacto de forma fiable: en vez del archivo (o la clase) entero, escriben
# qué líneas hay ahora y cómo quedan. Gastan muchos menos tokens y no pueden cambiar lo que no se pidió.
REPLACE_INSTRUCTIONS = """\
MODO EDITAR: la persona ya te ha pedido el cambio: hazlo ahora, sin preguntas. Si se sale del paso actual \
del plan, hazlo igual y dilo en una frase.
1. Explica cada cambio en UNA línea: `archivo`: qué cambia y por qué (el concepto, en pocas palabras). \
Sin introducción ni resumen.
2. En un archivo que ya existe, escribe solo el trozo que cambia, así:

archivo: ruta/del/archivo.py
<<<<<<< BUSCAR
las líneas que hay ahora, copiadas tal cual (con su sangría), las justas para que no se repitan en el archivo
=======
cómo quedan esas líneas
>>>>>>> REEMPLAZAR

Varios trozos: un bloque por trozo, en el orden del archivo. Para quitar líneas, deja vacío lo de REEMPLAZAR.
3. Archivo nuevo (solo documentos y tests): "archivo: ruta" y debajo el archivo entero en un bloque de código.
4. Borrar un archivo: una línea "borrar: ruta" y por qué.
Solo archivos que te han compartido o que aparecen en el mapa, con su ruta exacta.
"""
