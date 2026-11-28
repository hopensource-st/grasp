# 🌻 Grasp

Tutor de programación **local y privado** especializado en **programación orientada a objetos** y en el patrón **Modelo-Vista-Controlador**, en Java y Python.

Grasp no te da el código a la primera: te pregunta, te explica los conceptos y te guía para que lo entiendas. Cuando se lo pides, te da la solución completa organizada en clases y capas MVC.

- **100 % local:** usa un modelo de IA en tu ordenador a través de [Ollama](https://ollama.com). Tu código nunca sale de tu máquina.
- **Gratis y open source:** licencia AGPL-3.0.
- **Varias conversaciones** guardadas, con opción de vaciarlas o borrarlas.
- **Lee tu proyecto:** abre una carpeta, marca archivos y pregunta sobre tu propio código (solo lectura).
- **Mapa de arquitectura:** genera `ARQUITECTURA.md` con las capas MVC, qué hace cada archivo, un diagrama de conexiones y los fallos de arquitectura. Se crea con tu permiso la primera vez y después se actualiza solo tras cada cambio. El tutor lo usa como resumen de todo el proyecto.

## Uso (Windows)

1. Descarga y abre `Grasp.exe`.
2. La primera vez, si hace falta, Grasp ofrece instalar Ollama y descarga el modelo (~5 GB).
3. Se abre la ventana del chat. Al cerrarla, Grasp se apaga.

Requisitos recomendados: 16 GB de RAM y una tarjeta gráfica con 8 GB o más. Sin tarjeta gráfica funciona, pero más despacio.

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
│   ├── code_structure.py       análisis sin IA: clases, imports, capas MVC e infracciones
│   ├── architecture_map.py     genera ARQUITECTURA.md (descripciones del modelo, con caché)
│   ├── llm_client.py           habla con la API de Ollama
│   └── tutor_prompt.py         instrucciones del tutor (su "personalidad")
├── controllers/          CONTROLADOR
│   └── chat_controller.py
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
| `GRASP_MODEL` | `qwen2.5-coder:7b` | Modelo de Ollama que se usa (y que se descarga si falta) |
| `GRASP_CONTEXT_TOKENS` | `8192` | Memoria de trabajo del modelo, en tokens |
| `OLLAMA_URL` | `http://localhost:11434` | Dónde está Ollama |
| `GRASP_HOST` / `GRASP_PORT` | `127.0.0.1` / `8000` | Dirección del servidor interno de Grasp |
| `GRASP_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Nombres con los que se acepta llamar al servidor |
| `GRASP_DATA` | `%LOCALAPPDATA%\Grasp` | Carpeta de las conversaciones (`grasp.db`) y del registro (`grasp.log`) |

### Cambiar el modelo por defecto

Hay que hacerlo cuando sale un modelo mejor, o cuando el actual desaparece del catálogo de Ollama. Si el modelo ya no existe, Grasp muestra el error *"No se pudo descargar el modelo"* al arrancar.

**1. Elige el modelo** en el catálogo de Ollama: <https://ollama.com/library>. Comprueba que:
- sirve para chatear (los modelos `-instruct` o de chat, no los `-base`, ni los de embeddings);
- es bueno con código y explicando (las familias `*-coder` suelen ser buena opción);
- cabe en el hardware de tus usuarios. Como referencia, un modelo de 7–8B ocupa ~5 GB y necesita unos 8 GB de memoria de la tarjeta gráfica, y uno de 14B ocupa ~9 GB y necesita unos 12 GB;
- su licencia te permite usarlo y distribuirlo (Apache-2.0 y MIT son las más sencillas).

Apunta el nombre exacto con su etiqueta de tamaño, por ejemplo `qwen2.5-coder:14b`.

**2. Pruébalo antes** con Ollama y con Grasp desde el código:

```powershell
ollama pull qwen2.5-coder:14b
ollama run qwen2.5-coder:14b "Explícame qué es la encapsulación en Java"

$env:GRASP_MODEL = "qwen2.5-coder:14b"
.venv\Scripts\python -m grasp
```

Haz unas preguntas y comprueba que sigue las instrucciones del tutor: debe preguntar y guiar antes de dar código, y responder en español. Si no lo hace bien, ajusta [`tutor_prompt.py`](src/grasp/models/tutor_prompt.py) o elige otro modelo.

**3. Cámbialo en `config.py`:**

```python
MODEL = os.environ.get("GRASP_MODEL", "qwen2.5-coder:14b")
```

Si el modelo admite más contexto y tus usuarios tienen hardware de sobra, puedes subir también `CONTEXT_TOKENS`. Más contexto significa que recuerda más mensajes, pero también que usa más memoria.

**4. Actualiza también** el valor por defecto de `GRASP_MODEL` en [`compose.yaml`](compose.yaml) (dos sitios: el comentario de la primera vez y la sección `environment`).

**5. Recompila y distribuye:**

```powershell
.venv\Scripts\python -m pytest
.\build_exe.ps1
```

La primera vez que cada usuario abra el nuevo `Grasp.exe`, se descargará el modelo nuevo automáticamente. El modelo antiguo se queda en su disco. Puede borrarlo con `ollama rm <modelo-antiguo>`.

### Usar otro modelo sin recompilar

En un ordenador concreto, define la variable de entorno de usuario y vuelve a abrir Grasp:

```powershell
setx GRASP_MODEL "qwen2.5-coder:14b"
```

Para volver al modelo por defecto: `reg delete HKCU\Environment /v GRASP_MODEL /f`.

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
- [Mermaid](https://github.com/mermaid-js/mermaid): MIT; [marked](https://github.com/markedjs/marked): MIT; [DOMPurify](https://github.com/cure53/DOMPurify): Apache-2.0 / MPL-2.0
- Tipografía [Fraunces](https://github.com/undercasetype/Fraunces): SIL OFL 1.1
- Modelo por defecto [Qwen2.5-Coder 7B](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct): Apache-2.0
