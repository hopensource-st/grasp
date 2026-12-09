# 🌻 Grasp

**Tutor de programación para quien está aprendiendo.** Grasp no te escribe el código a la primera: te pregunta, te explica los conceptos y te guía para que lo entiendas tú. Cuando se lo pides, te propone los cambios en tus archivos y solo los aplica si das el visto bueno.

Funciona con cualquier lenguaje (también HTML, CSS y JavaScript), y su especialidad es la **programación orientada a objetos** y la **arquitectura**: MVC en aplicaciones Python y Java, aplicaciones Android (Kotlin o Java, con sus XML) y componentes en videojuegos con Unity (C#). También te ayuda con **análisis de datos y estadística**.

Puedes usarlo de dos formas:

- **En tu ordenador**, con un modelo de IA gratuito a través de [Ollama](https://ollama.com). Tu código no sale de tu máquina.
- **Con una IA de internet**, usando tu propia clave (por ejemplo, de [Infomaniak](https://www.infomaniak.com/es/alojamiento/ai-tools), empresa suiza con energía renovable). Es la opción para ordenadores sin tarjeta gráfica potente, y da acceso a modelos más grandes.

Es **gratis y open source** (licencia AGPL-3.0).

### ⬇️ [Descargar Grasp.exe para Windows](https://github.com/hopensource-st/grasp/releases/latest/download/Grasp.exe)

Un solo archivo, sin instalación. Novedades y versiones anteriores en [Releases](https://github.com/hopensource-st/grasp/releases).

![Grasp explica por qué la validación no va en la vista y después propone moverla al modelo](docs/capturas/conversacion.png)

---

## Qué puede hacer por ti

**Aprender**
- **Te explica lo justo:** el concepto que necesitas (clases, encapsulación, herencia, interfaces, capas MVC…) con un ejemplo corto y una pregunta para que pienses el siguiente paso.
- **Errores para aprender a depurar:** pega un error y te explica qué significa, dónde está, cómo encontrarlo tú y una pista, sin darte la solución hecha.
- **Datos y estadística:** te recomienda una técnica y una alternativa, sus supuestos, la fórmula bien dibujada, el código en Python, SQL o R y cómo leer el resultado. Tú analizas: Grasp no lee tus datos.

**Diseñar antes de programar**
- **Un proceso guiado en nueve partes:** si sabes qué quieres hacer pero no qué necesita la aplicación, Grasp te lleva de la idea al plan de pasos. El qué va en `REQUISITOS.md` y el cómo en `DISEÑO.md`.
- **Un formulario en cada parte:** te explica para qué sirve la parte y qué conviene pensar, y mientras escribes ves al momento, sin IA, cómo queda la sección (con sus diagramas) y qué falta. Primero piensas tú; después el tutor revisa lo que has escrito.
- **El tutor no te da el diseño hecho:** corrige lo tuyo, pregunta solo por lo que falta y, si no sabes algo, te da una pista. Si quieres que escriba él una sección, pídeselo («escríbela tú») y marcará lo que suponga.
- **Ver diseño:** tu diseño en nueve vistas (fichas, clases, secuencia, estados, entidad-relación, sistema, API, escala y decisiones), cada una con su «cómo se lee» y avisos de lo que conviene revisar. Desde ahí también editas fichas y relaciones, y usas la calculadora de escala.
- **Cada cambio en su archivo:** con el proyecto ya diseñado, una funcionalidad nueva o una reestructuración se diseña aparte, en `cambios/`, y al terminar se integra en `DISEÑO.md`. Una aplicación puede tener muchas.

![Formulario de la parte Datos: a la izquierda las tablas que escribes; a la derecha, el diagrama entidad-relación dibujado al momento y el aviso de una consulta sin índice](docs/capturas/formulario-datos.png)

**Trabajar con tu proyecto**
- **Lee tu código:** abre la carpeta de tu proyecto y pregunta. Si no marcas archivos, Grasp elige los que hacen falta y te dice cuáles ha mirado.
- **Mapa de arquitectura:** genera `ARQUITECTURA.md` con las capas, qué hace cada archivo, un diagrama de conexiones y los fallos de diseño. Se mantiene al día solo.
- **Revisa tu intento:** escribe tú el código del paso y pide que lo revise. Grasp corrige lo que has cambiado desde que empezó el paso.
- **Especificación primero:** cada paso del plan puede llevar criterios de aceptación. Escribes un test por criterio y después el código; *Comprobar* ejecuta tus tests (pytest, en proyectos Python).
- **Checklist de cierre:** al pulsar *Paso hecho*, Grasp te enseña el checklist del paso con lo que ha podido comprobar solo ya marcado: los tests, las dependencias que van al revés, los errores que se tragan sin avisar y los nombres vagos.
- **Test de las flechas:** en proyectos organizados por roles, Grasp puede crear un test que falla si un import va en contra de la regla de las flechas.

**Cambiar tus archivos (modo Editar)**
- Pide un cambio y Grasp **crea, modifica o borra archivos**. Antes te enseña las diferencias en verde y rojo, con una línea de explicación por cambio.
- **Documentos, tests y código, siguiendo el diseño:** sin plan no se crea código nuevo, y cada propuesta avisa si una clase no tiene ficha o una dependencia va al revés.
- **Lo escribo yo:** si quieres practicar, activa esta casilla junto al modo. Grasp sigue proponiendo documentos y tests, pero no toca tu código: te dice qué clases y métodos escribir, los escribes tú y pides *Revisar mi intento*.
- **Nada se escribe sin tu permiso:** solo cuando pulsas *Aplicar*, y siempre puedes *Deshacer*.
- Con una IA de internet, el modelo escribe **solo las líneas que cambian**, no el archivo entero: gasta muchos menos tokens y no puede tocar lo que no has pedido.

![Tarjeta de cambios propuestos: qué se añade y qué se quita en cada archivo, antes de aplicar nada](docs/capturas/cambios-propuestos.png)

**Al lado de tu editor**
- Pensado para usarlo con la pantalla partida junto a tu IDE: a media pantalla la barra lateral se pliega y el chat ocupa todo el ancho.
- *Siempre visible* deja la ventana de Grasp encima del editor aunque pulses en otra.

<img src="docs/capturas/media-pantalla.png" alt="Grasp a media pantalla, con la barra lateral plegada" width="480">

---

## Empezar

1. [Descarga `Grasp.exe`](https://github.com/hopensource-st/grasp/releases/latest/download/Grasp.exe) y ábrelo con doble clic.
   - Windows mostrará «Windows protegió su PC» porque el `.exe` no está firmado: pulsa **Más información → Ejecutar de todas formas**.
2. La primera vez, Grasp te pide que elijas dónde funciona la IA: **«En este ordenador»** o **«En internet, con tu clave»**. Puedes cambiarlo cuando quieras con el botón **Cambiar**, junto al nombre del modelo.
3. Se abre la ventana del chat. Al cerrarla, Grasp se apaga.

### ¿En tu ordenador o en internet?

| | En tu ordenador (Ollama) | Con una IA de internet |
|---|---|---|
| **Privacidad** | Total: nada sale de tu ordenador | Tus preguntas y el código que Grasp lee se envían a ese servicio |
| **Coste** | Gratis | Pagas lo que usas (con Infomaniak, céntimos al día con un uso normal) |
| **Ordenador** | 16 GB de RAM y una tarjeta gráfica de 8 GB o más (sin ella funciona, pero lento) | Cualquiera con conexión a internet |
| **Calidad** | Modelos pequeños (7–14B): bien para aprender | Modelos grandes (70B o más): explican mejor y editan con más precisión |
| **Descarga** | Ollama y un modelo de 5–9 GB, una sola vez | Nada |

### Opción A: en tu ordenador

1. Elige **«En este ordenador»**. Si no tienes Ollama, Grasp te ofrece instalarlo (gratuito y open source).
2. Elige el modelo:
   - **Ligero** (~5 GB): rápido, para la mayoría de ordenadores.
   - **Potente** (~9 GB): explica mejor y se equivoca menos. Mejor con 12 GB de tarjeta gráfica.
   - **Teoría y datos** (~7 GB): razona mejor la estadística y los algoritmos, pero es más lento.

   Grasp te recomienda el que mejor encaja con tu tarjeta gráfica y lo descarga con una barra de progreso.
3. A partir de ahí funciona sin internet.

### Opción B: con una IA de internet

1. Consigue una clave de API. Recomendamos **[Infomaniak](https://www.infomaniak.com/es/alojamiento/ai-tools)**: empresa suiza e independiente, con energía 100 % renovable, sujeta a leyes de privacidad equivalentes al RGPD y con modelos de código abierto. Al darte de alta tienes un millón de créditos gratis para probar.
   - En el Manager de Infomaniak, activa **AI Services** y crea un token en [Perfil → Tokens de API](https://manager.infomaniak.com/v3/ng/profile/user/token/list). Cópialo en cuanto lo crees: no se vuelve a mostrar.
   - Te recomendamos **fijar un límite de gasto** en el Manager.
2. En Grasp, pulsa **Cambiar** → **«En internet, con tu clave»** → elige el servicio y pega la clave. Con Infomaniak no hace falta nada más: Grasp averigua solo la dirección de tu cuenta.
3. Pulsa **Ver modelos**, elige uno y pulsa **Probar y usar**.

**Qué modelo elegir con Infomaniak:** `swiss-ai/Apertus-v1.5-70B`. Es el que mejor sigue las instrucciones de edición de Grasp, el que menos gasta y el más transparente: lo han entrenado universidades suizas con datos documentados. Evita para Grasp los modelos que «piensan» antes de responder (como Qwen 3.5 397B): aciertan, pero ese razonamiento oculto también se cobra y gastan mucho más.

**Otros servicios compatibles:** Groq (tiene capa gratuita), Google Gemini, OpenRouter, DeepSeek, OpenAI, Mistral o cualquier API compatible con la de OpenAI (opción «Otro»). Ojo: en algunas capas gratuitas el servicio puede usar tus datos para entrenar sus modelos.

**Cuánto gastas:** debajo de cada respuesta, Grasp te dice los tokens que ha usado (por ejemplo, «1.474 tokens de entrada · 132 de salida»). La clave se guarda solo en tu ordenador (`settings.json`) y nunca vuelve a la página.

> ⚠️ Con una IA de internet, **el código que Grasp lee de tu proyecto se envía a ese servicio**. No la uses con código privado del trabajo ni con archivos que tengan contraseñas o claves dentro.

---

## Cómo se usa

### Lo básico

1. **Abre tu proyecto** con **Abrir carpeta del proyecto**. Grasp detecta qué tipo de proyecto es (aplicación MVC, aplicación Android, videojuego Unity, análisis de datos u organizado por roles) y adapta sus consejos. Puedes marcar archivos para preguntar por ellos o dejar que Grasp elija.
2. **Crea el mapa** con **Crear mapa**. Grasp genera `ARQUITECTURA.md`, que le sirve de resumen de todo tu proyecto.
3. **Elige el modo** antes de escribir:
   - **Tutor:** preguntas y explicaciones. Te guía sin darte el código, salvo que se lo pidas.
   - **Revisar mi intento:** corrige lo que has escrito tú desde que empezó el paso.
   - **Editar:** propone cambios en tus documentos, tus tests y tu código (con *Lo escribo yo*, el código lo escribes tú). Revisa las diferencias y pulsa *Aplicar*, o *Deshacer* después.
4. **Elige qué estás haciendo**, en el selector de al lado del modo. Grasp adapta lo que te pide según lo que elijas:

| Opción | Cuándo | Qué hace Grasp |
|---|---|---|
| **Pregunta suelta** | Una duda que no es de un paso | Responde y, si en realidad es una aplicación entera, te sugiere *Desarrollo nuevo* |
| **Desarrollo nuevo** | Empiezas una aplicación | Te lleva por las nueve partes del diseño hasta el plan |
| **Paso del plan** | Ya hay plan en `DISEÑO.md` | Te acompaña en el paso actual, sin adelantar los siguientes |
| **Funcionalidad nueva** | La aplicación hará algo que antes no hacía | Diseñas el cambio en su archivo de `cambios/` y lo integras |
| **Reestructurar** | Hace lo mismo, organizado de otra forma | Igual, con sus propias partes: qué duele, cómo está ahora y la red de seguridad |
| **Arreglar un fallo** | Algo falla o hace lo que no debe | Depuración en seis pasos y un test que reproduce el fallo |
| **Cambio pequeño** | Un ajuste acotado | Frase completa, fichas afectadas y qué blindar |

Las cuatro últimas aparecen cuando el proyecto ya tiene plan.

### Diseñar una aplicación nueva (Desarrollo nuevo)

1. Elige **Desarrollo nuevo**. Funciona también sin carpeta: lo que guardes va al borrador de la conversación hasta que pulses **Guardar en esta carpeta**.
2. Encima del chat verás en qué parte estás, por ejemplo «parte 3 de 9: Escala». Las partes son: Aclarar, Requisitos, Escala, Contratos, Arquitectura, Datos, la inmersión en el diseño de objetos (7.1 Fichas de clase, 7.2 Relaciones, 7.3 Secuencia, 7.4 Estados y 7.5 Blindar; en Android, también 7.6 Recursos XML), Cuellos de botella y Plan.
3. Pulsa **Formulario**. Arriba tienes «Para qué sirve»; a la izquierda, los campos con su ayuda; a la derecha, la sección tal como quedará y los avisos, al momento. Las pestañas te llevan a cualquier parte, también a las ya hechas para revisarlas.
   - En **Aclarar**, las preguntas guía ya están escritas: responde al menos tres y di qué decides por cada respuesta. Aunque la aplicación sea para ti, escribirlas es buena costumbre.
   - Si el proyecto es local, de una persona, **Escala**, **Arquitectura** y **Cuellos de botella** se resuelven en una línea.
   - **Datos** y **Estados** se pueden marcar como «No hace falta», con su motivo.
4. Pulsa **Guardar** (pasa a la parte siguiente) o **Guardar y pedir revisión**, para que el tutor te diga qué está bien, qué falta y por qué. **Deshacer** quita el último guardado.
5. Si prefieres hablarlo en el chat, adelante: el tutor corrige lo que cuentas. Si le pides que escriba él la sección, pulsa después **Parte hecha** para guardarla.
6. Con la última parte, el plan queda en `DISEÑO.md`. Elige **Paso del plan** y ve paso a paso: programa (o pide a Grasp que lo haga en modo Editar), pulsa **Comprobar** para pasar tus tests y **Paso hecho** para cerrar el paso con su checklist.

### Cambiar una aplicación que ya tiene diseño

- **Funcionalidad nueva o Reestructurar:** ponle nombre y pulsa **Crear**. Se crea su archivo en `cambios/` (por ejemplo `cambios/exportar-contactos.md`) y se abre el formulario de su primera parte. Las partes que no apliquen (por ejemplo, contratos en una funcionalidad sin endpoints) se marcan como «No hace falta» con su motivo. Cuando estén todas, pulsa **Integrar en DISEÑO.md**: las fichas, los contratos y los pasos pasan al proyecto, y queda una línea en «Historial de cambios». Después, elige **Paso del plan** para programarlo.

  ![Formulario de una funcionalidad nueva, parte Comportamiento: los mensajes de la secuencia a la izquierda y, a la derecha, el diagrama de secuencia y el de estados](docs/capturas/formulario-funcionalidad.png)

- **Arreglar un fallo:** el tutor te guía por los seis pasos de depuración (leer el error, reproducirlo, localizarlo, una hipótesis, arreglar la causa y limpiar). Antes de arreglarlo escribes un test que lo reproduce, y ese test es su registro (el fallo no tiene archivo propio). Cuando *Comprobar* falla, encima del chat aparece el paso de depuración en el que estás, con **Paso siguiente** y **Terminar**.
- **Cambio pequeño:** se habla en el chat; Grasp te pide la frase completa del cambio, las fichas que toca y qué blindar.

**Ideas para empezar:**
- *«Quiero hacer una agenda de contactos en Python. ¿Por dónde empiezo?»*
- *«¿Por qué esta clase tiene demasiadas responsabilidades?»* (con el archivo marcado)
- En modo Editar: *«Valida el email al crear un contacto: si no tiene @, lanza ValueError.»*

---

## Privacidad

- **En tu ordenador:** las conversaciones, el modelo y tu código se quedan en tu máquina. Grasp solo se conecta a internet para descargar Ollama y el modelo la primera vez.
- **Con una IA de internet:** se envía al servicio lo que preguntas, las instrucciones del tutor y los archivos de tu proyecto que hacen falta para responder. Grasp no envía nada más ni a nadie más.
- Grasp solo lee tu proyecto; nunca escribe en él sin que pulses *Aplicar*.
- Tus conversaciones se guardan en `%LOCALAPPDATA%\Grasp`.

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

Requiere Python 3.12 o superior. [Ollama](https://ollama.com) solo hace falta para usar la IA en el ordenador; con una IA de internet basta con una clave.

### Estructura

```
src/grasp/                 cada carpeta por lo que es (su rol); los imports apuntan hacia dentro
├── __main__.py            arranque: prepara Ollama, servidor en segundo plano y ventana
├── assembly.py            montaje: crea las piezas reales y las conecta (también para Docker)
├── config.py              toda la configuración (ver abajo)
├── domain/                DOMINIO: los conceptos, solo con la librería estándar
│   ├── conversation.py         Message, Conversation y recorte del contexto
│   ├── file_change.py          un cambio de archivo propuesto (FileEdit, FileChange, Replacement)
│   ├── project_profile.py      perfiles de proyecto (MVC, Unity, datos, Android, por roles): capas, reglas y archivos
│   ├── roles.py                los roles del manual y la regla de las flechas (de quién puede depender cada uno)
│   ├── decisions.py            las decisiones del proyecto (con motivo y lo que cuesta) y los avisos aceptados
│   ├── debugging.py            la depuración en seis pasos del manual: qué conseguir en cada uno y cuándo está hecho
│   ├── documents.py            los documentos del proyecto (REQUISITOS.md, DISEÑO.md, ARQUITECTURA.md)
│   ├── design_process.py       el proceso de diseño: sus partes, dónde va cada una y en cuál está el proyecto
│   ├── design.py               DISEÑO.md como tipos (fichas, relaciones, diagramas), de ida y vuelta
│   ├── scale.py                la calculadora de escala: peticiones por segundo y datos, con sus cuentas
│   ├── work_item.py            un cambio con archivo propio (funcionalidad o reestructuración): partes y en cuál va
│   ├── data_model.py           el modelo de datos (tablas, columnas, relaciones) de un erDiagram o de un .sql
│   └── model_catalog.py        los modelos que se ofrecen (Ligero / Potente / Teoría y datos)
├── logic/                 LÓGICA: decide sin tocar el exterior (sin disco, red ni IA)
│   ├── tutor_context.py        qué se envía al modelo en cada pregunta, y en qué orden
│   ├── document_context.py     qué parte de los documentos y del mapa cabe en la memoria del modelo
│   ├── reply_parser.py         leer la respuesta del modo Editar: archivos, rutas, BUSCAR/REEMPLAZAR
│   ├── change_plan.py          calcular los cambios a partir de lo que hay en cada archivo
│   ├── merging.py, python_merge.py   encajar texto nuevo (Markdown, trozos, fragmentos de Python)
│   ├── naming.py               convenciones de nombres de archivo
│   ├── code_structure.py       análisis sin IA (Python, Java, Kotlin, C#, XML): clases, dependencias e infracciones
│   ├── map_render.py           el Markdown de ARQUITECTURA.md
│   ├── code_checks.py          avisos automáticos (seguridad, limpieza y los del manual) sobre el código nuevo
│   ├── arrow_test.py           el test de las flechas que Grasp ofrece crear en los proyectos por roles
│   ├── study_plan.py           la parte o el paso actual como mensaje para el modelo; pasos y criterios
│   ├── part_forms.py           los formularios de cada parte de un cambio: para qué sirve, campos, sección y avisos
│   ├── project_forms.py        los formularios de las nueve partes de «Desarrollo nuevo», con el formato de cada sección
│   ├── work_integration.py     integrar un cambio terminado en DISEÑO.md: fichas, contratos, pasos e historial
│   ├── diagrams.py             «Ver diseño»: nueve vistas del diseño, cada una con su «cómo se lee»
│   ├── design_checks.py        avisos del diseño y de los datos: qué pasa, por qué importa y cómo arreglarlo
│   ├── proposal_checks.py      avisos de las propuestas: clases sin ficha y dependencias al revés
│   ├── write_myself.py         «Lo escribo yo»: con la casilla activada, Editar no toca el código
│   ├── closing_checklist.py    el checklist de cierre del manual, con lo que se comprueba sin IA ya comprobado
│   └── error_trace.py, data_question.py   reconocer un error pegado o una pregunta de datos
├── prompts/               TEXTOS para el modelo: la personalidad de Grasp en un solo sitio
├── effects/               EFECTOS: tocan el mundo, solo conocen el dominio
│   ├── workspace.py            carpeta de proyecto abierta (rutas seguras)
│   ├── project_files.py, profile_detection.py   leer el código y elegir el perfil
│   ├── code_edit.py            leer el texto actual, aplicar y deshacer cambios
│   ├── architecture_map.py, description_cache.py   leer y escribir el mapa; caché de descripciones
│   ├── conversation_store.py   conversaciones en SQLite
│   ├── attempt.py              modo Revisar: foto del código al empezar el paso
│   ├── test_runner.py          «Comprobar»: ejecuta los tests con pytest
│   ├── settings.py             preferencias guardadas
│   └── ai/                     Ollama, IA de internet (compatible con OpenAI) e instalar Ollama
├── app/                   COORDINACIÓN: los casos de uso, unen lógica y efectos
│   ├── services.py             conecta los servicios (lo usan el montaje y los tests)
│   ├── session.py              el proyecto abierto
│   ├── chat.py                 atender una pregunta
│   ├── proposals.py            cambios del modo Editar: proponer, aplicar y deshacer
│   ├── project.py              mapa, plan, «Comprobar» y «Paso hecho»
│   ├── design.py               «Ver diseño» y el editor: guardar, vista previa y deshacer
│   ├── new_development.py      «Desarrollo nuevo»: en qué parte estás, «Parte hecha» y el borrador sin carpeta
│   ├── work.py                 los cambios de cambios/: crear, guardar cada parte, integrar y deshacer
│   ├── describer.py, file_selector.py   consultas cortas a la IA (describir un archivo, elegir archivos)
│   └── ai_model.py             elegir el modelo: descargarlo (Ollama) o probar y guardar una API
└── web/                   FRONTERA: rutas HTTP (FastAPI) y la página del chat
    ├── server.py               create_app: las rutas, que solo llaman a los servicios
    └── static/                 index.html, grasp.css y js/ (un módulo por parte de la página, sin compilar)
```

`tests/test_arquitectura.py` comprueba que cada carpeta solo importa lo que le toca.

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
| `GRASP_DATA` | `%LOCALAPPDATA%\Grasp` | Carpeta de las conversaciones (`grasp.db`), el modelo elegido y la clave de la API (`settings.json`) y el registro (`grasp.log`) |

### Cambiar los modelos que se ofrecen

Los modelos entre los que elige el usuario están en [`src/grasp/domain/model_catalog.py`](src/grasp/domain/model_catalog.py). Hay que cambiarlos cuando sale un modelo mejor, o cuando uno desaparece del catálogo de Ollama (Grasp mostraría *"No se pudo descargar el modelo"*).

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

Comprueba que sigue las instrucciones del tutor (pregunta antes de dar código, va al grano, responde en español). Si no, ajusta [`prompts/tutor.py`](src/grasp/prompts/tutor.py) o elige otro.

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
   git tag v0.5.1
   git push origin v0.5.1
   ```
   (O desde la web: **Releases → Draft a new release → Choose a tag → v0.5.1 → Publish release**.)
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
