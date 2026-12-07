# Evaluación de Grasp con lo aprendido en la formación

Qué mejorar en Grasp a partir de la parte básica de la formación (`docs/apuntes-formacion-diseno.md`,
sesiones 1 a 12). Dos frentes:

- **A. Cómo nos ayuda a diseñar**: lo que Grasp pregunta y pide en cada parte del proceso.
- **B. Su propio diseño**: qué manda al modelo, cuánto gasta y dónde pierde tiempo, sobre todo
  con modelos pequeños.

Es una propuesta: **no se ha tocado código**. Cada punto dice de qué sesión sale, qué pasa hoy
(con el archivo donde se ve), qué se propone, cuánto cuesta y cómo se comprueba que ha servido.

---

## Lo que ya está bien y no hay que tocar

La formación también sirve para confirmar decisiones. Estas ya siguen lo aprendido:

- **El proceso de nueve partes ya es el marco de la sesión 1**, con su ligereza en proyectos
  locales (`domain/process.py`, `light_when_local`).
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

- **Hoy**: `TUTOR_PROMPT` (~1.150 tokens, `prompts/tutor.py`) va en cada pregunta y tiene dos
  problemas:
  - **Describe el proceso antiguo** (línea 12: «1. Requisitos, 2. Diseño: fichas, arquitectura,
    pseudocódigo, stack..., 3. Paso a paso»), mientras la nota de fase describe el de nueve
    partes. A un modelo pequeño, dos órdenes contradictorias le confunden.
  - **Lleva las reglas de nombres de todos los lenguajes** (línea 45: Python, Java, Kotlin, C#,
    recursos de Android) aunque el proyecto sea de uno solo.
- **Propuesta**:
  - Dejar solo la identidad, el método y el estilo (objetivo: unos 500 tokens).
  - Quitar el orden de trabajo: ya lo dice la nota de fase, que sabe en qué parte estáis.
  - Llevar las reglas de nombres a cada perfil (`layout_rules`), para que solo vaya la del
    lenguaje del proyecto.
- **Qué se gana**: unos 600 tokens menos por pregunta y ninguna contradicción.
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

Los textos de cada parte están en `prompts/process.py`. Casi todo lo de la formación es de
**sistemas en red**, así que la regla general es: **en proyectos locales, nada nuevo o una
línea**; en proyectos en red, la pregunta completa. Grasp ya distingue los dos casos con la línea
«Alcance» de Aclarar.

También hay que cuidar no convertir cada parte en un examen. Una pregunta más por parte como
mucho, y solo si cambia el diseño.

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
- **En una guía de consulta**: el resto de la formación, para que la persona lo lea cuando quiera
  (la versión 0.6.0 ya prevé una «guía de consulta»). Así Grasp enseña sin mandarle al modelo la
  formación entera en cada pregunta.

---

## Orden propuesto

| Orden | Qué | Por qué en este orden |
|---|---|---|
| 1 | **B1** Medir lo que gasta cada respuesta con Ollama | Sin esto no se sabe si lo demás mejora algo |
| 2 | **B3** Instrucciones del tutor más cortas, **B6** tiempo máximo de espera | Cambios pequeños, con efecto inmediato |
| 3 | **B2** Orden de los mensajes, **B4** límite al historial | El mayor ahorro esperado; se comprueban con B1 |
| 4 | **B5** Llamadas extra sin IA o en cola | Ahorro medio; necesita B1 para verlo |
| 5 | **A1 a A9**, en un solo cambio de `prompts/process.py` | Cambia lo que enseña: se valida con el banco de pruebas y con un diseño de prueba en local y otro en red |
| Más adelante | Aviso automático de invariantes que cruzan módulos (A9) y guía de consulta (A10) | Hay que diseñarlos antes |

Cada paso, con su sección en `NOTAS_DEV.md` y su comprobación en el banco de pruebas.

## Preguntas para decidir

1. ¿Te parece bien empezar por B (eficiencia) y dejar A (lo que enseña) para después, o prefieres
   al revés?
2. Para A: ¿las preguntas nuevas solo en proyectos «en red», como se propone, o también una
   versión corta en proyectos locales?
3. Para B4: ¿te parece bien que Grasp «olvide» la parte vieja de la conversación, ya que lo
   acordado vive en los documentos?
4. Tienes cambios a medias en el repositorio (decisiones del proyecto, comprobaciones de
   propuestas, diagramas). ¿Los terminamos y hacemos commit antes de empezar con esto, para no
   mezclar?
