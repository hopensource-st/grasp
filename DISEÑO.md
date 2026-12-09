# Diseño de Grasp

Cómo se construye lo que pide [REQUISITOS.md](REQUISITOS.md). Escrito con el mismo proceso que Grasp enseña: contratos, arquitectura, roles, fichas, datos, inmersión en lo difícil, cuellos de botella, decisiones y plan.

## Contratos

Lo que entra y sale de Grasp, antes de decidir cómo se hace por dentro.

### API local (la página habla con el servidor)

| Grupo | Operaciones | Qué entra y qué sale |
|---|---|---|
| Modelo de IA | `GET/POST /model`, `POST /model/api`, `POST /model/api/models` | El modelo elegido, la clave y la lista de modelos de una IA de internet |
| Conversaciones | `GET/POST/DELETE /conversations`, `GET/DELETE /conversations/{id}`, `DELETE /conversations/{id}/messages`, `GET /conversations/{id}/usage` | Conversaciones y mensajes guardados; el gasto de tokens de la última respuesta |
| Chat | `POST /conversations/{id}/chat` | Pregunta, modo (tutor, revisar, editar) y archivos → respuesta trozo a trozo |
| Proyecto | `GET/POST/DELETE /workspace`, `GET/POST /workspace/map`, `POST /workspace/check`, `POST /workspace/plan/step-done` | Carpeta abierta, perfil y archivos; el mapa; resultado de los tests; avanzar de paso |
| Desarrollo nuevo | `GET /process`, `POST /conversations/{id}/part-done`, `POST /conversations/{id}/draft/save` | En qué parte estás, si hay borrador y si se puede guardar; guardar la sección de la última respuesta del tutor; pasar el borrador a la carpeta abierta |
| Propuestas | `GET/DELETE /conversations/{id}/proposal`, `POST .../proposal/quiz`, `POST .../proposal/apply`, `POST /changes/undo` | Cambios propuestos con su diff; pregunta de comprensión; aplicar y deshacer |
| **Diseño (nuevo)** | `GET /design` | Diseño leído de `DISEÑO.md`: elementos, diagramas en Mermaid con su «cómo se lee» y avisos |
| | `POST /design/elements` (con `remove` para quitar), `POST /design/preview`, `POST /design/undo` | Una operación del editor (añadir, cambiar o quitar una ficha o una relación) → diseño actualizado o error con el motivo; la vista previa no guarda; deshacer, el último cambio. Quitar va por `POST` y no por `DELETE` porque una relación no tiene nombre: se identifica por sus cuatro campos |
| | `POST /design/scale` | Usuarios y acciones al día → peticiones por segundo (media y pico) y datos al año |
| | `POST /design/brief/{funcionalidad}` | El encargo para la IA de la persona, en texto |
| | `POST /design/review` | Avisos de código que no respeta el diseño |

### Contrato con la IA

`AIClient`: `stream_chat(mensajes) → trozos de texto`, `model`, `context_tokens`, `last_usage`. Dos implementaciones reales: Ollama (local) y la API compatible con OpenAI (internet). Es el único contrato con varias implementaciones, y por eso el único que se escribe como interfaz.

## Arquitectura de alto nivel

```mermaid
flowchart LR
  persona((Persona)) --> ventana[Ventana Grasp.exe<br/>pywebview]
  ventana --> pagina[Página<br/>HTML + JS en módulos]
  pagina -->|HTTP local| web[web/<br/>FastAPI]
  web --> app[app/<br/>casos de uso]
  app --> logic[logic/<br/>decide]
  logic --> domain[domain/<br/>conceptos]
  app --> effects[effects/]
  effects --> sqlite[(SQLite<br/>grasp.db)]
  effects --> carpeta[(Carpeta del proyecto<br/>código, REQUISITOS.md, DISEÑO.md)]
  effects --> ia[Ollama o IA de internet]
  effects --> pytest[pytest del proyecto]
```

Un solo proceso en el ordenador de la persona. No hay servidor compartido ni base de datos externa: la escala (una persona) no lo pide.

**Stack:** Python 3.12+ con FastAPI (API local con respuestas trozo a trozo; alternativa: Flask, sin streaming tan cómodo); pywebview (ventana de escritorio con WebView2 sin empaquetar un navegador; alternativa: Electron, mucho más pesado); SQLite (incluido en Python; alternativa: archivos JSON, sin consultas); Mermaid, marked, KaTeX y DOMPurify incluidos en la carpeta, para funcionar sin internet; PyInstaller para el `.exe`.

## Roles y carpetas

Cada pieza está en su carpeta por lo que **es**, no por el tema. La flecha apunta hacia dentro: `domain/` no conoce a nadie.

| Carpeta | Rol | Qué va | Puede importar |
|---|---|---|---|
| `domain/` | Dominio | Conceptos con sus reglas: conversación, proceso y partes, requisitos, diseño, propuesta de cambios, perfiles, avisos | Solo la librería estándar y `domain/` |
| `logic/` | Lógica | Decide sin tocar el exterior: qué se envía al modelo, leer su respuesta, analizar código, evaluar el diseño, dibujar diagramas | `domain/`, `prompts/` |
| `prompts/` | (Textos) | Todos los textos para el modelo: la personalidad de Grasp en un solo sitio | Nada |
| `effects/` | Efectos | Toca el mundo: carpeta del proyecto, SQLite, ajustes, fotos del paso, tests, clientes de IA | `domain/` |
| `app/` | Coordinación | Casos de uso: une lógica y efectos para cada operación | Todo lo anterior |
| `web/` | Frontera | FastAPI y la página: traduce peticiones a casos de uso y errores a respuestas | `app/`, `domain/` y los errores de `effects/` |
| `assembly.py` | Montaje | Crea las piezas reales a partir de la configuración y las conecta | Todo |
| `__main__.py` | Arranque | Prepara Ollama, arranca el servidor montado y abre la ventana | `assembly.py` |

```mermaid
flowchart LR
  web --> app
  app --> logic
  app --> effects
  logic --> domain
  logic --> prompts
  effects --> domain
```

El montaje está en `assembly.py` y no en `__main__.py` porque `__main__.py` abre la ventana (pywebview), que en Docker no existe: Docker arranca `uvicorn grasp.assembly:create_app --factory`. `tests/test_arquitectura.py` comprueba esta tabla.

## Fichas de clase

Las piezas principales de la estructura nueva (los tipos pequeños del dominio se ven en el código).

### Session
- Rol: coordinación
- Responsabilidad: recuerda el proyecto abierto (carpeta, perfil, foto del paso) y da acceso a sus documentos.
- Colabora con: Workspace, ProjectProfile, DocsStore, Snapshots
- Invariantes: sin carpeta abierta no hay perfil ni foto.

### ChatService
- Rol: coordinación
- Responsabilidad: atiende una pregunta: pide el contexto, habla con la IA y guarda la conversación.
- Colabora con: TutorContext, AIClient, ConversationStore, FileSelector, ProposalService

### TutorContext
- Rol: lógica
- Responsabilidad: decide qué mensajes se envían al modelo (modo, parte del proceso, secciones del diseño, archivos) sin pasarse de su memoria.
- Métodos: build(pregunta, modo, documentos, archivos, memoria): mensajes en orden
- Colabora con: MemoryPlan, Process, Design
- Invariantes: el total estimado nunca pasa de la memoria del modelo menos la reserva de la respuesta.

### ProposalService
- Rol: coordinación
- Responsabilidad: convierte la respuesta del modo Editar en cambios propuestos, los aplica con permiso y los deshace.
- Colabora con: ReplyParser, ChangePlan, Workspace
- Invariantes: sin plan no se propone ningún archivo de código nuevo; con «Lo escribo yo» activado, ningún archivo de código (los documentos y los tests, sí).

### ReplyParser
- Rol: lógica
- Responsabilidad: lee en la respuesta del modelo qué archivos cambiar y cómo (bloques con ruta, BUSCAR/REEMPLAZAR, secciones de Markdown).
- Colabora con: nadie

### ProjectService
- Rol: coordinación
- Responsabilidad: mapa de arquitectura, plan de pasos, «Comprobar» y «Paso hecho».
- Colabora con: Session, CodeStructure, FileDescriber, TestRunner

### DesignService
- Rol: coordinación
- Responsabilidad: aplica una operación del editor al diseño, lo guarda y devuelve diagramas y avisos.
- Métodos: view(): vistas, preview(operación): vistas sin guardar, save(operación): vistas, undo(): vistas
- Colabora con: Design, DesignChecks, Diagrams, DocsStore
- Invariantes: si una operación no vale, no se escribe nada; cada operación se aplica sobre el documento recién leído; solo se deshace si nadie ha tocado el documento después.
- Notas: en un proyecto del proceso antiguo, el primer cambio pasa las fichas y relaciones de REQUISITOS.md a DISEÑO.md con su texto tal cual, y deja una línea que dice adónde han ido.

### Design
- Rol: dominio
- Responsabilidad: el contenido de `DISEÑO.md` como tipos: contratos, sistema, fichas, relaciones, secuencias, estados, datos, decisiones y plan; se lee y se escribe sin perder nada.
- Métodos: parse(texto): Design, render(): texto, with_card(ficha, nombre_anterior), without_card(nombre), with_relation(relación), without_relation(relación), problems(): avisos de lo escrito a mano
- Colabora con: nadie
- Invariantes: cada ficha tiene un nombre único; una relación une fichas que existen; una multiplicidad es `1`, `0..1`, `*`, `1..*` o `n..m`; leer y volver a escribir deja el documento igual.

### Process
- Rol: dominio
- Responsabilidad: las partes del proceso (nivel sistema y nivel objetos, ciclo completo o corto) y en cuál está el proyecto según sus documentos.
- Métodos: full_cycle(xml): partes en orden, current_part(requisitos, diseño, xml): Part, system_number(parte): 1 a 9, is_local(requisitos): bool
- Colabora con: nadie
- Invariantes: una parte está hecha si su sección está en alguno de los dos documentos; los textos para el modelo no están aquí, sino en `prompts/process_scripts.py`.

### DesignChecks
- Rol: lógica
- Responsabilidad: avisos que se calculan sobre el diseño: cohesión, acoplamiento, ciclos, herencia, interfaces con una sola implementación, clases sin invariante, tablas sin clave, normalización, índices.
- Métodos: design_checks(fichas, relaciones): avisos, data_checks(modelo de datos): avisos
- Colabora con: Design, DataModel
- Notas: cada aviso dice qué pasa, por qué importa y cómo se suele arreglar. No son errores, son preguntas: el de la «y» solo salta si la «y» va seguida de un verbo (no cuando cierra una lista).

### DataModel
- Rol: dominio
- Responsabilidad: el modelo de datos como tablas, columnas y relaciones, leído de un `erDiagram` o de los CREATE TABLE de un `.sql`.
- Métodos: parse_er(código): modelo, parse_sql(texto): modelo, to_mermaid(): texto
- Colabora con: nadie
- Notas: Mermaid no tiene índices; en el diagrama se marcan con «índice» en el comentario de la columna.

### Diagrams
- Rol: lógica
- Responsabilidad: convierte el diseño en siete vistas (fichas, clases, secuencia, estados, entidad-relación, sistema y API) y añade a cada una su «cómo se lee».
- Métodos: design_views(requisitos, diseño): vistas, class_diagram(fichas, relaciones): Mermaid
- Colabora con: Design
- Notas: el diagrama de clases se calcula a partir de las fichas y la tabla de relaciones (agrupado por rol; un «Colabora con» sin relación se dibuja como «usa»); los demás son los bloques Mermaid del documento. Una vista vacía dice en qué parte del proceso se rellena.

### AIClient
- Rol: efectos (contrato)
- Responsabilidad: envía mensajes al modelo y devuelve la respuesta trozo a trozo.
- Colabora con: nadie
- Invariantes: si la IA no responde, lanza `OSError` con el motivo; nunca devuelve una respuesta vacía como si fuera buena.

### DocsStore
- Rol: efectos
- Responsabilidad: lee y escribe `REQUISITOS.md`, `DISEÑO.md` y `ARQUITECTURA.md` en la carpeta del proyecto.
- Colabora con: Workspace
- Notas: de momento lo hacen `Session` (leer) y `effects/architecture_map.py` (el mapa); se separa cuando llegue `DISEÑO.md`.

## Datos

Lo que Grasp guarda, en su carpeta de datos (`%LOCALAPPDATA%\Grasp`):

```mermaid
erDiagram
  conversations ||--o{ messages : tiene
  conversations {
    INTEGER id PK
    TEXT title "NOT NULL"
    TEXT updated_at "NOT NULL"
  }
  messages {
    INTEGER id PK
    INTEGER conversation_id FK "NOT NULL, índice"
    TEXT role "NOT NULL"
    TEXT content "NOT NULL"
  }
  descriptions {
    TEXT root PK
    TEXT path PK
    TEXT hash
    TEXT text
  }
```

- **Relacional (SQLite):** las conversaciones se leen siempre por conversación y en orden, y las descripciones por (carpeta, archivo): consultas simples con claves claras.
- **Índice de `messages.conversation_id`:** sin él, cada vez que se abría una conversación se recorría la tabla entera. Es el aviso «clave foránea sin índice» que Grasp enseña; se añadió en la reorganización (`messages_by_conversation`). Como Mermaid no tiene índices, en el diagrama se marca con «índice» en el comentario de la columna.
- **Archivos:** `settings.json` (modelo y clave de API), `window.json` (ventana), `fotos/` (código al empezar cada paso). En el proyecto: `REQUISITOS.md`, `DISEÑO.md` y `ARQUITECTURA.md`, legibles y editables a mano.

## Inmersión 1: que todo quepa en la memoria del modelo

**El problema:** cada mensaje lleva las instrucciones, la parte del proceso, `REQUISITOS.md`, el mapa y los archivos. Con `DISEÑO.md`, todo eso crece con el proyecto, y el modelo local tiene 9216 tokens.

**Solución:** `TutorContext` elige por secciones, sin IA:
1. Siempre: instrucciones, parte actual del proceso e **índice del diseño** (nombre y responsabilidad de cada ficha, decisiones del proyecto): pocas líneas.
2. Enteras, la sección de la parte actual si ya existe (el plan, por ejemplo), la de la parte anterior (de la que parte lo que se está haciendo: las fichas salen de los contratos), las decisiones, y las fichas que la pregunta nombra o que corresponden a los archivos marcados. Del resto, el título de cada sección.
3. El mapa entero si cabe; si no, la lista de archivos sin el diagrama; si tampoco, solo los archivos relevantes.
4. Después, los archivos, mientras quepan (como ahora).

**Compromiso:** el modelo puede no ver algo del diseño que importaba. Se acepta porque la alternativa (mandarlo todo) no cabe; el índice le dice qué existe, y las instrucciones le piden que diga qué sección le falta.

**Comprobación:** con un `DISEÑO.md` de 30 fichas, preguntar por una envía su ficha entera y del resto solo el índice; el total nunca pasa de la memoria.

**Cómo quedó:** `logic/document_context.py`, lógica pura. Los documentos pueden ocupar hasta 1/4 de la memoria del modelo y el mapa hasta 1/8; si no caben enteros, se resumen por secciones y, como último recurso, se cortan con un aviso. Los documentos de Grasp (unos 9.800 tokens enteros, más que toda la memoria del modelo local) pasan a ocupar unos 2.300.

## Inmersión 2: `DISEÑO.md` de ida y vuelta

**El problema:** el editor escribe `DISEÑO.md` y la persona también puede editarlo a mano; ninguno puede borrar lo del otro.

**Solución:** formato fijo y legible. Las fichas van como `### Nombre` con sus campos (`- Rol:`, `- Responsabilidad:`, `- Atributos:`, `- Métodos:`, `- Colabora con:`, `- Invariantes:`); las relaciones y las tablas, como tablas de Markdown; las secuencias, los estados y el sistema, como bloques Mermaid (ya son texto estándar y legible). `Design.parse` guarda tal cual todo lo que no reconoce (secciones nuevas, notas, párrafos), y `render` lo vuelve a poner en su sitio.

Las relaciones van en una tabla con estas columnas, en cualquier sección (si no hay, la primera relación crea `## Relaciones` al final). El ejemplo va dentro de un bloque de código: así Grasp no lo toma por una relación de verdad de este documento.

```markdown
| Desde | Relación | Hacia | Multiplicidad |
|---|---|---|---|
| Agenda | contiene | Contacto | 1 a * |
```

Los tipos son `usa`, `tiene`, `contiene`, `hereda de` e `implementa`; la multiplicidad, vacía o con sus dos extremos («1 a *», «0..1 a 1..*»).

Cómo se consigue sin perder nada: cada ficha y la tabla de relaciones **recuerdan su texto original** y lo devuelven tal cual mientras nadie las cambie; el resto del documento se guarda como texto. Solo lo que toca el editor se reescribe, con los saltos de línea del documento. Una ficha termina en el siguiente título, bloque de código o tabla, para que eso no acabe dentro de «Notas». Las operaciones del editor son métodos que devuelven un diseño nuevo o un `DesignError` con el motivo, escrito para la persona.

**Compromiso:** dentro de una ficha, el editor reescribe sus campos en orden fijo; el texto libre de una ficha se conserva como «Notas». Lo escrito a mano que no cumple las reglas (una relación con una ficha que no existe) no impide leer el documento: sale en `problems()`.

**Comprobación:** leer y volver a escribir cualquier `DISEÑO.md` lo deja igual; añadir una relación entre fichas que no existen da un error que explica por qué.

## Cuellos de botella

Qué se rompe primero si algo crece 10 veces:

- **Documentos 10 veces más grandes:** no caben en la memoria del modelo. Lo resuelve la inmersión 1.
- **Proyecto de 20.000 archivos:** la lista se corta en 2000 y el primer mapa hace una llamada a la IA por archivo (lento la primera vez). Si hace falta: describir solo el código, en segundo plano y en lotes.
- **Conversaciones muy largas:** ya se recorta lo antiguo; lo antiguo se olvida. Mejora pendiente: resumirlo.
- **Página:** `index.html` tenía 994 líneas y el editor la habría duplicado. Ya está partida en módulos de JavaScript.

## Decisiones del proyecto

Las convenciones que mantienen Grasp coherente (integridad conceptual). Cualquier cambio se comprueba contra ellas. Cada una puede llevar su motivo y lo que cuesta («Motivo: … Cuesta: …»); un aviso que se acepta a sabiendas se escribe aquí como «Aviso aceptado», con su motivo.

- **Lo calculable, sin IA:** diagramas, avisos, cuentas de escala, rutas, fases. La IA explica y pregunta; no decide lo que se puede calcular.
- **Los documentos del proyecto son la fuente de verdad:** `REQUISITOS.md` (qué), `DISEÑO.md` (cómo y plan), `ARQUITECTURA.md` (lo que hay). Grasp no guarda el diseño en otro sitio.
- **El plan vive en `DISEÑO.md`;** en proyectos antiguos se lee de `REQUISITOS.md`.
- **Nada sin permiso:** lo que propone la IA se aprueba antes de escribirse. El editor de diseño guarda directamente, porque es la propia persona quien edita.
- **Los textos para el modelo solo en `prompts/`.**
- **Interfaces solo con dos implementaciones reales** (hoy, `AIClient`). Nada «por si acaso».
- **`domain/` solo importa la librería estándar,** y un test lo comprueba.
- **Errores:** el código nuevo lanza errores con nombre y motivo (nunca `None` para «no encontrado»); la frontera los convierte en respuestas HTTP con un mensaje que se puede enseñar.
- **Nombres:** el código en inglés; los textos, los comentarios y la documentación en español de España, sin emojis.
- **Sin dependencias nuevas sin un motivo escrito;** el JavaScript va en módulos, sin compilación.
- **Grasp escribe el código; la persona puede escribirlo ella con «Lo escribo yo».** Motivo: depender de otra IA para el código (el antiguo «encargo») rompe el trabajo en dos herramientas, y un tope de líneas no distingue lo que se entiende de lo que no. Cuesta: es más fácil aprobar código sin entenderlo; lo compensan la línea que explica cada cambio, la predicción antes de «Comprobar», el checklist de cierre y la casilla para practicar.

## Plan de implementación

Versión 0.6.0. La parte A no cambia nada de lo que se ve: la red de seguridad son los tests.

- [x] Perfil Android: Kotlin, Java y XML en el mapa, enlaces entre layouts, código y manifiesto, avisos y nombres
  - Comprueba: dado un proyecto con `app/src/main/AndroidManifest.xml`, cuando se abre, entonces el perfil es Android y los XML están en el mapa
- [x] Requisitos y diseño por partes, deducidas de las secciones del documento
  - Comprueba: dado un documento con «## Objetivo», cuando se calcula la parte actual, entonces es «Requisitos funcionales»
- [x] Juntar los textos para el modelo en `prompts/`
  - Comprueba: dado el código de Grasp, cuando se buscan instrucciones al modelo fuera de `prompts/`, entonces no hay ninguna
- [x] Sacar de `_stream` el contexto del tutor a `logic/tutor_context.py`, como lógica pura
  - Comprueba: dados un modo, una parte del proceso y unos documentos, cuando se monta el contexto, entonces salen los mismos mensajes que antes
- [x] Partir `ChatController` en `Session`, `ChatService`, `ProposalService` y `ProjectService`
  - Comprueba: dados los tests actuales, cuando se ejecutan, entonces pasan sin cambiar lo que comprueban
- [x] Partir `code_edit.py`: leer la respuesta, fusionar Markdown, nombres, y aplicar o deshacer
- [x] Mover cada pieza a su carpeta por rol, montar en `assembly.py` y añadir el índice de `messages`
  - Comprueba: dado un archivo de `domain/`, cuando importa algo que no es de la librería estándar ni de `domain/`, entonces el test falla
- [x] Partir el JavaScript de `index.html` en módulos
- [x] Explorar: diagramas `erDiagram`, `sequenceDiagram`, `stateDiagram` y `flowchart` de Mermaid en la ventana de Grasp
  - Resultado (Mermaid 11.4.1): los cinco tipos que necesita «Ver diseño» (`classDiagram`, `sequenceDiagram`, `stateDiagram-v2`, `erDiagram` y `flowchart` con `subgraph` para el sistema) se dibujan bien, en tema claro y oscuro
  - Tildes: valen en clases, secuencias, estados y flowchart. En `erDiagram` no: una entidad con tilde va entre comillas (`"Línea de pedido"`) y los atributos, sin tildes. Lo que genere Grasp tiene que respetarlo
  - Pulsar un elemento: con `securityLevel: "strict"` Mermaid desactiva sus `click`, pero se puede escuchar el clic en el SVG. Cada elemento se reconoce así: clases `g.node#classId-<Nombre>-<n>`, flowchart `g.node#flowchart-<id>-<n>`, estados `g.node#state-<Nombre>-<n>` y participantes de secuencia `rect.actor[name]`. Las entidades usan `g#entity-<Nombre>-<uuid>`, pero el nombre pierde tildes y espacios, así que se reconocen por su texto
  - Diagrama con errores: Mermaid ponía un cartel de «Syntax error». Ahora se comprueba antes (`mermaid.parse`) y, si falla, se queda como código, que se puede leer y corregir
- [x] `Design`: `DISEÑO.md` como tipos, de ida y vuelta
  - Por ahora, fichas, relaciones y diagramas Mermaid (secuencias, estados, sistema, entidad-relación se leen como diagramas). Datos, decisiones y plan se guardan como texto hasta que llegue la función que los use
  - Comprueba: dado un `DISEÑO.md`, cuando se lee y se vuelve a escribir, entonces queda igual
  - Comprueba: dada una relación con una ficha que no existe, cuando se añade, entonces da un error que lo explica
- [x] `Process`: las nueve partes en dos niveles, ciclo completo o corto, y plan leído de `DISEÑO.md`
  - Decisiones: el alcance lo dice la línea «- Alcance: local, una persona» de Aclarar; el ciclo (paso del plan, funcionalidad nueva o cambio pequeño) se elige en un selector junto al modo, que solo sale con plan; en los proyectos del proceso antiguo, sus secciones cuentan por su equivalente («## Clases» son las fichas, «## Pseudocódigo» la secuencia) y el plan se sigue leyendo de `REQUISITOS.md` si está allí
  - Comprueba: dado un proyecto local de una persona, cuando llega la parte de escala, entonces se pide una sola línea
- [x] Contexto por secciones (inmersión 1)
  - Comprueba: dado un `DISEÑO.md` de 30 fichas, cuando se pregunta por una, entonces va su ficha entera y del resto solo el índice
- [x] «Ver diseño»: fichas, clases, secuencia, estados, entidad-relación, sistema y API, cada uno con su «cómo se lee»
  - `logic/diagrams.py` (sustituye a `design_view.py`, que no tenía botón), `app/design.py` con `GET /design`, y un panel con pestañas en la página, base del editor
- [x] Editor de diseño: panel con pestañas y formularios, vista en vivo y explicación al pulsar un elemento
  - Fase A: fichas y relaciones. Las tablas de datos y las secuencias, en una fase posterior (hay que leer y escribir Mermaid)
  - Comprueba: dada una ficha nueva en el formulario, cuando se guarda, entonces aparece en el diagrama y en `DISEÑO.md`
- [x] Calculadora de escala
  - `domain/scale.py` (cuentas puras, cada cifra con su cuenta y una frase de qué quiere decir), `POST /design/scale`, pestaña «Escala» en «Ver diseño» y un botón que escribe o sustituye «## Escala» en REQUISITOS.md (se deshace como el editor)
  - Comprueba: dados 1000 usuarios con 20 acciones al día, cuando se calcula, entonces salen unas 0,23 peticiones por segundo de media
- [x] Avisos del diseño y del modelo de datos (y diagrama entidad-relación a partir de los `.sql` del proyecto)
  - `domain/data_model.py`, `logic/design_checks.py`; los avisos salen en cada vista (diseño en Fichas y Clases y en la ficha que se edita; datos en Entidad-relación, también para «En el código»). Aceptar un aviso con un motivo llega con las decisiones del proyecto
  - Comprueba: dada una tabla sin clave primaria, cuando se evalúa, entonces sale el aviso con su porqué
- [x] Perfil por roles y test del import en los proyectos de la persona; avisos del manual en el código
  - `domain/roles.py` (una sola regla de las flechas para fichas, carpetas y test), perfil `ROLES` (se detecta con carpetas de tres roles o más), botón «Crear test de las flechas» que propone `tests/test_flechas.py` como cambio que se aprueba, y en `code_checks.py` los avisos del manual en Python y Java: dominio que toca el mundo, errores escondidos, textos mágicos repetidos y nombres que no dicen nada. Kotlin, más adelante
- [x] Decisiones del proyecto y «leer el diseño antes de proponer»
  - `domain/decisions.py` (la sección como tipos, de ida y vuelta), pestaña «Decisiones» con su formulario, «Aceptar con un motivo» en cada aviso (se guarda como decisión y el aviso pasa a «Aceptados»), el tutor nombra las decisiones que afectan a un cambio y no las contradice en silencio, y `logic/proposal_checks.py` avisa sin IA de clases sin ficha y de dependencias al revés en las propuestas
- [x] Predicción antes de «Comprobar», checklist de cierre y depuración en seis pasos
  - Predicción obligatoria con tres atajos y comparación con el resultado; checklist de cierre al pulsar «Paso hecho» (`logic/closing_checklist.py`: tests, test del import, errores tragados y nombres comprobados sin IA; avisa pero deja cerrar); con los tests en rojo, barra de depuración en seis pasos (`domain/debugging.py`) y el tutor ayuda solo en el paso actual
- [x] Modo Editar: documentos, tests y arreglos de hasta 10 líneas *(el límite se quitó después: ver «Lo escribo yo»)*
  - `logic/edit_limits.py` (sin IA): por archivo de código, como mucho 10 líneas cambiadas y ningún archivo nuevo; documentos y tests sin límite. Lo que se pasa se quita de la propuesta con su motivo (el resto se puede aplicar) y se invita a escribirlo y pedir «Revisar mi intento»; el modelo recibe el límite (`EDIT_LIMIT_NOTE`). El encargo llega en el paso siguiente
  - Comprueba: dado un cambio de 30 líneas en un archivo de código, cuando se propone, entonces no se aplica y se ofrece el encargo
- [x] «Desarrollo nuevo» (también sin carpeta) y arrancar en cada parte
  - Junto al modo, sin plan: «Pregunta suelta» (por defecto) o «Desarrollo nuevo». Sin carpeta, lo acordado va al borrador de la conversación (tabla `drafts`); «Parte hecha» guarda las secciones de la última respuesta del tutor y «Guardar en esta carpeta» pasa el borrador a los documentos (`app/new_development.py`). El tutor ya no pregunta lo que la persona ha contado: arranca con ello y marca sus suposiciones con *(supongo)*; las instrucciones generales pierden el orden de trabajo antiguo (requisitos con login y seguridad de golpe)
  - Comprueba: dada una conversación sin carpeta con la sección Aclarar en la última respuesta, cuando se pulsa «Parte hecha», entonces el borrador la guarda y la parte actual pasa a Requisitos
- [x] Grasp escribe el código, con el interruptor «Lo escribo yo»
  - Sin límite de líneas en Editar y sin encargo para otra IA: Grasp escribe el código, con permiso y siguiendo el diseño (sin plan no crea código nuevo; avisos de clases sin ficha y dependencias al revés). La casilla «Lo escribo yo», junto al modo y solo en Editar, deja fuera los archivos de código (`logic/write_myself.py`, sin IA) y el modelo recibe la regla (`WRITE_MYSELF_NOTE`)
  - Comprueba: dada una propuesta con un controlador y un test, cuando se aplica, entonces se escriben los dos; con «Lo escribo yo», solo el test, y el controlador sale con su motivo
- [x] Guía de consulta a partir del manual
  - Es el propio manual, en el repositorio (`docs/manual-diseno-orientado-a-objetos.pdf`) y enlazado desde las fuentes de `GRASP_PLAN.md`: se consulta allí, no dentro de Grasp
- [x] Cuatro tipos de trabajo con el plan hecho, y funcionalidades y reestructuraciones en su archivo de `cambios/`
  - Funcionalidad nueva, reestructurar, arreglar un fallo y cambio pequeño. Las dos primeras tienen archivo propio (`domain/work_item.py`) con un formulario por parte, como la calculadora de escala (`logic/part_forms.py`): para qué sirve, campos con ayuda, la sección y avisos al momento sin IA, y partes que se saltan con su motivo. Al terminar, «Integrar en DISEÑO.md» (`logic/work_integration.py`)
  - Comprueba: dada una funcionalidad con todas sus partes, cuando se integra, entonces sus fichas están en DISEÑO.md, sus pasos en el plan y queda una línea en «Historial de cambios»
