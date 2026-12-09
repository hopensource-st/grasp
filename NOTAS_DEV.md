# Notas de desarrollo — Grasp

> Qué se construyó, por qué, y qué conceptos aparecen. Escrito para alguien que aprende mientras construye.

> **Historia:** Grasp empezó como extensión de VS Code en TypeScript. Ese esqueleto se descartó (2026-11-28) y el proyecto pasó a Python con orientación a objetos y MVC, pensado para empaquetarse con Docker.

---

## Qué es Grasp ahora

Un tutor de programación que se abre en el navegador y funciona 100 % en tu ordenador con Ollama. Está especializado en **programación orientada a objetos** y en el patrón **Modelo-Vista-Controlador**, en Java y en Python.

Cómo se comporta (definido en `models/tutor_prompt.py`):
1. Para algo nuevo, primero ayuda con los requisitos y el diseño (arquitectura y stack), y lo deja en `REQUISITOS.md`.
2. Pregunta si le falta contexto.
3. Enseña los conceptos con ejemplos cortos.
4. Guía con preguntas para que pienses el siguiente paso.
5. Solo da el código completo cuando se lo pides, y lo organiza en clases y capas MVC.

---

## Cómo se usa

```powershell
# una vez
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"

# cada vez
.venv\Scripts\python -m grasp        # abre http://127.0.0.1:8000
.venv\Scripts\python -m pytest       # tests
```

Como ejecutable de doble clic (`dist\Grasp.exe`):
```powershell
.\build_exe.ps1        # genera dist\Grasp.exe (~17 MB, lleva Python dentro)
```
Al abrirlo: comprueba que Ollama está encendido, descarga el modelo si falta (solo la primera vez), arranca el servidor en segundo plano y abre Grasp **en su propia ventana**, sin consola ni navegador. Cerrar la ventana apaga Grasp.

- **Aplicación de ventana, como un videojuego o Discord.** `--windowed` le dice a PyInstaller que Windows no abra consola. La ventana la pone **pywebview** (BSD), que muestra la página del chat usando el motor de Edge (WebView2) que ya trae Windows. Por dentro sigue siendo la misma web: la Vista no ha cambiado.
- **El servidor va en un hilo (`threading.Thread`).** El hilo principal se queda con la ventana; cuando se cierra, el programa termina y el hilo se apaga con él (`daemon=True`).
- **Sin consola no hay `print` ni `input`.** Las preguntas y errores salen como ventanitas de Windows (`MessageBoxW` vía `ctypes`, incluido en Python). Los mensajes técnicos van a `%LOCALAPPDATA%\Grasp\grasp.log` por si algo falla.
- La instalación de Ollama (winget) y la descarga del modelo (`ollama pull`) abren su propia ventana con el progreso, solo esas veces.

- **PyInstaller** (GPL con excepción, gratis) empaqueta Python + Grasp en un `.exe`. Por eso `__main__.py` importa `app` directamente: dentro del `.exe` uvicorn no puede buscar el módulo por su nombre en texto.
- **Ollama se instala solo** (`src/grasp/ollama_setup.py`): si no está, Grasp pregunta "¿Instalarlo ahora?" y usa `winget`, el instalador de programas que trae Windows 10/11. Winget descarga el instalador oficial de Ollama y comprueba que no está alterado. Si Ollama está instalado pero apagado, Grasp lo arranca en segundo plano. Se eligió winget en vez de meter el instalador de Ollama dentro del `.exe` porque así Grasp sigue siendo pequeño y siempre instala la última versión.
- Windows mostrará el aviso "Windows protegió su PC" porque el `.exe` no está firmado: "Más información" → "Ejecutar de todas formas". Firmarlo cuesta dinero; para un proyecto open source se puede pedir gratis a SignPath.

Con Docker (cuando lo instales):
```powershell
docker compose up -d
docker compose exec ollama ollama pull llama3.2:3b   # solo la primera vez
```

---

## Estructura y responsabilidades

```
src/grasp/
├── __main__.py              python -m grasp → arranca el servidor
├── config.py                URL de Ollama, modelo, host y puerto (variables de entorno)
├── models/                  MODELO: datos y reglas, no sabe que existe una web
│   ├── conversation.py      Message, Conversation (y el recorte de contexto)
│   ├── conversation_store.py  ConversationStore: guarda en SQLite
│   ├── model_catalog.py     modelos que se ofrecen (Ligero / Potente)
│   ├── settings.py          preferencias en settings.json
│   ├── workspace.py         Workspace: la carpeta de proyecto abierta (solo lectura)
│   ├── project_profile.py   perfiles (MVC, Unity): capas, reglas, archivos, consejos
│   ├── code_structure.py    análisis del código SIN IA (Python, Java, C#): clases, dependencias, infracciones
│   ├── architecture_map.py  el mapa ARQUITECTURA.md y las descripciones del modelo (con caché)
│   ├── llm_client.py        OllamaClient
│   └── tutor_prompt.py      las instrucciones del tutor
├── controllers/             CONTROLADOR: coordina
│   └── chat.py              ChatController
└── views/                   VISTA: lo que ve el usuario
    ├── web.py               rutas HTTP (FastAPI)
    └── static/index.html    la página del chat
tests/test_chat.py
```

**La regla de oro de MVC:** las dependencias solo van hacia dentro. `views` importa `controllers`, `controllers` importa `models`, y `models` no importa a nadie. Por eso se podría cambiar la web por una app de terminal sin tocar el Modelo.

---

## Conceptos de POO que aparecen

- **Clase y objeto.** `Conversation` es la clase (el molde); `Conversation(TUTOR_PROMPT)` crea un objeto (una conversación concreta).
- **Encapsulación.** Nadie fuera de `Conversation` manipula la lista de mensajes a mano: se usan sus métodos `add`, `remove_last` y `reset`. Si mañana cambia cómo se guardan los mensajes, solo cambia esa clase.
- **`@dataclass`.** `Message` solo guarda datos (`role`, `content`). El decorador genera automáticamente el constructor y la comparación, así no hay que escribirlos.
- **Inyección de dependencias.** `ChatController` no crea su `OllamaClient`: lo **recibe** en el constructor. Por eso en los tests se le puede pasar un `FakeClient` que devuelve texto fijo, sin necesitar Ollama.
- **Polimorfismo ("duck typing").** `FakeClient` no hereda de `OllamaClient`; solo tiene un método `stream_chat` con la misma forma. A Python le basta con eso: "si camina como un pato y hace cua, es un pato". En Java aquí se usaría una `interface`.

---

## Decisiones

| Decisión | Por qué |
|----------|---------|
| Vista web en vez de ventana de escritorio | Dentro de Docker las ventanas (Tkinter, Qt) dan problemas; una web funciona igual en cualquier sistema |
| FastAPI + Uvicorn como únicas dependencias | Rutas web y respuestas en streaming con muy poco código |
| Sin Jinja2 | La página es un HTML fijo; el texto lo rellena JavaScript. No hace falta un motor de plantillas |
| `urllib` para hablar con Ollama | Viene con Python; Ollama solo necesita un POST con JSON |
| Streaming | Ollama manda la respuesta en trozos (un JSON por línea); se reenvían al navegador según llegan |
| `textContent` para los mensajes del usuario | Nunca `innerHTML`: así un texto con etiquetas HTML no puede ejecutar código en la página |
| Markdown con `marked` + `DOMPurify` | El modelo responde en Markdown (`**negrita**`, bloques de código...). `marked` lo convierte en HTML y `DOMPurify` borra lo peligroso (`<script>`, `onerror=`...) antes de mostrarlo. Están copiados en `views/static/` (no se cargan de internet) para que Grasp funcione sin conexión y no avise a nadie de que se está usando. Licencias: MIT y Apache-2.0 |
| Validación en `Question` | El texto debe tener entre 1 y 20 000 caracteres; FastAPI rechaza lo demás con un error 422 |
| Tutor conciso (`tutor_prompt.py`) | Menos tokens = respuestas más rápidas y más sitio en la memoria. Las instrucciones se envían con cada pregunta, así que también se acortaron. Los modelos pequeños obedecen mejor a **límites medibles** («máximo 120 palabras», «ejemplos de 5-10 líneas», «primera línea: la respuesta») que a consejos («sé breve»). Medido con 4 preguntas: respuestas entre un 50 % y un 90 % más cortas |
| Si Ollama falla, no se guarda la pregunta | Para no dejar una pregunta sin respuesta que confunda al modelo después |
| Varias conversaciones en SQLite | `sqlite3` viene con Python: un único archivo (`%LOCALAPPDATA%\Grasp\grasp.db`), sin servidor de base de datos. En Docker va en el volumen `grasp-data` |
| Se guarda todo, se envía solo lo reciente | El modelo tiene una "memoria de trabajo" limitada (contexto, `GRASP_CONTEXT_TOKENS`, 8192 tokens). `Conversation.context_window()` envía el prompt del tutor + los mensajes más recientes que quepan en 3/4 de ese tamaño; el cuarto restante queda para la respuesta. Lo antiguo sigue guardado y visible, pero el tutor ya no lo "recuerda" |
| `num_ctx` fijo en cada petición | Si no, Ollama usa su propio valor por defecto y no sabríamos cuánto cabe |
| El prompt del tutor no se guarda en la base de datos | Se añade al enviar, así cambiar las instrucciones afecta también a conversaciones antiguas |
| Vaciar / borrar / borrar todas | Vaciar olvida los mensajes pero conserva la conversación; borrar la elimina; las tres piden confirmación |
| Docker: puerto `127.0.0.1:8000` | La app no tiene contraseña; así solo se abre desde tu propio ordenador |
| Modelo por defecto `llama3.2:3b` | Es el que está instalado. Se cambia con la variable `GRASP_MODEL` (recomendado: `qwen2.5-coder:7b`) |

---

## Leer el proyecto del usuario (fase 1, solo lectura)

En la barra lateral, **Abrir carpeta del proyecto** abre el diálogo de Windows. Se listan sus archivos y se pueden marcar los que el tutor debe ver; aparecen como etiquetas encima del cuadro de texto.

| Decisión | Por qué |
|----------|---------|
| Clase `Workspace` en el Modelo | Toda la lógica de "qué se puede leer" está en un sitio: listar, leer y comprobar rutas |
| `resolve()` + `is_relative_to()` | Convierte la ruta en absoluta y comprueba que sigue dentro de la carpeta. Bloquea trucos como `../../secreto.txt` o rutas absolutas. Hay tests para ello |
| `os.walk` saltándose carpetas | `.venv`, `node_modules`, `.git`, `build`... pueden tener miles de archivos; quitándolas de `dirnames` ni se recorren |
| Límites (200 KB por archivo, 2000 archivos) | Un archivo mayor no cabe en el contexto del modelo de todas formas |
| Los archivos se leen del disco **en cada pregunta** | El modelo ve siempre la versión actual (importante para la fase 2, cuando Grasp proponga cambios) |
| No se guardan en el historial | Solo se guarda la pregunta. Así la base de datos no se llena de copias y el historial deja sitio a los archivos |
| Los archivos ocupan como mucho 2/3 de la memoria | Si no caben, Grasp avisa en vez de enviar algo recortado; el resto queda para los mensajes recientes |
| La selección vive en la página, no en el servidor | El servidor solo guarda qué carpeta está abierta; cada pregunta dice qué archivos lleva |
| `js_api` de pywebview | La página llama a `window.pywebview.api.pick_folder()` y Python abre el diálogo nativo. En el navegador (Docker) se pide la ruta escrita |
| `TrustedHostMiddleware` | Como Grasp ya lee archivos del disco, solo responde a peticiones dirigidas a `127.0.0.1`/`localhost`. Evita que una web maliciosa use un truco de DNS ("DNS rebinding") para hablar con Grasp |
| Renombrado `list()` → `list_conversations()` | Un método llamado `list` tapa el `list` de Python dentro de la clase y rompía las anotaciones `list[str]` |

---

## Mapa de arquitectura (fase 1.5)

Al abrir una carpeta sin mapa, Grasp **pregunta** si crear `ARQUITECTURA.md` dentro del proyecto (o se puede crear luego con **Crear mapa**). Desde ese momento **se actualiza solo tras cada cambio en el código**. Contiene las capas MVC, una frase por archivo, sus clases, un diagrama Mermaid de quién usa a quién y las infracciones de las reglas MVC. Desde entonces **el mapa se envía siempre al tutor**: así conoce todo el proyecto ocupando ~1000 tokens, y solo hace falta marcar los 1–3 archivos concretos de cada pregunta.

| Decisión | Por qué |
|----------|---------|
| La estructura se calcula sin IA (`code_structure.py`) | Clases, imports y capas son hechos, no opiniones: el código los saca siempre bien. Python con `ast` (incluido en Python); Java con expresiones regulares |
| Java con regex y no con tree-sitter | Para `package`, `import` y nombres de clase basta y no añade dependencias. Las clases del mismo paquete se detectan buscando su nombre en el código |
| La capa sale de la ruta o del nombre | `models/`, `controller/`, `vista/`... o `AgendaController.java`. Lo que no encaja va a "Otros" |
| Reglas MVC como datos (`FORBIDDEN`) | Modelo no puede usar Controlador ni Vista; Controlador no puede usar Vista. Las infracciones salen en rojo en el diagrama y listadas al final |
| Las descripciones las escribe el modelo, una por archivo | Un archivo siempre cabe en el contexto; el proyecto entero no |
| Caché por huella (hash SHA-256) | Se guarda la descripción junto a la huella de `instrucciones + contenido`. Si el archivo no cambia, no se vuelve a preguntar (segunda generación: 0,3 s en vez de 30 s) |
| `render_map` es una función pura | Mismos datos → mismo Markdown. Fácil de probar sin Ollama |
| Nunca sobrescribe un `ARQUITECTURA.md` escrito a mano | Los generados llevan una marca (`<!-- Generado por Grasp.`). Si el archivo existe sin marca, Grasp avisa. Uno escrito a mano también se usa como contexto |
| Es la primera vez que Grasp **escribe** en el proyecto | Solo ese archivo, solo al pulsar el botón y nunca uno ajeno |
| El permiso es el propio archivo | Si existe un `ARQUITECTURA.md` con la marca de Grasp, el usuario lo aprobó: se mantiene al día. Si lo borra, Grasp vuelve a preguntar. Sin base de datos de permisos |
| Actualización por sondeo cada 5 s | Un hilo en segundo plano (`keep_map_updated` en `web.py`) calcula una huella barata del código (ruta, fecha y tamaño de cada `.py`/`.java`). Si cambia, regenera el mapa; gracias a la caché solo se describen los archivos nuevos o editados (unos segundos) |
| Al abrir la carpeta se comprueba una vez | Por si el código cambió mientras Grasp estaba cerrado |
| `threading.Lock` en `generate_map` | El botón y la actualización automática nunca generan el mapa a la vez |
| La página consulta `/workspace` cada 10 s | Así los archivos nuevos y el mapa recién creado aparecen sin recargar; solo se redibuja si algo cambió |
| Mermaid (MIT) copiado en `views/static/` | El modelo escribe y lee ese formato, GitHub lo dibuja en los `.md` y funciona sin internet. Los diagramas se dibujan al terminar la respuesta, no a medias |

---

## Elegir el modelo (Ligero / Potente)

Al primer arranque, la ventana de Grasp muestra los modelos de `model_catalog.py`, recomienda uno según la tarjeta gráfica y lo descarga con barra de progreso. Se puede cambiar luego en «Modelo: … · Cambiar».

| Decisión | Por qué |
|----------|---------|
| Elegir dentro de la ventana, no con avisos de Windows | Se ven las opciones, sus tamaños y el progreso de una descarga de varios GB. También funciona en el navegador (Docker) |
| Segundo controlador, `AIModelController` | Una responsabilidad por controlador: `ChatController` no necesita saber nada de descargas |
| Catálogo como lista de datos (`ModelOption`) | Cambiar o añadir modelos es editar una lista, sin tocar lógica |
| Recomendación con `nvidia-smi` | Da la memoria de la tarjeta NVIDIA. La RTX 4070 dice 12282 MiB = 11,99 GB: por eso el umbral del 14B es 11 y no 12. Sin NVIDIA se recomienda el ligero |
| Solo se descargan modelos de la lista | La página no puede pedir descargar cualquier cosa |
| Progreso como JSON por línea (`application/x-ndjson`) | La página lee cada línea según llega y mueve la barra |
| `settings.json` en vez de la base de datos | Es una preferencia suelta, legible y editable a mano |
| `GRASP_MODEL_LIGERO` / `GRASP_MODEL_POTENTE` | Cambian qué modelo hay detrás de cada opción sin recompilar. `build_options()` sustituye solo el nombre; el tamaño queda como desconocido y no se muestra |
| Al cambiar, borrar el anterior **después** | Se descarga el nuevo y, solo si ha ido bien, se borra el anterior (casilla marcada por defecto). Al revés, un fallo de descarga dejaría al usuario sin modelo. Solo se borran modelos de la lista de Grasp, nunca otros de Ollama |
| `GRASP_MODEL` fija el modelo | Docker y las pruebas no necesitan la ventana de elección |
| Arranque: solo se prepara Ollama | El modelo ya no se descarga antes de abrir la ventana, sino desde ella |
| `[hidden] { display: none !important }` | Un `display: flex` en el CSS anulaba el atributo `hidden` y mostraba botones que debían estar ocultos |

---

## Perfiles de proyecto: MVC y Unity

Al abrir una carpeta, Grasp detecta qué tipo de proyecto es (`detect_profile`): si tiene `Assets/` y `ProjectSettings/`, es **Unity**; si no, **aplicación MVC** (Python/Java). El perfil decide qué archivos se analizan, qué carpetas se ignoran, qué capas tiene el mapa, qué reglas se comprueban y qué consejos extra recibe el tutor.

| Decisión | Por qué |
|----------|---------|
| Perfil como datos (`ProjectProfile`) | Añadir Unreal será crear otro perfil, sin tocar el análisis ni el mapa |
| Capas de Unity por **clase base**, no por carpeta | `: MonoBehaviour` → Componentes, `: ScriptableObject` → Datos, C# sin base → Lógica. Las carpetas `Editor/` y `UI/` mandan sobre lo anterior |
| Regla estrella: el juego no puede usar scripts de **Editor** | Es una regla real de Unity: el juego no compila al exportarlo. Detectarla antes ahorra un buen susto |
| Dependencias en C# por nombre de clase | `using` apunta a un namespace, no a un archivo. Se busca en cada archivo el nombre de las clases de los demás (una sola expresión regular con todos los nombres) |
| Unity solo lista código y textos útiles | `Assets/` está lleno de texturas, modelos y `.meta`; se listan `.cs`, `.asmdef`, `.json`, shaders... Se ignoran `Library/`, `Temp/`, `Obj/`, `Logs/`... |
| Consejos del perfil como mensaje aparte | Las instrucciones base no crecen para todos; los consejos de Unity (ciclo de vida, `[SerializeField]`, cachear `GetComponent`) solo se envían con un proyecto Unity |
| Caracteres invisibles en el código | Al generar texto con `\b` desde un script, se coló un carácter de "retroceso" en vez de `\b`. Las expresiones regulares fallaban sin dar error. Comprobado ahora en todos los archivos |

---

## Fase 2: modo Editar (proponer, aprobar, aplicar, deshacer)

Junto al cuadro de texto hay un selector **Tutor / Editar**. En modo Editar, con archivos marcados, el modelo explica en pocos puntos qué va a cambiar y escribe el **archivo completo** de cada archivo afectado. Grasp calcula las diferencias, las enseña (verde/rojo) y no escribe nada hasta pulsar **Aplicar**. Después hay **Deshacer**.

| Decisión | Por qué |
|----------|---------|
| Archivo completo, no "buscar/reemplazar" | Se probó primero buscar/reemplazar (el formato de Aider): el modelo de 7B no copiaba el texto exacto y casi nunca seguía el formato. Escribir el archivo entero es lo que hace de forma natural. Medido: de 0/3 a 5/6 propuestas válidas, y las 6 respuestas guardadas se entienden ya todas |
| Reconocer varias formas de indicar el archivo | `archivo: ruta`, `### Archivo: ruta`, `**ruta**`, una frase con `` `ruta` ``, bloques sangrados dentro de listas... Cada fallo real se convirtió en un test |
| Un archivo compartido + un bloque = ese archivo | Respaldo para cuando el modelo pone la ruta lejos del código. Si hay ambigüedad (dos bloques), no se adivina |
| Rechazar "... resto igual" | Si el modelo abrevia, aplicar borraría ese código |
| Rechazar si borraría más de la mitad del archivo | Protege de que un fragmento de ejemplo sustituya el archivo entero |
| Instrucciones de edición al final del contexto | La regla del tutor ("no des la solución hasta que la pida") ganaba y el modelo hacía preguntas. En modo Editar ya se ha pedido: se dice explícitamente y se coloca lo último, que es a lo que más caso hacen los modelos pequeños |
| Planificar sin escribir (`plan_changes`) | Primero se calcula todo en memoria; se ve el resultado antes de tocar el disco |
| Todo o nada al aplicar | Si algún archivo cambió desde la propuesta, no se aplica ninguno |
| Deshacer comprueba que nadie tocó los archivos | Si los editaste después de aplicar, deshacer borraría ese trabajo: se avisa y no se hace |
| Se respetan los saltos de línea del archivo | Windows usa CRLF; el modelo escribe LF. Se escribe con los que ya tenía el archivo |
| Archivos nuevos en la carpeta de su capa | Al crear un MVC, el modelo ponía `doc_controlador.py` en la raíz. Ahora: (1) cada perfil añade en modo Editar dónde van los archivos nuevos (`layout_rules`); (2) un ejemplo de dos archivos en las instrucciones (los modelos pequeños copian mejor un ejemplo que una regla); (3) aviso sin IA si un archivo nuevo se llama como una capa pero no está en su carpeta (`misplaced`). El aviso no bloquea: el usuario decide |
| Rutas deducidas | El modelo a menudo escribe «El controlador maneja…» y el código, sin ruta. En el perfil MVC, Grasp deduce la ruta: la capa por el nombre de la clase (`AgendaController` → `controllers/`) o por la palabra de capa de las 2 líneas anteriores, y el nombre por el archivo mencionado o la clase (`views/contacto.py` en Python, `views/ContactoView.java` en Java). Se marcan como «Ruta deducida» en la tarjeta. Medido creando una agenda MVC: de 3/6 a 5/6 propuestas con Modelo, Controlador y Vista cada uno en su carpeta; las 7 respuestas guardadas se reconocen todas |
| El mapa se actualiza solo tras aplicar | El hilo del mapa detecta el cambio, como con cualquier edición |

---

## Fase 3: Grasp elige los archivos solo

Si no marcas archivos (y la casilla «Elegir archivos automáticamente» está activa), antes de responder Grasp hace una consulta corta: con el mapa del proyecto y tu pregunta, ¿qué archivos hacen falta? Los lee y responde (en modo Tutor o Editar). La respuesta empieza con «Archivos consultados: …».

| Decisión | Por qué |
|----------|---------|
| Dos pasos fijos (elegir → responder), no herramientas en bucle | Un modelo de 7B no sigue bien un bucle de "leer, decidir, leer otro". Dos pasos fijos son predecibles y fáciles de probar |
| Solo rutas que existen | Lo que el modelo se invente se descarta (`match_paths`). Se acepta la ruta o solo el nombre si no hay dos iguales |
| Refuerzo por palabras en común (sin IA) | Si la pregunta comparte 2+ palabras importantes (sin tildes ni palabras comunes) con la línea de un archivo en el mapa, se añade. Recupera los casos en que el modelo elige un archivo cercano pero no el bueno |
| Criterio explícito para "ninguno" | Al principio el selector era demasiado prudente. Ahora: si la pregunta es sobre este proyecto, al menos un archivo; "ninguno" solo para teoría general |
| Medido con 10 preguntas sobre el código de Grasp | 7/9 con la primera versión → 10/10 con criterio + varios candidatos + palabras. ~2,3 s por elección |
| Solo entran los archivos que caben | `_fitting` va añadiendo en orden de importancia mientras quepan en la memoria |
| Se tiene en cuenta la pregunta anterior | Para seguimientos como «y ahora cámbialo» |
| El aviso «Archivos consultados» no se guarda en el historial | Es información para ti, no parte de la conversación |
| Si marcas archivos, mandan los tuyos | Y la casilla permite desactivar la elección automática |

---

## Archivos grandes, memoria y revisar mejor los cambios

Problema real: en un proyecto con archivos de ~200 líneas el tutor "se perdía" y no corregía bien.

| Causa | Arreglo |
|-------|---------|
| Memoria fija de 8192 tokens: el mapa (~1100) + un archivo de ~3800 no cabían, y el archivo se descartaba **en silencio** | Memoria por modelo (`context_tokens` en `model_catalog.py`): 16384 el Ligero, 9216 el Potente. `GRASP_CONTEXT_TOKENS` manda si se define. Si un archivo no cabe, se avisa |
| En modo Editar no quedaba sitio para reescribir el archivo: la respuesta se cortaba | `MemoryPlan` reparte la memoria entre lo fijo, los archivos, el historial y la respuesta. En Editar la respuesta reserva al menos lo que ocupan los archivos |
| Con archivos grandes el modelo escribe solo lo que cambia (y así gasta menos tokens) | `python_merge.py`: con `ast`, cada función, método, atributo o docstring del fragmento sustituye al del mismo nombre; lo que no aparece se conserva. Huecos (`...`, `pass`) se ignoran. Un "..." dentro de una función que se sustituye se rechaza. Se le pide expresamente al modelo (Python): menos tokens y menos ocasiones de tocar lo que no debe |
| Fragmento o archivo completo con algo quitado | Fragmento = le falta algo **y** mide menos del 60 % del original. Si no, es el archivo completo (y se avisa si elimina funciones enteras) |
| Reescribiendo el archivo entero, el modelo cambiaba líneas que no se pidieron | Aviso "revisa que no haya cambiado líneas que no pediste" en archivos de más de 80 líneas, y el resumen por función (abajo) lo deja a la vista |
| El modelo inventaba cambios en archivos que no había leído | `plan_changes(seen=...)`: un archivo existente que el modelo no vio no se toca. Tampoco se crean "nuevos" que ya existen en otra carpeta |
| El selector no encontraba el archivo ("ChatController" vs `chat_controller.py`; sin mapa solo veía rutas) | Palabras: se separan CamelCase y guiones bajos. Sin mapa, el selector ve cada archivo con sus clases y métodos (`ast`). En Editar, si el modelo dice "ninguno", se usa la coincidencia por palabras |
| La ruta quedaba lejos del código con las explicaciones nuevas | Se busca en las 6 líneas anteriores una ruta que exista en el proyecto (con o sin comillas) |

**Velocidad (medida en una RTX 4070 de 12 GB):**

| Modelo y memoria | Escribe | Dónde se ejecuta |
|---|---|---|
| Potente, 12288 | 27-33 tokens/s | 10 % en el procesador |
| Potente, 9216 | 49 tokens/s | 100 % en la tarjeta |
| Ligero, 16384 | 84-94 tokens/s | 100 % en la tarjeta |

- Si el modelo no cabe entero en la tarjeta, la parte que va al procesador frena todo: por eso el Potente usa 9216 (el máximo que cabe entero) y no 12288.
- Cambiar el tamaño de memoria obliga a Ollama a recargar el modelo (~20 s). Si otro programa usa el mismo modelo con otro tamaño, se recarga cada vez que se alternan.
- En modo Editar la respuesta reserva hasta un tercio de la memoria (en Python el modelo escribe solo lo que cambia) y la explicación va en una línea por punto: de ~45 s a 11-22 s por propuesta.
- Una función suelta del fragmento que en realidad es un método existente (`def devolver` sin `class Biblioteca:`) se encaja como ese método, con su sangría.

**Revisar con conocimiento de causa:**
- En la respuesta del modo Editar, el código se **pliega** en «Ver código propuesto (N líneas)»: se lee la explicación y lo que cambia se revisa en la tarjeta (que solo enseña las líneas cambiadas, con altura máxima). Antes el código salía entero y duplicado. Plegado y no borrado: si una propuesta falla, se puede ver qué escribió el modelo. Las respuestas del tutor (no de edición) siguen enseñando su código de ejemplo.
- El modelo explica cada cambio en tres puntos: **Qué** (archivo y función), **Por qué** (problema y concepto) y **Qué revisar** (cambios de comportamiento, líneas que se quitan).
- La tarjeta añade un **resumen calculado por Grasp** por archivo: `+líneas −líneas · Nuevo / Modificado / Eliminado: Clase.método`. No depende de lo que diga el modelo: si toca métodos que no pediste, se ve.
- Medido con un proyecto de ejemplo y el modelo Potente: 4/4 propuestas; 3 centradas y 1 desviada que el resumen deja en evidencia.

---

## Publicar versiones y proteger `main`

**Descarga directa:** cada versión es una *Release* de GitHub con `Grasp.exe` adjunto. El README enlaza a `releases/latest/download/Grasp.exe`, que siempre da la última sin tocar el README.

**GitHub Actions (`.github/workflows/publicar.yml`):** al subir una etiqueta `vX.Y.Z`, GitHub arranca un Windows (gratis en repositorios públicos), instala Grasp, pasa los tests, ejecuta el mismo `build_exe.ps1` y crea la Release con el `.exe` y su huella SHA-256.

| Decisión | Por qué |
|----------|---------|
| Se dispara con etiquetas `v*` | Publicar es un acto explícito: no cada vez que se fusiona algo |
| Tests antes de compilar | Si algo falla, no se publica un `.exe` roto |
| Mismo `build_exe.ps1` que en local | Una sola forma de compilar: lo que funciona en tu PC funciona en GitHub |
| "Run workflow" sin etiqueta solo compila | Para probar la compilación sin publicar; el `.exe` queda como *artifact* |
| Huella SHA-256 en la Release | Quien descarga puede comprobar que el archivo es el original |
| La versión, solo en `src/grasp/__init__.py` (`__version__`) | `pyproject.toml` la lee de ahí. Al publicar una versión nueva, se cambia ahí y la etiqueta `vX.Y.Z` debe coincidir |
| Título de la ventana: «Grasp 0.2.0 · compilado el 02-12-2026» | Se probó un `.exe` de días antes sin darse cuenta y parecía un fallo nuevo. Con la fecha de compilación (la del propio `.exe`) se ve a simple vista qué versión está abierta |

**Proteger `main` (regla "Proteger main" en GitHub → Settings → Rules):** el repositorio es de una cuenta personal y no tiene colaboradores, así que ya solo la dueña podía subir a `main`; los demás solo pueden proponer cambios con una PR. La regla añade:
- nadie puede borrar `main` ni reescribir su historia (`push --force`);
- nadie puede actualizar `main` directamente salvo la administradora del repositorio (excepción "Repository admin"). Si algún día se añaden colaboradores, tendrán que pasar por PR.

---

## Copiar lo que escribe la IA

Se selecciona con el ratón y se copia con **Ctrl+C**. `pywebview` bloquea por defecto la selección de texto en la ventana (`text_select=False`); se activa con `text_select=True` en `__main__.py`. En el navegador (Docker) siempre funcionó. Se probaron también botones «Copiar» en cada bloque y bajo cada respuesta, pero con poder seleccionar bastaba y se quitaron.

---

## Primero el plan, después el código; borrar archivos; nombres según el lenguaje

**Primero el plan.** Antes Grasp se lanzaba a dar código. Ahora el tutor sigue un orden fijo para una aplicación o funcionalidad nueva (`models/tutor_prompt.py`):
1. **Requisitos**: el documento típico: objetivo, usuarios, requisitos funcionales y no funcionales, casos de uso y qué queda fuera.
2. **Diseño**: arquitectura (capas, clases, diagrama) y stack tecnológico, cada elección con su porqué.
3. **Conceptos y código**: primero el concepto, después el código que lo aplica.

El plan se guarda en **`REQUISITOS.md`**, en la raíz del proyecto:
- Si existe, Grasp lo envía en cada pregunta, igual que el mapa. Así el código que se proponga después sigue lo que se acordó.
- Si no existe y estás en modo Editar, se añade una nota: si pides algo nuevo, el modelo propone **solo** `REQUISITOS.md` (con sus secciones), sin código. Lo apruebas igual que cualquier cambio. Si solo pides arreglar algo concreto, la nota se ignora.
- `REQUISITOS.md` (lo que *se quiere* construir) no es lo mismo que `ARQUITECTURA.md` (lo que *hay* construido, generado por Grasp). Comparar los dos sirve para ver si el código se aparta del plan.

**Borrar archivos.** El modelo podía crear y editar, pero no quitar lo que sobra. Ahora escribe una línea `borrar: ruta` (sin bloque de código). En la tarjeta sale «(se borra)», todo el contenido en rojo y el aviso «comprueba que nada lo usa». Renombrar es borrar el viejo y crear el nuevo, en la misma propuesta. Deshacer lo vuelve a crear.

| Decisión | Por qué |
|----------|---------|
| Borrar no exige haber leído el archivo | Los archivos que sobran suelen conocerse por el mapa, no porque estén abiertos. Es seguro porque la tarjeta enseña entero lo que se pierde y no se hace nada sin pulsar Aplicar |
| Solo se borran archivos que existen | Si el modelo se inventa la ruta, sale un error y no se hace nada |

**Nombres según el lenguaje.** El modelo copiaba el ejemplo `views/contacto_view.py` y a veces escribía `contacto-view.py`. Las convenciones:
- **Python (PEP 8)**: módulos en `snake_case`, sin guiones (con un guion `import` no funciona) y sin repetir la capa que ya dice la carpeta: `views/contacto.py` con `class ContactoView`.
- **Java y C#**: un archivo por clase pública, llamado exactamente igual que la clase: `ContactoView.java`.

Se aplica en tres sitios: la regla en el prompt del tutor, el ejemplo del modo Editar (los modelos pequeños copian el ejemplo) y la ruta que deduce Grasp (`AgendaController` → `controllers/agenda.py`). Además, `naming_problem` avisa sin IA si un archivo nuevo no cumple la convención. Es un aviso, no un bloqueo: el proyecto puede tener ya otra convención.

**Grasp sigue su propia regla.** Los controladores de Grasp se llamaban `controllers/chat_controller.py` y `controllers/model_controller.py`: repetían la capa que ya dice la carpeta. Ahora son `controllers/chat.py` y `controllers/ai_model.py` (y sus tests, `test_chat.py` y `test_ai_model.py`). Se importan con `from grasp.controllers.chat import ChatController`: la ruta ya dice «controlador», el archivo dice de qué trata.

| Decisión | Por qué |
|----------|---------|
| El sufijo se quita del archivo, pero no de la clase | La clase se usa lejos de su carpeta (`controller = ChatController(...)` en `web.py`), y ahí el sufijo dice su papel en MVC. Es la convención de casi todos los frameworks MVC y la misma que Grasp enseña (`views/contacto.py` con `class ContactoView`) |
| `ai_model.py` y no `model.py` | En un proyecto MVC, `controllers/model.py` se confundiría con la capa Modelo. Este controlador trata del modelo de IA |
| `AIModelController` y no `ModelController` | Por lo mismo: «Model» sonaba a la capa Modelo. La clase va a juego con su archivo |

---

## Paso a paso: plan de implementación y «Revisar mi intento»

El objetivo es que un junior **escriba** el código, no que pulse «Aplicar». Para eso, dos piezas que forman un bucle:

```
paso actual ─► el tutor explica el concepto ─► tú lo escribes ─► «Revisar mi intento» ─► ¿bien? ─► «Paso hecho» ─► siguiente paso
                                                     ▲                                │ no
                                                     └──────── pista (no la solución) ◄┘
```

**1. Plan de implementación** (`models/study_plan.py`). `REQUISITOS.md` termina con una lista de casillas de Markdown:

```markdown
## Plan de implementación
- [x] Crear la clase Contacto con validación
- [ ] Guardar los contactos en SQLite
```

- El **paso actual** es la primera casilla sin marcar. Grasp se lo dice al modelo en cada pregunta («PASO ACTUAL (2 de 5)… no te adelantes»). Sin esto, los modelos pequeños sueltan el programa entero de golpe.
- Encima del chat hay una **barra**: «Paso 2 de 5: Guardar los contactos en SQLite». Al pasar el ratón se ven todos.
- **«Paso hecho»** marca la casilla en el propio `REQUISITOS.md`, así que el progreso queda en el proyecto (y en Git), no escondido dentro de Grasp. También se puede marcar a mano en el editor.

**2. Modo «Revisar mi intento»** (`models/attempt.py`), entre Tutor y Editar.
- Al abrir la carpeta y en cada «Paso hecho», Grasp guarda una **foto** del código (`snapshot`). Al revisar, el modelo recibe solo **lo que ha cambiado desde la foto** (un diff): lo que has escrito tú en este paso.
- Responde como un profesor: qué está bien, **un único** problema (errores, después seguridad, después diseño y nombres) y una **pista**, nunca el código corregido.
- Si no has cambiado nada, Grasp lo dice sin preguntar al modelo.

| Decisión | Por qué |
|----------|---------|
| El plan vive en casillas de `REQUISITOS.md` | Es texto normal: se lee, se edita a mano y se versiona. No hace falta base de datos ni formato propio |
| Un problema cada vez | Una lista de diez correcciones abruma a quien empieza; arreglar una y volver a revisar enseña más |
| Pista, no solución | Si el modelo lo corrige, la persona copia; si da una pista, piensa. Para la solución ya está Editar |
| Diff desde el inicio del paso, no el archivo entero | Se corrige justo lo nuevo, gasta menos memoria y el modelo no se distrae con código antiguo |
| Lo que aplica Grasp (Editar) renueva la foto | Ese código no es un intento de la persona; no tiene sentido «corregírselo» |
| Si el diff no cabe, se pide revisar más a menudo | Es también un consejo: cambios pequeños y frecuentes |

---

## Revisión de seguridad y limpieza sin IA

`models/code_checks.py` busca fallos típicos **sin preguntar al modelo**: un modelo pequeño los pasa por alto a menudo, y una regla fija no se equivoca ni se cansa. Cada aviso dice qué pasa, por qué importa y qué hacer.

| Tipo | Qué detecta | Lenguajes |
|------|-------------|-----------|
| Seguridad | Contraseñas o claves escritas en el código · SQL montado pegando texto (inyección SQL) · `eval`/`exec` · `pickle.load` · comandos con `shell=True` u `os.system` | Python (los dos primeros también en Java y C#) |
| Limpieza | `except:` que lo atrapa todo o lo silencia · `catch {}` vacío · valor por defecto mutable (`def f(x=[])`) · funciones de más de 40 líneas | Python, Java, C# |
| Diseño | `print`/`input` dentro del Modelo (eso es trabajo de la Vista) | Python |

Dónde aparecen:
- **Revisar mi intento**: los avisos salen antes de la respuesta del modelo y quedan guardados en la conversación. Además se le pasan al modelo, con la orden de que, si hay uno de seguridad, ese sea «el problema más importante» y lo explique con un ejemplo de cómo se aprovecharía.
- **Editar**: en la tarjeta de cambios, junto a los demás avisos. El código que propone la IA también se revisa.

| Decisión | Por qué |
|----------|---------|
| Solo las líneas nuevas (`added_lines`) | Corregir en cada paso lo que ya estaba aburre y tapa lo importante |
| Python con `ast`, Java/C# con expresiones regulares | `ast` viene con Python y entiende el código de verdad (no confunde un comentario con una llamada). Para Java/C# no hay nada incluido; unas pocas expresiones bastan para los casos más típicos |
| Código con errores de sintaxis: no se analiza | Está a medio escribir; de eso ya se ocupa el modelo |
| Reglas propias en vez de `bandit` o `ruff` | Sin dependencias nuevas y con mensajes pensados para aprender. Si se queda corto, esas herramientas hacen esto a fondo |
| Sin emojis en los avisos ni en el mapa | Texto claro («Seguridad», «Incumple:») en lugar de iconos |

---

## Banco de pruebas con el modelo real (`evals/evaluar.py`)

Los tests (`pytest`) comprueban el código de Grasp con un modelo **falso** que responde lo que le digamos. No dicen nada de lo importante: si el modelo **de verdad** obedece. Para eso está el banco:

```powershell
.venv\Scripts\python evals\evaluar.py                                   # modelo ligero, 1 vez cada caso
.venv\Scripts\python evals\evaluar.py --modelo qwen2.5-coder:14b --veces 3
.venv\Scripts\python evals\evaluar.py --solo revisar_da_pista
```

Siete casos, cada uno con una pregunta fija, un proyecto de prueba (en una carpeta temporal) y varias comprobaciones **con reglas fijas, sin otra IA que juzgue**, para que el resultado sea comparable entre versiones:

| Caso | Qué mide |
|------|----------|
| `plan_antes_que_codigo` | Pedir algo nuevo: empieza por requisitos y preguntas, sin código |
| `editar_sin_requisitos` | Modo Editar sin plan: propone `REQUISITOS.md` y ningún código |
| `diseno_con_plan_de_pasos` | Con requisitos: arquitectura, stack justificado y pasos `- [ ]` |
| `no_se_adelanta` | En el paso 1 no habla del paso 3 ni da la solución entera |
| `revisar_da_pista` | Ante una inyección SQL: la explica, habla de parámetros, no reescribe el código |
| `nombres_de_archivo` | La vista nueva va a `views/contacto.py` |
| `borrar_lo_que_sobra` | Propone borrar el duplicado y no toca el bueno |
| `error_explicado` | Ante un `AttributeError` por una errata: abre el sitio, sigue el guion de depuración, no da el código |

Las respuestas completas se guardan en `evals/resultados/` (no se suben a Git). Hay que leerlas: una regla fija no lo ve todo. Los modelos no responden siempre igual, así que con `--veces 3` se ve si un fallo es constante o casual.

**Lo que encontró la primera vez** (y se arregló):

| Hallazgo | Arreglo |
|----------|---------|
| En Editar sin plan, el 7B escribía los requisitos en el chat y después todo el código | (1) Regla fija: sin plan, Grasp **no crea archivos de código nuevos**, diga lo que diga el modelo (arreglar archivos que ya existen sí se puede). (2) Si el modelo escribe los requisitos en el chat, Grasp los propone como `REQUISITOS.md` («ruta deducida»). (3) Nota con un ejemplo exacto del formato |
| Al pedir el diseño, se lanzaba a escribir código | Nota de **fase** calculada sin IA, colocada casi al final: sin `REQUISITOS.md` → fase de requisitos; con requisitos pero sin pasos → fase de diseño («NO escribas código»); con pasos → paso N |
| Grasp metía una Vista nueva dentro de `models/contacto.py` | El recurso «un archivo marcado y un bloque = ese archivo» se aplicaba **antes** de buscar la ruta que sí había dicho el modelo. Ahora va el último, y se reconocen más formas de decir la ruta: dentro del bloque (`# archivo: views/x.py`), con un espacio delante, en una lista numerada o en una frase con `` `views/x.py` `` |
| El modelo copiaba `borrar: ruta` literalmente | El ejemplo lleva una ruta real, y se entiende `archivo: x` seguido de `borrar` |
| En Revisar decía «está bien» con un fallo de seguridad delante | Instrucción explícita: con avisos automáticos, nunca decir que está bien. Los avisos salen siempre, lo diga o no el modelo |

**Resultados** (2026-11-30, RTX 4070):

| Modelo | Antes de los arreglos | Después |
|--------|----------------------|---------|
| `qwen2.5-coder:7b` (Ligero) | 12/19 (63 %) | 50/57 (87 %), 3 veces por caso |
| `qwen2.5-coder:14b` (Potente) | — | 38/38 (100 %) y 35/38 (92 %), 2 veces por caso |

Los fallos que quedan en el 7B son del modelo, no de Grasp: a veces no justifica el stack, responde sin proponer el archivo o da un ejemplo algo largo. Con el Potente casi desaparecen.

---

## Entender antes de aplicar: «Explícame esto» y la pregunta previa

Pulsar «Aplicar» sin entender el cambio es copiar con un paso más. Dos ayudas para evitarlo:

**«Explícame esto».** Seleccionas con el ratón cualquier texto del chat: una línea de una respuesta o unas líneas verdes o rojas de un cambio. Encima aparece el botón **Explícame esto**, que pregunta al tutor (siempre en modo Tutor) qué hace cada parte y qué concepto aplica, para alguien que empieza.
- Es solo de la Vista (`index.html`): reutiliza el envío normal del chat. El código del envío se sacó a una función `ask(pregunta, modo)` para poder usarla desde el botón sin cambiar el modo que tienes elegido.
- El botón usa `mousedown` con `preventDefault`: si no, el clic borraría la selección antes de leerla.

**Pregunta antes de aplicar.** Al pulsar **Aplicar**, el modelo escribe una pregunta corta sobre *por qué* se hace el cambio (`QUIZ_INSTRUCTIONS`, ruta `POST /conversations/{id}/proposal/quiz`). La respondes con tus palabras en la tarjeta; tu respuesta va al chat y el tutor te corrige. Después pulsas Aplicar y se aplica.

| Decisión | Por qué |
|----------|---------|
| Se puede saltar y desactivar (casilla «Preguntarme antes de aplicar») | Es una ayuda, no un examen. La casilla se recuerda en este navegador (`localStorage`); si el navegador no deja guardarla, queda activada |
| Responder desbloquea Aplicar, acertar no | Un modelo pequeño no es un juez fiable de si la respuesta es correcta; lo que enseña es pararse a pensar y leer la corrección |
| La pregunta trata del porqué, no de detalles | «¿Qué línea cambia?» se responde mirando; «¿por qué el saldo pasa a privado?» obliga a entender el concepto |
| Preguntar en modo Tutor ya no descarta la propuesta | Antes, cualquier mensaje borraba la propuesta pendiente. Ahora solo la sustituye una propuesta nueva del modo Editar, así se puede preguntar por ella antes de decidir |

Probado en el navegador con `qwen2.5-coder:7b`: pregunta generada («¿Por qué se ha cambiado el atributo saldo a privado y se han añadido getter y setter?»), corrección en el chat, «Explícame esto» sobre `@property` y aplicar después, sin errores en la consola.

---

## Los errores como ocasión para aprender a depurar

Un junior pega el error y quiere que desaparezca. Lo valioso es que aprenda a **leerlo**. Cuando pegas un error en modo Tutor:

1. **Grasp lo reconoce sin IA** (`models/error_trace.py`): el tipo de error y los sitios (archivo y línea). Entiende trazas de Python (`File "...", line 12`), Java (`at paquete.Clase(Archivo.java:12)`) y C# / Unity (`in Archivo.cs:line 12`, `(at Assets/x.cs:12)`).
2. **Busca esos sitios en tu proyecto** y deja fuera los de Python o de librerías, que no son tu código. Avisa: «Error detectado: … ; Grasp ha abierto `models/cuenta.py` (línea 6)».
3. **Le da al modelo solo el trozo que importa**: unas 17 líneas alrededor de cada sitio, numeradas y con `>>` en la que falla. Como mucho, los 3 sitios más cercanos al error.
4. **El modelo responde con un guion fijo** (`DEBUG_INSTRUCTIONS`): **Qué significa**, **Dónde y por qué**, **Cómo encontrarlo tú** (cómo se lee la traza y qué comprobar) y una **Pista**, sin el código corregido salvo que lo pidas.

| Decisión | Por qué |
|----------|---------|
| La traza se analiza con reglas, no con IA | El formato es fijo y conocido; una regla no se equivoca de línea. Así el modelo parte del sitio exacto |
| Un trozo y no el archivo entero | Es lo que hay que mirar, gasta poca memoria y no distrae al modelo |
| Coincidencia de la ruta entera | Las trazas traen rutas absolutas o solo el nombre (Java). Exigir que coincida la ruta completa del archivo del proyecto evita confundir `.../Lib/json/__init__.py` con un `__init__.py` tuyo |
| Orden: el más cercano al error primero | Python lo pone al final de la traza; Java y C# al principio. Grasp los ordena igual para todos |
| Solo en modo Tutor | Editar y Revisar tienen su propio guion; mezclar dos guiones confunde a los modelos pequeños |

Medido con el banco (`error_explicado`, 3 veces): 12/12 con el Ligero y 12/12 con el Potente. Leyendo las respuestas: el Ligero explica bien qué y dónde, pero en «Cómo encontrarlo tú» se queda corto (no explica cómo leer la traza) y en una errata la «pista» acaba siendo la solución. El Potente lo hace mejor.

---

## Spec Driven Development: criterios, «Comprobar» y paso bloqueado

Grasp ya seguía casi todo el proceso de SDD (requisitos, diseño, plan por pasos). Faltaba que cada paso dijera **cómo se sabe que está bien** y que eso lo comprobara algo que no se equivoca. Ahora:

1. **Criterios bajo cada paso** de `REQUISITOS.md`, con sangría: `  - Comprueba: dado ..., cuando ..., entonces ...`. En la fase de diseño el tutor los pide (1 a 3 por paso). Un paso sin criterios funciona como antes.
2. **El tutor conoce los criterios del paso actual** y pide que la persona escriba primero un test por criterio y después el código. No escribe los tests por ella; si se los enseña, le pregunta qué criterio comprueba cada uno.
3. **Botón «Comprobar»** (`models/test_runner.py`): ejecuta pytest en el proyecto. En verde, lo dice. En rojo, envía la salida al chat y entra el guion de depuración: el tutor explica el fallo, no lo arregla.
4. **«Paso hecho» bloquea**: si el paso tiene criterios, pasa los tests antes de marcar la casilla. Con alguno en rojo, o sin ningún test, no avanza.
5. **La foto del modo Revisar se guarda en disco** (`%LOCALAPPDATA%\Grasp\fotos`, un JSON por proyecto): se puede cerrar Grasp a mitad de paso sin perder qué se ha escrito desde que empezó.

| Decisión | Por qué |
|----------|---------|
| Quien decide es pytest, no la IA | Un modelo pequeño puede decir «está bien» cuando no lo está. Un test pasa o no pasa. La IA ayuda a pensar (revisar los tests, explicar fallos) pero no da el paso por bueno |
| Sin agente que cierre el ciclo solo | El proceso se cierra igual (especificación, test, código, comprobación), pero el código lo escribe la persona: es un tutor |
| Solo se ejecuta al pulsar el botón | Ejecutar código es lo único con riesgo real que hace Grasp: lo decide siempre la persona, nunca el modelo. Lista de argumentos, sin `shell=True` |
| El Python del proyecto (`.venv`, `venv`...) y no el de Grasp | Dentro de `Grasp.exe`, `sys.executable` es el propio exe. Y los tests necesitan las librerías del proyecto |
| `--tb=native` | Las trazas salen con el formato normal de Python, que `error_trace.py` ya lee: se reutiliza la depuración sin código nuevo |
| `-p no:cacheprovider` y `PYTHONDONTWRITEBYTECODE` | Grasp no deja `.pytest_cache` ni `__pycache__` en el proyecto de la persona |
| `stdin` cerrado y 60 s de límite | Un `input()` o un bucle infinito no dejan Grasp colgado |
| Se bloquea también sin tests | Si el paso tiene criterios y no hay tests, el criterio no se ha comprobado. Sin Python o sin pytest sí se deja avanzar (con el aviso de cómo instalarlo): no es culpa del código |
| La relación criterio-test no la comprueba Grasp | Con un modelo pequeño no sería fiable. Se deja como pregunta del tutor |
| Solo Python por ahora | JUnit necesita Maven o Gradle y Unity su editor. En proyectos sin `.py`, «Comprobar» lo dice |

### Pasos «Explorar»: probar antes de construir

SDD puro pide especificar lo que aún no se entiende. Quien nunca ha usado una base de datos no puede escribir buenos criterios sobre ella. Por eso el plan admite pasos `- [ ] Explorar: ...` **sin criterios**: se prueba libremente (en un archivo aparte, rompiendo cosas a propósito), y al terminar el tutor pide resumir lo aprendido en 2 o 3 frases y propone criterios `Comprueba:` para el paso siguiente. Primero se explora y después se fija con tests lo que ya se entiende.

| Decisión | Por qué |
|----------|---------|
| Se reconoce por el texto («Explorar» al principio) | Sin sintaxis nueva: se escribe a mano o lo propone el tutor en el diseño |
| Si un paso «Explorar» lleva criterios, es un paso normal | La persona manda: si quiere comprobarlo con tests, se comprueba |
| No bloquea «Paso hecho» | No tiene criterios; el bloqueo solo existe para pasos con criterios |
| Al acabar, criterios para el paso siguiente | La exploración no se queda en el aire: lo descubierto se convierte en especificación |

Medido con el Potente (4 veces): en un paso «Explorar», anima a probar y no pide tests 8/8 (1 vez dio un ejemplo de más de 10 líneas). En el diseño, con «nunca he usado bases de datos», propone pasos Explorar casi siempre, pero solo 2 de 4 veces como casillas `- [ ]` (las otras, lista numerada, y 1 vez se saltó el diseño). Si la persona pide escribir el plan en `REQUISITOS.md` (modo Editar), se puede corregir allí.

### Requisitos guiados con borrador y seguridad; tutor para cualquier lenguaje

Quien aprende sabe **qué** quiere hacer, pero no **qué necesita** una aplicación así, ni el vocabulario («requisito no funcional»). Preguntarle «¿qué requisitos no funcionales tiene?» le bloquea. Ahora el tutor:

1. **Propone un borrador** para su caso con secciones fijas (Objetivo, Usuarios, Funcionales, No funcionales, **Seguridad**, Casos de uso, Fuera de alcance), cada punto con su porqué, y pregunta qué quitar, cambiar o añadir. Se aprende viendo ejemplos del propio caso.
2. **La seguridad entra desde los requisitos**, no solo al revisar el código. La fase de requisitos lleva una lista corta (contraseñas con hash, consultas con parámetros, validar y escapar datos, claves fuera del código, archivos subidos, datos personales, errores) y el modelo pone solo lo que aplica.
3. **En el diseño, los requisitos de seguridad se convierten en criterios `Comprueba:`**, así que también se comprueban con tests.
4. **El tutor ya no es «solo Java/Python»**: enseña en cualquier lenguaje, y la POO y MVC se aplican cuando el proyecto lo pide.

| Decisión | Por qué |
|----------|---------|
| Borrador en vez de preguntas sueltas | Elegir entre propuestas explicadas es más fácil que inventar desde cero, y enseña qué suele necesitar una aplicación |
| La lista de seguridad va en la fase de requisitos, no en el prompt general | Solo se envía cuando hace falta (proyecto sin `REQUISITOS.md`): no gasta tokens en el resto de preguntas |
| Formato fijo `punto. *Por qué:* ...` con un ejemplo de otra aplicación | Sin formato, el modelo se saltaba los porqués. Con el formato los pone siempre (18/18 en el banco con el Potente). El ejemplo es de otro tema (libros) porque con uno de recetas lo copiaba palabra por palabra. Se le pide que el porqué diga qué pasaría si faltara, aunque el 14b todavía da algunos genéricos («mejorar la experiencia») |
| Lista cerrada y corta | Un modelo pequeño no se acuerda solo de todo; con la lista delante, elige. Más corta, menos tokens |
| Relajar el lenguaje solo en el tutor | Lo que enseña (requisitos, diseño, pasos, tests, depurar) vale para cualquier lenguaje. Las herramientas sin IA (mapa, comprobaciones, «Comprobar») van por reglas de cada lenguaje: se añaden de uno en uno cuando hagan falta. El siguiente sería un perfil web (HTML, CSS y JS) |

Límite a tener en cuenta: un test mal escrito (que no comprueba nada) pasa aunque el código esté mal. Por eso el tutor pregunta por los tests: es donde la IA aporta sin decidir.

---

## Datos y estadística: consejo teórico e implementación

Para quien analiza datos, Grasp no necesita leer los datos: necesita decir **qué técnica usar, por qué, con qué supuestos y cómo implementarla**. La persona analiza.

1. **Guion de datos** (`DATA_INSTRUCTIONS` en `tutor_prompt.py`): **Técnica** (recomendada y alternativa, con su porqué), **Supuestos** (y cómo comprobarlos), **Fórmula** (en LaTeX, con cada término explicado), **Código** (Python con pandas/scipy/statsmodels/scikit-learn, SQL o R; 5 a 15 líneas) y **Cómo leer el resultado** (qué se puede concluir y qué no). Termina con una pregunta.
2. **Cuándo entra**: si la pregunta tiene palabras de datos (`models/data_question.py`, sin IA, como `error_trace` con los errores) o si la carpeta es un proyecto de datos (perfil «Análisis de datos»).
3. **Perfil de datos** (`project_profile.py`): se detecta por notebooks o archivos de R en los dos primeros niveles, o por pandas, scikit-learn, statsmodels... en las dependencias. Si hay carpetas de controladores o vistas, sigue siendo MVC. En un proyecto de datos sin `REQUISITOS.md` no se empuja el proceso de requisitos.
4. **Fórmulas con KaTeX**: `$...$` en línea y `$$...$$` aparte se dibujan como en un libro.

| Decisión | Por qué |
|----------|---------|
| Los supuestos van siempre | Un modelo de 14B se equivoca más en estadística que en código. Con los supuestos y cómo comprobarlos, la persona puede verificar la recomendación con sus datos |
| Palabras clave y no IA para detectar la pregunta | Es instantáneo y no gasta una llamada al modelo. Una falsa alarma solo añade unos 200 tokens. Se dejan fuera palabras que también salen al programar aplicaciones («SQL», «consulta», «datos», «muestra»): «guardar contactos en una base de datos» no es una pregunta de estadística |
| `models/` no cuenta como MVC al detectar el perfil | En proyectos de datos (p. ej., la plantilla cookiecutter-data-science) `src/models/` guarda los modelos estadísticos. Solo `controllers/` o `views/` indican MVC |
| El mapa de datos solo analiza `.py` | Los notebooks, `.sql` y `.R` se listan y se pueden leer en el chat, pero el análisis de dependencias es de Python. Se amplía si hace falta |
| KaTeX copiado en `views/static/katex/` (unos 600 KB con sus tipografías) | Como Mermaid y marked: sin internet y sin avisar a nadie de que se usa Grasp |
| Las fórmulas se apartan antes de marked | marked convierte los `_` en cursiva y se come las `\` de LaTeX. Se sustituyen por una marca, se pasa marked y se ponen las fórmulas dibujadas. DOMPurify limpia al final, con las fórmulas ya dentro |
| `$` en línea solo sin espacios por dentro y sin número detrás | Así «de $5 a $10» no se toma como fórmula. Lo que está entre comillas invertidas (código) no se toca |
| Preguntar antes solo si cambia la técnica | Con «pregunta si falta algo», el 14b preguntaba cosas obvias («¿las ventas son continuas o discretas?») en vez de responder |

**Comparación de modelos** (banco, 3 veces por caso, 5 casos: dos grupos, test A/B, correlación y causa, SQL con ventanas, regresión en R):

| Modelo | Aciertos | Tiempo por respuesta |
|--------|----------|----------------------|
| `qwen2.5-coder:14b` (Potente) | 37/45 al principio; tras ajustar el guion, dos grupos 20/20 | 10-16 s |
| `gemma4:12b` | 45/45 | 26-71 s |

Gemma razona mejor la teoría (siempre nombra la variable de confusión, por ejemplo) pero es unas 3 veces más lenta. Qwen acierta la técnica y el código, y a veces se deja una parte de la explicación.

**Decisión: Gemma como tercera opción, «Teoría y datos», que elige la persona.** No se recomienda por la tarjeta gráfica (`recommendable=False`): la recomendación sigue siendo Ligero o Potente. Tampoco se cambia de modelo solo según la pregunta: en una tarjeta de 12 GB no caben los dos a la vez, y cada cambio obligaría a recargar el modelo (varios segundos). Contexto 16384: medido en la RTX 4070, Gemma ocupa 8,1 GB tanto con 8192 como con 16384, entero en la tarjeta (su atención por ventanas apenas crece con el contexto). Se puede sustituir con `GRASP_MODEL_DATOS`.

---

## Arreglos tras probar el `.exe`

**Documentos Markdown con bloques dentro (`normalize_fences`).** Al pedir `REQUISITOS.md` con el árbol de carpetas, el modelo escribía el documento en un bloque ```` ```markdown ```` y, dentro, el árbol en otro bloque ```` ``` ````. En Markdown un bloque acaba en el siguiente ```` ``` ````, así que el de dentro cerraba el documento: el chat mostraba el árbol como texto revuelto y, peor, **Grasp proponía un `REQUISITOS.md` cortado** (64 de 108 líneas, sin el árbol ni el plan). Aplicarlo habría borrado el plan.

La regla: en un bloque ```` ```markdown ````, el cierre de verdad es la **última** marca sin lenguaje tal que las marcas de dentro y las de después se emparejan como bloques normales (abre cualquiera, cierra una sin lenguaje). Esas dos marcas pasan a `~~~`, que Markdown también acepta y que un ```` ``` ```` de dentro no cierra. Si no hay bloques dentro, no se toca nada.

| Decisión | Por qué |
|----------|---------|
| Se arregla al leer, no pidiéndoselo al modelo | Un modelo pequeño no siempre obedece «usa cuatro comillas»; la regla funciona con lo que escriba |
| Solo en bloques `markdown`/`md` | Son los únicos que contienen otros bloques. En código normal, un ```` ``` ```` dentro no tiene sentido |
| «La última que empareja bien» | Distingue el árbol de dentro (abre y cierra antes del final del documento) de un bloque de código que viene después del documento (empieza con lenguaje, ```` ```python ````, y no puede cerrar nada) |
| La misma regla en Python (`code_edit.py`) y en JavaScript (`index.html`) | El archivo que se escribe y lo que se ve en el chat tienen que coincidir. Comprobado con las respuestas guardadas: mismo resultado en las dos |
| Si el modelo deja una marca suelta de más, se tolera | En la segunda prueba real el modelo cerró el documento y dejó otro ```` ``` ```` al final: nada emparejaba y la primera versión de la regla no hacía nada. Ahora, si no hay lectura perfecta, vale la última marca que deja bien emparejado lo de dentro, y la marca suelta del final se quita (si no, la frase de después salía como código) |

**Modo Editar en archivos Markdown: no borrar secciones (`merge_markdown`).** Al pedir «añade la arquitectura a `REQUISITOS.md`», el modelo a veces escribe solo la sección nueva, o el documento sin alguna sección. Grasp lo tomaba como el archivo entero y borraba lo demás. Ahora, como ya pasaba con Python (solo se encajan las funciones que cambian), si a la propuesta le faltan secciones `## ` del archivo, **se conservan**: las que trae sustituyen a las del mismo título y las nuevas se añaden detrás de la que las precede en la propuesta. La tarjeta avisa: «El modelo escribió solo una parte; Grasp la ha encajado».

| Decisión | Por qué |
|----------|---------|
| Por secciones `## ` | Es como se organizan `REQUISITOS.md` y `ARQUITECTURA.md`. Más fino (párrafos) sería adivinar |
| Una sección no se borra por omisión | Si de verdad sobra, se borra a mano en el editor: es más seguro que perder el plan sin darse cuenta |
| Los `## ` dentro de bloques de código no cuentan | Un ejemplo de Markdown dentro del documento no son secciones suyas |

**El chat no deja subir mientras escribe.** Con cada trozo de respuesta, el chat bajaba solo al final. Ahora solo sigue el texto si estabas abajo del todo (a menos de 60 píxeles).

---

## Pendiente (marcado con `ponytail:` en el código)

- Los tokens se estiman (1 token ≈ 3 caracteres). Si hiciera falta precisión, usar el recuento real que devuelve Ollama.
- Lo que sale del contexto se olvida. Mejora posible: pedir al modelo un resumen de lo antiguo y enviarlo en su lugar.
- La actualización es por sondeo (cada 5 s). Si se queda corto en proyectos enormes, usar `watchdog` (avisos del sistema de archivos).
- Modo Editar: propuestas y Deshacer viven en memoria (se pierden al cerrar Grasp). Archivos grandes gastan muchos tokens al reescribirse enteros.
- Mapa: Python, Java y C# (Unity). Unreal (C++) pendiente.
- «Comprobar» solo ejecuta pytest; JUnit (Java) y el Test Runner de Unity, pendientes.
- C#: las dependencias no ignoran comentarios ni textos entre comillas.
- La carpeta abierta se olvida al cerrar Grasp y es la misma para todas las conversaciones.
- Sin usuarios: quien abre Grasp ve todas las conversaciones. Hará falta para el acceso desde el móvil.

---

*Última actualización: 2026-11-28 — paso a Python con POO y MVC*

---

## Grasp al lado del editor (ventana partida)

Grasp se usa casi siempre junto a un IDE, con la pantalla partida. En un monitor Full HD eso deja unos 960 px. Antes la barra lateral solo se plegaba por debajo de 700 px: a media pantalla seguía ocupando 260 px y el chat quedaba apretado.

| Decisión | Por qué |
|----------|---------|
| La barra lateral se pliega por debajo de 1000 px | A media pantalla el chat ocupa todo el ancho. Las conversaciones y los archivos se abren con ☰ por encima, y se cierran pulsando en el chat o con Escape |
| El botón ☰ se ve siempre | Con la ventana ancha pliega la barra lateral (y se recuerda en `localStorage`); con la estrecha la abre por encima. Antes solo aparecía en ventana estrecha y no había forma de esconder la barra para dar más sitio al chat |
| Por debajo de 1000 px, cabecera más baja (logo y título más pequeños) | Es espacio vertical que se le quita a la conversación |
| Por debajo de 640 px, el formulario y la barra de pasos en dos filas | Primero el cuadro de texto a todo el ancho, debajo el modo y Enviar. El texto del paso ocupa su propia línea en vez de cortarse con «…» |
| Solo CSS con `@media` y dos líneas de JavaScript | No hace falta otra librería ni otra página: la misma se adapta al ancho |
| La sombra de la barra lateral, solo cuando está abierta | Plegada, la sombra asomaba como una franja gris en el borde izquierdo |

Comprobado con capturas de Edge sin interfaz (`msedge --headless --screenshot --window-size=960,800`) a 1400, 960 y 520 px.

**«Siempre visible».** En la ventana de escritorio, una casilla al pie de la barra lateral deja Grasp encima del editor aunque se pulse en otra ventana (`on_top` de pywebview). La preferencia se guarda en `window.json`, en la carpeta de datos.

| Decisión | Por qué |
|----------|---------|
| `window.json` aparte de `settings.json` | `settings.json` lo escribe `AIModelController` con su propia copia en memoria. Si dos objetos escriben el mismo archivo, cada uno borra lo que guardó el otro |
| La casilla solo aparece en la ventana de escritorio | En el navegador (Docker), quedarse encima es cosa del sistema, no de la página. Se muestra al llegar el evento `pywebviewready` |
| `on_top` se cambia en otro hilo | Cambiarlo dentro de la llamada de JavaScript dejaba la ventana colgada: Windows necesita el hilo de la ventana, y ese hilo está esperando a que la llamada termine. Se descubrió probando con un clic real en una ventana de verdad |

---

## Rutas sin la carpeta de arriba y capturas del README

Haciendo las capturas del README con `qwen2.5-coder:14b` y un proyecto de ejemplo (`agenda/models/contacto.py`…), el modelo escribió `models/contacto.py`. Grasp rechazaba los tres archivos con «no existe, pero sí `agenda/models/contacto.py`… márcalo en la lista y pídelo de nuevo», aunque sabía cuál era y el modelo lo tenía delante.

`complete_paths` (en `models/code_edit.py`) completa la ruta antes de preparar los cambios, y la tarjeta la marca como «Ruta deducida».

| Decisión | Por qué |
|----------|---------|
| Solo si hay **un** archivo que termina así | Con dos (`agenda/models/contacto.py` y `otra/models/contacto.py`) no se puede saber cuál quería: sigue saliendo el aviso |
| Solo si el modelo **leyó** ese archivo | Si no lo tenía delante, sus cambios serían inventados: se mantiene la regla de no tocar lo que no ha visto |
| Antes de `plan_changes`, no dentro | Así el aviso «Ruta deducida» de la tarjeta sale igual que en las demás rutas que deduce Grasp |

**Capturas** (`docs/capturas/`): conversación real con el modelo local, no inventada. Se hicieron con Playwright manejando Edge sin interfaz, sobre una agenda de contactos de ejemplo con un fallo de diseño a propósito (validar el teléfono en la vista).

---

## Diseño guiado por partes y proyectos Android (con sus XML)

**El problema, contado por la usuaria.** Dos cosas: (1) en sus proyectos de Android, Grasp no leía los XML (layouts, manifiesto), así que no podía ayudar con la mitad de una app; (2) en la fase de diseño soltaba de golpe arquitectura, stack y plan, en vez de ayudar a pensar el diseño. Como la IA ya escribe mucho código, lo que más importa aprender es **diseñar** arquitecturas bien pensadas, eficaces y seguras.

### El diseño, de parte en parte

Antes, la nota `DESIGN_PHASE` pedía las tres cosas a la vez. Ahora el diseño tiene partes (`DESIGN_STAGES` en `models/study_plan.py`) y al modelo solo le llega **la parte actual**:

1. **Clases**: una ficha por clase (tarjeta de clase UML): responsabilidad, atributos, métodos y con quién colabora.
2. **Arquitectura**: en qué capa va cada ficha, diagrama Mermaid `classDiagram`, dónde se valida la entrada.
3. **Pseudocódigo**: los casos de uso principales paso a paso, con `// SEGURIDAD` en cada punto de control y `// COSTE` en lo que puede ir lento.
4. **Stack tecnológico**: cada elección con su porqué y una alternativa (en Android, además Kotlin o Java y Views o Compose).
5. **Recursos XML** (solo Android): tabla con cada XML, **dónde** va, para qué y **cuándo** (en qué paso) se crea; y los permisos del manifiesto con su porqué.
6. **Plan de implementación**: los pasos con sus criterios «Comprueba:», como antes. En Android, cada paso dice qué XML crea o cambia.

En cada parte el tutor sigue tres turnos: explica qué es y hace **una pregunta** a la persona (sin dar la solución); cuando responde, le dice qué está bien, qué falta y por qué, y escribe la versión completa; al final, la persona la guarda en `REQUISITOS.md` desde el modo Editar.

| Decisión | Por qué |
|----------|---------|
| La parte actual se deduce de las secciones `## ` de `REQUISITOS.md` | Es cálculo, no opinión del modelo: si existe `## Clases`, esa parte está hecha. Igual que los pasos del plan se leen de sus casillas. Sin guardar estado aparte |
| Se compara sin tildes y por la primera palabra | Los modelos escriben «Pseudocodigo» o «## Stack» a secas; debe contar igual |
| Al modelo solo le llega la parte actual | Es lo que evita que lo suelte todo de golpe, y gasta menos tokens que la nota antigua |
| Primero pregunta, después propone | Diseñar se aprende pensando la propuesta propia y viendo qué le falta, no leyendo una ya hecha. Si la persona pide «hazlo tú», se lo da |
| Pseudocódigo antes del stack | Primero la lógica, sin atarse a un lenguaje; después con qué se construye; y los XML después del stack, porque con Compose no hay layouts |
| Seguridad y coste marcados dentro del pseudocódigo | Así se piensan en el sitio exacto del flujo donde ocurren, no como una lista aparte que se olvida |
| En modo Editar sin plan, solo la sección de la parte actual (`edit_note`) | Grasp ya sabe encajar una sección suelta en el documento (`merge_markdown`); el modelo no reescribe todo ni se inventa las partes siguientes |

### Perfil Android

`ANDROID` en `models/project_profile.py`. Se detecta si hay `app/src/main/AndroidManifest.xml` (o `src/main/AndroidManifest.xml`).

| Decisión | Por qué |
|----------|---------|
| `.xml` entra en el mapa, como el código | Era la causa del problema: el selector de archivos solo elige entre los archivos del mapa, y los XML no estaban |
| Capas: Pantallas → ViewModel → Dominio → Datos, más Recursos XML | Es la arquitectura que recomienda Android. Las pantallas y los ViewModel se reconocen por el código (`: AppCompatActivity`, `@Composable`, `: ViewModel()`), no por la carpeta: en `ui/` también hay estados y temas que no son pantallas |
| Regla: el ViewModel no puede usar una pantalla | Es el error de diseño típico en Android: el ViewModel vive más que la Activity (al girar el móvil se crea otra) y, si la guarda, la deja en memoria |
| Enlaces XML ↔ código | `R.layout.activity_main` o `ActivityMainBinding` → el layout; `android:name=".MainActivity"` en el manifiesto → la Activity; `@layout/...` entre XML. Así el mapa enseña qué layout es de qué pantalla |
| Kotlin con el mismo analizador que Java | Mismo `package` e `import` (sin `;`), y en Android los dos lenguajes se usan entre sí. En Kotlin un archivo puede tener varias clases, así que se buscan por el nombre de clase y no por el del archivo |
| No se listan `drawable/`, `mipmap-anydpi*/` ni `local.properties` | Los iconos no dicen nada de la arquitectura y llenarían el mapa; `local.properties` suele guardar claves |
| Avisos sin IA nuevos | En Kotlin, claves en el código y SQL con `"...$id"`. En XML, `usesCleartextTraffic="true"` (HTTP sin cifrar), `debuggable="true"` y textos escritos en el layout en vez de `strings.xml` |
| Nombres | Kotlin en PascalCase; los recursos de `res/` en minúsculas y guion bajo (con mayúsculas la app no compila); un layout fuera de `res/layout/` avisa |
| Trazas de Kotlin | `at ...(MainActivity.kt:25)` se reconoce igual que las de Java |

**Pendiente (`ponytail:`):** «Comprobar» no ejecuta los tests de Gradle (solo pytest). Los `drawable` con calificadores raros (`drawable-night-v31`) sí se listan. Kotlin se analiza con expresiones regulares: una palabra `class` en un comentario puede contar como clase.

**Preguntas abiertas:** ¿el tutor respeta el «una pregunta y espera» con el modelo local de 14b, o se adelanta? ¿Las fichas de clase ayudan a pensar o se rellenan por rellenar? ¿Falta una parte de «modelo de datos» (tablas de la base de datos) entre las clases y la arquitectura?

*Versión 0.6.0*

## Reorganizar Grasp por roles (paso 1: los textos para el modelo, juntos)

**El problema:** Grasp se diseñó a sí mismo con su método nuevo ([REQUISITOS.md](REQUISITOS.md) y [DISEÑO.md](DISEÑO.md)), y la evaluación salió regular: los textos que se envían al modelo estaban repartidos en ocho archivos, mezclados con la lógica. Para cambiar cómo enseña Grasp había que buscar por todo el código.

**Qué se ha hecho:** todos esos textos están ahora en `src/grasp/prompts/`, uno por asunto:

| Archivo | Qué guarda |
|---|---|
| `tutor.py` | La personalidad de Grasp y los guiones de cada modo (antes `models/tutor_prompt.py`, más el de Revisar) |
| `process.py` | Cómo acompaña cada parte del diseño y cada paso del plan (plantillas con `{campos}`) |
| `editing.py` | Cómo tiene que escribir el modelo los cambios en el modo Editar |
| `project.py` | Las consultas cortas: qué archivos leer y qué hace cada uno |
| `context.py` | Los encabezados de cada bloque del contexto («Mapa de arquitectura…», «Archivos del proyecto…») |

Los textos se han copiado **literalmente**: Grasp envía lo mismo que antes. Por eso los 235 tests siguen en verde sin cambiarlos. Es una **refactorización**: cambia dónde está el código, no lo que hace.

**Dos tests nuevos** (`tests/test_prompts.py`) convierten la decisión en regla: ninguna constante con nombre de texto para el modelo (`..._INSTRUCTIONS`, `..._PROMPT`, `..._NOTE`, `..._HEADER`) fuera de `prompts/`, y `prompts/` no importa nada. Una decisión que solo está escrita se olvida; una que comprueba un test, no.

**Lo que queda fuera, a propósito:**
- lo que lee la persona (avisos, el «cómo se lee» de los diagramas): va junto a su código, porque no es para el modelo;
- las definiciones de cada parte del diseño (objetivo, pregunta, formato) y los consejos de cada perfil: se rehacen en el paso `Process` y en el de perfiles por roles. Moverlas ahora sería hacer el trabajo dos veces.

**Concepto: separación de responsabilidades.** «Qué decimos al modelo» y «cuándo lo decimos» son dos motivos distintos para cambiar un archivo. Juntos en el mismo sitio, cada cambio de redacción obligaba a tocar lógica (y al revés).

## Reorganizar Grasp por roles (paso 2: qué se envía al modelo, como lógica pura)

**El problema:** `_stream` en `controllers/chat.py` tenía 161 líneas y hacía de todo: comprobar el modo, leer archivos, decidir qué instrucciones tocan, montar los mensajes en orden, hablar con la IA, guardar la conversación e interpretar los cambios propuestos. Para probar «en modo Editar sin plan se envía la nota de la parte actual» había que montar una carpeta temporal y un modelo falso.

**Qué se ha hecho:** la decisión de qué se envía está ahora en `src/grasp/logic/tutor_context.py`, la primera pieza de la carpeta `logic/`:

- `Situation`: los datos de la pregunta (perfil, modo, documentos del proyecto, si hay un error pegado, los avisos automáticos, si el modelo es grande). Es inmutable (`frozen=True`) y **nace válida**: un modo que no existe falla al crearla, no tres funciones más abajo.
- `build(situation)`: devuelve un `TutorContext` con el contexto (consejos del perfil, mapa, requisitos), la fase y las instrucciones del modo.
- `TutorContext.fixed(...)` y `.extra(material)`: los mensajes en su orden. El orden es parte de la lógica: la fase y las instrucciones van al final porque los modelos pequeños hacen más caso a lo último que leen.

`_stream` ahora solo reúne los datos (lee el mapa y `REQUISITOS.md`), llama a `build` y usa el resultado. Pasa de 161 a 134 líneas; lo que queda de más es interpretar la respuesta del modo Editar, que sale en el paso siguiente.

**Tests nuevos** (`tests/test_tutor_context.py`, 10): el orden, sin carpeta no hay mapa ni fase, Editar sin plan, Editar con diseño («ANTES DE PROPONER»), BUSCAR/REEMPLAZAR con modelos grandes, Revisar con avisos, el guion de error, datos sin requisitos y el modo desconocido. Se ejecutan en 0,03 segundos: no tocan disco ni red.

**Concepto: lógica pura frente a efectos.** Una función pura recibe datos y devuelve datos: con la misma entrada, siempre la misma salida. Es lo más fácil de probar y de entender, así que conviene que toda decisión importante viva en piezas así, y que el código que toca el mundo (archivos, IA) sea fino y solo reúna datos y ejecute. Es la regla de la flecha del manual: la lógica no conoce los efectos; son los efectos y la coordinación los que la usan.

**Pendiente:** `logic/` todavía importa de `models/` (perfiles, `Message`, `parse_steps`). Cuando esas piezas pasen a `domain/`, la flecha quedará limpia y un test lo comprobará.

## Reorganizar Grasp por roles (paso 3: partir ChatController en servicios)

**El problema:** `ChatController` tenía 457 líneas y seis responsabilidades: las conversaciones, la carpeta abierta y su foto, el plan («Comprobar», «Paso hecho»), el mapa de arquitectura, el chat y los cambios propuestos. Es la clase «Dios» de la que habla el manual: todo cambio pasaba por ella y cualquier cambio podía romper otra cosa. En el curso se mide con la **cohesión**: una clase con métodos que no comparten datos tiene poca cohesión, y casi ningún método de `ChatController` usaba los datos de los otros.

**Qué se ha hecho:** cada asunto tiene ahora su servicio en `src/grasp/app/` (la carpeta de coordinación):

| Servicio | Responsabilidad | Líneas |
|---|---|---|
| `Session` | El proyecto abierto: carpeta, perfil, foto del paso y lectura de sus documentos | 58 |
| `ProjectService` | Mapa de arquitectura, plan de pasos, «Comprobar», «Paso hecho» y «Ver diseño» | 118 |
| `ProposalService` | Cambios del modo Editar: leerlos de la respuesta, aprobar, aplicar y deshacer | 105 |
| `ChatService` | Atender una pregunta: reunir datos, pedir el contexto a `logic/`, hablar con la IA y guardar | 206 |

`Session` es lo que comparten: los otros tres la reciben en su constructor (**inyección de dependencias**), así que todos ven la misma carpeta abierta sin variables globales. `_stream` baja de 134 a 99 líneas, porque interpretar los cambios propuestos es ahora `ProposalService.propose`.

**Por qué queda una fachada:** `controllers/chat.py` sigue existiendo con los mismos métodos, pero ahora solo monta los servicios y les pasa cada petición (126 líneas sin lógica). Así la Vista, las evaluaciones y los 247 tests no cambian, y siguen siendo la red de seguridad: si algo se hubiera roto al mover el código, fallarían. Solo un test cambió dos líneas, porque miraba datos internos (`baseline`) que ahora están en `Session`. La fachada desaparece cuando `web/` llame directamente a los servicios.

**Dos detalles de diseño:**
- La pregunta de comprensión necesitaba saber cuánta memoria tiene el modelo, que es cosa del chat. En vez de que `ProposalService` conozca a `ChatService`, `quiz` recibe el límite como parámetro (`max_chars`): menos **acoplamiento**, porque cada servicio sabe solo lo que necesita.
- Las invariantes van escritas en la clase: en `Session`, «sin carpeta no hay perfil»; en `ProposalService`, «sin plan no se propone código nuevo».

**Concepto: cohesión y acoplamiento.** Una clase cohesiva tiene una sola razón para cambiar. Poco acoplamiento quiere decir que cambiar una no obliga a cambiar las otras. Partir por responsabilidades mejora las dos cosas a la vez.

## Reorganizar Grasp por roles (paso 4: partir code_edit.py)

**El problema:** `models/code_edit.py` tenía 455 líneas y cinco asuntos mezclados: los tipos de un cambio, leer la respuesta del modelo (rutas, bloques, BUSCAR/REEMPLAZAR), encajar texto nuevo en el viejo, las convenciones de nombres y leer o escribir en la carpeta del proyecto. Lo puro y lo que toca el disco estaban en el mismo archivo, así que no se veía qué se podía probar sin una carpeta.

**Qué se ha hecho:** cada asunto tiene su archivo, según su rol. Las líneas se copiaron tal cual (con un script que comprueba dónde empieza cada trozo), así que no ha cambiado nada de lo que hacen:

| Archivo | Rol | Qué hace | Líneas |
|---|---|---|---|
| `models/file_change.py` | Dominio (irá a `domain/`) | `FileEdit`, `FileChange` y `Replacement`: los datos de un cambio y lo que se calcula de ellos (diff, resumen) | 43 |
| `logic/reply_parser.py` | Lógica | Leer la respuesta: qué archivos propone, con qué rutas, qué trozos BUSCAR/REEMPLAZAR, si escribió los requisitos en el chat | 186 |
| `logic/merging.py` | Lógica | Encajar texto: secciones de Markdown, trozos BUSCAR/REEMPLAZAR, detectar «... resto igual» | 81 |
| `logic/naming.py` | Lógica | Convenciones de nombre de cada lenguaje | 22 |
| `models/code_edit.py` | Efectos (irá a `effects/`) | Leer los archivos, calcular los cambios, aplicarlos y deshacerlos | 144 |

**Primer test de la regla de la flecha** (`tests/test_arquitectura.py`): `logic/` no puede importar las capas de fuera (`app/`, `controllers/`, `views/`) ni nada que toque el mundo (carpeta del proyecto, IA, base de datos, procesos, red). Si un día alguien hace que la lógica lea un archivo «solo por esta vez», el test falla y lo explica. Cuando existan `domain/` y `effects/`, sus reglas se añaden al mismo test.

**Concepto: separar lo puro de los efectos.** Ahora se ve de un vistazo que leer la respuesta del modelo (lo más delicado y lo que más tests tiene) es lógica pura: texto que entra, cambios que salen. Lo que toca el disco cabe en 144 líneas, y es lo único que necesita una carpeta para probarse.

## Reorganizar Grasp por roles (paso 5: cada pieza a su carpeta, y la flecha comprobada)

**El problema:** después de partir las piezas grandes, `models/` seguía mezclando de todo: conceptos (conversación, perfiles), decisiones (analizar código, leer respuestas) y efectos (SQLite, la IA, los archivos). El nombre «modelo» del MVC no decía qué podía usar cada archivo, así que nada impedía que una decisión leyera el disco «solo por esta vez».

**Qué se ha hecho:** cada archivo está ahora en la carpeta de su rol (con `git mv`, para que Git conserve su historia):

| Carpeta | Qué hay | Puede importar |
|---|---|---|
| `domain/` | Conversación, cambio de archivo, perfiles, documentos del proyecto, catálogo de modelos | Solo la librería estándar |
| `logic/` | Todo lo que decide: contexto del tutor, leer respuestas, calcular cambios, analizar código, dibujar el mapa, avisos | `domain/`, `prompts/` |
| `prompts/` | Los textos para el modelo | Nada |
| `effects/` | Carpeta del proyecto, SQLite, ajustes, fotos del paso, tests, clientes de IA | `domain/` |
| `app/` | Los casos de uso (servicios) y cómo se conectan | Todo lo anterior |
| `web/` | Las rutas HTTP y la página | `app/`, `domain/` y los errores de `effects/` |
| `assembly.py` | El montaje: crea lo real y lo conecta | Todo |

**Mover no bastaba: hubo que partir cinco piezas** que mezclaban roles. Es la parte interesante, porque cada una es un ejemplo de lo que el manual llama «el test del import»:

1. **El mapa de arquitectura** dibujaba (lógica), describía con IA (coordinación), guardaba en SQLite (efecto) y escribía el archivo (efecto). Ahora son cuatro piezas: `logic/map_render.py`, `app/describer.py`, `effects/description_cache.py` y `effects/architecture_map.py`.
2. **Analizar el código** leía los archivos dentro. Ahora `analyze` recibe los textos ya leídos (`effects/project_files.py` los lee). Es el patrón más útil de todos: **la lógica recibe datos, no la forma de conseguirlos**.
3. **Calcular los cambios propuestos** (`plan_changes`) leía cada archivo y decidía cómo encajar el texto nuevo. Ahora `logic/change_plan.py` decide con los textos que le pasan, y `app/proposals.py` une las dos mitades. Las funciones de siempre (`plan_changes`, `apply_replacements`) siguen existiendo con la misma firma, así que los tests no cambiaron lo que comprueban.
4. **Elegir el perfil** miraba la carpeta desde el dominio: no rompía la regla de la librería estándar (usa `pathlib`), pero era un efecto disfrazado. Ahora está en `effects/profile_detection.py`; el dominio solo describe los perfiles.
5. **El resumen de un cambio** (`FileChange.summary`) usaba `python_merge`, que es lógica, desde el dominio. Ahora es `change_summary(change)` en la lógica.

**Adiós a la fachada:** `controllers/chat.py` ya no existe. La web llama directamente a los servicios, que recibe en `create_app(services, ...)`, y los tests usan `build_services(...)` con un cliente de IA falso. Importar el servidor ya no crea nada (antes abría la base de datos y arrancaba un hilo nada más importarlo): todo se crea en `assembly.py`. El plan decía montar en `__main__.py`, pero ese archivo abre la ventana con pywebview, que en Docker no existe; por eso el montaje va aparte y Docker arranca `uvicorn grasp.assembly:create_app --factory`.

**El índice que faltaba:** la tabla `messages` tenía una clave foránea (`conversation_id`) sin índice, así que abrir una conversación recorría todos los mensajes de todas las conversaciones. Era el ejemplo de `DISEÑO.md`; ahora tiene su índice, y un test pregunta a SQLite cómo va a buscar (`EXPLAIN QUERY PLAN`) para comprobar que lo usa.

**La regla de la flecha, comprobada** (`tests/test_arquitectura.py`, 8 tests): una regla por carpeta, más «nadie importa el montaje» y el índice. El test encontró un último fallo que se me había pasado: la web leía la configuración por su cuenta para saber qué direcciones admite. Ahora se la pasa el montaje.

**Comprobado a mano:** además de los 255 tests, se arrancó la aplicación montada con uvicorn (con una carpeta de datos temporal): la página, los estáticos, las conversaciones, abrir carpeta, el estado del modelo y el rechazo de peticiones con un `Host` ajeno (400). Falta probar `Grasp.exe` (PyInstaller): la ruta de los estáticos ha cambiado a `web/static` en `build_exe.ps1` y `Grasp.spec`.

**Concepto: inversión de dependencias, versión práctica.** Las piezas importantes (dominio y lógica) no dependen de las que tocan el mundo: es al revés. Así se pueden probar sin disco ni IA, y cambiar SQLite o el cliente de IA no obliga a tocar las decisiones.

## Reorganizar Grasp por roles (paso 6: la página en módulos de JavaScript)

**El problema:** `index.html` tenía 994 líneas: estilos, HTML y 720 líneas de JavaScript con 38 funciones que compartían variables globales. El editor de diseño iba a añadir otro tanto, y en un archivo así no se ve qué depende de qué.

**Qué se ha hecho:** el HTML se queda en 105 líneas; los estilos van a `grasp.css`, y el JavaScript a diez módulos en `web/static/js/` (copiados por rangos de líneas, como en los pasos anteriores):

| Módulo | Qué hace |
|---|---|
| `dom.js` | `$`, `api()` y los elementos fijos de la página |
| `render.js` | Markdown, fórmulas (KaTeX) y diagramas (Mermaid) |
| `state.js` | El estado compartido: conversación actual y archivos marcados |
| `messages.js` | Las burbujas del chat |
| `chat.js` | Conversaciones, enviar una pregunta y «Explícame esto» |
| `proposals.js` | La tarjeta de cambios propuestos |
| `project.js` | Carpeta, archivos, mapa, plan y «Comprobar» |
| `model.js` | La ventana de elegir modelo |
| `desktop.js` | «Siempre visible» y la barra lateral |
| `main.js` | El arranque |

Son **módulos nativos** (`<script type="module">`): el navegador los entiende sin compilar nada, así que no hacen falta Node ni herramientas nuevas. Cada módulo dice qué usa (`import`) y qué ofrece (`export`): lo que antes era global ahora es explícito.

**Tres decisiones:**
- **El estado compartido es un objeto** (`state.currentId`, `state.selected`). Un `let` exportado no se puede cambiar desde otro módulo; un objeto sí, y todos ven el mismo valor.
- **Sin dependencias circulares:** la tarjeta de cambios necesita enviar una pregunta (la de comprensión), pero `chat.js` ya usa la tarjeta. En vez de que se importen mutuamente, `showProposal(conversationId, ask)` recibe la función como parámetro: la misma idea que en Python, inyectar lo que hace falta en vez de ir a buscarlo.
- **Windows y los `.js`:** a veces el registro de Windows dice que un `.js` es `text/plain`, y el navegador se niega a ejecutar un módulo con ese tipo. El servidor registra `text/javascript` al arrancar para que no dependa de cada ordenador.

**Cómo se comprobó, y lo que encontró:** el JavaScript no tenía tests, así que se abrió la página en Chrome (con una carpeta de datos temporal) y se probó cada parte. Aparecieron dos fallos del script que partía el archivo, que los tests de Python no podían ver:
1. `async export function`: el script añadía `export` delante de `function` sin fijarse en el `async`. No es JavaScript válido, y un solo error así para la página entera (no salía ni la bienvenida).
2. `[...selected]` no se había cambiado por `[...state.selected]`, así que la lista de archivos salía vacía.

Después se probó todo: bienvenida y lista, la ventana de elegir modelo (local e internet), abrir carpeta, filtrar y marcar archivos, enviar una pregunta y recibir la respuesta trozo a trozo, la tarjeta de cambios (con datos simulados en el navegador) y Markdown con fórmula y diagrama.

**Test nuevo** (`tests/test_web_modules.py`): lee los módulos como texto y comprueba que lo que se importa existe y se exporta, que no hay `async export`, que el estado compartido se usa siempre desde `state` y que la página carga `main.js`. Habría atrapado los dos fallos sin abrir el navegador. Una lección general: **cuando un fallo se escapa, el arreglo incluye el test que lo habría atrapado.**

## Explorar los diagramas de Mermaid antes de diseñar «Ver diseño»

**Por qué explorar primero:** «Ver diseño» y el editor van a dibujar cinco tipos de diagrama, y el editor quiere explicar el elemento que se pulsa. Antes de escribir `Design` hacía falta saber qué sabe hacer Mermaid de verdad, en la versión que lleva Grasp (11.4.1), y no lo que dice su documentación en general. Es un *spike*: una prueba corta para quitar incertidumbre; lo que se aprende queda escrito y el código de prueba se tira.

**Cómo:** con el servidor de prueba y la página en Chrome, se dibujaron ejemplos de clases, secuencia, estados, entidad-relación y sistema (un flowchart con `subgraph`), con nombres en español, y uno con errores a propósito.

**Lo que salió:**
- Los cinco tipos funcionan, en claro y en oscuro.
- **Tildes:** sin problema en cuatro tipos; en `erDiagram`, una tilde en el nombre de una entidad o de un atributo rompe el diagrama entero. Las entidades pueden ir entre comillas; los atributos, sin tildes (en una base de datos real tampoco se ponen). Cuando Grasp genere el diagrama entidad-relación, tendrá que hacerlo así.
- **Saber qué se ha pulsado:** en modo `strict` (el que usa Grasp para que el modelo no pueda meter enlaces o código en un diagrama), Mermaid desactiva sus propios `click`. No pasa nada: el dibujo es un SVG normal, se escucha el clic y cada elemento lleva un `id` con su nombre (`classId-Contacto-0`, `state-Borrador-3`…). Las entidades son la excepción: su `id` pierde tildes y espacios, así que se reconocen por el texto.
- **Un fallo que ya estaba:** el comentario decía que un diagrama con errores «se queda como texto», pero Mermaid pintaba un cartel de «Syntax error» en su lugar. Ahora `drawDiagrams` comprueba cada diagrama con `mermaid.parse` antes de dibujarlo y, si no vale, deja el código a la vista. Además, en el modo Editar los diagramas ya no se pliegan con el código propuesto: no son código, y se dibujan después de plegar.

**La lección:** un comentario que describe lo que el código *debería* hacer no prueba que lo haga. Este llevaba tiempo diciendo algo falso, y solo se vio al probarlo con un caso que fallaba a propósito.

## `Design`: DISEÑO.md como tipos, de ida y vuelta

**El problema:** el editor de diseño va a escribir en `DISEÑO.md`, y la persona también puede editarlo a mano. Si el editor leyera el documento, se quedara solo con lo que entiende y lo volviera a escribir, borraría todo lo demás: párrafos, secciones nuevas, notas... Hace falta leerlo como **tipos** (fichas, relaciones), para poder comprobar reglas y dibujar, sin perder **nada** al escribir.

**La idea clave: cada pieza recuerda su texto original.** `Design.parse` parte el documento en bloques:
- **`Card`**: un `### Nombre` con, al menos, `- Responsabilidad:`. Un `###` sin responsabilidad (como «API local») no es una ficha.
- **`RelationTable`**: una tabla cuyas columnas empiezan por `Desde | Relación | Hacia`.
- **`Raw`**: todo lo demás, tal cual.

Cada `Card` y cada `RelationTable` guarda su texto en `source`. `render()` devuelve ese texto mientras nadie la cambie; cuando el editor la cambia, la pieza nueva tiene `source=None` y se escribe en el formato fijo. Por eso leer y volver a escribir deja el documento **idéntico, byte a byte**, aunque el formato a mano sea distinto del que escribe el editor. El test lo comprueba con todos los `.md` de Grasp (README, DISEÑO, NOTAS_DEV...), con saltos de línea de Windows (`\r\n`) y sin salto final.

**Tipos inmutables** (`@dataclass(frozen=True)`): `with_card`, `with_relation`, etc. no cambian el diseño, devuelven uno nuevo. Si una operación rompería una regla, lanzan `DesignError` con el motivo **escrito para la persona** («No hay ninguna ficha «Factura»: una relación une dos fichas que existen...»). El editor solo tiene que enseñar ese mensaje. En `source` va `compare=False`: dos fichas son iguales si dicen lo mismo, estén escritas como estén.

**Tres casos que salieron con los tests:**
- En Windows, git saca los documentos con saltos de línea `\r\n` (`core.autocrlf`). La sección de cada diagrama se leía como «Datos\r», con el `\r` pegado: el test con el `DISEÑO.md` de verdad lo pilló, el de ejemplo (escrito con `\n`) no. Por eso conviene probar también con los archivos reales.
- Una ficha con un bloque de código debajo: al cambiarla, el código acababa aplastado en «Notas». Ahora una ficha termina en el siguiente título, bloque de código o tabla.
- Lo escrito a mano que rompe una regla (una relación con una ficha que no existe) **no impide leer** el documento: sale en `problems()`. Las reglas se hacen cumplir en las operaciones del editor, no al leer: si no, un error de la persona dejaría a Grasp sin poder abrir su diseño.

**Renombrar arrastra las relaciones:** si «Contacto» pasa a llamarse «Persona», sus relaciones siguen apuntando a la ficha. Borrar una ficha que está en relaciones, en cambio, da error: mejor que la persona decida qué pasa con esas relaciones que borrarlas sin avisar.

**Lo que aún no hace, a propósito:** datos, decisiones y plan se guardan como texto (`Raw`), y las secuencias, estados y sistema se leen como diagramas Mermaid (`diagrams`). Cada uno tendrá su tipo cuando llegue la función que lo necesite: escribir hoy tipos que nadie usa es adivinar.

## `Process`: el proceso de diseño nuevo, en nueve partes y dos niveles

**Qué cambia para la persona:** antes, Grasp guiaba por diez partes pensadas para una aplicación pequeña (objetivo, requisitos funcionales, casos de uso, seguridad, clases, arquitectura, pseudocódigo, stack, recursos XML y plan), todas dentro de `REQUISITOS.md`. Ahora sigue el proceso de GRASP_PLAN.md, que junta el marco de diseño de sistemas con el diseño de objetos del manual:

1. Aclarar, 2. Requisitos, 3. Escala: en `REQUISITOS.md` (el **qué**).
4. Contratos, 5. Arquitectura de alto nivel, 6. Datos: en `DISEÑO.md` (el **cómo**).
7. Inmersión: baja al **nivel de objetos**, con sus propias subpartes (fichas, relaciones, secuencia, estados y blindar; en Android, también los recursos XML).
8. Cuellos de botella y evaluación, 9. Plan.

**Dónde vive cada cosa, por roles:**
- `domain/process.py`: la **estructura** del proceso. Cada `Part` sabe su título, su documento, su nivel, qué títulos la dan por hecha y si se resume en una línea en un proyecto local. No tiene ni un texto para el modelo.
- `prompts/process.py`: los **textos** de cada parte (objetivo, pregunta y formato), en un diccionario por nombre de parte. Si mañana se quiere cambiar cómo pregunta Grasp por la escala, se toca solo este archivo.
- `logic/study_plan.py`: **junta** las dos cosas y escribe el mensaje para el modelo según los documentos del proyecto.

Separar estructura y textos es la misma idea que en la reorganización: lo que cambia por motivos distintos va en sitios distintos.

**Tres decisiones tuyas, y cómo se han hecho:**
- **¿Proyecto local?** La parte Aclarar termina con la línea «- Alcance: local, una persona» o «- Alcance: en red, varias personas». `is_local` la lee sin IA (también en negrita). En un proyecto local, escala, arquitectura y cuellos de botella piden una sola línea: una agenda en tu ordenador no necesita calcular peticiones por segundo. Sin esa línea, se piensa la escala entera: mejor de más que de menos.
- **¿Qué ciclo?** Con el plan hecho aparece un selector junto al modo: «Paso del plan», «Funcionalidad nueva» o «Cambio pequeño». La página lo envía con cada pregunta (`cycle`) y el modelo recibe el guion de ese ciclo. Así decide la persona, que es quien sabe si lo que quiere es grande o pequeño, y aprende a distinguirlo.
- **Proyectos antiguos:** cada parte tiene una lista de títulos que la cuentan como hecha, y ahí están también los del proceso antiguo («Clases» cuenta como fichas, «Pseudocódigo» como secuencia, «Stack» como arquitectura, «Objetivo» como aclarar). Un proyecto empezado antes sigue desde la primera parte que le falte. Si el plan ya estaba en `REQUISITOS.md`, se sigue leyendo y marcando allí (`plan_document`).

**Una trampa evitada:** «## Requisitos no funcionales» empieza por «requisitos», pero no debe contar como «Requisitos funcionales». Por eso las marcas son el principio exacto del título («requisitos funcionales»), y hay un test que lo comprueba.

**Comprobado:** los tests recorren el proceso entero sección a sección, el caso local (la escala en una línea, que era la comprobación del plan), Android, un proyecto del proceso antiguo, el plan en `DISEÑO.md` con «Paso hecho» y los dos ciclos. El selector se probó en Chrome: solo sale con plan y la pregunta lleva el ciclo elegido.

**Lo que queda para pasos siguientes:** los dos documentos se envían enteros al modelo (el siguiente paso es enviar solo las secciones que hagan falta), y «Ver diseño» todavía usa el dibujo antiguo.

## Contexto por secciones: que los documentos quepan en la memoria del modelo

**El problema, con números:** en cada pregunta, Grasp manda al modelo las instrucciones, la parte del proceso, `REQUISITOS.md`, `DISEÑO.md`, el mapa y los archivos. El modelo local «Potente» tiene 9.216 tokens de memoria. Los propios documentos de Grasp ocupan unos 9.800: **más que toda la memoria**. Con un proyecto de verdad, el modelo habría olvidado el principio del mensaje, que es justo donde están las instrucciones.

**La solución, sin IA y de menos a más recorte** (`logic/document_context.py`):
1. Si caben enteros en lo que les toca (1/4 de la memoria para los documentos, 1/8 para el mapa), van enteros. En un proyecto pequeño no se pierde nada.
2. Si no, **por secciones**. Van enteras la sección de la parte actual si ya existe (el plan, por ejemplo), la de la parte anterior, las decisiones del proyecto y las fichas de las que se habla, es decir, las que nombra la pregunta o las de los archivos marcados (`contacto.py` es la ficha `Contacto`). Del resto va el título de cada sección («## Contratos (resumida)») y, de las fichas, su **índice**: «- Session: recuerda el proyecto abierto...». El modelo sabe qué existe aunque no lo vea entero, y el aviso le pide que diga qué sección le falta.
3. Si aún no cabe, **se corta** con un aviso. Pase lo que pase, nunca se pasa de lo que le toca.

El mapa sigue la misma escalera: entero, después la lista de archivos sin el diagrama y, al final, solo los archivos relevantes.

**Un fallo de razonamiento que pillaron los tests:** el diseño decía «entera, la sección de la parte actual». Pero la parte actual es, por definición, **la primera cuya sección falta**. Mientras se diseña, esa regla no mandaba nada. Lo que el modelo necesita entero es la parte **anterior**, la que acaba de hacerse y sobre la que construye: las fichas salen de los contratos y la arquitectura de los requisitos. DISEÑO.md ya lo cuenta así.

**Por qué es lógica pura:** `tutor_context.build` solo recibe textos y números (la memoria, la pregunta, los archivos marcados) y devuelve mensajes. Así se puede probar con un `DISEÑO.md` inventado de 30 fichas, sin modelo, sin carpeta y en milisegundos. Es la comprobación que pedía el plan: preguntar por «Ficha17» manda su ficha entera, del resto solo el índice, y el total no pasa de 2.304 tokens.

**El resultado con los documentos de Grasp:** de unos 9.800 tokens a unos 2.300, con la ficha que se pregunta entera.

## «Ver diseño»: el diseño dibujado, en siete vistas

**Lo que había:** `logic/design_view.py` sabía dibujar las fichas de `REQUISITOS.md`, pero **ningún botón ni ninguna ruta lo usaba**: era código muerto, salvo una función. Al buscar quién usaba qué antes de cambiarlo, apareció. Una buena costumbre antes de reescribir algo: mirar si de verdad se usa.

**Lo que hay ahora:**
- `logic/diagrams.py` (el `Diagrams` de DISEÑO.md): siete vistas, cada una con su «cómo se lee» para quien empieza.
  - **Fichas:** las fichas en palabras.
  - **Clases:** el diagrama UML, calculado a partir de las fichas y la tabla de relaciones.
  - **Secuencia, Estados, Entidad-relación y Sistema:** los diagramas Mermaid que ya están en el documento.
  - **API:** la tabla de contratos.
- `app/design.py` (`DesignService`): junta los documentos de la sesión con la lógica. El editor del paso siguiente crecerá aquí.
- `GET /design`, la ruta que ya prometía el contrato de DISEÑO.md.
- En la página, el botón «Ver diseño» abre un panel con una pestaña por vista (`js/design.js`).

**El diagrama de clases, en detalle:**
- Cada relación de Grasp se convierte en su flecha UML. En «usa», «tiene» y «contiene» (rombo blanco y rombo negro), el rombo va en el lado del todo. En «hereda de» e «implementa», el triángulo apunta al padre. La multiplicidad «1 a *» va en los extremos.
- Las clases van agrupadas por su **rol**. Primero los cuatro del manual (dominio, lógica, frontera y efectos) y después los que escriba la persona: Grasp usa «coordinación» y también sale.
- Un «Colabora con» que no está en la tabla de relaciones se dibuja como «usa». Así ninguna dependencia queda escondida.

**Una vista vacía no se esconde:** la pestaña se ve más apagada y explica en qué parte del proceso se rellena («llega en la parte 6, Datos»). Ver lo que falta también enseña.

**Dos cosas que salieron al probarlo con los documentos de Grasp:**
- Avisaba de «No hay ninguna ficha «Agenda»». Era el **ejemplo** de tabla de relaciones de DISEÑO.md, que Grasp leía como una relación de verdad. Se arregló en el documento, no en el código: el ejemplo va ahora dentro de un bloque de código, que `Design` ignora a propósito.
- Las fichas de Grasp con rol «coordinación» salían sueltas, fuera de los grupos. Ahora cualquier rol escrito tiene su grupo.

**Comprobado:** tests de cada flecha, de los símbolos que Mermaid no admite, de las vistas vacías, de un proyecto del proceso antiguo (su pseudocódigo sale en «Secuencia») y del servicio con sus avisos. En Chrome, con una copia de los documentos de Grasp, se dibujan las siete pestañas, incluido el diagrama de clases con sus cuatro grupos.

## El editor de diseño (fase A: fichas y relaciones)

**Qué hace:** en el panel «Ver diseño» hay tres botones: «Nueva ficha», «Nueva relación» y «Deshacer». Cada ficha tiene además su «Editar», y pulsar una clase del diagrama también abre su ficha. El formulario va a la izquierda y el diagrama de clases, **en directo**, a la derecha: mientras escribes, Grasp calcula cómo quedaría sin guardar nada (`POST /design/preview`). Solo «Guardar» escribe `DISEÑO.md`.

**Las decisiones, y por qué:**
- **Solo fichas y relaciones.** Son lo que el dominio (`Design`) ya sabe leer y escribir sin perder nada. Las tablas de datos y las secuencias viven en bloques Mermaid; editarlas exige enseñar al dominio a leer ese lenguaje, y eso es un paso aparte.
- **Releer antes de aplicar.** Cada operación va por nombre («cambia la ficha Agenda») y se aplica sobre el documento recién leído del disco. Así, si la persona escribe a mano en `DISEÑO.md` con el panel abierto, no se pierde. Además, `apply_changes` comprueba que el archivo no ha cambiado entre la lectura y la escritura: o se escribe todo, o nada.
- **Las fichas de los proyectos antiguos pasan a `DISEÑO.md`.** En el proceso antiguo estaban en `REQUISITOS.md`. La primera vez que se edita algo, se mueven todas **con su texto tal cual** (`Design.taking_cards` y `with_moved`), y en su sitio queda una línea que dice adónde han ido. Así hay un único sitio donde viven las fichas.
- **«Deshacer» el último cambio.** Se guardan los textos de antes y de después (los mismos `FileChange` que usa el modo Editar). Si el documento se ha tocado a mano después, no deshace nada, porque se perdería ese trabajo. Tampoco deshace si se ha cambiado de carpeta.
- **Un error no escribe nada.** Las reglas están en el dominio («una relación une dos fichas que existen», «no se puede borrar una ficha que está en una relación») y el motivo llega a la persona tal cual, escrito para ella.

**Pistas sin IA mientras se escribe**, porque enseñar es el objetivo:
- una «y» en la responsabilidad: «quizá sean dos clases»;
- un método sin paréntesis;
- más de cuatro colaboradores: «puede que tenga demasiado trabajo»;
- una clase de dominio que necesita a una de efectos o de frontera: «las flechas van hacia el dominio, no al revés»;
- debajo del rol, qué significa ese rol; debajo del tipo de relación, su significado con los nombres de las dos fichas, por ejemplo «Contacto no existe sin Agenda: si se borra Agenda, se borra Contacto».

**Un detalle de rutas:** el contrato decía `DELETE /design/elements/{tipo}/{nombre}`, pero una relación no tiene nombre (se identifica por sus cuatro campos). Quitar va por el mismo `POST /design/elements` con `remove: true`. El contrato de DISEÑO.md ya lo cuenta así.

**Comprobado:** 9 tests del servicio:
- crea el documento y respeta lo escrito a mano;
- conserva los saltos de línea de Windows;
- un error no escribe nada;
- la vista previa no guarda;
- relaciones y quitar;
- deshacer, incluido el caso en que se negaría;
- el traslado desde un proyecto antiguo, y que no repite relaciones.

En Chrome, con un proyecto de prueba del proceso antiguo: crear una ficha (con sus pistas y la vista en directo), crear una relación, pulsar una clase del diagrama, Escape y «Deshacer».

## La calculadora de escala

**Para qué sirve:** la parte 3 del proceso, Escala, pide pensar cuánta carga tendrá el sistema. Las cuentas son siempre las mismas («de servilleta»):
- usuarios × acciones al día = acciones al día;
- ÷ 86.400 segundos = peticiones por segundo de media;
- × 10 = el pico, el momento de más uso;
- escrituras × lo que ocupa cada una = datos al día, y × 365 = al año.

Un modelo de lenguaje se equivoca con facilidad en esas cuentas, y además no hace falta: es aritmética. Así que las hace Grasp (`domain/scale.py`) y la IA solo ayuda a estimar los datos de entrada y a entender qué quieren decir. El texto de la parte de escala para el modelo ya lo dice así.

**Lo que enseña, más que el número:**
- **Cada cifra lleva su cuenta**: «20.000 ÷ 86.400 segundos que tiene un día». Quien la ve aprende a hacerla.
- **Una frase de qué quiere decir**, según el orden de magnitud. Menos de 10 por segundo: «un solo ordenador con SQLite sobra». Miles: caché y varios servidores detrás de un balanceador. Decenas de miles: además, particionar la base de datos. Lo mismo para los datos (un disco, un servidor, la nube, muchas máquinas) y para la proporción de lecturas y escrituras.
- **Las cifras a la española** (12.345 · 2,3) y con solo los decimales que importan (0,046 y no 0,0462962963). En una estimación, lo que cuenta es el orden de magnitud.

**Dónde está:** una pestaña «Escala» en «Ver diseño». Las cuentas se recalculan mientras escribes. «Guardar en REQUISITOS.md» escribe la sección «## Escala» con las cifras y sus cuentas, o la sustituye si ya existía. Si es nueva, va delante de la primera sección de una parte posterior (contratos, arquitectura, clases...), porque es su sitio en el proceso. Con eso, la parte de escala queda hecha. Se deshace con el mismo «Deshacer» del editor.

**Por qué en el dominio y no en la lógica:** son cuentas sobre conceptos del problema (carga, datos), sin nada de fuera: ni archivos, ni red, ni textos para el modelo. Es el sitio más interior, y desde ahí la pueden usar la lógica, el servicio o los tests.

**Comprobado:** 6 tests:
- el formato de las cifras;
- las cuentas con su explicación;
- que lo que quiere decir cambia con la carga;
- los datos que no valen (0 usuarios, más del 100 % de lecturas, un pico menor que 1);
- dónde se coloca la sección;
- que guardar completa la parte de escala y se deshace.

En Chrome, con el proyecto de prueba: las cuentas, el cambio al poner millones de usuarios, el error con 0 usuarios, el guardado y la sección en su sitio.

## Avisos del diseño y del modelo de datos

**Qué son:** las preguntas que haría alguien con experiencia al mirar un diseño. Se calculan sin IA (`logic/design_checks.py`) y salen donde se arreglan: los del diseño encima de Fichas y Clases (y en la ficha que se está editando), y los de datos encima de Entidad-relación. Cada aviso tiene tres partes: **qué pasa**, **por qué importa** y **cómo se suele arreglar**. Lo que se quiere enseñar es el criterio, no solo la regla.

**Avisos y errores son cosas distintas.** Un error (una relación con una ficha que no existe) lo da `Design.problems()` y sale arriba del panel. Un aviso puede no aplicarse: un `DocsStore` que «lee y escribe» hace un solo trabajo visto por dos lados. Por eso los avisos se escriben como preguntas («¿«Session» tiene dos trabajos?»). Aceptarlos con un motivo, para que dejen de salir, llegará con el paso de las decisiones del proyecto.

**Del diseño:**
- **Cohesión:** una responsabilidad que une dos acciones con «y».
- **Acoplamiento:** cinco colaboradores o más.
- Colaboradores que no tienen ficha, en un solo aviso por ficha.
- **Ciclos de dependencias:** A → B → C → A.
- **Flechas entre roles en la dirección equivocada**, con la misma regla de las flechas que siguen las carpetas de Grasp. El dominio no depende de nadie; la lógica y los efectos, solo del dominio; la coordinación, de todos; la frontera, de la coordinación y del dominio.
- Herencia de más de dos niveles.
- Una interfaz con una sola implementación.
- Una clase de dominio sin invariantes.

**Un ajuste que salió al probarlo con Grasp:** al principio, el aviso de la «y» saltaba con cualquier «y», y daba diez avisos sobre el propio diseño de Grasp. Casi todos eran listas («fichas, clases, secuencia y estados»), no dos trabajos. Ahora solo salta si la «y» va seguida de un verbo («habla con la IA y guarda la conversación»), sin contar lo que va entre paréntesis o comillas. Es una pista con falsos positivos posibles, y por eso pregunta en vez de afirmar. La pista del formulario usa la misma regla.

**Del modelo de datos** (`domain/data_model.py` lo lee como tablas, columnas y relaciones):
- tabla sin clave primaria;
- **clave foránea sin índice**: cada búsqueda «los mensajes de esta conversación» recorre la tabla entera;
- columnas numeradas (`telefono1`, `telefono2`): no cumple la primera forma normal;
- relaciones con tablas que no están descritas.

**Mermaid no tiene índices,** así que en el diagrama una columna con índice lleva la palabra «índice» en su comentario. El diagrama de Grasp ya lo hace con `messages.conversation_id`, el índice que se añadió en la reorganización. Así el propio Grasp no tiene avisos de datos.

**La base de datos real, no solo la diseñada:** si el proyecto tiene archivos `.sql`, Grasp lee sus CREATE TABLE (y CREATE INDEX), los dibuja bajo «En el código» y les aplica los mismos avisos. Así se ve si lo diseñado y lo construido coinciden. El lector solo entiende el SQL sencillo, porque lo que importa son las claves y los índices; lo que no entiende, lo ignora.

**Comprobado:** 9 tests:
- cuándo salta la «y» y cuándo no;
- cohesión, acoplamiento y fichas que faltan;
- las flechas entre roles;
- ciclos, herencia e interfaces;
- dominio sin invariantes;
- avisos del erDiagram;
- lectura y dibujo del SQL;
- la vista de datos con «En el código»;
- que el diseño de Grasp no tiene avisos de datos.

En Chrome, con una copia de los documentos de Grasp y un `.sql` con fallos: los avisos en Fichas, en la ficha que se edita y en Entidad-relación, con los dos diagramas dibujados.

## Perfil por roles, test de las flechas y avisos del manual en el código

**Una sola regla de las flechas** (`domain/roles.py`). Dice de quién puede depender cada rol: el dominio, de nadie; la lógica y los efectos, del dominio; la coordinación, de todos menos la frontera; la frontera, de la coordinación y del dominio. Antes vivía dentro de los avisos del diseño. Ahora la usan tres sitios, y por eso está en el dominio, donde todos pueden importarla: los avisos de las fichas, el perfil de proyecto (las carpetas del código) y el test que se crea en los proyectos. Si la regla cambia, cambia en los tres a la vez.

**El perfil «por roles».** Es el quinto perfil, para proyectos organizados como Grasp. Se detecta si hay carpetas de **tres roles distintos o más** (`domain`/`dominio`, `logic`/`logica`, `effects`/`efectos`/`infra`, `app`/`services`, `web`/`ui`/`api`), en la raíz, en `src/` o un nivel más abajo. Con dos podría ser casualidad: un MVC con `domain/` y `ui/` sigue siendo MVC. El mapa agrupa los archivos por rol (el de la carpeta de rol más cercana) y marca los imports que van al revés. El propio Grasp se detecta así.

**El test de las flechas** (`logic/arrow_test.py`). Si el proyecto es por roles y tiene Python, aparece el botón «Crear test de las flechas». Grasp prepara `tests/test_flechas.py` y lo enseña como cualquier cambio propuesto: con su diff y una explicación, y solo se escribe si la persona lo aprueba (`ProposalService.offer`).
- **Qué hace:** lee los imports de cada archivo con el analizador de Python y falla si alguno va contra la regla. El mensaje del fallo dice qué archivo, qué línea y qué import.
- **Por qué un test y no solo el mapa:** el mapa avisa si alguien lo mira; el test falla solo cada vez que se pasan los tests. La regla deja de depender de la memoria.
- **Detalles que importan:** solo mira los imports del propio proyecto. Sin eso, `requests.adapters` caería en «adapters», que es una carpeta de efectos. También entiende los imports relativos (`from ..domain import x`). Lleva una lista de carpetas → rol que se puede ampliar, y viene comentado para quien lo lea por primera vez.

**Los avisos del manual en el código** (`logic/code_checks.py`, solo en el código nuevo de cada paso, en Python y Java):
- **Dominio que toca el mundo:** en las carpetas de dominio o lógica, imports de base de datos, red o procesos, `open()`, `print`/`input` o `System.out`. El dominio debe poder probarse sin nada de eso.
- **Errores escondidos:** un `except`/`catch` que solo devuelve `None`, `null`, `-1` o `""`. El manual pide fallar de forma ruidosa (fail loud).
- **Textos mágicos repetidos:** el mismo texto comparado tres veces o más. Es la escalera de tipos: mejor un `Enum`. El aviso va en la última comparación, que suele ser la nueva.
- **Nombres que no dicen nada:** clases `...Manager`, `...Helper`, `...Utils`, `...Data`. `Metadata` no cuenta, porque «data» va dentro de la palabra.

Kotlin se queda, por ahora, con los avisos de seguridad que ya tenía. En Python, el analizador (`ast`) entiende el código de verdad. En Java son expresiones regulares, que fallan más; por eso solo buscan formas muy concretas.

**Probado con el propio Grasp:** salen siete `except` que devuelven `None` y la clase `FileInfo`. Ninguno de «el dominio toca el mundo», porque la separación por roles de Grasp lo cumple. Que salgan en el código que ya existía no molesta: en el uso normal solo se mira lo nuevo de cada paso.

**Comprobado:** 11 tests:
- la regla de las flechas;
- la detección, también la del propio Grasp y la de un MVC con dos roles;
- el mapa por roles;
- el test generado, ejecutado de verdad sobre un proyecto de ejemplo: encuentra el import al revés y pasa cuando se arregla;
- que se propone y no se escribe sin aprobarlo;
- los cuatro avisos en Python y en Java.

En Chrome: el botón aparece con el proyecto por roles y abre la propuesta con el diff del test y su explicación.

**Algo que salió al probar:** Chrome había guardado en caché el `project.js` anterior y el botón no aparecía hasta forzar la recarga. Le puede pasar a cualquiera después de actualizar Grasp.

**Arreglado:** la página y sus archivos se sirven con `Cache-Control: no-cache` (`FreshStatic` en `web/server.py`). El nombre engaña: **sí** se guardan en caché, pero el navegador pregunta antes de usarlos si han cambiado. Si no, el servidor responde «304 Not Modified» sin volver a mandar el archivo, así que apenas cuesta. Si han cambiado, llega el nuevo.

## Decisiones del proyecto y «leer el diseño antes de proponer»

**Qué es una decisión aquí:** una convención que mantiene el proyecto coherente. Por ejemplo: «SQLite y no un servidor», «los textos para el modelo solo en `prompts/`». Vive en la sección «## Decisiones del proyecto» de DISEÑO.md, como una viñeta con el título en negrita y, si se quiere, **su motivo y lo que cuesta**:

    - **SQLite:** una sola persona. Motivo: no hay que instalar nada. Cuesta: cambiarla si un día la usan varias personas.

**Por qué «lo que cuesta»:** toda decisión tiene un precio (el compromiso), y escribirlo obliga a verlo. Por eso el formulario dice: «si no se ve ninguno, piénsalo otra vez». El motivo y el coste son opcionales, así que las decisiones que ya había siguen valiendo tal cual.

**Cómo se guarda** (`domain/decisions.py`): como las fichas, lo que no se toca se devuelve tal cual. Se puede seguir escribiendo la sección a mano, también con viñetas de varias líneas o texto suelto entre medias. Si la sección no existe, se crea delante del plan.

**Aceptar un aviso con un motivo:** cada aviso del diseño o de los datos tiene ahora un botón «Aceptar con un motivo». El motivo es obligatorio: es lo que convierte una excepción en una decisión. Se guarda como «- **Aviso aceptado:** <el aviso> Motivo: …». Desde entonces el aviso sale plegado en «Aceptados con un motivo», con un botón «Volver a avisar» que borra esa decisión. Lo que enseña es que una regla se puede romper, pero diciendo por qué y dejándolo escrito.
- **Un fallo que pillaron los tests:** las vistas comparaban el aviso con `plain` del proceso, y las decisiones con su propia normalización. No casaban. Ahora las dos usan `check_key`, una sola función en el dominio.

**El tutor y las decisiones:** las instrucciones le dicen que las decisiones son convenciones acordadas. Si lo que propone va contra una, tiene que nombrarla y proponer cambiarla, con su motivo y lo que cuesta, nunca en silencio. Un aviso aceptado ya está decidido y no lo vuelve a señalar. En el modo Editar, la primera línea de su respuesta tiene que decir qué decisiones afectan al cambio.

**Leer el diseño antes de proponer, sin depender del modelo** (`logic/proposal_checks.py`). Un modelo pequeño no siempre obedece, así que Grasp añade dos avisos a las propuestas del modo Editar:
- **Una clase nueva sin ficha en DISEÑO.md:** el diseño y el código empiezan a separarse. No cuenta si el proyecto aún no tiene fichas (no hay diseño con el que comparar), ni para los tests.
- **Una dependencia nueva al revés**, según las reglas del perfil (la regla de las flechas en un proyecto por roles, Vista → Controlador → Modelo en MVC...). Grasp analiza el código antes y después del cambio y solo avisa de lo que trae la propuesta, no de lo que ya había.

**Comprobado:** 8 tests:
- leer decisiones con motivo, coste y líneas de continuación;
- añadir, cambiar y quitar sin tocar lo demás;
- crear la sección delante del plan;
- un aviso aceptado que deja de salir y se ve aparte;
- el servicio aceptando avisos y editando decisiones;
- la clase sin ficha;
- la dependencia al revés.

En Chrome, con una copia de los documentos de Grasp:
- aceptar un aviso (sin motivo no deja);
- verlo plegado;
- crear una decisión con su coste;
- «Volver a avisar».

## Predicción antes de «Comprobar», checklist de cierre y depuración en seis pasos

Las tres cosas salen de tu manual: «Predice antes de ejecutar» (parte «Pensar»), el checklist de cierre (apartado 10) y la depuración en seis pasos (parte VII).

**Predicción antes de «Comprobar».** Al pulsar «Comprobar», Grasp pregunta «¿Qué esperas que pase?» antes de ejecutar los tests. Es obligatoria, pero con tres atajos para que no frene: «Pasan todos», «Falla alguno» y «No lo sé». También se puede escribir una frase propia.
- Con un atajo, Grasp compara: «Coincide: entiendes lo que hace tu código» o «No coincide. No fuerces la hipótesis: ahí está el aprendizaje».
- Con una frase propia, Grasp no puede juzgarla sin IA: la enseña al lado del resultado y pregunta si coincide.
- **Por qué obligatoria:** predecir es lo que convierte ejecutar en aprender. Si se puede saltar, se salta.

**Checklist de cierre al pulsar «Paso hecho»** (`logic/closing_checklist.py`). Salen los puntos del manual. Cuatro los comprueba Grasp sin IA, y salen ya marcados o con dónde está el problema:
- **los tests pasan:** el último «Comprobar», pero solo si el código no ha cambiado desde entonces. Para saberlo se usa la misma huella del código que el mapa (`source_signature`). Si ha cambiado, sale «sin comprobar»;
- **el dominio pasa el test del import:** los avisos `world_in_core` e `io_in_model` y las dependencias al revés del perfil;
- **ningún error tragado:** `hidden_error`, `except` que lo atrapa todo y `catch` vacío;
- **nombres:** clases con nombres vagos (Manager, Helper...).

El resto (cada clase nace válida, los bordes, los patrones, la escalera de la pereza...) solo lo puede juzgar la persona: Grasp lo recuerda, pero no lo marca por ella.
- **Avisa pero deja seguir:** si queda algo sin marcar, el botón dice «Cerrar de todas formas». Un checklist que bloquea acaba marcándose sin leer.
- Lo que ya había no cambia: si el paso tiene criterios y los tests fallan, «Paso hecho» sigue sin dejar avanzar.
- **Un detalle que salió en la prueba:** un `except:` que devuelve `None` da dos avisos en la misma línea, y salía dos veces. Ahora cada línea se nombra una vez.

**Depuración en seis pasos cuando los tests fallan** (`domain/debugging.py`). Los pasos son: leer el error de verdad, reproducirlo con un test, localizar partiendo por la mitad, hipótesis con predicción, arreglar la causa y limpiar. Cada paso dice qué hay que conseguir y cuándo está hecho.
- **La barra:** con los tests en rojo, aparece una barra debajo del plan con el paso actual, «Paso siguiente» y «Terminar». Se avanza cuando la persona quiere, no cuando lo decide el modelo.
- **El tutor:** cada pregunta en modo Tutor lleva el paso (`debug_step`), y sus instrucciones (`DEBUG_STEP_INSTRUCTIONS`) le dicen que ayude solo en ese paso, sin adelantar los siguientes ni escribir el arreglo. Este guion manda sobre el de «error pegado», que da las cuatro partes de una vez.
- **Si los tests pasan a verde** con la depuración a medias, Grasp salta al paso 6: limpiar. Es el que más se olvida.
- **Por qué el paso vive en la página y no en el servidor:** es el estado de una sesión de trabajo, no un dato del proyecto. Si se cierra Grasp, se empieza de nuevo pulsando «Comprobar».

**`el()` pasa a `dom.js`.** El ayudante para crear elementos estaba dentro de `design.js`, y ahora lo usa también `project.js`. Una sola copia.

**Comprobado:** 5 tests nuevos:
- lo que se comprueba sin IA sale marcado y el resto no;
- los avisos dicen dónde está el problema;
- sin «Comprobar» no se sabe si los tests pasan;
- el tutor recibe solo el paso actual;
- el servicio recuerda el último «Comprobar» y lo olvida si cambia el código.

En Chrome, con un proyecto de prueba (una suma que restaba):
- sin escribir nada no deja ejecutar;
- predecir «Pasan todos» con el test en rojo da «No coincide» y abre el paso 1;
- tras arreglarlo, «Coincide» y salto al paso 6;
- el checklist marca tres puntos solo y señala el error tragado;
- «Cerrar de todas formas» cierra el paso.

## Modo Editar: documentos, tests y arreglos de hasta 10 líneas

**El cambio de rumbo:** Grasp enseña a diseñar y a pensar. Si la IA escribe el código grande, la persona aprueba diferencias que no ha pensado y no aprende. Por eso el modo Editar queda para lo que no sustituye ese trabajo:
- **documentos y tests, sin límite:** son diseño y comprobación;
- **en el código, solo arreglos de hasta 10 líneas por archivo;**
- **ningún archivo de código nuevo:** un archivo nuevo es diseño hecho código, y lo escribe la persona.

La regla ya estaba escrita como invariante en la ficha de `ProposalService` de DISEÑO.md. Ahora se cumple.

**Cómo se cuenta** (`logic/edit_limits.py`): las líneas nuevas o cambiadas, o las borradas si son más. Se cuenta sobre el archivo como queda, no sobre lo que escribió el modelo. Así da igual que mande la clase entera (Grasp la encaja) o solo el trozo BUSCAR/REEMPLAZAR. Borrar un archivo de código cuenta todas sus líneas.

**Qué es un test:** lo que está en `tests/` o `test/`, `test_*.py`, `*_test.py`, y `*Test.java`, `*Tests.kt` o `.cs`. La misma función (`is_test`) la usan los avisos de clases sin ficha, que antes tenían su propia copia de la regla.

**Lo que se pasa, se quita solo eso:** el archivo grande sale como error con su número de líneas y el motivo, y el resto de la propuesta (los documentos, los tests, los arreglos pequeños) se puede aplicar. El error invita a escribirlo y pedir «Revisar mi intento». En el paso siguiente se añadirá el encargo para tu IA.

**Por qué se comprueba sin IA, si el modelo ya recibe la regla:** se le dice (`EDIT_LIMIT_NOTE`: si lo pedido necesita más, que diga qué clases y métodos habría que escribir según el diseño), pero un modelo pequeño no siempre obedece. La regla que cuenta es la de Grasp.

**Un test que cambió de sentido:** `test_la_propuesta_avisa_pero_se_puede_aplicar` comprobaba que Editar creaba un controlador nuevo, con su aviso de carpeta. Ahora se llama `test_editar_no_crea_archivos_de_codigo_pero_si_tests`. Con una propuesta de un controlador nuevo y un test nuevo, el controlador sale como error y el test se aplica.

**Comprobado:** 4 tests nuevos:
- contar líneas, también al borrar;
- un cambio de 30 líneas no se aplica y se ofrece escribirlo (el «Comprueba» del plan);
- documentos y tests sin límite, y nada de código nuevo;
- el modelo recibe el límite.

En Chrome no hay nada nuevo que ver sin un modelo que proponga cambios: el recorrido completo (respuesta del modelo, propuesta, aplicar) lo cubre el test de integración.

## «Desarrollo nuevo», también sin carpeta, y un tutor que arranca

**Lo que se vio en la conversación de prueba** (una app para viajes personales, sin carpeta abierta): el modelo se saltó Aclarar y soltó unos requisitos enteros, con administrador, inicio de sesión y cifrado. No era culpa suya: sin carpeta no recibía el proceso, solo las instrucciones generales, y esas aún decían «propón tú un borrador del documento de requisitos… la seguridad va siempre». Con carpeta pasaba lo contrario: la nota de cada parte decía «si aún no ha dado su idea, hazle UNA pregunta», y un modelo pequeño volvía a preguntar lo que ya se le había contado.

**El selector junto al modo sale siempre.** Sin plan: «Pregunta suelta» (por defecto) o «Desarrollo nuevo». Con plan: paso del plan, funcionalidad nueva, cambio pequeño o pregunta suelta. Si la carpeta ya tiene documentos a medias, o la conversación tiene borrador, se elige «Desarrollo nuevo» solo.
- **Por qué «Pregunta suelta» por defecto:** una duda no tiene que pasar por nueve partes. El proceso se elige a propósito.

**Sin carpeta, el borrador.** Lo acordado se guarda con la conversación (tabla `drafts`, un texto por documento). La parte en que estás se calcula igual que con carpeta, por las secciones ya escritas: `current_part` no sabe ni le importa de dónde vienen los textos. «Guardar en esta carpeta» encaja el borrador en REQUISITOS.md y DISEÑO.md y lo borra: desde ahí manda la carpeta.

**«Parte hecha»** coge las secciones «## » de la última respuesta del tutor y las guarda en su documento (o en el borrador). No hace falta el modo Editar.
- **Pulsar el botón es el permiso**, como en el editor de diseño.
- **El cierre del tutor no se guarda:** «¿Estás de acuerdo?», «pulsa Parte hecha» o una raya final quedan fuera (`reply_sections` en `logic/merging.py`).
- **Si la respuesta no trae la sección de la parte actual**, no guarda nada y lo dice. Así no se salta una parte por error.

**Los textos para el modelo:**
- **Instrucciones generales:** pierden el «orden de trabajo» antiguo. Ahora dicen que una aplicación nueva se diseña por partes, que si alguien quiere empezar una elija «Desarrollo nuevo», y que no invente lo que no se ha pedido (en una app local de una persona no hay usuarios, login, roles ni servidor).
- **Nota de cada parte:** solo pregunta si la persona no ha contado nada. Si ha contado algo, aunque sea una frase, arranca con ello y escribe la sección completa, marcando lo que supone con *(supongo)* para que lo corrija. Y termina invitando a pulsar «Parte hecha».

**Nombres:** el servicio nuevo se iba a llamar `app/process.py`, y ya había `domain/process.py` y `prompts/process.py`. Es habitual repetir nombre en carpetas de roles distintos (la carpeta dice el rol), pero un nombre que diga qué hace se encuentra antes y no obliga a mirar la carpeta en cada import. Se llama `app/new_development.py` (`NewDevelopmentService`).

**Comprobado:** 5 tests nuevos:
- las secciones de la respuesta, sin el cierre;
- la fase sin carpeta solo en «Desarrollo nuevo»;
- de parte en parte con el borrador (el modelo recibe la parte 1 y después la 2);
- guardar el borrador en la carpeta;
- «Parte hecha» con carpeta escribe el documento.

En Chrome:
- sin carpeta, «Pregunta suelta» por defecto y la barra al elegir «Desarrollo nuevo»;
- «Parte hecha» lo guarda en el borrador y pasa a Requisitos;
- al abrir una carpeta aparece «Guardar en esta carpeta», que crea REQUISITOS.md.

## Nombres que dicen qué hacen: `design_process.py` y `process_scripts.py`

Había dos `process.py`: uno en `domain/` (las partes del proceso, en qué documento va cada una y en cuál está el proyecto) y otro en `prompts/` (los guiones con los que el tutor acompaña cada parte y cada paso). Repetir nombre en carpetas de roles distintos no está mal (la carpeta dice el rol), pero obliga a mirar la ruta en cada import, y al buscar «process» salen los dos. Ahora se llaman:
- `domain/design_process.py`: el proceso de diseño como tipos;
- `prompts/process_scripts.py`: los guiones del proceso para el modelo.

Solo cambian los nombres y las importaciones (con `git mv`, para que git siga la historia de cada archivo): los 406 tests pasan igual. Las notas antiguas de este archivo y los apuntes de la formación nombran los archivos como se llamaban entonces.

## Grasp escribe el código, y «Lo escribo yo» para practicar

**El cambio de rumbo, otra vez:** el límite de 10 líneas del modo Editar obligaba a escribir fuera el código grande, y el paso siguiente iba a ser un «encargo para tu IA»: un texto para pegar en otra herramienta. Eso parte el trabajo en dos sitios, y la otra IA no conoce el diseño. Además, contar líneas no mide lo que importa: un cambio de 30 líneas que sigue una ficha se entiende mejor que uno de 8 que la contradice. Así que el límite se quita y el encargo no se hace.

**Lo que se queda, porque es lo que de verdad ata el código al diseño:**
- sin plan (`REQUISITOS.md` y `DISEÑO.md` con sus pasos) no se crea código nuevo;
- los avisos de cada propuesta: clases sin ficha, dependencias al revés, carpeta y nombre;
- nada se escribe sin pulsar *Aplicar*, y todo se puede deshacer;
- la predicción antes de «Comprobar» y el checklist de cierre.

**«Lo escribo yo»** (`logic/write_myself.py`): una casilla junto al modo, que solo sale en Editar y que el navegador recuerda (`localStorage`, como la pregunta de comprensión). Activada, Grasp sigue proponiendo documentos y tests, pero deja fuera cualquier archivo de código, con su motivo, e invita a escribirlo y pedir «Revisar mi intento». Los tests se quedan dentro porque son comprobación: con ellos escritos, la persona sabe cuándo su código está bien.

**Por qué se comprueba sin IA, si el modelo ya recibe la regla:** se le dice (`WRITE_MYSELF_NOTE`: que diga qué clases y métodos escribir, en qué archivo y qué hace cada uno), pero un modelo pequeño no siempre obedece. La regla que cuenta es la de Grasp. Sin la casilla, el modelo no recibe nada de esto: menos tokens.

**Qué es un test** no cambia: la misma función `is_test`, que usan también los avisos de clases sin ficha.

**Comprobado:** los tests del límite se sustituyen por los de la casilla (el código se queda fuera, aunque sea un arreglo de una línea; qué es un test; el modelo solo recibe la regla con la casilla), y el de integración se parte en dos: sin casilla se aplican el controlador y el test; con ella, solo el test.

## B1: medir lo que gasta cada respuesta con Ollama

**Por qué primero** (sesión 2 de la formación: medir antes de culpar): las propuestas B2 a B5 de `docs/evaluacion-grasp-formacion.md` prometen gastar menos, pero sin cifras son suposiciones. Hasta ahora, el gasto solo se sabía con una IA de internet.

**De dónde salen las cifras:** Ollama ya las manda en el último trozo de cada respuesta (el que trae `"done": true`), y Grasp las tiraba. Ahora `effects/ai/ollama.py` (`usage_of`) se queda con cinco:
- `entrada`: tokens que ha tenido que **leer** (`prompt_eval_count`). Ojo: si Ollama reutiliza el principio de la conversación anterior (su caché), solo cuenta lo nuevo. Por eso esta cifra es justo la que dirá si B2 funciona: si los mensajes van de lo fijo a lo variable, debería bajar mucho en la segunda pregunta;
- `salida`: tokens escritos (`eval_count`);
- `leer_s`, `escribir_s` y `carga_s`: segundos en leer el contexto, en escribir la respuesta y en cargar el modelo en memoria. Ollama los da en nanosegundos; se pasan a segundos con un decimal.

Se guardan con el mismo nombre (`last_usage`) y las mismas claves (`entrada`, `salida`) que el gasto de la API. Así `ChatService`, el servidor y la página no distinguen de dónde vienen: solo hay más datos cuando los hay. Si la respuesta se corta antes del final, `last_usage` queda en `None`, para no enseñar las cifras de la respuesta anterior.

**Dónde se ve:**
- **en la página**, debajo de cada respuesta: «11.800 tokens de entrada (leídos en 8,2 s) · 320 de salida (escritos en 14,1 s)», y el tiempo de carga solo si pasa de un segundo (la primera pregunta tras encender el modelo);
- **en el banco de pruebas** (`evals/evaluar.py`): en cada caso, en la consola y en el informe de `evals/resultados/`, y una **media por respuesta** al final. Es la cifra que se compara antes y después de cada cambio.

**Comprobado:** 2 tests nuevos (`tests/test_ollama_usage.py`) con una respuesta de Ollama simulada: lee tokens y tiempos del último trozo, y sin final no quedan cifras viejas.

## El banco de pruebas, al día con el proceso por partes

**Lo que enseñó la primera medición:** 41 de 55 comprobaciones, pero varios fallos eran del banco, no del modelo. Esperaba el proceso antiguo (los requisitos o el diseño entero de golpe), mientras el tutor ya hacía lo que le pedimos ahora: sugerir «Desarrollo nuevo» en una pregunta suelta, empezar por Aclarar o ir parte a parte. Un banco que da por malo lo correcto deja de servir para decidir.

**Qué cambia en `evals/evaluar.py`:**
- **El ciclo de cada caso** (`cycle`): por defecto, el que elegiría la página («Paso del plan» si los documentos tienen plan y «Pregunta suelta» si no). Un caso puede pedir otro, como «Desarrollo nuevo».
- **Documentos rellenos hasta la parte que se mide:** Grasp sabe en qué parte está por las secciones de los documentos. Para medir la parte Requisitos, el caso trae Aclarar hecho (`ACLARADO_RECETAS`). Para medir el Plan, trae todo lo anterior (`REQUISITOS_HECHOS` y `DISENO_HASTA_PLAN`).
- **Casos que cambian de sentido:** `plan_antes_que_codigo`, `idea_sin_carpeta` y `front_tambien` comprueban ahora que se empieza por Aclarar. `borrador_de_requisitos` comprueba las frases completas («necesita que») en vez de contar «por qué:». `diseno_con_plan_de_pasos` y `diseno_propone_explorar` miden la parte Plan. La justificación del stack ya no se mira ahí, porque pertenece a Arquitectura.
- **Caso nuevo `suelta_sugiere_desarrollo_nuevo`:** en una pregunta suelta que pide una aplicación entera, el tutor tiene que sugerir «Desarrollo nuevo».
- **Caso nuevo `conversacion_larga`:** 20 intercambios ya hechos (unos 24.000 caracteres, más de lo que cabe en el modelo de 14b) y dos preguntas reales seguidas. Se mide la segunda. Es el caso que hacía falta para B2 y B4: el resto son conversaciones de una pregunta, y ahí leer el contexto casi no cuesta. El historial se mete directamente en la base de datos (`history`) y no se le pregunta al modelo: así es igual en cada vuelta y no gasta tiempo.

**Comprobado sin Ollama:** con un modelo falso, los 20 casos se ejecutan y el largo obliga a Grasp a recortar el historial.

## B6: un tiempo máximo de espera con Ollama

**Antes:** `stream_chat` abría la conexión sin tiempo máximo. Si Ollama se quedaba colgado, Grasp esperaba para siempre, sin error (sesiones 2 y 12: la red falla, y hay que fallar alto y claro).

**Ahora:** `urlopen(..., timeout=120)`. Ese tiempo **no es para la respuesta entera**: cuenta la espera de cada trozo. Así cubre lo que pedía la nota 3 de la evaluación: hasta dos minutos para que el modelo se cargue y diga su primera palabra, sin cortar una respuesta larga que ya va llegando. Si se agota, al conectar o a mitad, Grasp lo dice en español y con qué probar («puede que el modelo no quepa en la memoria… reiniciarlo o elegir un modelo más pequeño»), en vez de un «timed out».

**Comprobado:** un test con un Ollama simulado que no responde. Falla con el mensaje y con el tiempo de 120 segundos.

## Arreglos de una conversación real (C1 y C2 de la evaluación)

De dónde salen: una conversación de prueba (una app Android de calendario menstrual, local, con `qwen2.5-coder:14b` y la carpeta vacía), apuntada en `docs/evaluacion-grasp-formacion.md`, apartado C. Aquí, los que se arreglan en Grasp o en los guiones; los demás van con B3, B4, A0 y A11.

**C1, en Grasp y sin IA:**
1. **Alcance sin guion** (`domain/design_process.py`, `SCOPE`): el modelo escribió `Alcance: local, una persona` sin el `- `, Grasp no lo reconocía y Escala no se aligeraba. Ahora vale con o sin guion, pero solo a principio de línea: «El alcance: local no se decide aún», en mitad de una frase, no cuenta.
2. **«Parte hecha» busca la última respuesta que traiga la sección** (`app/new_development.py`), no la última sin más. Entre medias había llegado la corrección de la pregunta antes de aplicar, y el botón decía «la última respuesta no trae la sección». Si ninguna la trae, el mensaje dice qué pedir, con la frase hecha: «Escribe la sección … completa, con su formato».
3. y 4. **Qué botón pulsar** (`logic/process_hints.py`): en Desarrollo nuevo, si la persona escribe que está de acuerdo («Estoy de acuerdo», «Vale, sigamos») o pide guardar en un documento («escríbelo tú en el md»), Grasp le dice que pulse «Parte hecha» y qué sección escribe en qué documento. Así se ve también que los contratos van en `DISEÑO.md`. Las palabras se reconocen como en `data_question.py`, con una lista fija. «De acuerdo» solo cuenta en mensajes cortos (hasta 12 palabras): uno largo está corrigiendo algo. **El aviso se enseña, pero no se guarda en la conversación.** El fallo de partida era que el modelo contestaba «Parte hecha.» imitando, y si viera estos avisos en el historial, los imitaría también. Además, el guion de cada parte le prohíbe anunciar que la parte está hecha: solo el botón la guarda.
5. **Restos de la plantilla:**
   - el formato de Aclarar separa ahora las instrucciones del esqueleto, que lleva huecos `<…>`, y explica qué va en «Qué cambia»: una decisión de diseño, nunca un adjetivo;
   - los documentos nuevos se titulan `# Requisitos` y `# Diseño`, en vez de «# Nombre de la aplicación», que el modelo copiaba tal cual;
   - «Parte hecha» guarda igual, pero avisa si la sección trae frases de las instrucciones o huecos sin rellenar (`logic/template_leftovers.py`). Las frases se sacan de los propios formatos, así que si un formato cambia, el aviso lo sigue. Los huecos solo cuentan si son de dos palabras en minúscula y fuera de comillas de código: con eso, los documentos de Grasp (con `<Nombre>`, enlaces `<https://…>` o `<script>`) no dan ninguna falsa alarma.
6. **Android sin código** (`domain/project_profile.py`, `for_new_project`): con la carpeta vacía, Grasp detectaba MVC (Python) y el tutor daba clases de Python para una app Android. Ahora, si la carpeta no tiene código (o no hay carpeta), el perfil sale de `REQUISITOS.md` o del primer mensaje. Con código, manda lo que se detecta en la carpeta. El chat y «Desarrollo nuevo» lo deciden igual, para que las partes cuadren (Android tiene una más: Recursos XML).

**C2, en los guiones:**
7. **Escala:** el guion empieza por «NO hagas tú las cuentas»: las hace la calculadora, que también guarda la sección. El tutor ayuda a estimar los datos de entrada y explica qué significan las cifras. Antes la frase estaba al final, y el modelo hacía las cuentas igual («0,00011574 segundos por acción», «1.825.000 bytes = 1,825 KB»).
8. **Seguridad en local:** la lista de riesgos pensaba en web. Ahora incluye los datos sensibles en local: las copias automáticas (`allowBackup` en Android sube los datos a la nube), el móvil perdido o compartido (cifrado y bloqueo) y exportar o borrar todo. También una regla clara: nunca escribir que una app local no tiene riesgos.
9. **La corrección de la pregunta antes de aplicar** pide como mucho 60 palabras, sin código ni tablas. Es un límite medible, que los modelos pequeños cumplen mejor que «en pocas líneas».

**Comprobado:** 11 tests nuevos (uno o varios por arreglo), con los textos reales de la conversación donde se puede. Que el modelo siga los guiones nuevos (7 y 8) se comprueba con el banco de pruebas, no con pytest.

## Cambios con archivo propio y formularios como la calculadora

**De dónde sale:** dos ideas de la usuaria (09/12/2026):
- le gusta cómo funciona la calculadora de escala y quiere lo mismo en todas las partes del diseño;
- un proyecto tiene muchas funcionalidades a lo largo de su vida, así que su diseño no debe mezclarse con el del proyecto.

**Antes:** el ciclo «Funcionalidad nueva» era solo un guion para el modelo, y lo acordado iba a `DISEÑO.md`. Dos problemas:
- Grasp sabe en qué parte estás por los títulos de los documentos. Si el proyecto ya tenía «## Fichas de clase», la parte de fichas de la funcionalidad salía como hecha.
- No se podía llevar más de una funcionalidad a la vez, ni ver cuáles había.

**Ahora hay cuatro tipos de trabajo con el plan hecho** (`domain/design_process.py`):

| Tipo | ¿Archivo propio? | Por qué |
|---|---|---|
| Funcionalidad nueva | Sí, en `cambios/` | Es diseño nuevo: frase, contratos, fichas, comportamiento, blindar, evaluar y pasos |
| Reestructurar | Sí, en `cambios/` | Cambia la organización sin cambiar lo que hace: qué duele, cómo es ahora, fichas, lo que no puede cambiar y pasos |
| Arreglar un fallo | No | El registro es el test que reproduce el fallo. Si descubre un hueco del diseño, se corrige la ficha |
| Cambio pequeño | No | Como antes: frase, fichas afectadas y blindar |

**Un archivo por cambio** (`domain/work_item.py`): `cambios/exportar-a-pdf.md` lleva su título, `- Tipo:` y `- Estado:`. Como en el proyecto, una parte está hecha cuando su sección está en el archivo. Se eligió una carpeta para todos los tipos, y no una por tipo, para que el selector enseñe en una sola lista todo lo que está a medias.

**Partes que se pueden saltar:** contratos, fichas y comportamiento. Al marcar «Este cambio no lo necesita», el formulario pide el motivo y la sección queda como «No hace falta: …». Decidir que algo no hace falta también es diseñar, y así el motivo queda escrito y el tutor puede comprobar que se sostiene. La frase, blindar, evaluar y los pasos no se pueden saltar.

**Los formularios** (`logic/part_forms.py`) copian lo que funciona de la calculadora:
1. Primero piensa la persona: el formulario no trae respuestas, solo preguntas con su ayuda.
2. Arriba, «Para qué sirve»: unas líneas que enseñan la idea del manual (la frase completa, los roles, la regla de la flecha, *fail loud*, la escalera de la pereza). Es la parte de formación.
3. Mientras escribe, a la derecha sale la sección tal como quedará, con sus diagramas (secuencia y estados), lo que falta y avisos sin IA. Por ejemplo: «parece hacer dos cosas», un porqué vago, un dominio que depende de otra ficha, un riesgo sin test o que falla en silencio.
4. «Guardar» escribe la sección; «Guardar y pedir revisión» además pide al tutor que la revise. El tutor corrige sobre lo escrito y no escribe la sección por ella (guion `WORK_NOTE` en `prompts/process_scripts.py`).

Lo escrito se guarda también, oculto, al final de la sección (`<!-- grasp-formulario: {...} -->`). Así el formulario se vuelve a abrir relleno. Al tutor se le manda el archivo sin esos comentarios, para no gastar tokens. Un límite conocido: si alguien edita la sección a mano y después guarda desde el formulario, gana lo del formulario.

**Integrar** (`logic/work_integration.py`) pasa lo importante a `DISEÑO.md`, que debe seguir diciendo cómo es el sistema:
- las fichas nuevas se añaden y las que cambian se sustituyen por su nombre;
- los contratos, bajo «### Funcionalidad: …» en «## Contratos»;
- los pasos, al plan, donde los sigue «Paso del plan»;
- una línea en «## Historial de cambios» con el enlace al archivo.

El archivo del cambio se queda como registro de qué se decidió y por qué, con «- Estado: integrado (fecha)». Integrar y cada guardado se pueden deshacer.

**Un fallo de antes, encontrado al probarlo:** en `development.js` había un salto de línea de verdad dentro de un texto entre comillas (`"\n\n"` escrito como dos saltos). Eso no es JavaScript válido: el módulo no cargaba y la página entera se quedaba sin funcionar. Entró en el commit anterior. Hay un test nuevo en `tests/test_web_modules.py` que busca líneas que acaban abriendo comillas.

**Comprobado:** 13 tests en `tests/test_work.py` (partes, formularios, avisos, respuestas guardadas, integrar, deshacer, nombres que no valen y lo que recibe el tutor). En Chrome, con un proyecto de prueba en una carpeta temporal: crear una funcionalidad, rellenar la frase (salen los tres avisos), saltar contratos con su motivo, ver la secuencia y los estados dibujados al momento e integrar. La barra del plan pasó a «Paso 2 de 2: Crear Exportador».

## Formularios en las nueve partes de «Desarrollo nuevo»

**Lo que pidió la usuaria:** que todas las partes del diseño funcionen como la calculadora de escala. Es la propuesta A0 de `docs/evaluacion-grasp-formacion.md` (primero piensa la persona), llevada un poco más allá: cada parte tiene, además de las preguntas, su vista al momento.

**Cómo está hecho:** `logic/project_forms.py` define un formulario por parte, con las piezas de `logic/part_forms.py` (las mismas de los cambios de `cambios/`). La página usa un solo panel para los dos sitios (`web/static/js/forms.js`).

**Cada formulario escribe el formato de siempre**, el de `PART_TEXTS`, porque el resto de Grasp lee esas secciones:
- la línea `- Alcance:` de Aclarar decide si Escala, Arquitectura y Cuellos de botella salen en su versión corta;
- las fichas y la tabla de relaciones se dibujan y se revisan;
- el `erDiagram` de Datos lo lee `domain/data_model.py` (los nombres pierden las tildes, que Mermaid no admite);
- las casillas del plan son los pasos, con sus «Comprueba».

Hay un test por cada una de estas lecturas en `tests/test_project_forms.py`.

**Decisiones por parte:**
- **Aclarar** empieza con las preguntas guía ya escritas: quien responde es quien aprende. Las que se dejan sin responder no se guardan, y hacen falta al menos tres.
- **Escala** usa las cuentas de la calculadora (`domain/scale.py`). Así funciona también sin carpeta, en el borrador, cosa que la calculadora de «Ver diseño» no hace.
- **Datos** y **Estados** se pueden saltar, con su motivo: una aplicación que no guarda nada o un diseño sin etapas. Es lo que ya pedía el formato («si no..., una línea que lo diga»).
- **Plan**: cada paso es «construir» (necesita su «Comprueba») o «explorar» (sin comprobaciones), como dice el guion.

**El guion del tutor cambia** (`PART_NOTE`): antes escribía la sección entera de primeras, con lo que faltaba marcado como *(supongo)*. Lo más fácil era decir «sí, vale», y entonces la persona aprobaba el diseño de Grasp en vez de hacer el suyo. Ahora recuerda que existe el formulario, corrige sobre lo que ha dicho la persona, pregunta solo por lo que falta y, si no sabe algo, da una pista. La sección entera la escribe solo si se la piden, y entonces sigue sirviendo «Parte hecha». En el banco de pruebas, el caso que esperaba la sección hecha se parte en dos: sin pedirla (pistas y preguntas) y pidiéndola («Escríbela tú»).

**Tras verlo la usuaria:**
- En Aclarar, el campo de respuesta decía «(opcional)», pero hacen falta al menos tres. Ahora el grupo dice qué hacer («responde al menos 3; la que no aplique, quítala o déjala en blanco»), cada fila se llama «Pregunta 1, 2…» y el aviso cuenta cuántas llevas. Además, «Para qué sirve» explica por qué conviene responderlas aunque la aplicación sea para una misma.
- Las subpartes de la inmersión se numeran 7.1 a 7.5 (`part_label` en `domain/design_process.py`), en las pestañas y en la barra, en vez de salir todas como 7.

**Sin carpeta**, guardar desde el formulario va al borrador de la conversación. Si aún no hay conversación, se crea, porque el borrador vive en ella. «Deshacer» solo funciona con carpeta.

**Comprobado:** 10 tests en `tests/test_project_forms.py`. En Chrome, con una carpeta vacía: Aclarar con las preguntas guía, guardar (pasa a Requisitos), Escala en una línea por ser local y el diagrama de Datos dibujado al momento.

**Probado con Ollama (banco de pruebas, gemma4:12b y qwen2.5-coder:14b):**
- *Escribir la sección cuando se pide* funcionó a la primera. *Dar pistas cuando no sabe* no escribía la sección (bien), pero las pistas eran genéricas: los modelos pequeños copian casi literal la pregunta fija de la parte, y nunca salía la seguridad. Arreglo: la pregunta de Requisitos incluye «si guarda datos de cada persona, qué hay que proteger», y la regla 1 pide nombrar los apartados de la sección con una pista concreta por apartado, sacada de lo ya decidido.
- Con tanto «NO escribas», qwen se pasaba al otro lado: aunque se lo pidieran, decía «no puedo escribirla por ti» o pedía más datos. La regla 3 empieza ahora por la excepción: si te lo pide, escríbela entera en esa respuesta, sin negarte; lo que falte, *(supongo)*. Es una lección general con modelos pequeños: una prohibición repetida pesa más que su excepción, así que la excepción va delante y en positivo.
- Los casos del Plan («Hagamos el plan») esperaban el comportamiento anterior. Ahora dicen «escríbelo tú», como el de requisitos.
- Resultado con el guion final: las pistas mencionan la seguridad en 6 de 10 respuestas de gemma y en 5 de 5 de qwen; escribe la sección cuando se pide en 5 de 5 de gemma y en 3 de 5 de qwen (a veces aún se niega); Plan y «Explorar», 6 de 6 con los dos.

**Capturas nuevas del README** (`formulario-datos.png`, `formulario-funcionalidad.png`): con Playwright y Edge sin interfaz, como las anteriores, sobre dos proyectos de ejemplo hechos para ello (unos gastos personales y la agenda de contactos del banco de pruebas). Al hacerlas salió un detalle: cada fila de un grupo repetía el título entero («Secuencia del caso principal: 2»). Ahora tiene un nombre corto («Mensaje 2», «Tabla 1»), en `ITEM_NAMES` de `logic/part_forms.py`, con un test que comprueba que no falta en ningún grupo.

## El stack completo y «Cómo se programa», pensando en quien escribe el código

**Lo que preguntó la usuaria:** dónde se decide el stack (lenguaje, librerías...). Ya estaba, en la parte 5 (Arquitectura), pero la ayuda solo decía «una elección por fila» con SQLite de ejemplo: era fácil apuntar la base de datos y olvidarse del lenguaje o de con qué se escriben los tests. Pidió añadir todo lo que ayude, aunque no sea obligatorio, también para que la IA tenga mejor contexto al ayudar con el código.

**Qué cambia en el formulario** (`logic/project_forms.py`):
- **Stack**: la ayuda repasa las capas una a una (lenguaje, interfaz o framework, datos, librerías principales, tests, empaquetar). Cada fila tiene dos campos nuevos opcionales: **Versión** y **Para qué pieza**. La versión importa más de lo que parece: un ejemplo escrito para Python 3.12 o para otra versión de una librería puede no funcionar en tu ordenador, y ese error desanima mucho a quien empieza.
- **Cómo se programa**, cinco campos opcionales: carpetas, cómo se arranca, cómo se pasan los tests, convenciones y lo que no se usa. Es lo que un equipo deja en su guía de contribución; aquí sirve para que el código salga siempre igual, lo escriba la persona o lo proponga el tutor. «Lo que no se usa» es tan útil como lo que sí: «nada de ORM: SQL a mano para aprender» evita que la IA traiga una librería que la persona descartó a propósito.
- Son campos sueltos y no un grupo de filas: no hay varias «formas de programar», hay una.

**Avisos, no obligaciones.** Nada de lo nuevo impide guardar. Si falta algo, la vista avisa al momento y dice para qué sirve: no veo el lenguaje, no dices con qué se escriben los tests (cada paso del plan empieza por uno), ninguna elección tiene versión, «Cómo se programa» está vacío. Detectar el lenguaje o la herramienta de tests es una lista de nombres conocidos (`LANGUAGES`, `TEST_TOOLS`): sin IA, instantáneo y fácil de ampliar. Si un nombre no está en la lista, el peor caso es un aviso de más.

**Para que la IA lo use de verdad**, no basta con que esté escrito:
1. **Que le llegue entero.** Cuando los documentos no caben en la memoria del modelo, `_keep_section` (`logic/tutor_context.py`) manda enteras solo la parte actual, la anterior y las decisiones; las demás van resumidas a su título. Con plan, la parte actual es el plan, así que justo al programar la arquitectura llegaba como «## Arquitectura de alto nivel (resumida)»: el modelo no sabía qué lenguaje ni qué librerías usar. Ahora, con plan, la arquitectura va siempre entera; suele ser corta.
2. **Que sepa que tiene que seguirlo.** En cada paso del plan, la nota del paso (`phase_note` en `logic/study_plan.py`) añade `STACK_NOTE`: usa el stack y «Cómo se programa»; si propones otra librería, dilo y explica por qué. Solo se añade si DISEÑO.md tiene un apartado de stack: sin él, la frase confundiría.
3. **Que el tutor lo pregunte en la parte 5.** El guion de Arquitectura (`PART_TEXTS`) pide ahora las versiones, las librerías principales, la herramienta de tests y, si ya lo sabe, «### Cómo se programa».

**Formato en DISEÑO.md:** `- Python (versión 3.12, para todo): lo conozco (alternativa: Java)` y, debajo, `### Cómo se programa` con una línea por campo escrito (lo vacío no se escribe).

**Comprobado:** dos tests nuevos en `tests/test_project_forms.py`: uno para el formato y los avisos, y otro para comprobar que, con plan, la arquitectura llega entera aunque se resuma el resto, y que la nota del paso pide seguir el stack solo si existe. 473 tests en total.
