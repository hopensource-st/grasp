# 🌻 Grasp

Tutor de programación **local y privado** para quien está aprendiendo, en cualquier lenguaje (también front: HTML, CSS y JavaScript). Su especialidad es la **programación orientada a objetos** y la arquitectura: **MVC** en aplicaciones Java/Python y **arquitectura por componentes** en videojuegos con **Unity (C#)**. El mapa de arquitectura, las comprobaciones de seguridad y *Comprobar* funcionan, por ahora, con Python, Java y C#; con otros lenguajes, el tutor ayuda en el chat.

**Te ayuda desde el principio:** si sabes qué quieres hacer pero no qué necesita la aplicación, Grasp te propone un borrador de requisitos para tu caso, seguridad incluida, explica cada punto y tú decides qué se queda.

**También para análisis de datos:** pregunta qué técnica, algoritmo o fórmula usar y Grasp te responde con la técnica recomendada y una alternativa, sus supuestos y cómo comprobarlos, la fórmula explicada (bien dibujada), el código en Python, SQL o R y cómo leer el resultado. Tú analizas: Grasp no lee tus datos.

Grasp no te da el código a la primera: te pregunta, te explica los conceptos y te guía para que lo entiendas. Cuando se lo pides, te da la solución completa organizada en clases y capas MVC.

### ⬇️ [Descargar Grasp.exe para Windows](https://github.com/hopensource-st/grasp/releases/latest/download/Grasp.exe)

Un solo archivo, sin instalación. Todas las versiones y novedades en [Releases](https://github.com/hopensource-st/grasp/releases).

- **100 % local:** usa un modelo de IA en tu ordenador a través de [Ollama](https://ollama.com). Tu código nunca sale de tu máquina.
- **Gratis y open source:** licencia AGPL-3.0.
- **Varias conversaciones** guardadas, con opción de vaciarlas o borrarlas.
- **Lee tu proyecto:** abre una carpeta, marca archivos y pregunta sobre tu propio código (solo lectura).
- **Detecta el tipo de proyecto:** aplicación MVC (Python/Java) o videojuego Unity (C#), y adapta las capas, las reglas y los consejos del tutor.
- **Elige los archivos solo:** si no marcas ninguno, Grasp decide qué archivos de tu proyecto necesita para cada pregunta (con el mapa) y te dice cuáles ha consultado.
- **Modo Editar:** pide un cambio y Grasp explica qué va a hacer, enseña las diferencias en verde y rojo y solo toca tus archivos cuando pulsas *Aplicar* (con *Deshacer*).
- **Datos y estadística:** se activa sola si la pregunta habla de datos (regresión, p-valor, pandas...) o si la carpeta es un proyecto de datos (notebooks, archivos de R o librerías como pandas). Las fórmulas se ven como en un libro.
- **Especificación primero (Spec Driven Development):** cada paso del plan en `REQUISITOS.md` puede llevar criterios (`- Comprueba: dado ..., cuando ..., entonces ...`). Escribes un test por criterio y después el código; *Comprobar* ejecuta tus tests con pytest y, si fallan, el tutor te ayuda a entender por qué. *Paso hecho* no avanza con los tests en rojo. Por ahora, solo en proyectos Python.
- **Mapa de arquitectura:** genera `ARQUITECTURA.md` con las capas MVC, qué hace cada archivo, un diagrama de conexiones y los fallos de arquitectura. Se crea con tu permiso la primera vez y después se actualiza solo tras cada cambio. El tutor lo usa como resumen de todo el proyecto.

## Uso (Windows)

1. [Descarga `Grasp.exe`](https://github.com/hopensource-st/grasp/releases/latest/download/Grasp.exe) y ábrelo.
   - Windows mostrará «Windows protegió su PC» porque el `.exe` no está firmado: pulsa **Más información → Ejecutar de todas formas**.
2. La primera vez, si hace falta, Grasp ofrece instalar Ollama y te deja elegir el modelo de IA: **Ligero** (~5 GB), **Potente** (~9 GB) o **Teoría y datos** (~7 GB, razona mejor la estadística y los algoritmos, pero es más lento). Recomienda entre Ligero y Potente el que encaja con tu tarjeta gráfica y lo descarga con una barra de progreso. Se puede cambiar después desde la barra lateral.
3. Se abre la ventana del chat. Al cerrarla, Grasp se apaga.

Requisitos: Windows 10 u 11 y conexión a internet la primera vez (para Ollama y el modelo). Recomendado: 16 GB de RAM y una tarjeta gráfica con 8 GB o más. Sin tarjeta gráfica funciona, pero más despacio.

---

## Para desarrolladores

### Puesta en marcha

```powershell
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"

.venv\Scripts\python -m grasp      # abre Grasp en su ventana
.venv\Scripts\python -m pytest     # tests (no necesitan Ollama)
.\build_exe.ps1                    # genera dist\Grasp.exe
```

Requiere Python 3.12 o superior y [Ollama](https://ollama.com) instalado.

### Estructura

```
src/grasp/
├── __main__.py           arranque: prepara Ollama, servidor en segundo plano y ventana
├── config.py             toda la configuración (ver abajo)
├── ollama_setup.py       encuentra, arranca o instala Ollama (winget)
├── models/               MODELO: datos, IA y almacenamiento
│   ├── conversation.py         Message, Conversation y recorte del contexto
│   ├── conversation_store.py   guarda las conversaciones en SQLite
│   ├── workspace.py            carpeta de proyecto abierta (solo lectura, rutas seguras)
│   ├── project_profile.py      perfiles de proyecto (MVC, Unity, datos): capas, reglas y archivos
│   ├── code_edit.py            cambios propuestos: entenderlos, comprobarlos, aplicar y deshacer
│   ├── python_merge.py         encaja fragmentos de Python (solo lo que cambia) y resume los cambios
│   ├── file_selector.py        elige qué archivos necesita cada pregunta
│   ├── data_question.py        reconoce las preguntas de datos y estadística (sin IA)
│   ├── code_structure.py       análisis sin IA (Python, Java, C#): clases, dependencias e infracciones
│   ├── architecture_map.py     genera ARQUITECTURA.md (descripciones del modelo, con caché)
│   ├── study_plan.py           pasos del plan y sus criterios (REQUISITOS.md)
│   ├── attempt.py              modo Revisar: foto del código al empezar el paso (guardada en disco)
│   ├── test_runner.py          «Comprobar»: ejecuta los tests del proyecto con pytest
│   ├── llm_client.py           habla con la API de Ollama (chat y descargas)
│   ├── model_catalog.py        los modelos que se ofrecen (Ligero / Potente / Teoría y datos)
│   ├── settings.py             preferencias guardadas (modelo elegido)
│   └── tutor_prompt.py         instrucciones del tutor (su "personalidad")
├── controllers/          CONTROLADOR
│   ├── chat_controller.py      conversaciones, proyecto y mapa
│   └── model_controller.py     elegir, descargar y recordar el modelo
└── views/                VISTA: rutas web (FastAPI) y la página del chat
```

Las explicaciones de cada decisión están en [`NOTAS_DEV.md`](NOTAS_DEV.md).

---

## Configuración

Todo se configura en [`src/grasp/config.py`](src/grasp/config.py). Cada valor se puede cambiar de dos formas:

- **Cambiar el valor por defecto en `config.py`** y recompilar el `.exe`. El cambio afecta a todos los que usen ese `.exe`.
- **Definir una variable de entorno.** No hace falta recompilar y solo afecta a ese ordenador.

| Variable de entorno | Por defecto | Para qué sirve |
|---|---|---|
| `GRASP_MODEL` | *(sin definir)* | Fija un modelo concreto y Grasp no pregunta cuál usar (útil en Docker o para probar otros) |
| `GRASP_MODEL_LIGERO` | `qwen2.5-coder:7b` | Modelo que se ofrece como opción «Ligero» |
| `GRASP_MODEL_POTENTE` | `qwen2.5-coder:14b` | Modelo que se ofrece como opción «Potente» |
| `GRASP_MODEL_DATOS` | `gemma4:12b` | Modelo que se ofrece como opción «Teoría y datos» |
| `GRASP_CONTEXT_TOKENS` | *(según el modelo)* | Memoria de trabajo del modelo, en tokens (Ligero 16384, Potente 9216: lo máximo que cabe entero en una tarjeta de 12 GB; Teoría y datos 16384) |
| `OLLAMA_URL` | `http://localhost:11434` | Dónde está Ollama |
| `GRASP_HOST` / `GRASP_PORT` | `127.0.0.1` / `8000` | Dirección del servidor interno de Grasp |
| `GRASP_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Nombres con los que se acepta llamar al servidor |
| `GRASP_DATA` | `%LOCALAPPDATA%\Grasp` | Carpeta de las conversaciones (`grasp.db`), el modelo elegido (`settings.json`) y el registro (`grasp.log`) |

### Cambiar los modelos que se ofrecen

Los modelos entre los que elige el usuario están en [`src/grasp/models/model_catalog.py`](src/grasp/models/model_catalog.py). Hay que cambiarlos cuando sale un modelo mejor, o cuando uno desaparece del catálogo de Ollama (Grasp mostraría *"No se pudo descargar el modelo"*).

**1. Elige el modelo** en <https://ollama.com/library>. Comprueba que:
- sirve para chatear (versiones `-instruct` o de chat; no `-base` ni de embeddings);
- es bueno con código y explicando (las familias `*-coder` suelen serlo);
- cabe en el hardware de tus usuarios: un 7–8B ocupa ~5 GB y va bien con 6–8 GB de tarjeta gráfica; un 14B ocupa ~9 GB y necesita ~11–12 GB;
- su licencia permite usarlo y distribuirlo (Apache-2.0 y MIT son las más sencillas).

**2. Pruébalo antes** sin tocar el catálogo:

```powershell
ollama pull qwen2.5-coder:14b
$env:GRASP_MODEL = "qwen2.5-coder:14b"
.venv\Scripts\python -m grasp
```

Comprueba que sigue las instrucciones del tutor (pregunta antes de dar código, va al grano, responde en español). Si no, ajusta [`tutor_prompt.py`](src/grasp/models/tutor_prompt.py) o elige otro.

**3. Ponlo como opción.** Hay dos formas:

*Sin recompilar* (solo en ese ordenador), con variables de entorno de usuario:

```powershell
setx GRASP_MODEL_LIGERO "qwen2.5-coder:3b"
setx GRASP_MODEL_POTENTE "qwen2.5-coder:32b"
```

Vuelve a abrir Grasp: la ventana de elección ofrecerá esos modelos (sin mostrar su tamaño, que Grasp no conoce). Se puede definir solo una de las dos. Para volver a los de serie: `reg delete HKCU\Environment /v GRASP_MODEL_POTENTE /f` (y lo mismo con `GRASP_MODEL_LIGERO`).

*Para todos los usuarios* (cambia el `.exe`), edita la lista en `model_catalog.py`:

```python
DEFAULT_OPTIONS = (
    ModelOption("qwen2.5-coder:7b", "Ligero", 4.7, 6, "Rápido. Funciona bien en la mayoría de ordenadores."),
    ModelOption("qwen2.5-coder:14b", "Potente", 9.0, 11, "Explica mejor y se equivoca menos. Más lento."),
)
```

Campos: nombre exacto en Ollama, nombre visible, GB de descarga, GB de tarjeta gráfica a partir de los que se recomienda, descripción. Ordénalos de menor a mayor: Grasp recomienda el más grande que quepa en la tarjeta del usuario.

**4. Actualiza** el valor por defecto de `GRASP_MODEL` en [`compose.yaml`](compose.yaml) (dos sitios).

**5. Pasa los tests, recompila y distribuye:**

```powershell
.venv\Scripts\python -m pytest
.\build_exe.ps1
```

Si el modelo que tenía elegido un usuario ya no está instalado, Grasp le vuelve a mostrar la ventana de elección al abrirlo. El modelo antiguo se queda en su disco; se borra con `ollama rm <modelo>`.

### Usar otro modelo sin recompilar

En un ordenador concreto, define la variable de entorno de usuario y vuelve a abrir Grasp:

```powershell
setx GRASP_MODEL "qwen2.5-coder:14b"
```

Para volver a elegir desde Grasp: `reg delete HKCU\Environment /v GRASP_MODEL /f`.

---

## Publicar una versión

No hace falta compilar en tu ordenador: lo hace GitHub ([`.github/workflows/publicar.yml`](.github/workflows/publicar.yml)).

1. Fusiona los cambios en `main`.
2. Crea una etiqueta con el número de versión y súbela:
   ```powershell
   git checkout main
   git pull
   git tag v0.2.0
   git push origin v0.2.0
   ```
   (O desde la web: **Releases → Draft a new release → Choose a tag → v0.2.0 → Publish release**.)
3. GitHub pasa los tests en un Windows suyo, compila `Grasp.exe` y crea la Release con el `.exe` y su huella SHA-256. Si un test falla, no se publica nada. Se sigue en la pestaña **Actions**.

El enlace de descarga del README (`releases/latest/download/Grasp.exe`) pasa a dar la versión nueva sin tocar nada.

Para probar la compilación sin publicar: **Actions → Publicar versión → Run workflow**. El `.exe` queda en el resultado de esa ejecución, en «Artifacts».

---

## Docker

```powershell
docker compose up -d
docker compose exec ollama ollama pull qwen2.5-coder:7b   # solo la primera vez
```

Abre <http://localhost:8000>. Las conversaciones se guardan en el volumen `grasp-data`.

Para que Grasp pueda leer un proyecto desde Docker, móntalo en el contenedor (por ejemplo `- C:/mis-proyectos:/proyectos:ro` en `volumes`) y al abrir la carpeta escribe la ruta de dentro del contenedor (`/proyectos/...`).

## Licencias de terceros

- [Ollama](https://github.com/ollama/ollama): MIT
- [FastAPI](https://github.com/fastapi/fastapi): MIT; [Uvicorn](https://github.com/encode/uvicorn): BSD-3; [pywebview](https://github.com/r0x0r/pywebview): BSD-3
- [Mermaid](https://github.com/mermaid-js/mermaid): MIT; [marked](https://github.com/markedjs/marked): MIT; [DOMPurify](https://github.com/cure53/DOMPurify): Apache-2.0 / MPL-2.0; [KaTeX](https://github.com/KaTeX/KaTeX) (fórmulas, con sus tipografías): MIT
- Tipografía [Fraunces](https://github.com/undercasetype/Fraunces): SIL OFL 1.1
- Modelo por defecto [Qwen2.5-Coder 7B](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct): Apache-2.0
