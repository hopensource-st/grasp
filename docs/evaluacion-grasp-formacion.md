# Evaluación de Grasp con lo aprendido en la formación

Qué mejorar en Grasp a partir de la parte básica de la formación (`docs/apuntes-formacion-diseno.md`,
sesiones 1 a 12). Dos frentes:

- **A. Cómo nos ayuda a diseñar**: lo que Grasp pregunta y pide en cada parte del proceso.
- **B. Su propio diseño**: qué manda al modelo, cuánto gasta y dónde pierde tiempo, sobre todo
  con modelos pequeños.

Es una propuesta: **no se ha tocado código**. Cada punto dice de qué sesión sale, qué pasa hoy
(con el archivo donde se ve), qué se propone, cuánto cuesta y cómo se comprueba que ha servido.

## Dónde seguir (8 de diciembre)

**Hecho:** B1 (medir el gasto), B6 (tiempo máximo con Ollama), el banco de pruebas al día con el
proceso por partes y una conversación larga, y los arreglos C1 y C2 de una conversación real.

**Pendiente antes de seguir:**
1. Reconstruir el exe (`build_exe.ps1`) y probar los arreglos de C1 en una conversación nueva.
2. Pasar el banco de pruebas (`evals/evaluar.py --modelo qwen2.5-coder:14b`) para ver que el modelo
   sigue los guiones nuevos de Escala y Seguridad. Usa Ollama: comprobar antes que no hay otras
   pruebas en marcha.

**Lo siguiente:** B2 + B4 (orden de los mensajes e historial desde la parte actual, recortado a
saltos), medido con el caso `conversacion_larga` del banco. Después B3, A0 y A11, con los puntos de
C3 que van con cada uno. El orden completo, en «Orden propuesto», al final.

---

## Lo que ya está bien y no hay que tocar

La formación también sirve para confirmar decisiones. Estas ya siguen lo aprendido:

- **El proceso de nueve partes ya es el marco de la sesión 1**, con su ligereza en proyectos
  locales (`domain/design_process.py`, `light_when_local`).
- **Contexto por secciones** (`logic/document_context.py`): si los documentos no caben, se manda
  el índice y las secciones que importan. Es la idea de «la caché nunca decide; el documento es
  la fuente de verdad».
- **Conexión nueva a Ollama en cada llamada** (`effects/ai/ollama.py`): según la sesión 2 sería un
  error, pero en local cuesta milisegundos frente a segundos de generación. No compensa cambiarlo.
- **Una sola carpeta abierta, guardada en memoria** (`app/session.py`): un servidor con estado,
  que la sesión 3 desaconseja para crecer. Grasp es de una persona en su ordenador, así que está
  bien. Conviene dejarlo escrito como decisión del proyecto, con su precio.
- **Un solo proceso, sin microservicios** (sesión 12): es un monolito modular por roles, con la
  flecha comprobada por un test. Es exactamente lo recomendado para un equipo de una persona.
- **Las decisiones con «Motivo» y «Cuesta»** (`domain/decisions.py`, en curso): es «nombrar el
  compromiso» de la sesión 1. Varias propuestas de abajo reutilizan ese formato.

---

## B. El diseño de Grasp: gastar menos y responder antes

Va primero porque se nota en todos los usos, y porque mejora los modelos pequeños sin cambiar lo
que enseña.

### Lo que se manda hoy en cada pregunta

Medido con `estimate_tokens` (1 token ≈ 3 caracteres):

| Pieza | Tokens | ¿Cuándo va? |
|---|---|---|
| Instrucciones del tutor (`TUTOR_PROMPT`) | ~1.150 | Siempre |
| Nota de la parte del proceso, con su formato | ~450 a 700 | Mientras se diseña |
| Instrucciones de Editar | ~570 (o ~300 las precisas) | En Editar |
| `REQUISITOS.md` + `DISEÑO.md` | Hasta 1/4 de la memoria | Siempre, si existen |
| Mapa (`ARQUITECTURA.md`) | Hasta 1/8 de la memoria | Siempre, si existe |
| Historial | **Todo lo que sobre** | Siempre |

Con el modelo ligero (16.384 tokens de memoria) se reserva un cuarto para la respuesta, y el resto
se llena entero en cuanto la conversación es un poco larga. Cada pregunta procesa unos 12.000
tokens.

### B1. Medir antes de cambiar nada (sesión 2: medir antes de culpar)

- **Hoy**: el gasto de cada respuesta solo se guarda con una IA de internet
  (`app/chat.py:148`, `last_usage`). Con Ollama no se sabe cuántos tokens se procesan ni cuánto
  se tarda en leer el contexto frente a lo que se tarda en escribir.
- **Propuesta**: leer lo que Ollama ya devuelve en su último trozo (`prompt_eval_count`,
  `prompt_eval_duration`, `eval_count` y `eval_duration`) y guardarlo igual que el gasto de la
  API. Añadir esas cifras al banco de pruebas (`evals/evaluar.py`).
- **Coste**: pequeño, en `effects/ai/ollama.py` y en el banco de pruebas.
- **Por qué primero**: sin estas cifras, B2 a B5 son suposiciones. Con ellas, cada cambio se
  puede comparar antes y después.

### Medido con B1 (8 de diciembre, `qwen2.5-coder:14b`, banco de pruebas al día)

| Qué | Tokens leídos | Leer | Escribir |
|---|---|---|---|
| Media de los 20 casos (una pregunta cada uno) | 1.613 | 0,4 s | 4,7 s (218 tokens) |
| Conversación larga, pregunta previa | 5.423 | 2,2 s | 1,2 s |
| Conversación larga, **la pregunta siguiente** | **5.417** | **2,3 s** | 4,2 s |

- **En conversaciones cortas, lo que tarda es escribir**, no leer: unas 12 veces más. Ahí B3 apenas
  ahorra tiempo (sigue valiendo para dejar memoria libre y que el modelo obedezca mejor).
- **En una conversación larga, la caché no sirve de nada:** la segunda pregunta vuelve a leer los
  5.417 tokens, igual que la primera. Es lo que preveía la nota 1: al recortar el historial de uno en
  uno, el principio cambia en cada turno. **B2 + B4 podrían ahorrar unos 2 segundos por pregunta** en
  conversaciones largas, y algo más en ordenadores más lentos. Pasan a ser lo siguiente.
- **En la conversación larga, el tutor se olvida del estilo:** da la clase entera (15 líneas) en vez
  de una pista. Con mucho historial, las instrucciones pesan menos. B4 (historial solo desde la parte
  actual) también debería ayudar aquí.
- **Una contradicción que confirma B3:** en Editar sin plan, aunque la persona ya esté en «Desarrollo
  nuevo», el tutor contesta «Elige "Desarrollo nuevo"». Lo manda `TUTOR_PROMPT` («si no te lo dice…»)
  porque en ese caso no recibe la nota de la parte, solo la de Editar.
- **Una pregunta para A0:** con Aclarar hecho y «no sé qué requisitos necesita, ¿me ayudas?», el tutor
  pregunta qué tiene que poder hacer cada usuario en vez de proponer un borrador. Encaja con «primero
  responde la persona», pero no cuando dice que no lo sabe.

### B2. Ordenar los mensajes de lo fijo a lo variable (sesión 5: la caché solo sirve si acierta)

- **Hoy**: `context_window` (`domain/conversation.py:75`) monta los mensajes así:

  ```
  instrucciones del tutor → documentos y mapa → material de esta pregunta (archivos, diff, error)
  → fase e instrucciones del modo → historial → pregunta
  ```

- **El problema**: Ollama reutiliza el trabajo ya hecho para la parte del principio que no ha
  cambiado desde la pregunta anterior (una caché por prefijo). En cuanto un mensaje cambia, todo
  lo que va detrás se vuelve a procesar. Como el material, la fase y las instrucciones cambian en
  cada pregunta y van **delante** del historial, el historial entero se vuelve a leer siempre.
  Es la invalidación de la sesión 5: la «clave» de la caché es el principio del mensaje, y lo
  estamos cambiando en cada petición.
- **Un segundo problema**: el comentario de `logic/tutor_context.py` dice que la fase y las
  instrucciones van al final porque los modelos pequeños hacen más caso a lo último que leen.
  Pero el historial va detrás, así que en realidad lo último es la conversación.
- **Propuesta**: ordenar de lo que menos cambia a lo que más:

  ```
  instrucciones del tutor → documentos y mapa (solo lo que no depende de la pregunta)
  → historial → material de esta pregunta → fase e instrucciones del modo → pregunta
  ```

  Ojo con un detalle: cuando los documentos no caben, las fichas que nombra la pregunta van
  enteras (`_relevant_card`). Esa parte depende de la pregunta y rompería la caché, así que debe
  pasar al tramo variable del final.
- **Qué se gana**: solo se procesa lo nuevo de cada turno, y las instrucciones vuelven a ser lo
  último que lee el modelo.
- **Coste**: medio. Toca `context_window`, `TutorContext.extra` y sus tests.
- **Cómo se comprueba**: con B1, `prompt_eval_count` del segundo turno debería bajar mucho, y el
  banco de pruebas debería obedecer igual o mejor.

### B3. Instrucciones del tutor más cortas y sin contradicciones (sesión 1: solo lo que cambia el diseño)

- **Hoy**: `TUTOR_PROMPT` (~980 tokens, `prompts/tutor.py`) va en cada pregunta.
  - *Ya resuelto* (commit 79ba399): describía el proceso antiguo y contradecía a la nota de fase.
    Ahora remite a las partes.
  - **Sigue llevando las reglas de nombres de todos los lenguajes** (línea 39: Python, Java,
    Kotlin, C#, recursos de Android), aunque el proyecto use uno solo.
- **Propuesta**:
  - Llevar las reglas de nombres a cada perfil (`layout_rules`), para que solo vaya la del
    lenguaje del proyecto.
  - Repasar el resto con el objetivo de unos 500 tokens: identidad, método y estilo.
- **Qué se gana**: unos 400 tokens menos por pregunta.
- **Coste**: bajo en código, pero hay que repasar con el banco de pruebas que el modelo sigue
  obedeciendo.

### B4. Historial con límite: la verdad está en los documentos (sesiones 3 y 5)

- **Hoy**: el historial se come toda la memoria que sobra (`app/chat.py:140`). Más historial
  significa respuestas más lentas, y en modelos pequeños una atención más diluida: lo importante
  se pierde entre mensajes viejos.
- **La idea de la formación**: el estado duradero no debe vivir en un sitio frágil (sesión 3) y
  las copias no deciden (sesión 5). En Grasp, lo acordado vive en `REQUISITOS.md` y `DISEÑO.md`;
  la conversación es solo el camino hasta ahí. Una vez guardada una sección, el modelo no
  necesita releer la discusión que la produjo.
- **Propuesta**: limitar el historial a una parte fija de la memoria (por ejemplo, un cuarto), o a
  los últimos turnos. Lo acordado ya va en los documentos.
- **Coste**: bajo. Es un número en `MemoryPlan`.
- **Riesgo**: perder contexto de una discusión todavía no guardada. Se ve en el banco de pruebas
  con conversaciones largas.

### B5. Las llamadas extra al modelo: menos y sin pisarse (sesiones 2, 8 y 10)

Hay tres llamadas al modelo aparte de la respuesta:

| Llamada | Cuándo | Qué cuesta |
|---|---|---|
| Elegir archivos (`app/file_selector.py`) | Cada pregunta con «elegir archivos» y sin archivos marcados | Una llamada entera más antes de responder |
| Describir archivos para el mapa (`app/describer.py`) | En segundo plano, cada vez que cambia un archivo | Compite con el chat por el modelo |
| Pregunta de comprensión (`app/proposals.py:121`) | Antes de aplicar cambios | Una llamada corta |

Con Ollama hay, por defecto, un solo hueco de trabajo para el modelo cargado. Si una de estas
llamadas se cuela entre dos preguntas, **borra la caché por prefijo** de la conversación (B2), y
si coincide con una respuesta, la retrasa.

- **Propuesta**:
  - **Elegir archivos sin IA primero** (escalera de la pereza): si la búsqueda por palabras
    (`keyword_match`, que ya existe) da un candidato claro, no llamar al modelo. Llamarlo solo si
    hay dudas.
  - **El mapa, en una cola de baja prioridad** (sesión 8): no describir archivos mientras hay una
    respuesta en marcha, y juntar varios archivos cambiados en una sola tanda.
- **Coste**: medio.
- **Cómo se comprueba**: con B1, contando llamadas por pregunta y el tiempo hasta la primera
  palabra.

### B6. Un tiempo máximo de espera al hablar con Ollama (sesiones 2 y 12: la red falla)

- **Hoy**: `stream_chat` abre la conexión sin tiempo máximo (`effects/ai/ollama.py:51`). Si Ollama
  se queda colgado, Grasp espera para siempre, sin error.
- **Propuesta**: un tiempo máximo generoso para la primera respuesta, con un mensaje claro si se
  supera. Es fallar alto y claro.
- **Coste**: mínimo.

---

## A. Cómo nos ayuda a diseñar

Los textos de cada parte están en `prompts/process_scripts.py`. Casi todo lo de la formación es de
**sistemas en red**, así que la regla general es: **en proyectos locales, nada nuevo o una
línea**; en proyectos en red, la pregunta completa. Grasp ya distingue los dos casos con la línea
«Alcance» de Aclarar.

También hay que cuidar no convertir cada parte en un examen. Una pregunta más por parte como
mucho, y solo si cambia el diseño.

### A0. Primero responde la persona, después corrige Grasp: «cuéntamelo a tu manera» o pregunta a pregunta

*Propuesta de la usuaria (2026-12-07).*

- **Hoy**: en cada parte, Grasp escribe enseguida la versión completa, con ejemplos, y pregunta si
  le parece bien. La regla actual (`PART_NOTE`, paso 2, en `prompts/process_scripts.py`) lo pide
  así: si la persona ha contado algo, aunque sea una frase, Grasp escribe la sección entera y
  rellena lo que falta como *(supongo)*. Además, los formatos de cada parte llevan filas de
  ejemplo («¿Cuántas personas la usan a la vez? | Una | ...»), que el modelo tiende a copiar como
  respuesta.
- **El problema**: la persona recibe opciones antes de haber pensado. Lo más fácil es decir «sí,
  me parece bien», y entonces no ha diseñado ella: ha aprobado el diseño de Grasp. Va contra la
  idea base del manual (primero se piensa) y contra la sesión 1 (las preguntas de aclarar hacen
  el trabajo de diagnóstico; quien las responde es quien aprende).
- **Propuesta**: al empezar cada parte se abre una ventana para que la persona cuente su idea
  antes de que Grasp diga nada. Hay **dos formas de responder, a elegir**, y en las dos Grasp
  corrige **lo que ella ha dicho**, sin dar opciones de primeras:
  1. **Las preguntas guía, fijas y sin IA.** Cada parte tiene su lista corta (de 3 a 6), escrita
     en el código junto a sus textos. Por ejemplo, en Aclarar:
     - ¿Qué problema resuelve, con tus palabras?
     - ¿Para quién?
     - ¿Dónde funcionará: en un ordenador o móvil de una persona, o en red para varias?
     - ¿Cuántas personas la usarán a la vez?
     - ¿Qué tiene que recordar entre usos?
     - ¿Qué es lo que más miedo te da que salga mal?
  2. **Forma A, «cuéntamelo a tu manera»** (la que sale por defecto). Un solo cuadro de texto
     libre. Las preguntas guía se ven al lado como recordatorio de qué conviene pensar, no como
     algo que rellenar. Es la forma natural cuando ya se tiene la idea en la cabeza.
  3. **Forma B, «pregunta a pregunta»**. Un botón cambia a un cuadro por pregunta. Ayuda cuando
     no se sabe por dónde empezar. Se puede dejar una en blanco o escribir «no lo sé»; Grasp le
     da una pista para pensarla, no la respuesta.
  4. **Grasp corrige sobre lo que ha contado**: qué está bien, qué falta, qué contradice a otra
     cosa que ha dicho o a una parte anterior, y por qué. Si en la forma A no ha tocado alguna de
     las preguntas guía, Grasp **le pregunta solo por esas** (como mucho dos a la vez), sin
     contestarlas por ella. La sección completa con el formato la escribe solo cuando la persona
     lo pide o pulsa «Parte hecha».
  5. **Al guardar**, la sección se monta con lo que ha dicho la persona, corregido, no con
     suposiciones de Grasp.
- **Por qué dos formas**: la pregunta a pregunta asegura que se piensa todo, pero puede parecer un
  trámite. La libre respeta cómo piensa cada cual y suele dar respuestas más ricas, pero es más
  fácil dejarse algo. Con las preguntas guía a la vista y Grasp preguntando solo por lo que falte,
  la forma libre conserva lo bueno de la otra.
- **Ya hay piezas parecidas**: la calculadora de escala (`web/static/js/design.js`) es un
  formulario sin IA para una parte, y el editor de fichas y relaciones lo es para las partes de
  objetos. El cuestionario generaliza esa idea a las partes de texto (Aclarar, Requisitos,
  Contratos, Arquitectura, Datos, Cuellos de botella).
- **Cambios de texto que acompañan**:
  - En `PART_NOTE`, quitar «escribe la versión completa... con *(supongo)*». En su lugar: corregir
    las respuestas y no escribir la sección hasta que la persona lo pida o pulse «Parte hecha».
  - Quitar las filas de ejemplo de los formatos, o dejarlas con contenido que no se pueda copiar
    (`| (pregunta) | (respuesta) | (qué cambia) |`).
  - Cada pregunta nueva de A2, A3, A7, A8 y A9 entra como una pregunta guía más de su parte. Las
    de A1, A4, A5 y A6, solo en proyectos en red.
  - Una instrucción para la forma libre: comparar lo contado con las preguntas guía y preguntar
    solo por las que no ha tocado.
- **Qué se gana**:
  - En aprendizaje: la persona piensa antes de ver ninguna respuesta.
  - En tokens: las preguntas no gastan ni una llamada al modelo. Hoy, abrir una parte cuesta un
    turno del modelo para explicar y preguntar, y otro para corregir. Con la ventana queda un solo
    turno, el de corregir (en la forma B, con las respuestas ya ordenadas por pregunta).
  - Con modelos pequeños: corregir respuestas concretas es una tarea más acotada que inventar una
    sección entera, así que se equivocan menos.
- **Coste**: medio. Hacen falta las preguntas guía de cada parte (contenido), la ventana con sus
  dos formas (un formulario como el de la escala, con un botón para cambiar de forma), un endpoint
  que mande lo contado al chat como un mensaje ordenado, y cambiar `PART_NOTE`.
- **Cómo se comprueba**: en el banco de pruebas, con las dos formas:
  - la primera respuesta de Grasp no contiene la sección completa y sí cita lo que ha dicho la
    persona;
  - en la forma libre, si falta una pregunta guía, Grasp pregunta por ella sin responderla.

### A1. La pregunta que se repite: ¿qué cuesta que esto vaya mal? (sesiones 4, 5, 6, 9, 10 y 11)

La idea más repetida de la formación: no se elige para todo el sistema, sino **dato a dato y pieza
a pieza**, según lo que cuesta que vaya mal.

- **Hoy**: la parte Datos pide relacional o no relacional para toda la aplicación y un diagrama
  de entidades.
- **Propuesta**: en proyectos en red, añadir a Datos una tabla corta por dato importante:

  | Dato | Cómo se accede | ¿Qué cuesta que esté mal o viejo? | Dónde vive, caché y coherencia |
  |---|---|---|---|
  | Reservas | Por pista y día; se cruzan con vecinos | Mucho: dos reservas para una pista | Relacional, sin caché, coherencia fuerte |

  Es la tabla del polideportivo de las sesiones 4 a 6. Junta en una sola pregunta tres lecciones.
- **En local**: no aplica (una línea: «una base local; todo coherente»).

### A2. Requisitos: el no funcional que manda y compromisos con precio (sesión 1)

Ya estaba en la bandeja de los apuntes.

- Marcar uno o dos requisitos no funcionales como «manda» y decir qué decisión de arquitectura
  sale de cada uno.
- Escribir los compromisos con el mismo formato que las decisiones del proyecto
  (`domain/decisions.py`): **qué se elige, Motivo y Cuesta**. Así Grasp puede leerlos y, más
  adelante, pasarlos a «Decisiones del proyecto» sin reescribirlos.
- En Aclarar, avisar de que una pregunta cuya respuesta no cambia nada sobra.

### A3. Escala: en local, el recurso escaso (sesión 1)

- **Hoy**: en local, una línea: «la escala no condiciona el diseño».
- **Propuesta**: preguntar cuál es el recurso que se acaba antes (memoria, disco, batería, el
  contexto de un modelo, el tiempo de una consulta). Sigue siendo una línea, pero obliga a
  pensarlo.

### A4. Arquitectura en red: dónde vive el estado y qué pasa si algo falla (sesiones 2, 3, 6, 8 y 12)

- **Propuesta**, solo en proyectos en red, dos líneas más debajo del diagrama:
  - **Estado**: ¿el servidor recuerda algo entre peticiones? Si es así, ¿qué pasaría con dos
    servidores?
  - **Fallos**: por cada pieza externa (base de datos, correo, pagos, API de otro), qué hace la
    aplicación si falla o va lenta: dar un error claro, seguir con lo que tiene o dejarlo para
    después en una cola. Es CP o AP (sesión 6) sin decir «CAP».

### A5. Contratos: errores con significado y operaciones que se pueden repetir (sesiones 8, 9 y 10)

- **Hoy**: la tabla de Contratos ya tiene una columna «Errores».
- **Propuesta**, en proyectos en red:
  - Pedir que cada error diga cómo lo verá el cliente (por ejemplo, 409 «la pista ya está
    reservada»), no solo su nombre.
  - Una columna «¿Repetir es seguro?» para las operaciones que crean o cobran algo: qué pasa si
    el cliente reintenta (idempotencia).
  - Una línea sobre qué operaciones necesitan límite de ritmo (inicio de sesión, crear, buscar).

### A6. Secuencia: qué necesita la persona ya y qué puede esperar (sesiones 2 y 8)

- **Hoy**: la secuencia marca SEGURIDAD y COSTE.
- **Propuesta**: en proyectos en red, marcar también qué pasos van **en síncrono** (la persona
  necesita la respuesta ya) y cuáles pueden ir **después** (por cola), y contar las llamadas por
  red de la acción principal.

### A7. Cuellos de botella: medir primero y subir la escalera de uno en uno (sesiones 3, 5, 7, 11 y 12)

- **Hoy**: qué se rompe con 10 veces más carga y qué se haría.
- **Propuesta**: que «qué se haría» siga la escalera de la pereza de la formación, en orden, y
  diga en qué peldaño está el problema:

  > índice o consulta mejor → máquina más grande → caché → réplicas de lectura → particionar;
  > monolito modular → separar una pieza.

  Y antes de proponer nada, decir dónde se va el tiempo de la acción principal.

### A8. Inmersión: elegir primero la parte difícil (sesión 1)

- **Hoy**: la inmersión recorre siempre las mismas subpartes de objetos.
- **Propuesta**: abrirla con «¿cuál es la parte más difícil de esta aplicación y por qué?», y
  dedicar ahí la mayor parte del detalle.

### A9. Las invariantes deciden las fronteras (sesiones 4, 7 y 12)

Una idea que el manual ya tiene y que la formación refuerza mucho: **lo que una regla necesita
ver junto se queda junto** (en la misma tabla con su restricción, en la misma partición, en el
mismo módulo).

- **Propuesta**: en la evaluación de Cuellos de botella (acoplamiento, cohesión e integridad),
  añadir una pregunta: ¿alguna invariante necesita datos de dos módulos distintos?
- **Más adelante, sin IA**: `logic/design_checks.py` podría avisar si una invariante de una ficha
  nombra clases de otro módulo. Es solo una idea, que habría que diseñar.

### A10. Dónde poner lo aprendido para que no gaste tokens

Si cada concepto de la formación va en los textos de las partes, el contexto crece. La regla para
no pasarse:

- **En el texto de la parte**: solo la pregunta y el formato de esa parte (lo de A1 a A9).
- **En la guía de consulta**: el resto, para leerlo cuando se quiera. La guía es el manual en el
  repositorio (`docs/manual-diseno-orientado-a-objetos.pdf`) y estos apuntes (`docs/apuntes-formacion-diseno.md`),
  no una parte de Grasp. Así Grasp enseña sin mandarle al modelo la formación entera en cada pregunta.

### A11. Pensar como una desarrolladora: las preguntas de ingeniera

*Propuesta de la usuaria (2026-12-07).*

Más allá de rellenar partes, lo que Grasp quiere enseñar es **un modo de pensar**. La formación lo
resume en unas pocas preguntas que una desarrolladora con experiencia se hace sola, en cualquier
parte del diseño (son las ideas que se repiten, del cierre de los apuntes):

| Pregunta de ingeniera | De dónde sale |
|---|---|
| ¿Qué cuesta que esto vaya mal? ¿Qué es peor, equivocarse o no contestar? | Sesiones 4, 5, 6, 10 y 11 |
| ¿Qué pasa si esta pieza falla o va lenta? | Sesiones 2, 6, 8 y 12 |
| ¿Qué se rompe primero con 10 veces más? | Sesiones 1, 3 y 7 |
| ¿Dónde está la verdad de este dato? ¿Esto es el dato o una copia? | Sesiones 5, 7 y 11 |
| ¿Qué regla tiene que cumplirse siempre, y qué necesita ver junto? | Sesiones 4, 7 y 12 |
| ¿Hay algo más sencillo que funcione? ¿Lo he medido? | Sesiones 2, 3, 5, 7, 11 y 12 |
| ¿Qué gano, qué pierdo y por qué compensa? | Sesión 1 |

- **Propuesta**:
  - **Que Grasp las haga, no que las explique.** Cuando corrige una parte, en vez de dar la
    conclusión («aquí hace falta una caché»), hace la pregunta de ingeniera que lleva a ella («¿qué
    pasa si 500 personas piden esto a la vez?»). Una por respuesta como mucho, la que más importe
    en ese momento.
  - **Nombrarlas siempre igual**, para que la persona las reconozca y acabe haciéndoselas sola.
    Por ejemplo: «Pregunta de ingeniera: ¿qué pasa si falla?».
  - **Retirar la ayuda poco a poco.** Cuando la persona ya se hace una pregunta por su cuenta (la
    responde en lo que cuenta sin que se la pidan), Grasp deja de hacérsela. Es la forma de pasar
    de que Grasp piense por ella a que piense ella.
  - **Una tarjeta para tener a mano**: las siete preguntas en la guía de consulta (A10), en una
    página imprimible.
- **Coste**: bajo en código (una lista fija y una línea en las instrucciones de corrección). Retirar
  la ayuda es más difícil: necesita que Grasp recuerde qué preguntas ya se hace la persona. Se
  puede dejar para después.
- **Tokens**: la lista ocupa poco, y solo va mientras se diseña.

### A12. Dibujar en papel, guiado

*Propuesta de la usuaria (2026-12-07).*

Dibujar a mano obliga a pensar de otra forma que escribir: hay que decidir qué es una caja, qué
toca a qué y qué viaja por cada flecha. Las fichas CRC del curso de diseño orientado a objetos son
justo eso: tarjetas de papel.

- **Propuesta**: en las partes que tienen dibujo, Grasp ofrece «¿Lo dibujamos en papel primero?» y
  guía el dibujo **paso a paso**, de uno en uno, esperando a que la persona diga «hecho»:

  | Parte | Qué se dibuja | Pasos guiados, por ejemplo |
  |---|---|---|
  | Arquitectura | Cajas y flechas | 1. Una caja por cada pieza grande (quien usa la aplicación, la interfaz, la lógica, los datos, servicios de fuera). 2. Une con una flecha lo que habla con quién. 3. Escribe encima de cada flecha qué viaja. 4. Marca con una X lo que pasaría si esa flecha se corta |
  | Datos | Tablas y líneas | 1. Un rectángulo por cada cosa que hay que recordar. 2. Dentro, sus datos, y subraya el que la identifica. 3. Une con una línea las que se relacionan y escribe «1» o «muchos» en cada punta |
  | Fichas | Tarjetas CRC | 1. Una tarjeta por clase, con su nombre arriba. 2. A la izquierda, lo que sabe y hace. 3. A la derecha, con quién colabora. 4. Si no cabe en la tarjeta, hace demasiado |
  | Secuencia | Columnas y flechas en el tiempo | 1. Una columna por pieza, de izquierda a derecha. 2. Bajando, una flecha por cada mensaje, en orden. 3. Rodea el paso donde se valida algo |
  | Estados | Círculos y flechas | 1. Un círculo por cada etapa. 2. Una flecha por cada cambio, con lo que lo provoca. 3. ¿Hay alguna etapa de la que no se sale? |

- **Después del papel, comparar** (sin necesidad de que el modelo vea la foto):
  1. La persona pasa su dibujo a Grasp: en el editor de fichas y relaciones que ya existe, o como
     una lista sencilla («Interfaz → Lógica: la reserva»).
  2. Grasp dibuja su versión en pantalla con Mermaid y señala las diferencias: una pieza que no
     está, una flecha al revés, algo que viaja sin validar.
  3. Corrige sobre el dibujo de la persona, como en A0.

  Si algún día se usa un modelo que lee imágenes, se podría subir la foto del papel. Los modelos
  locales de ahora (`qwen2.5-coder`) no las leen, así que la propuesta no depende de eso.
- **Ya hay una pieza que sirve**: «Ver diseño» explica cada vista con su «cómo se lee»
  (`logic/diagrams.py`). Los pasos de «cómo se dibuja» son ese mismo texto al revés, y pueden vivir
  a su lado.
- **Una plantilla para imprimir**: una hoja con los marcos vacíos de cada dibujo y las preguntas
  de ingeniera (A11) en el margen. Es lo más barato de todo y no gasta tokens.
- **Coste**: bajo a medio. Los pasos son textos fijos, sin IA. Comparar dibujos se apoya en el
  editor y en los diagramas que ya existen.

---

## C. Fallos vistos usando Grasp

Salen de una conversación real (8 de diciembre, `qwen2.5-coder:14b`, carpeta vacía): una aplicación
Android de calendario menstrual, local, de Aclarar a Contratos, en 44 mensajes. Cada punto dice qué
pasó (con el mensaje), la causa si se ha comprobado y el arreglo propuesto. **C1 y C2, hechos** (8 de
diciembre, ver `NOTAS_DEV.md`); C3 sigue pendiente con sus propuestas.

### C1. Arreglos de Grasp, sin IA y baratos

1. **Local sin guion.** El modelo escribió `Alcance: local, una persona` sin `- ` delante, y
   `is_local` (`domain/design_process.py`, `SCOPE`) solo lo reconoce con guion (comprobado). Escala
   no se aligeró y el tutor hizo cuentas para una persona. *Arreglo:* aceptar la línea con o sin
   guion. *Comprueba:* dada «Alcance: local» sin guion, cuando se lee, entonces es local.
2. **«Parte hecha» tropieza con la pregunta de comprensión.** `part_done` (`app/new_development.py`)
   mira la última respuesta del tutor, y era la corrección de la pregunta antes de aplicar, sin la
   sección. Salió «La última respuesta no trae la sección…» y la persona no entendía qué faltaba
   (mensaje 17). *Arreglo:* buscar hacia atrás la última respuesta que traiga la sección de la parte
   actual, y si no hay ninguna, un mensaje que diga qué pedir.
3. **El tutor dice «Parte hecha.» sin que nada se guarde** (mensajes 8, 10, 18, 20, 22): a «Estoy
   de acuerdo» contesta «Parte hecha.» y «Siguiente parte: Requisitos.», sin guardar. *Arreglo:* el
   guion le prohíbe anunciarlo (lo hace el botón); y si en Desarrollo nuevo la persona escribe que
   está de acuerdo, Grasp le recuerda el botón sin IA.
4. **Pedir guardar en modo Tutor no hace nada** (mensajes 39 a 44): «inclúyelo en el documento»,
   «escríbelo tú en el md», «quiero que lo añadas tú»; el tutor repite el documento entero tres
   veces. *Arreglo:* si en Tutor se pide guardar o añadir al documento, Grasp dice cómo («Parte
   hecha» o el modo Editar). Además, los contratos van en `DISEÑO.md` y el tutor aceptó
   `REQUISITOS.md` sin corregirlo.
5. **Copia la plantilla como contenido** (mensajes 2 a 22): «El problema con sus palabras, en una o
   dos frases. Después, de 3 a 5 preguntas…», «# Nombre de la aplicación», la fila de ejemplo
   «basta con SQLite»; la columna «Qué cambia» con relleno («Específico público», «Amplia
   funcionalidad»). Causa: el formato de `prompts/process_scripts.py` mezcla instrucciones con el
   esqueleto. *Arreglo:* separarlas (instrucciones fuera, esqueleto con huecos claros) y un aviso
   sin IA si una sección trae frases de la plantilla.
6. **Código Python en una aplicación Android** (mensaje 28): con la carpeta vacía no se detecta el
   perfil. *Arreglo:* sin perfil, deducir Android de Aclarar o del primer mensaje.

### C2. Guiones del tutor

7. **Escala: hace las cuentas él, y mal** (mensaje 24): «0.00011574 segundos por acción» (eran
   peticiones por segundo), «1.825.000 bytes = 1,825 KB» (son 1,8 MB). Va contra «lo calculable,
   sin IA». *Arreglo:* el guion de Escala manda a la calculadora y solo comenta lo que sale.
8. **Seguridad: «no hay riesgos en una aplicación local»** (mensaje 20). Con datos de salud es
   falso: la copia automática de Android (`allowBackup`) los sube a la nube, contra «control
   total»; faltan cifrado, bloqueo y exportar o borrar todo. *Arreglo:* añadir a la lista de
   Seguridad los riesgos de datos sensibles en local (copias, cifrado, exportar y borrar).
9. **Corrección de la pregunta de comprensión demasiado larga** (mensaje 16): bloque de código y la
   tabla repetida. *Arreglo:* el guion de la corrección con un máximo medible (p. ej. 60 palabras,
   sin código).

### C3. Van con otras propuestas

10. **Inventa respuestas en Aclarar sin marcarlas** (mensaje 2: «Mujeres», «presión arterial,
    peso», «alertas: sí»), y no pregunta cuando el mensaje llega cortado (mensaje 3). Con **A0**:
    primero responde la persona; lo supuesto, con *(supongo)*.
11. **Reescribe secciones y documentos enteros en cada turno** (Aclarar tres veces,
    `REQUISITOS.md` cinco, unos 2.500 tokens cada vez: según B1, cerca de un minuto de espera).
    Con **B3**: escribir solo la sección que cambia; Grasp ya sabe encajarla.
12. **Se salta partes con mucho historial** (mensaje 28: de Escala a Arquitectura, con código; la
    persona tuvo que pegarle «parte 4 de 9: Contratos»). Igual que el caso largo del banco. Con
    **B4**: historial desde la parte actual.
13. **Contratos flojos** (mensajes 30 a 38): «endpoints» en una aplicación local; mezcla lo que pide
    la persona con lo que la aplicación hace sola (la persona lo vio en `obtener_periodos` y
    `calcular_estadisticas`, y el tutor no le explicó la diferencia); errores vacíos (solapes,
    duración cero, fechas futuras) y salidas vagas («resultado de la operación»). Con **A5 y A11**:
    preguntas guía («¿quién la llama: la persona o la propia aplicación?», «¿qué puede ir mal?»).
14. **No ve requisitos que se pisan** (mensaje 22): «comprimir cada 6 meses», «resúmenes anuales»
    y «borrar dejando el último año», a la vez. Con **A11**: una pregunta de ingeniera de revisión
    («¿algún requisito dice lo mismo que otro o lo contradice?»).
15. **Menores:** mezcla «usted» y «tú»; «el usuario» en masculino. Con **B3**: una línea en
    `TUTOR_PROMPT` (tú, y «la persona»).

---

## Revisión crítica: cuánto vale cada propuesta

Repaso honesto, punto por punto, después de escribirlas todas.

| Propuesta | Veredicto | Matiz |
|---|---|---|
| B1 Medir | Sólida | Barata, y sin ella no se puede juzgar lo demás. Ollama ya devuelve las cifras |
| B2 Orden de los mensajes | Probablemente el mayor ahorro, **pero hay que confirmarlo con B1** | Ver nota 1: sola rinde poco en conversaciones largas; necesita B4 |
| B3 Instrucciones más cortas | Razonable, ahorro modesto | Unos 400 tokens son un 3 % de la memoria del modelo ligero. Vale la pena por lo barata que es, no por el ahorro |
| B4 Límite al historial | Razonable, **con un cambio** | Ver nota 2: mejor cortar por partes del proceso que por un número de tokens |
| B5 Llamadas extra | Razonable, impacto por confirmar | La búsqueda por palabras es floja (pide dos palabras en común) y podría elegir peores archivos. La cola del mapa importa si se edita código mientras se chatea, que es justo lo que pasa en «Paso a paso». Decidir con B1 |
| B6 Tiempo máximo | Sólida | Ver nota 3: el tiempo máximo tiene que ser para empezar a responder, no para la respuesta entera |
| A0 Contar primero | La de más valor para enseñar | Para que no parezca un trámite: «cuéntamelo a tu manera» por defecto, con la opción de ir pregunta a pregunta |
| A1, A4, A5, A6 | **Necesarias para la siguiente etapa** | Hoy los proyectos son casi todos locales, pero Grasp tiene que poder diseñar herramientas en línea para otras personas (ver nota 4). Se diseñan ya como preguntas guía de A0 y solo se activan con «Alcance: en red» |
| A2, A3, A7, A8, A9 | Razonables | Aplican también en local. Son las que merecen entrar primero |
| A9 (aviso sin IA) | Más fácil de lo que parecía | Las fichas ya se leen como datos: basta con buscar nombres de clases de otro módulo dentro de sus invariantes |
| A10 Guía de consulta | Hecha | Es el manual y los apuntes en el repositorio: la formación entera, sin gastar tokens |
| A11 Preguntas de ingeniera | Mucho valor, poco coste | Es el centro de «enseñar a pensar». La parte cara (retirar la ayuda poco a poco) puede esperar |
| A12 Dibujar en papel | Valiosa y barata | No necesita IA para los pasos ni que el modelo lea imágenes. Empezar por la plantilla imprimible y los pasos de Arquitectura y Fichas |

**Nota 1: B2 y B4 van juntas.** La caché por prefijo solo acierta si el principio del mensaje no
cambia. Cuando la conversación llena la memoria, Grasp quita el mensaje más antiguo en cada turno.
Eso cambia lo que va justo detrás de los documentos, y la caché falla igual que ahora. Para que B2
rinda, el historial tiene que recortarse **a saltos y no de uno en uno**: cuando se llena, se quita
un trozo grande de golpe, y los siguientes turnos vuelven a acertar.

**Nota 2: cortar el historial por partes del proceso.** Grasp arranca cada parte con lo que la
persona ha contado, así que dentro de una parte la conversación sí importa. Lo que no hace falta
es la discusión de las partes ya guardadas, porque ya está en los documentos. Mejor regla que «un
cuarto de la memoria»: **historial desde que empezó la parte actual, más los documentos**. Es una
frontera natural, coincide con el recorte a saltos de la nota 1 y se explica fácil.

**Nota 3: el tiempo máximo de B6.** Con un modelo que no estaba cargado, o que va en parte por el
procesador, la primera palabra puede tardar más de medio minuto. El tiempo máximo tiene que cubrir
la carga del modelo (por ejemplo, dos minutos hasta el primer trozo) y no cortar una respuesta
larga que ya está llegando.

**Nota 4: el proceso entero importa porque Grasp crecerá a herramientas en línea.** Si más
adelante Grasp tiene que ayudar a diseñar aplicaciones que usen otras personas por internet,
todo lo de la formación que ahora parece «solo en red» (estado, fallos, coherencia, colas, límites,
API) pasa a ser central. Lo razonable no es dejarlo fuera, sino tenerlo diseñado como preguntas
guía que se activan con la línea «Alcance: en red» de Aclarar. Así los proyectos locales no cargan
con ello, y los de red lo tienen desde el principio. Para probarlo hará falta un proyecto de prueba
en red en el banco de pruebas (por ejemplo, el polideportivo de los apuntes).

## Orden propuesto

| Orden | Qué | Por qué en este orden |
|---|---|---|
| ~~1~~ | ~~**B1** Medir~~ y ~~**B6** tiempo máximo~~ | Hechos (8 de diciembre), con el banco de pruebas al día |
| ~~2~~ | ~~**C1** y **C2**: arreglos sin IA y guiones (puntos 1 a 9)~~ | Hechos (8 de diciembre) |
| 3 | **B2** Orden de los mensajes, junto con **B4** historial por partes y recortado a saltos | Medido: la caché no sirve en conversaciones largas (unos 2 s por pregunta); también ayuda a C3.12 |
| 4 | **B3** Instrucciones más cortas y sin contradicciones, con C3.11 y C3.15 | Ahorra poco tiempo, pero quita la contradicción de Editar sin plan |
| 5 | **A0** Primero cuenta la persona, con C3.10 | Es la de más valor para enseñar |
| 6 | **A11** Preguntas de ingeniera, **A2, A3, A7, A8 y A9** como preguntas guía de A0, con C3.13 y C3.14 | El modo de pensar, y lo que también sirve en local |
| 7 | **A12** Dibujar en papel: plantilla imprimible y pasos de Arquitectura y Fichas | Barato y sin IA; el resto de dibujos después |
| 8 | **A1, A4, A5 y A6** como preguntas guía solo en red, con el polideportivo como proyecto de prueba | Preparar la etapa de herramientas en línea (nota 4) |
| 9 | **B5** Llamadas extra sin IA o en cola | Solo si B1 muestra que pesan |
| Más adelante | Aviso automático de invariantes (A9), retirar la ayuda poco a poco (A11) y leer fotos del papel (A12) | Hay que diseñarlos antes, o dependen de modelos que aún no se usan |

Cada paso, con su sección en `NOTAS_DEV.md` y su comprobación en el banco de pruebas.

## Decisiones pendientes

1. ~~Si se empieza por B o por A~~: por B (B1 y B6 hechos).
2. Para A: si las preguntas nuevas van solo en proyectos «en red» o también, en versión corta, en
   los locales.
3. Para B4: si Grasp puede dejar fuera la parte vieja de la conversación, ya que lo acordado vive
   en los documentos.
4. Para A0: si la persona dice que no sabe (p. ej. «no sé qué requisitos necesita»), ¿el tutor
   propone un borrador o sigue preguntando? En el banco, hoy pregunta.
