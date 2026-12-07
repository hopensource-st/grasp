# Apuntes de la formación en diseño de software

Resumen, con nuestras palabras, de lo que se va viendo en la formación. Sigue la idea del
*Manual de Referencia de Diseño de Software Orientado a Objetos* (`docs/manual-diseno-orientado-a-objetos.pdf`):
no es una transcripción del curso, sino lo que hace falta para pensar y diseñar mejor.

Tiene dos usos:

1. **Repaso**: volver a una idea sin tener que rehacer la sesión.
2. **Mejorar cómo diseña Grasp, más adelante**: primero se completa el resumen de la formación.
   Cuando esté avanzado, se repasa entero para ver qué encaja en Grasp y qué no. Las sesiones 1
   y 2 ya tienen algunas ideas para Grasp, que se quedan como borrador para ese repaso.

## Reglas de estos apuntes

- Con nuestras palabras y ejemplos propios. Nada de copiar diapositivas, transcripciones ni
  ejercicios del curso (esos materiales se quedan en `referencias/`, fuera de Git).
- Una sesión, un apartado. Si una idea se repite en varias sesiones, se amplía donde apareció
  primero y se enlaza.
- Cuando algo choque con el manual, se apunta el choque en vez de elegir a escondidas.
- Las mejoras para Grasp son propuestas, no tareas hechas.

## Mapa con el manual

Dónde cae cada sesión dentro de las seis fases del manual. Sirve para ver qué fases se están
reforzando y cuáles siguen flojas.

| Fase del manual | Sesiones que la tocan |
|---|---|
| Pensar (frase completa, entender el problema) | 1 (nivel de sistema), 9 (la API antes que el cómo) |
| Estructurar (cuatro roles, regla de la flecha) | 2 (la red como efecto), 3 (dónde vive el estado), 8 (la cola aísla los efectos; publicar y suscribirse sigue la flecha), 12 (monolito modular; acoplamiento y cohesión deciden las fronteras) |
| Modelar (escalera de tipos, invariantes) | 4 (la forma de los datos, esquema), 7 (las invariantes deciden la clave de partición), 9 (esquemas de API como escalera de tipos), 12 (las invariantes deciden las fronteras de servicio) |
| Blindar (fronteras, fallar en voz alta) | 2 (cada petición llega como un desconocido), 4 (restricciones de la base; con NoSQL, la aplicación), 5 (la caché nunca decide; una sola fuente de verdad), 6 (CP como fallar alto y claro), 8 (idempotencia, cola de mensajes muertos), 9 (la API como frontera; límites de GraphQL), 10 (limitar el ritmo; 429 con Retry-After), 11 (la CDN como capa más externa) |
| Patrones (por dolor, escalera de la pereza) | 3 (primero vertical, después horizontal), 4 (una base relacional y añadir solo cuando duela), 5 (caché solo cuando se ha medido el dolor), 7 (máquina más grande, réplicas y, al final, particionar), 11 (CDN solo si hay distancia o picos), 12 (separar servicios solo cuando duele) |
| Cierre (checklist, depuración metódica) | |
| Fuera del manual (ideas nuevas) | 1 (escala, compromisos nombrados), 2 (cadena de una petición, estado del servidor), 3 (escalado, elasticidad), 4 (modelos NoSQL, ACID, persistencia políglota), 5 (estrategias de caché, estampida, expulsión), 6 (CAP, PACELC, modelos de coherencia), 7 (replicación, particionado, particiones calientes), 8 (colas, contrapresión, publicar y suscribirse), 9 (REST, GraphQL, gRPC), 10 (algoritmos de limitación, límites repartidos y por capas), 11 (CDN, traer y enviar desde el origen, cálculo en el borde), 12 (microservicios, sagas, trazas repartidas) |

---

## Plantilla de sesión

> Copiar este bloque para cada sesión nueva.

### Sesión N. Título

- **Fecha**:
- **Fase del manual**:

**Idea central en una frase**

**Ideas clave**

-

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| | | |

**Ejemplo trabajado** (mejor si es sobre Grasp o algo cotidiano)

**Relación con el manual**: lo confirma, lo amplía, lo contradice o es nuevo.

**Dudas abiertas**

-

---

<!-- Las sesiones van debajo de esta línea, de la más antigua a la más nueva. -->

### Sesión 1. El marco para diseñar un sistema

- **Fecha**: 2026-12-07
- **Fase del manual**: Pensar, a nivel de sistema (por encima de las clases)

**Idea central en una frase**

Diseñar un sistema sigue siempre el mismo orden: aclarar, requisitos, escala, API, esqueleto,
la parte difícil a fondo y qué se rompe primero. Importa más respetar el orden que acertar con
cada pieza.

**Por qué hace falta un orden**

- Ante un encargo vago («diséñame una red social») lo natural es ponerse a dibujar cajas. Así
  se acaba resolviendo un problema que nadie ha pedido.
- Sin orden se diseña por asociación de ideas: se explica de más la primera pieza que viene a la
  cabeza y lo importante (qué pasa si se cae un servidor) no sale nunca.
- Quien evalúa un diseño mira el proceso tanto como el resultado. Dos buenas preguntas antes de
  dibujar dicen más que un diagrama precioso del problema equivocado.

**Una imagen para recordarlo**

Encargar una reforma de cocina. Una mala reformista llega y empieza a tirar azulejos. Una buena
pregunta primero: cuántos cocináis, si cocináis a diario o solo el fin de semana, qué os molesta
de la cocina actual y cuánto podéis gastar. Esas preguntas no son cortesía: deciden si hace
falta una isla, un horno doble o solo cambiar los armarios.

**Los siete pasos**

1. **Aclarar.** Contar el problema con nuestras palabras y hacer de 3 a 5 preguntas cuya
   respuesta cambie el diseño. Si la respuesta da igual, la pregunta sobra. «¿Cuántos usuarios?»
   cambia la base de datos. «¿Las lecturas tienen que ser al instante?» decide si hace falta
   caché.
2. **Requisitos.** Separar lo que hace el sistema (funcionales: «puedo publicar y seguir a
   alguien») de cómo de bien lo hace (no funcionales: «el muro carga en menos de 200 ms aunque
   haya 10 veces más tráfico»). **Los no funcionales son los que deciden la arquitectura.**
3. **Escala.** Cuentas de servilleta: peticiones por segundo, datos nuevos al día y cuántas
   lecturas hay por cada escritura. No buscan precisión: sirven para saber si estamos en el orden
   de magnitud correcto. Para 100 personas y para 100 millones no basta con poner más
   servidores: hacen falta arquitecturas distintas.
4. **API.** Escribir las operaciones que ofrece el sistema, con lo que entra y lo que sale,
   antes de decidir cómo se guarda o se sirve. Las ambigüedades salen aquí, cuando aún son
   baratas de arreglar.
5. **Diseño de alto nivel.** Cajas y flechas: cliente, balanceador, servidores, caché, base de
   datos. Primero el esqueleto entero; el detalle después.
6. **Inmersión.** Elegir las una o dos partes más difíciles y resolverlas de verdad, con sus
   compromisos. Aquí se nota la experiencia: no basta con «usaremos una base de datos». Hay que
   decir algo como «repartimos los datos por usuario porque casi todo se consulta por usuario, y
   eso encarece las consultas que cruzan usuarios».
7. **Cuellos de botella.** Con el diseño ya funcionando, preguntar qué se rompe primero con 10
   veces más carga y qué cambiaríamos. Demuestra que conocemos los límites del diseño.

**Dos reglas que van por encima de los pasos**

- **Es una lista de comprobación, no un guion.** El tiempo se reparte según el problema. En un
  sistema sencillo, aclarar ocupa un momento y casi todo se va en la inmersión. En uno difícil,
  los requisitos pueden llevarse buena parte del tiempo.
- **Los requisitos no funcionales chocan entre sí**: coherencia fuerte frente a respuesta rápida,
  alta disponibilidad frente a sencillez. Lo que más vale es nombrar el choque, decir qué lado
  elegimos y por qué, en vez de fingir que se pueden tener los dos.

**Funcionales frente a no funcionales**

| | Funcionales | No funcionales |
|---|---|---|
| Responden a | Qué hace el sistema | Cómo de bien lo hace |
| Ejemplos | Publicar, seguir, ver el muro | Rapidez, disponibilidad, coherencia, que no se pierdan datos |
| Cuesta ponerse de acuerdo | Poco | Mucho: aquí están las decisiones de verdad |
| Deciden | La API y el modelo de datos | La arquitectura y cada compromiso que habrá que defender |

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| Requisito funcional (*functional requirement*) | Algo que el usuario puede hacer con el sistema | «La persona puede pedirle a Grasp que revise su diseño» |
| Requisito no funcional (*non-functional requirement*) | Una cualidad que el sistema debe tener mientras trabaja; pesa más en la arquitectura que cualquier función | «Grasp responde en un portátil normal sin tarjeta gráfica» |
| Cuentas de servilleta (*back-of-envelope estimation*) | Cálculo rápido de orden de magnitud para ver si una decisión tiene sentido | 1 millón de mensajes al día ≈ 12 por segundo de media |
| Inmersión (*deep dive*) | Resolver a fondo una parte difícil, con sus compromisos, en vez de quedarse en cajas y flechas | Decidir qué documentos caben en lo que el modelo puede leer de una vez |
| Cuello de botella (*bottleneck*) | Lo primero que falla o se ralentiza al crecer la carga; marca hasta dónde llega el diseño | En Grasp, la memoria del modelo antes que el número de usuarios |
| Compromiso (*trade-off*) | Ganar en una cualidad a costa de otra, elegido a sabiendas | Modelo pequeño: más rápido, pero razona peor |

**Errores típicos**

- Dibujar cajas sin haber hecho ni una pregunta.
- Irse todo el tiempo en requisitos y cuentas y no llegar a la inmersión. Entonces no queda nada
  que muestre criterio técnico.
- Tratar todos los requisitos por igual en vez de señalar los uno o dos que de verdad mandan
  («un millón de escrituras por segundo» manda mucho más que «interfaz bonita»).
- Presentar el diseño como si no tuviera puntos débiles en vez de nombrar el cuello de botella
  sin que nadie lo pida.
- Profundizar en una pieza que nadie ha pedido (un sistema de acceso muy elaborado) y despachar
  en una frase lo difícil de verdad (repartir las publicaciones a millones de seguidores).

**Dónde se ve en la práctica**

Este mismo esqueleto aparece en los libros y cursos de diseño de sistemas y en los documentos de
diseño de las empresas de software. Allí suele ir en este orden: problema, objetivos y no
objetivos, cifras de escala, API, arquitectura y una sección de detalles, que es la inmersión.

**Ejemplo trabajado: Grasp con los siete pasos**

1. *Aclarar*: ¿lo usa una persona o un aula entera? Una persona. ¿El modelo funciona en local o
   en la nube? En local, con Ollama. Cambia todo: no hace falta servidor ni cuentas de usuario.
2. *Requisitos*: funcional, «la persona diseña una aplicación por partes y Grasp le corrige cada
   una». No funcional que manda, «funciona con un modelo local en un ordenador corriente».
3. *Escala*: una persona, así que las peticiones por segundo dan igual. El recurso que se acaba
   es otro: **lo que el modelo puede leer de una vez** (su contexto).
4. *API*: las rutas de FastAPI que usa la página (chat, proyecto, propuestas de cambios).
5. *Alto nivel*: navegador, FastAPI y Ollama, con los documentos del proyecto en disco.
6. *Inmersión*: lo difícil es qué se le manda al modelo en cada turno sin pasarse de contexto.
   Es justo lo que resuelve `logic/tutor_context.py` con el contexto por secciones.
7. *Cuellos de botella*: con 10 veces más documentos, el contexto se llena antes que cualquier
   otra cosa.

Conclusión del ejemplo: en una aplicación local, la escala no se mide en usuarios sino en el
recurso escaso, sea la memoria, el contexto del modelo, la batería o el disco.

**Relación con el manual**

- **Lo amplía**: el manual empieza en «pensar» con la frase completa y baja enseguida a las
  clases. Este marco es el piso de arriba: el sistema entero antes que los objetos. En Grasp, la
  inmersión es justo el punto donde se baja del sistema a los objetos.
- **Lo confirma**: la frase completa del manual («cuando..., la aplicación..., porque...») es un
  requisito funcional con su dolor. Los patrones por dolor del manual y los compromisos de este
  marco son la misma idea: no se añade nada sin un motivo concreto.
- **Es nuevo**: las cuentas de escala y la regla de nombrar el compromiso y el lado elegido.

**Qué cambiaría en Grasp**

Grasp ya sigue este marco: nueve partes de nivel de sistema en `domain/process.py` y sus textos
en `prompts/process.py`. Aclarar ya pide de 3 a 5 preguntas con su columna «Qué cambia», y los
proyectos locales ya se resuelven con menos peso. Faltan estas cosas:

- **Señalar el requisito no funcional que manda.** Ahora pide de 2 a 4 sin orden. Propuesta:
  marcar uno o dos como «manda» y explicar qué decisión de arquitectura sale de cada uno.
- **Compromisos con lado elegido y precio.** La sección ya existe, pero el formato solo pide «qué
  frente a qué». Propuesta: cada compromiso en una línea con lo que se gana, lo que se pierde y
  por qué compensa en esta aplicación.
- **Elegir la parte difícil antes de la inmersión.** Ahora la inmersión recorre siempre las
  mismas subpartes de objetos. Propuesta: abrirla con «¿cuál es la parte más difícil de esta
  aplicación y por qué?» y dedicar ahí la mayor parte del detalle.
- **Escala local con el recurso escaso.** En proyectos locales la escala se resume en «no
  condiciona el diseño». Propuesta: preguntar cuál es el recurso que se acaba (memoria, disco,
  batería, contexto de un modelo) en vez de darla por resuelta.
- *(menor)* En Aclarar, avisar de que una pregunta cuya respuesta no cambia nada sobra.

**Dudas abiertas**

- En una aplicación local de una persona, ¿qué hace las veces de la API? ¿Las operaciones
  públicas de la lógica, las rutas de la interfaz o las dos cosas? Grasp las llama «Contratos»
  para cubrir las dos.
- ¿Cómo enseñar a repartir el tiempo entre pasos sin un entrevistador que marque el ritmo?

### Sesión 2. Cliente y servidor: la vida de una petición

- **Fecha**: 2026-12-07
- **Fase del manual**: Estructurar (las fronteras y los efectos) y Blindar; casi todo es nuevo
  respecto al manual

**Idea central en una frase**

Una petición web no es un solo paso. Es una cadena: nombre a dirección, dirección a conexión,
conexión a canal cifrado y, solo entonces, los datos. Cada eslabón añade espera y puede fallar.

**Por qué hace falta saberlo**

- Escribir una dirección y ver la página parece instantáneo y de una pieza. En realidad son
  varios viajes de ida y vuelta a sistemas distintos (servidores de nombres, el servidor de
  destino), cada uno con su espera.
- Si no se conoce la cadena, se culpa a quien no es. Se optimiza el código del servidor cuando lo
  lento era buscar el nombre o repetir el cifrado. O se diseña un sistema que repite pasos caros
  que podía reutilizar.
- Es una pregunta clásica: «cuéntame qué pasa cuando alguien llama a tu API». Fallar aquí se lee
  como un hueco en lo básico, por bueno que sea el resto del diseño.

**Una imagen para recordarlo**

Llamar por teléfono a una tienda para hacer un pedido. Primero buscas el número en la agenda
(DNS). Marcas, descuelgan y os confirmáis que estáis al habla (TCP). Como vas a dar la tarjeta,
compruebas que de verdad es la tienda y acordáis hablar de forma que nadie más os entienda
(TLS). Solo entonces haces el pedido y te contestan (HTTP). Si para cada pregunta cuelgas y
vuelves a empezar desde la agenda, la mayor parte de la llamada se va en trámites.

**La cadena, eslabón a eslabón**

1. **DNS: del nombre a la dirección.** El navegador mira su caché, después la del sistema y, si
   no lo sabe, pregunta a un resolvedor. Este recorre la jerarquía (servidores raíz, después los
   del dominio de primer nivel como `.es`, después el servidor del propio dominio) hasta tener la
   IP. La respuesta se guarda durante un tiempo (TTL) para no repetir el recorrido.
2. **TCP: abrir la conexión.** Un saludo en tres tiempos: el cliente propone (SYN), el servidor
   acepta y propone lo suyo (SYN-ACK) y el cliente confirma (ACK). A partir de ahí hay un canal
   fiable y ordenado en los dos sentidos.
3. **TLS: cifrar la conexión** (la «S» de HTTPS). Cliente y servidor eligen cómo cifrar. El
   servidor demuestra quién es con un certificado firmado por una autoridad de confianza, y los
   dos sacan una clave compartida para cifrar todo lo demás. Cuesta uno o dos viajes de ida y
   vuelta más.
4. **HTTP: por fin, la petición.** Método (GET, POST...), ruta, cabeceras (cookies, tipo de
   contenido, token de acceso) y, si hace falta, cuerpo. El servidor responde con un código de
   estado, cabeceras y cuerpo.
5. **Reutilizar la conexión.** Con *keep-alive* (HTTP/1.1) o multiplexación (HTTP/2), una
   conexión ya abierta y ya cifrada sirve para muchas peticiones. Por eso una aplicación que abre
   muchas conexiones cortas suele ir más lenta que una que mantiene pocas y largas.
6. **De dónde sale la espera.** De la distancia física (la señal tarda en viajar; por eso existen
   las CDN y los servidores por regiones) y del número de viajes de ida y vuelta. DNS, TCP y TLS
   antes del primer byte útil pueden costar varias veces lo que la petición en sí.
7. **El cliente no es solo un navegador.** Una app de móvil, otro servicio o un script que llama
   a una API también son el cliente. La cadena es la misma: resolver, conectar, asegurar e
   intercambiar.
8. **HTTP no tiene memoria.** Por defecto, el servidor no recuerda nada de una petición a la
   siguiente, así que cada petición lleva todo lo necesario (token, identificador de sesión).
   Es una decisión de diseño: se renuncia a la memoria a cambio de que cualquier servidor pueda
   atender cualquier petición. Eso es lo que permite añadir servidores cuando hace falta crecer
   (se desarrolla en la sesión 3).
9. **Lo mismo vale dentro del servidor.** Un servidor que habla con la base de datos mantiene un
   *pool* (una reserva) de conexiones abiertas en vez de abrir y cerrar una por consulta, por la
   misma razón: abrir es caro y usar una ya abierta es barato.

**Los dos enemigos de la rapidez en red y su arma**

| Enemigo | Arma |
|---|---|
| La distancia | Acercar los datos: CDN, servidores por regiones, terminar la conexión cerca del cliente |
| Los viajes de ida y vuelta | No repetirlos: caché de DNS, reutilizar conexiones, *pool* de conexiones a la base de datos |

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| DNS (*Domain Name System*) | El sistema repartido que traduce nombres de dominio a direcciones IP | `localhost` se traduce a `127.0.0.1` sin preguntar a nadie de fuera |
| Saludo TCP en tres tiempos (*three-way handshake*) | SYN, SYN-ACK, ACK: abre una conexión fiable y ordenada | Descolgar el teléfono y confirmar que se oye |
| Saludo TLS (*TLS handshake*) | Acordar el cifrado, comprobar el certificado y sacar una clave compartida | Comprobar que llamas a la tienda de verdad antes de dar la tarjeta |
| Sin estado (*statelessness*) | Cada petición se atiende por separado, sin recordar las anteriores | Un mostrador donde cada vez enseñas el resguardo |
| Viaje de ida y vuelta (*round trip*) | Mandar un mensaje y recibir la respuesta; la unidad básica de espera en red | Cada «¿me oyes?» / «sí» de la llamada |
| Mantener la conexión (*keep-alive*) | Reutilizar una conexión abierta y cifrada para varias peticiones | Hacer todas las preguntas en la misma llamada |
| Reserva de conexiones (*connection pool*) | Conexiones a la base de datos ya abiertas que se van prestando | Varias líneas siempre descolgadas con la tienda |
| TTL (*time to live*) | Cuánto tiempo vale una respuesta guardada antes de volver a preguntar | Si cambias de servidor, parte del mundo sigue yendo al viejo hasta que caduca |

**Errores típicos**

- Pensar en «la petición» como un paso instantáneo. Así no se ve de dónde sale la espera.
- Creer que HTTPS solo añade cifrado. También añade espera, sobre todo en la primera conexión.
- Abrir una conexión nueva en cada petición y pagar DNS, TCP y TLS cada vez sin motivo.
- Olvidar que el DNS tiene caché y TTL: si se apunta un dominio a otro servidor, el cambio no
  llega a todas partes a la vez.

**Dónde se ve en la práctica**

- Los resolvedores de DNS públicos existen para que el primer eslabón sea más rápido y fiable
  que el del proveedor de internet.
- HTTP/2 y HTTP/3 existen sobre todo para que una página con 80 recursos no pague 80 saludos.
- Los certificados gratuitos y automáticos convirtieron un trámite lento y de pago en algo
  automático, y por eso HTTPS es hoy lo normal.
- Las pasarelas de API de las empresas grandes cierran el saludo TCP y TLS cerca del cliente
  para acortar la cadena cuando la llamada viene de lejos.

**Ejemplo trabajado: la vida de una petición en Grasp**

Seguimos lo que pasa cuando la persona escribe en el chat de Grasp:

1. *Navegador → FastAPI* en `localhost`. No hay DNS de verdad (`localhost` lo resuelve el propio
   sistema), la conexión TCP no sale del ordenador y no hay TLS. Tampoco hace falta: nada viaja
   por la red.
2. *FastAPI → Ollama* en `localhost:11434`. `effects/ai/ollama.py` usa `urllib`, que abre una
   conexión nueva en cada llamada, sin reutilizarla. Según la lección sería un error, pero aquí
   cuesta milisegundos, frente a los segundos que tarda el modelo en generar. **No compensa
   cambiarlo**: el cuello de botella está en el modelo, no en la red.
3. *Si se elige una API en internet* (`effects/ai/api.py`), la cadena entera aparece: DNS, TCP y
   TLS en cada llamada. Aun así son décimas de segundo frente a segundos de generación.
4. *La respuesta llega a trozos* (`"stream": True`): la persona ve las primeras palabras sin
   esperar a la respuesta entera. La espera total es la misma, pero la que se percibe es mucho
   menor.
5. *Estado*: `app/session.py` guarda la carpeta abierta en memoria del servidor (una sola, con un
   comentario `ponytail:` que lo reconoce). Es un servidor **con estado**. Para una persona en su
   ordenador es lo más sencillo y está bien. Con dos servidores detrás de un balanceador dejaría
   de funcionar: cada uno tendría «su» carpeta abierta.

Conclusión del ejemplo: antes de optimizar una parte de la cadena, hay que saber cuánto pesa cada
eslabón. Medir antes de culpar es lo mismo que pide la depuración metódica del manual.

**Relación con el manual**

- **Lo amplía**: en el manual, la red es un **efecto** y la entrada de datos es una **frontera**.
  Esta lección explica qué hay dentro de ese efecto y por qué es lento y frágil, lo que justifica
  aislarlo en su capa.
- **Lo confirma**: «cada petición lleva todo lo necesario» encaja con validar en la frontera.
  Cada petición llega como un desconocido y se comprueba entera (token, datos), sin dar nada por
  supuesto.
- **Es nuevo**: el coste de los saludos, la reutilización de conexiones y la decisión de tener o
  no estado en el servidor como condición para poder crecer.

**Qué cambiaría en Grasp**

Grasp como programa no necesita cambios por esta lección (ver el ejemplo). Las mejoras son para
**cómo enseña a diseñar** aplicaciones en red:

- **Dónde vive el estado.** En la parte Arquitectura de proyectos en red, pedir una línea: ¿el
  servidor recuerda algo entre peticiones? Si es así, ¿qué, dónde y qué pasa con dos servidores?
- **Contar los viajes de ida y vuelta.** En Secuencia ya se marca COSTE para la red. Propuesta:
  en aplicaciones en red, contar cuántas llamadas por red hace la acción principal y si alguna se
  puede juntar, guardar en caché o reutilizar.
- **Reserva de conexiones en el stack.** Si la aplicación en red usa base de datos, que el stack
  diga cómo se conecta (con reserva o una conexión por consulta).
- **HTTPS en la lista de seguridad.** La parte Requisitos no lo nombra. Propuesta: «todo lo que
  viaja por la red, con HTTPS», solo en proyectos en red.
- *(menor)* En Cuellos de botella, pedir que se diga dónde se va el tiempo de la acción
  principal antes de proponer mejoras.

**Dudas abiertas**

- ¿Hasta qué nivel de detalle de red tiene que bajar Grasp con una persona que empieza? Quizá
  baste con «la red es lenta y puede fallar: cuenta las llamadas y decide dónde guardas el
  estado».
- ¿Conviene que Grasp explique por qué en local no hace falta HTTPS, para que no se aplique la
  regla a ciegas?

### Sesión 3. Escalar: hacia arriba o hacia los lados

- **Fecha**: 2026-12-07
- **Fase del manual**: fuera del manual (nivel de sistema); toca Estructurar al decidir dónde
  vive el estado

**Idea central en una frase**

Para atender más carga solo hay dos caminos: una máquina más potente (escalar en vertical) o
más máquinas repartiéndose el trabajo (escalar en horizontal). El segundo solo funciona si
ninguna máquina recuerda algo que las demás no sepan.

**Por qué hace falta saberlo**

- Un sistema pensado para mil personas no aguanta un millón por sí solo. Llega un momento en
  que el servidor se queda sin CPU, memoria o disco por mucho que se afine el código, y hay que
  cambiar la estructura, no solo acelerar.
- Los dos caminos tienen costes, límites y formas de fallar muy distintas. Elegir mal lleva a
  gastar de más o a una arquitectura que ya no puede crecer.
- Poner más máquinas no reparte la carga por arte de magia. Si un servidor guarda algo en su
  memoria (una sesión iniciada, por ejemplo), la siguiente petición de esa persona tiene que
  volver a él, y el reparto se rompe.

**Una imagen para recordarlo**

La cocina de un restaurante con mucha demanda. Escalar en vertical es darle al cocinero unos
fogones más grandes y mejores cuchillos: la misma persona, más capacidad, y llega un punto en que
no da más de sí. Escalar en horizontal es contratar a tres cocineros más. Pero si cada uno lleva
las comandas en la cabeza, nadie puede terminar un plato que empezó otro, y cuando uno se va a
casa sus comandas se pierden. La solución es colgar las comandas en un tablón común: cualquier
cocinero puede seguir cualquier pedido. Ese tablón es el almacén de estado compartido.

**Los conceptos, uno a uno**

1. **Escalar en vertical (*scale up*)**: más CPU, más RAM o discos más rápidos en la misma
   máquina. Es sencillo: no cambia la arquitectura, no aparecen fallos nuevos y el código ni se
   entera.
2. **Su techo y su riesgo.** Hay una máquina más grande que se puede comprar o alquilar, y a
   partir de ahí no hay más «arriba» por mucho presupuesto que haya. Además sigue siendo **un
   único punto de fallo**: si esa máquina cae, cae todo.
3. **Escalar en horizontal (*scale out*)**: más máquinas, con un balanceador de carga que reparte
   las peticiones. En principio no tiene techo, y si una máquina muere las demás siguen
   atendiendo.
4. **Su requisito: no guardar estado en el servidor.** Si un servidor guarda en su memoria algo
   de una persona (la sesión iniciada, una subida a medias, el contexto de una conexión
   abierta), sus siguientes peticiones tienen que llegar a ese mismo servidor, y ya no se puede
   repartir con libertad.
5. **Cómo se quita el estado del servidor.** Se saca a un sitio compartido: una base de datos,
   una caché repartida (como Redis) o un token que lleva el propio cliente (como un JWT firmado
   que contiene los datos de la sesión). Así cualquier servidor puede leerlo y atender cualquier
   petición.
6. **Lo que trae lo horizontal.** Problemas que lo vertical no tenía: una flota que coordinar, un
   balanceador que configurar (y que a su vez no puede caerse), llamadas por red donde antes había
   llamadas a funciones y la obligación de que todas las máquinas tengan el mismo código y la
   misma configuración.
7. **Se combinan.** En la práctica se escala en vertical lo que cuesta repartir (casi siempre la
   base de datos) y en horizontal lo que se reparte con facilidad (los servidores de aplicación
   sin estado). La base de datos es la pieza que más resiste lo horizontal; para ella existen
   técnicas aparte y más difíciles: réplicas y particionado (*sharding*).
8. **Cómo crece el coste.** En vertical, el coste se dispara al acercarse a las máquinas más
   grandes: pagas mucho más por un poco más de capacidad. En horizontal, el coste crece más o
   menos al mismo ritmo que la capacidad, con muchas máquinas corrientes en vez de una
   excepcional.
9. **Elasticidad.** Añadir y quitar capacidad sola según la demanda del momento. Solo es práctica
   en horizontal: se pueden encender servidores sin estado por la mañana y apagarlos de
   madrugada, pero a una máquina en marcha no se le cambia el número de CPU sobre la marcha.

**Vertical frente a horizontal**

| | Vertical (hacia arriba) | Horizontal (hacia los lados) |
|---|---|---|
| Qué es | Una máquina, más recursos | Más máquinas repartiéndose la carga |
| Cambios en la arquitectura | Ninguno | Balanceador y servidores sin estado |
| Techo | La máquina más grande que exista | En principio, ninguno |
| Si falla una máquina | Cae todo | Las demás siguen |
| Coste | Se dispara al final | Crece al ritmo de la capacidad |
| Elasticidad | No práctica | Sí |
| Dónde encaja | La base de datos, sistemas medianos | Servidores de aplicación sin estado |

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| Escalar en vertical (*vertical scaling*) | Más capacidad en la misma máquina | Pasar el servidor de 8 a 64 GB de RAM |
| Escalar en horizontal (*horizontal scaling*) | Más máquinas con la carga repartida, normalmente con un balanceador | Pasar de un servidor a cuatro iguales |
| Balanceador de carga (*load balancer*) | La pieza que recibe las peticiones y las reparte entre los servidores | El jefe de sala que asigna cada mesa a un camarero libre |
| Sin estado (*statelessness*) | El servidor no guarda en su memoria nada de una petición para la siguiente | El tablón de comandas: nadie depende de lo que recuerda un cocinero |
| Almacén de estado compartido (*shared session store*) | Donde se guarda el estado para que lo lean todos los servidores | Una caché como Redis con las sesiones iniciadas |
| Elasticidad (*elasticity*) | Añadir y quitar capacidad sola según la demanda | Más servidores en la hora punta, menos de madrugada |
| Único punto de fallo (*single point of failure*) | Una pieza cuyo fallo tira el sistema entero | El único servidor, por grande que sea |
| Réplica de lectura (*read replica*) | Copia de la base de datos que solo atiende lecturas | La base principal escribe; dos copias responden las consultas |
| Particionado (*sharding*) | Repartir los datos entre varias bases, cada una con una parte | Usuarios de la A a la M en una base, de la N a la Z en otra |

**Errores típicos**

- Dar por hecho que lo horizontal siempre es mejor. Una máquina bien dimensionada es más
  sencilla, más barata y suficiente para muchísimos sistemas reales.
- Poner servidores detrás de un balanceador sin quitar antes el estado local. Lo que se consigue
  son fallos raros, como sesiones que se cierran solas al azar, en vez de más capacidad.
- Pensar que añadir servidores sale gratis. Se paga en complejidad: llamadas por red,
  coordinación y un balanceador que también tiene que estar siempre disponible.
- Lanzarse a particionar la base de datos sin probar antes lo sencillo: una máquina más grande o
  réplicas de lectura.

**Dónde se ve en la práctica**

- Hay webs muy conocidas que funcionaron durante años con pocos servidores muy potentes. Fue una
  decisión pensada que funcionaba, no un retraso.
- Las plataformas de vídeo bajo demanda tienen miles de servidores sin estado que se encienden y
  se apagan siguiendo la audiencia de cada zona horaria.
- Los servicios de bases de datos en la nube ofrecen las dos cosas: cambiar a una máquina más
  grande (vertical) y réplicas de lectura (horizontal solo para lecturas). Eso muestra que en
  una base de datos repartir las escrituras es mucho más difícil que repartir las lecturas.
- Los orquestadores de contenedores tienen autoescalado horizontal precisamente para servicios
  sin estado.

**Ejemplo trabajado: la web de reservas de un polideportivo**

Una web donde los vecinos reservan pistas. Un servidor con la aplicación y la base de datos.

1. *Crece poco a poco.* Va algo lenta los lunes a las 9, cuando se abren las reservas de la
   semana. Lo primero, lo sencillo: una máquina más grande (vertical). Sin tocar código.
2. *Crece mucho.* El ayuntamiento la abre a toda la provincia y el lunes a las 9 ya no basta la
   máquina más grande razonable. Además, si se cae, nadie puede reservar. Toca lo horizontal:
   tres servidores de aplicación detrás de un balanceador.
3. *El fallo sorpresa.* Las sesiones iniciadas estaban en la memoria de cada servidor. Ahora a
   la gente se le cierra la sesión al azar, cada vez que el balanceador la manda a otro
   servidor. Arreglo: las sesiones pasan a una caché compartida (o a un token firmado que lleva
   el navegador).
4. *La base de datos.* Sigue siendo una sola. Se le da una máquina más grande (vertical) y, como
   casi todo son consultas de «qué pistas hay libres», una réplica de lectura. Particionar se
   deja para cuando de verdad haga falta.
5. *Elasticidad.* Como los servidores ya no tienen estado, se pueden poner seis el lunes por la
   mañana y dejar dos el resto de la semana.

Conclusión del ejemplo: primero lo vertical, que es más sencillo. Lo horizontal, cuando el techo
o el único punto de fallo lo exijan, y siempre después de sacar el estado del servidor.

**Relación con el manual**

- **Lo confirma**: la escalera de la pereza del manual (lo más sencillo que funcione) es
  exactamente «primero vertical, después horizontal, y particionar solo al final».
- **Lo amplía**: decidir dónde vive el estado es decidir qué es un **efecto**. Guardar la sesión
  en una caché compartida convierte algo que estaba «dentro» del servidor en un recurso externo,
  con su frontera y sus fallos.
- **Lo amplía**: retoma la sesión 2 (HTTP no tiene memoria) y explica por qué esa decisión
  importa: sin ella no se puede repartir la carga.
- **Es nuevo**: el techo y el coste de cada camino, la elasticidad y por qué la base de datos es
  la pieza que más cuesta repartir.

**Dudas abiertas**

- ¿Qué es mejor para quitar el estado: un almacén de sesiones compartido o un token que lleva el
  cliente? (Intuición: el token ahorra una consulta, pero cuesta más invalidarlo; por ejemplo,
  cerrar la sesión de alguien a la fuerza.)
- Réplicas y particionado aparecen aquí solo de pasada. Seguramente tengan su propia lección.
  *Respondida en la sesión 7.*

### Sesión 4. Bases de datos: SQL o NoSQL

- **Fecha**: 2026-12-07
- **Fase del manual**: Modelar (la forma de los datos) y Blindar (quién garantiza que los datos
  son correctos)

**Idea central en una frase**

SQL y NoSQL no son «lo viejo y lo nuevo» ni «lo lento y lo rápido». Son dos apuestas sobre qué
sale más caro perder: la estructura estricta y la coherencia entre tablas, o la flexibilidad y el
crecimiento horizontal sin esfuerzo.

**Por qué hace falta saberlo**

- La base de datos es de las decisiones más difíciles de deshacer. Cambiar de modelo cuando ya
  hay datos y tráfico reales es una obra enorme, así que hay que elegir con razones, no por moda.
- «NoSQL es más rápido» y «SQL no escala» son simplificaciones que llevan a elegir mal. Una base
  NoSQL mal modelada puede ir más lenta que una relacional con buenos índices, y una relacional
  llega mucho más lejos de lo que se cree antes de tener que particionar.
- Cada tipo de dato tiene su forma natural. Pedidos, clientes y existencias, muy relacionados y
  con coherencia estricta, encajan en un modelo. Registros de eventos o actividad, con mucho
  volumen y forma suelta, encajan en otro. Meter datos en un molde que no es el suyo da problemas
  que duran años.

**Una imagen para recordarlo**

Una biblioteca frente a un trastero con cajas etiquetadas.

- En la **biblioteca** (SQL) cada libro tiene su ficha de catálogo con los mismos campos.
  Puedes cruzar autor, tema y préstamos al momento y fiarte de que todo cuadra. A cambio, si
  llega un tipo de material nuevo (discos, mapas), hay que rediseñar las fichas.
- En el **trastero** (NoSQL) la etiqueta te lleva directa a la caja y dentro cabe lo que sea.
  Guardar algo nuevo es inmediato y, si te quedas sin sitio, alquilas otro trastero. Pero nadie
  comprueba que la caja «Navidad» tenga lo que crees, y preguntar «¿en qué cajas hay pilas?»
  obliga a abrirlas todas.

**Los conceptos, uno a uno**

1. **Relacional (SQL).** Tablas con un esquema fijo: filas y columnas con tipo. Las relaciones
   entre tablas se marcan con claves foráneas. Esa estructura permite los JOIN: juntar datos de
   varias tablas en una sola consulta coherente.
2. **ACID.** Las garantías que da una base relacional por defecto:
   - **Atomicidad**: una transacción ocurre entera o no ocurre.
   - **Coherencia** (*consistency*): los datos siempre cumplen las restricciones definidas.
   - **Aislamiento** (*isolation*): dos transacciones a la vez no se estropean entre sí.
   - **Durabilidad**: lo confirmado sobrevive a una caída.

   Es justo lo que se necesita con dinero, existencias o cualquier dato donde una actualización a
   medias sea inaceptable.
3. **NoSQL es un paraguas, no una sola alternativa.** Debajo hay modelos muy distintos:
   - **Documentos** (MongoDB): registros flexibles con forma de JSON.
   - **Clave-valor** (Redis, DynamoDB): de una clave al valor, sin más consulta que buscar por
     clave.
   - **Columnas anchas** (Cassandra): filas con columnas flexibles, pensadas para volúmenes
     enormes de escrituras.
   - **Grafos** (Neo4j): nodos y relaciones, para consultas que recorren conexiones, como una
     red de amistades.
4. **El esquema flexible tiene precio.** En documentos y clave-valor se puede añadir un campo a
   algunos registros sin migrar toda la base. Es muy útil cuando el producto cambia deprisa, pero
   la responsabilidad de que los datos sean coherentes pasa de la base a la aplicación: nadie
   obliga a que cada documento tenga los campos que esperas.
5. **Por qué NoSQL gana a gran volumen.** Casi todas están pensadas desde el principio para
   repartirse entre muchas máquinas con poca coordinación. Por eso suelen superar a una sola
   relacional con muchísimas escrituras. No es que el modelo sea más rápido en sí.
6. **Lo relacional también escala.** Réplicas de lectura, reserva de conexiones e incluso
   particionado existen para SQL. Lo que se encarece al repartir los datos entre máquinas es
   justo su punto fuerte: los JOIN y la coherencia entre filas dentro de una transacción. Esa es
   la razón de verdad para ir a NoSQL a gran escala.
7. **La pregunta es cómo se accede a los datos**, no cuál es mejor.
   - Si se juntan entidades relacionadas todo el tiempo y la coherencia es estricta (un libro de
     cuentas, un sistema de pedidos), encaja lo relacional.
   - Si casi todo son búsquedas por una clave conocida, con muchísimo volumen y una forma que
     cambia (sesiones, catálogo de productos, actividad), suele encajar mejor un modelo NoSQL.
8. **Lo normal es usar varias.** Una relacional para el núcleo de transacciones (pedidos,
   cuentas) y una NoSQL para un uso concreto de mucho volumen o forma flexible (caché de
   sesiones, índice de búsqueda, registro de actividad). Usar la base adecuada para cada caso se
   llama **persistencia políglota**.
9. **La trampa de «así no diseño esquema».** El esquema sigue existiendo. Solo pasa de estar
   impuesto por la base a ser un acuerdo implícito en el código, mucho más fácil de romper sin
   querer y mucho más difícil de detectar cuando se rompe.

**SQL frente a NoSQL**

| | SQL (relacional) | NoSQL |
|---|---|---|
| Esquema | Fijo: columnas con tipo y claves foráneas | Flexible (documentos, clave-valor, columnas anchas, grafos) |
| Garantías | ACID, segura para transacciones | Normalmente menos; la coherencia entre registros es cosa de la aplicación |
| Consultas entre entidades | Naturales, con JOIN | Caras o imposibles; se diseña para la consulta concreta |
| Crecer en horizontal | Difícil sin perder sus garantías | Pensado desde el principio |
| Encaja con | Datos muy relacionados y coherencia estricta | Mucho volumen y acceso sencillo, normalmente por clave |

**Cómo elegir, según el acceso a los datos**

```mermaid
flowchart TD
    A[¿Cómo se accede a los datos?] --> B{¿Hacen falta JOIN y ACID estricto?}
    B -- Sí --> SQL[Relacional]
    B -- No --> C{¿Qué forma tiene el acceso?}
    C -- Búsqueda por clave, volumen enorme --> KV[Clave-valor o columnas anchas]
    C -- Forma flexible que cambia --> DOC[Documentos]
    C -- Recorrer conexiones --> G[Grafos]
```

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| ACID | Atomicidad, coherencia, aislamiento y durabilidad: lo que garantiza una transacción relacional | Una transferencia: o se resta de una cuenta y se suma en la otra, o no pasa nada |
| Esquema (*schema*) | La estructura que deben cumplir los datos: tablas, columnas, tipos y relaciones | «Toda reserva tiene pista, fecha, hora y vecino» |
| JOIN | Juntar filas de varias tablas por una columna relacionada | Reservas junto con el nombre de cada vecino |
| Clave foránea (*foreign key*) | Columna que apunta a una fila de otra tabla; la base impide que apunte a algo que no existe | `reserva.vecino_id` apunta a `vecino.id` |
| Base de documentos (*document store*) | Guarda documentos flexibles con forma de JSON; cada uno puede tener campos distintos | Un catálogo donde las camisetas tienen talla y los libros, ISBN |
| Clave-valor (*key-value store*) | De una clave al valor, sin más | `sesion:8f3a` → datos de la sesión |
| Columnas anchas (*wide-column store*) | Filas con columnas flexibles, para muchísimas escrituras | Millones de mensajes de chat por minuto |
| Base de grafos (*graph database*) | Nodos y relaciones, para recorrer conexiones | «Amigos de mis amigos que viven en mi ciudad» |
| Persistencia políglota (*polyglot persistence*) | Varias bases en un sistema, cada una para el acceso que mejor le va | Pedidos en SQL, sesiones en clave-valor |

**Errores típicos**

- Elegir NoSQL porque «suena más escalable» sin mirar si el acceso necesita JOIN y coherencia
  estricta.
- Creer que esquema flexible significa que no hay esquema. La aplicación sigue necesitando una
  forma coherente; solo que nadie la impone.
- Creer que lo relacional no escala. Réplicas, reserva de conexiones y hasta particionado lo
  llevan muy lejos antes de que sea el cuello de botella.
- Usar una sola NoSQL para todo, incluidos datos muy relacionados, en vez de una base distinta
  para la parte que de verdad necesita otras garantías.

**Dónde se ve en la práctica**

- Bancos y pasarelas de pago llevan su libro de cuentas en bases relacionales: con dinero, ACID
  no se negocia.
- Las grandes tiendas en línea crearon bases clave-valor para el carrito y el catálogo cuando
  particionar una relacional se volvió más costoso que renunciar a los JOIN.
- Las redes sociales modelan las amistades como un grafo, porque «quién conoce a quién» es un
  problema de recorrer conexiones.
- Algunas plataformas de chat pasaron sus mensajes a bases de columnas anchas para aguantar
  miles de millones de escrituras sin particionar una relacional a mano.

**Ejemplo trabajado: los datos de una tienda en línea pequeña**

Se decide dato a dato, según cómo se accede a cada uno:

| Dato | Cómo se accede | Elección | Por qué |
|---|---|---|---|
| Clientes, pedidos, existencias, pagos | Se cruzan entre sí; nunca puede quedar un pedido cobrado sin restar existencias | Relacional | Hacen falta JOIN y ACID |
| Carrito y sesión | Por la clave de la sesión, muchas veces por minuto; si se pierde, molesta pero no es grave | Clave-valor | Búsqueda por clave, rápida, sin cruces |
| Catálogo | Cada tipo de producto tiene atributos distintos (talla, ISBN, voltaje) | Documentos, o relacional con un campo flexible | La forma cambia de un producto a otro |
| Registro de visitas | Solo se escribe, muchísimo, y se analiza después | Columnas anchas, cuando el volumen lo pida | Escrituras masivas, sin cruces |
| «Quien compró esto también compró» | Recorrer relaciones entre compras | Grafos, solo si llega a hacer falta | Es un problema de recorrer conexiones |

Conclusión del ejemplo: se empieza con una sola base relacional para todo lo importante, que es lo
más sencillo, y se añade otra base solo cuando un dato concreto la pide. Se elige dato a dato, no
para todo el sistema de golpe.

Volviendo al polideportivo de la sesión 3: dos vecinos reservan la misma pista a la misma hora en
el mismo segundo. El aislamiento de ACID, junto con una restricción de unicidad (pista, fecha,
hora), hace que una reserva entre y la otra reciba un error claro. Sin eso, las dos creerían que
han reservado.

**Relación con el manual**

- **Lo confirma**: las **invariantes** del manual son lo que una base relacional impone con sus
  restricciones (claves foráneas, unicidad, no nulo). Es blindar en la capa de datos.
- **Lo amplía**: con NoSQL, esas invariantes no desaparecen; pasan a la aplicación. Hay que
  blindarlas en la frontera y en el dominio, o nadie lo hará. Es el punto 9 de la lección
  visto desde el manual.
- **Lo confirma**: empezar con una sola base relacional y añadir otras solo cuando duela es la
  escalera de la pereza.
- **Es nuevo**: los cuatro modelos NoSQL, ACID con nombre y elegir según cómo se accede a los
  datos.

**Dudas abiertas**

- Las bases relacionales modernas admiten columnas con JSON. ¿Hasta dónde sirve ese término medio
  antes de que compense una base de documentos de verdad? *(Esto no viene en la lección; es una
  pregunta nuestra.)*
- La lección dice que NoSQL suele dar menos garantías de coherencia, pero no explica cuáles da.
  Seguramente venga una lección sobre coherencia (por ejemplo, coherencia eventual).
  *Respondida en la sesión 6: muchas NoSQL dan coherencia eventual y eligen AP.*

### Sesión 5. Cachés y cómo se invalidan

- **Fecha**: 2026-12-07
- **Fase del manual**: Patrones (una caché es una solución a un dolor concreto) y Blindar (una
  segunda copia de la verdad que puede mentir)

**Idea central en una frase**

Una caché solo ayuda si casi siempre acierta y es barato consultarla. Cada estrategia de caché
responde de una forma distinta a la misma pregunta: cuando cambia el dato original, ¿cómo se
entera la caché y qué ve quien lee mientras tanto?

**Por qué hace falta saberlo**

- La base de datos es lenta comparada con la memoria, y hay datos (un perfil, la página de un
  producto, una publicación popular) que se leen muchísimo más de lo que cambian. Volver a
  buscarlos en cada lectura gasta una capacidad que una caché ahorraría.
- En cuanto se pone una caché hay **dos copias de la verdad**, y hay que decidir qué pasa cuando
  cambia la original: ¿la copia se actualiza al momento, al rato, o se queda vieja sirviendo
  datos falsos hasta que alguien se da cuenta?
- Hay una frase muy citada entre informáticos: las dos cosas difíciles de la informática son
  invalidar cachés y poner nombres. No es una broma: mantener una caché correcta con lecturas y
  escrituras a la vez es un problema difícil de verdad, no un detalle para el final.

**Una imagen para recordarlo**

La pizarra en la puerta de un bar con los platos del día. La cocina es la fuente de verdad; la
pizarra, la caché. Los clientes miran la pizarra en vez de entrar a preguntar a cocina, que es
más rápido. Pero cuando se acaba la paella, la pizarra miente hasta que alguien la tacha.

- Si quien la tacha es el cocinero en el mismo momento en que se acaba: **invalidación
  explícita**.
- Si se borra entera cada hora y se vuelve a preguntar a cocina: **TTL**.
- Si se borra a la vez que entran treinta clientes, y los treinta van a preguntar a cocina al
  mismo tiempo: **estampida**.

**Los conceptos, uno a uno**

1. **Cache-aside (carga perezosa).** El patrón más común. La aplicación mira la caché; si no
   está (fallo), lee de la base de datos y guarda el resultado en la caché para la próxima vez.
   Las lecturas son rápidas después del primer fallo, pero la caché y la base pueden
   desincronizarse si el dato cambia por un camino que no pasa por aquí.
2. **Escritura simultánea (*write-through*).** Cada escritura va a la caché y a la base a la
   vez, y no se da por terminada hasta que están las dos. La caché siempre coincide con la base,
   pero cada escritura paga lo que tardan dos sistemas en vez de uno.
3. **Escritura diferida (*write-back* o *write-behind*).** La escritura va a la caché, se da por
   terminada y llega a la base más tarde, en segundo plano. Escribir es rápido, pero si la caché
   cae antes de volcar los datos, se pierden. Hay que diseñarlo con mucho cuidado.
4. **TTL (tiempo de vida).** La invalidación más sencilla: cada entrada caduca sola pasado un
   tiempo y obliga a leer otra vez de la fuente. No hace falta lógica de invalidación, pero la
   caché puede servir datos viejos durante todo ese tiempo. Elegir el TTL es un compromiso entre
   datos viejos y carga en la base.
5. **Invalidación explícita.** La aplicación borra o actualiza la entrada en el momento en que
   cambia el dato. Por ejemplo, cuando alguien edita su perfil, ese mismo camino borra el perfil
   de la caché y la siguiente lectura va a la base. Es más coherente que el TTL, pero obliga a
   encontrar y borrar **todas** las entradas afectadas por cada escritura, y eso se complica
   deprisa cuando los datos de la caché dependen unos de otros.
6. **Estampida (*cache stampede* o *thundering herd*).** Una entrada muy popular caduca y una
   avalancha de peticiones falla a la vez, todas van a la base al mismo instante para rellenarla y
   la tumban. Soluciones: un cerrojo para que solo una petición rellene mientras las demás
   esperan, o escalonar los TTL para que no caduque todo en el mismo segundo.
7. **Política de expulsión (*eviction policy*).** Decide qué se saca cuando la caché se llena,
   no cuando un dato envejece. La más habitual es **LRU** (lo usado hace más tiempo): sale lo que
   lleva más rato sin usarse, suponiendo que lo usado hace poco se volverá a usar pronto.
8. **Dónde se pone la caché.** En el navegador (cabeceras de caché de HTTP), en la CDN, delante
   del servidor de aplicación (Redis, Memcached) o dentro de la memoria de un proceso. Cuanto más
   cerca del cliente, más rápida, pero cabe menos y la comparten menos clientes.
9. **Qué se guarda en caché importa tanto como el cómo.** Compensa con datos que se leen mucho
   más de lo que se escriben y que aguantan algo de retraso. No compensa con datos que cambian
   casi en cada lectura o que no pueden estar ni un poco desfasados, como un saldo en tiempo
   real: la caché añade complejidad y riesgo sin apenas aciertos.

**Las estrategias de escritura, frente a frente**

| | Escritura simultánea (*write-through*) | Escritura diferida (*write-back*) |
|---|---|---|
| Cómo | A caché y base a la vez | A la caché ya; a la base, después |
| Coherencia | Siempre coinciden | La base va por detrás |
| Velocidad al escribir | Más lenta: dos sistemas | Rápida |
| Riesgo | Ninguno nuevo | Perder datos si la caché cae antes de volcar |

**Las formas de invalidar, frente a frente**

| | TTL | Invalidación explícita |
|---|---|---|
| Cómo se entera la caché | No se entera: caduca sola | Quien escribe la avisa |
| Datos viejos | Como mucho, durante el TTL | Casi nunca, si no se olvida ninguna entrada |
| Complejidad | Mínima | Crece con las dependencias entre datos |
| Encaja con | Datos donde un retraso no importa | Datos donde un retraso cuesta dinero o confianza |

**Cache-aside en una lectura**

```mermaid
flowchart LR
    A[Mirar la caché] -->|está| F[Devolver]
    A -->|no está o caducó| B[Leer de la base]
    B --> C[Guardar en la caché]
    C --> F
```

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| Caché | Copia rápida de datos que viven en otro sitio más lento | La pizarra de la puerta del bar |
| Fuente de verdad (*source of truth*) | El sitio donde el dato es correcto por definición | La cocina; la base de datos |
| Acierto y fallo (*hit* y *miss*) | Encontrar o no el dato en la caché | Mirar la pizarra y ver el plato, o tener que preguntar en cocina |
| Tasa de aciertos (*hit rate*) | Qué parte de las lecturas encuentran el dato en la caché | 9 de cada 10 lecturas no llegan a la base |
| Cache-aside | Mirar la caché; si falla, leer la base y guardar en caché | El patrón por defecto |
| Escritura simultánea (*write-through*) | Escribir en caché y base a la vez antes de dar por terminado | Cambiar el precio en la base y en la caché en la misma operación |
| Escritura diferida (*write-back*) | Escribir en la caché ya y en la base después | Contador de visitas que se vuelca a la base cada minuto |
| TTL (*time to live*) | Tiempo tras el que una entrada caduca sola | Los horarios del polideportivo se guardan un día |
| Dato viejo (*stale data*) | Copia que ya no coincide con la fuente de verdad | La pizarra anuncia paella cuando ya no queda |
| Estampida (*cache stampede*) | Muchas peticiones fallan a la vez y saturan la base al rellenar | Treinta clientes preguntando a cocina en el mismo momento |
| Política de expulsión (*eviction policy*) | Qué se saca cuando la caché se llena; lo normal, LRU | Se borra de la pizarra el plato que nadie pide desde hace horas |

**Errores típicos**

- Poner una caché sin un plan de invalidación y conformarse con «ya caducará» para datos donde el
  retraso sí importa.
- Un TTL tan largo que la gente ve datos claramente viejos, o tan corto que la caché casi no
  quita carga a la base, sin haber elegido ese compromiso a propósito.
- No pensar en la estampida: una sola clave popular que caduca provoca un pico de carga en la
  base justo cuando menos se lo puede permitir.
- Guardar en caché datos que cambian casi en cada lectura: complejidad y riesgo de incoherencia
  a cambio de casi ningún acierto.
- Olvidar que la caché es una segunda copia de la verdad: **todos** los caminos que escriben el
  dato tienen que ocuparse de la caché, no solo el principal.

**Dónde se ve en la práctica**

- Las redes sociales y los foros grandes guardan en Redis o Memcached el contenido popular para
  que millones de lecturas del mismo dato no lleguen a la base.
- Las CDN guardan los archivos estáticos con TTL durante minutos o días sin preguntar al
  servidor de origen.
- Las redes sociales ponen una capa de caché delante de su base de relaciones, porque casi todo
  se lee muchísimo más de lo que se edita.
- Las tiendas en línea grandes guardan mucho en caché, pero invalidan con cuidado precios y
  existencias, porque enseñar un precio viejo es un problema de negocio. TTL o invalidación
  explícita depende de lo caro que salga el dato viejo.

**Ejemplo trabajado: cachés en la web del polideportivo**

Se decide dato a dato, según cuánto se lee, cuánto cambia y cuánto cuesta que esté viejo:

| Dato | Se lee / cambia | ¿Cuánto cuesta que esté viejo? | Decisión |
|---|---|---|---|
| Horarios, tarifas y normas | Muchísimo / casi nunca | Poco | Caché en navegador y CDN con TTL largo (un día) e invalidación explícita al publicar cambios |
| Pistas libres de la semana | Muchísimo el lunes a las 9 / en cada reserva | Medio: ves libre una pista que ya no lo está | Cache-aside con TTL corto (unos segundos) y se borra al reservar esa pista |
| Saldo del monedero de cada vecino | Poco / en cada pago | Alto: dinero | Sin caché; siempre de la base |
| Contador de visitas a la web | Poco / muchísimo | Ninguno | Escritura diferida: se suma en memoria y se vuelca cada minuto |

Dos detalles importantes:

- **La caché nunca decide.** Aunque la caché diga que la pista está libre, la reserva la
  confirma la base de datos con su restricción de unicidad (sesión 4). Si la caché mentía, el
  vecino recibe un error claro, no una reserva doble.
- **La estampida del lunes a las 9.** Todo el mundo pide las pistas libres en el mismo minuto.
  Si la entrada caduca justo entonces, cientos de peticiones van a la base a la vez. Solución: un
  cerrojo para que solo una petición rellene la caché. *(Idea nuestra, no viene en la lección:
  rellenar la caché un poco antes de las 9, «calentarla», para que nadie la encuentre vacía.)*

Conclusión del ejemplo: no todo merece caché. La pregunta es cuánto se lee frente a cuánto
cambia y cuánto cuesta un dato viejo. Y lo que importa de verdad (dinero, reservas) lo decide
siempre la fuente de verdad, no la copia.

**Relación con el manual**

- **Lo confirma**: una caché es un **patrón por dolor**. Se pone cuando se ha medido que la base
  no da abasto (sesión 2: medir antes de culpar), no por si acaso. Antes, lo sencillo: índices o
  una consulta mejor.
- **Lo amplía**: el manual pide una sola fuente de verdad para cada dato. Una caché rompe esa
  regla a propósito, así que hay que dejar escrito cuál es la fuente de verdad y que las
  decisiones importantes se toman siempre contra ella. Eso es **blindar**.
- **Lo amplía**: «todos los caminos que escriben tienen que ocuparse de la caché» es un buen
  motivo para que solo haya **un** sitio en el código que escriba cada dato. Si hay varios, a
  alguno se le olvidará invalidar.
- **Es nuevo**: las estrategias de escritura e invalidación, la estampida, las políticas de
  expulsión y dónde colocar la caché.

**Dudas abiertas**

- Con cache-aside, si alguien escribe justo entre que otra petición lee de la base y guarda en
  la caché, ¿puede quedar guardado el valor viejo? La lección dice que esto es difícil con
  lecturas y escrituras a la vez, pero no explica cómo se evita.
- Al escribir un dato, ¿es mejor borrar la entrada de la caché o actualizarla con el valor nuevo?
  *(Pregunta nuestra.)*

### Sesión 6. Modelos de coherencia y el teorema CAP

- **Fecha**: 2026-12-07
- **Fase del manual**: Blindar (qué hace el sistema cuando algo falla) y fuera del manual (nivel
  de sistema)

**Idea central en una frase**

CAP no es un menú del que se eligen dos platos. Las particiones de red van a pasar se planeen o
no, así que la elección real de todo sistema repartido es qué hace durante una: seguir
contestando aunque pueda equivocarse, o negarse a contestar hasta estar seguro.

**Por qué hace falta saberlo**

- En cuanto un sistema ocupa más de una máquina unidas por red, esa red puede fallar: se cae un
  enlace, un centro de datos se queda aislado. El sistema tiene que decidir qué hacer en ese
  momento; no hay sistema repartido que se libre de esa decisión.
- «Coherencia» suena a algo bueno sin más, pero tiene grados (fuerte, eventual y puntos
  intermedios). La más fuerte choca con estar disponible o ser rápido. Tratarla como gratis o
  como todo o nada lleva a diseños que prometen más de lo que pueden cumplir.
- CAP es de las ideas peor citadas del diseño de sistemas. Malentender la tolerancia a
  particiones (que en un sistema repartido real no es opcional) lleva a conclusiones falsas como
  «hemos elegido CA».

**Una imagen para recordarlo**

Un grupo de amigos de viaje con un fondo común. Dos de ellos llevan las cuentas, cada uno en su
libreta, y las cuadran por mensajes cada vez que alguien paga. Un día van por separado a una zona
sin cobertura: eso es la **partición**. Cada uno tiene que decidir:

- **No pagar nada con el fondo hasta recuperar cobertura** y poder confirmar el saldo. Las
  cuentas nunca fallan, pero mientras tanto el fondo no sirve (**CP**).
- **Seguir pagando y apuntando en su libreta**, y cuadrar al volver. El fondo sigue sirviendo,
  pero al juntar las libretas pueden descubrir que entre los dos han gastado más de lo que había
  (**AP**).

Cuando hay cobertura no hay dilema: confirman y pagan. El dilema solo existe durante el corte.

**Los conceptos, uno a uno**

1. **El teorema CAP.** Un sistema de datos repartido solo puede garantizar dos de estas tres
   propiedades a la vez:
   - **Coherencia** (*consistency*): toda lectura ve la última escritura, o da error.
   - **Disponibilidad** (*availability*): toda petición recibe una respuesta que no es un error.
   - **Tolerancia a particiones** (*partition tolerance*): el sistema sigue funcionando aunque
     se pierdan o se retrasen mensajes entre sus máquinas.
2. **La P no es opcional.** En cualquier sistema repartido real acabará habiendo particiones: un
   cable cortado, un centro de datos aislado, un router que falla. Así que la elección real,
   durante una partición, es entre coherencia y disponibilidad: **CP o AP**.
3. **CP**: durante una partición elige coherencia. Prefiere no contestar (o dar un error) antes
   que devolver datos viejos o contradictorios. Es lo correcto cuando equivocarse es peor que no
   estar disponible, como en un libro de cuentas.
4. **AP**: durante una partición elige disponibilidad. Sigue contestando con los datos que tiene
   en su lado, aunque no coincidan con los del otro, y **reconcilia** las diferencias después. Es
   lo correcto cuando seguir respondiendo importa más que un desfase momentáneo, como un
   contador de «me gusta».
5. **Coherencia fuerte**: toda lectura devuelve la última escritura, como si solo hubiera una
   copia del dato, conteste la máquina que conteste. Es el modelo más fácil de razonar y el más
   caro de ofrecer con copias lejanas entre sí.
6. **Coherencia eventual**: si dejan de llegar escrituras, todas las copias acaban teniendo el
   mismo valor con el tiempo. Pero una lectura justo después de escribir puede devolver un valor
   viejo en alguna copia. Es mucho más débil, pero a menudo basta y es muchísimo más barata a
   gran escala.
7. **Hay puntos intermedios.**
   - **Leer lo que uno escribe** (*read-your-writes*): cada persona ve siempre sus propios
     cambios recientes, aunque los demás todavía no.
   - **Coherencia causal**: las operaciones que dependen unas de otras se ven en el mismo orden
     para todos; las que no tienen relación pueden verse en distinto orden. Por ejemplo, nadie ve
     una respuesta antes que la pregunta a la que responde.

   Los sistemas reales suelen elegir un punto concreto de este abanico, no uno de los dos
   extremos del libro.
8. **CAP solo habla de lo que pasa durante una partición.** Con la red sana, casi todos los
   sistemas ofrecen coherencia fuerte y alta disponibilidad a la vez. El dilema solo aparece
   durante el corte, y por eso es fácil diseñar sin tenerlo en cuenta: todo funciona hasta el día
   en que no.
9. **PACELC amplía CAP.** Si hay partición (**P**), se elige entre disponibilidad (**A**) y
   coherencia (**C**). Si no (**E**, *else*), sigue habiendo que elegir entre rapidez (**L**,
   *latency*) y coherencia (**C**), porque mantener copias con coherencia fuerte exige
   coordinarse, y eso lleva tiempo. El dilema no es solo de los días de avería: en el día a día
   se paga en espera.

**Una advertencia de vocabulario** *(nuestra, no viene en la lección)*: la C de CAP no es la C de
ACID (sesión 4). En ACID, coherencia significa que los datos cumplen las restricciones. En CAP,
que toda lectura ve la última escritura. Misma palabra, dos ideas distintas.

**CP frente a AP durante una partición**

| | CP (coherencia antes que disponibilidad) | AP (disponibilidad antes que coherencia) |
|---|---|---|
| Qué hace | Rechaza o retrasa peticiones | Sigue contestando con sus datos locales |
| Garantiza | Ninguna lectura vieja ni contradictoria | Que siempre hay respuesta |
| Precio | Algunas peticiones fallan | Datos viejos un rato; hay que reconciliar al volver |
| Encaja con | Dinero, existencias, reservas: equivocarse es peor que tardar | Redes sociales, contadores, «en línea / desconectado» |

**Qué hace una máquina cuando detecta una partición**

```mermaid
flowchart TD
    A[Partición de red] --> B{¿Equivocarse es peor que no estar disponible?}
    B -- Sí, p. ej. un libro de cuentas --> CP[CP: rechazar o dar error]
    B -- No, p. ej. un contador de me gusta --> AP[AP: contestar con los datos locales]
    CP --> C[Ninguna lectura vieja; algunas peticiones fallan]
    AP --> D[Siempre contesta; puede ir algo atrasado]
    D --> E[Reconciliar cuando se cure la partición]
```

**El abanico de la coherencia**, de más débil a más fuerte

| Modelo | Qué garantiza | Ejemplo propio |
|---|---|---|
| Eventual | Al final todas las copias coinciden, si dejan de llegar escrituras | El contador de visitas llega bien al cabo de unos segundos |
| Leer lo que uno escribe | Tú ves siempre tus propios cambios | Reservas una pista y aparece en «Mis reservas» al momento |
| Causal | Lo que depende de otra cosa se ve después de ella, para todos | Nadie ve «¡Gracias!» antes que el mensaje al que responde |
| Fuerte | Toda lectura ve la última escritura, en cualquier copia | El saldo de una cuenta |

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| Teorema CAP | Con una partición, un sistema repartido no puede ser a la vez coherente y disponible; como las particiones son inevitables, se elige entre CP y AP | Las libretas del viaje sin cobertura |
| Partición (*partition*) | Fallo de red que separa las máquinas en grupos que no se pueden comunicar | Dos centros de datos que pierden la conexión entre ellos |
| Coherencia fuerte (*strong consistency*) | Toda lectura ve la última escritura, conteste quien conteste | Como si solo hubiera una libreta |
| Coherencia eventual (*eventual consistency*) | Las copias acaban coincidiendo si dejan de llegar escrituras; mientras, puede leerse algo viejo | La réplica de lectura va unos segundos por detrás (sesión 3) |
| Reconciliar (*reconcile*) | Juntar las versiones de dos lados que han divergido y decidir el resultado | Cuadrar las dos libretas al recuperar cobertura |
| PACELC | Con partición, disponibilidad o coherencia; sin ella, rapidez o coherencia | Replicar en síncrono es más coherente, pero cada escritura espera a la copia |

**Errores típicos**

- Decir que un sistema «elige CA», como si la tolerancia a particiones fuera opcional. Todo
  sistema repartido real acabará teniendo una partición y necesita un comportamiento definido
  para ese momento.
- Creer que la coherencia eventual es «igual que la fuerte pero un poco más lenta». Solo
  garantiza que las copias coinciden **si dejan de llegar escrituras**; con carga continua se
  pueden leer datos claramente viejos o contradictorios.
- Aplicar el mismo modelo de coherencia a todo el sistema. Cada dato (un saldo, un contador de
  «me gusta») merece su propio punto del abanico.
- Usar CAP para discutir la rapidez en funcionamiento normal. CAP habla de las particiones; el
  día a día es cosa de PACELC.

**Dónde se ve en la práctica**

- Las bases NoSQL de clave-valor y de columnas anchas más conocidas tiran a AP: coherencia
  eventual por defecto y disponibles aunque falle la red. Encaja con carritos de compra y muros
  de actividad.
- Las bases relacionales con replicación síncrona, y alguna base global que usa relojes muy
  sincronizados, tiran a CP: prefieren la corrección aunque cueste disponibilidad o rapidez.
- Los sistemas que guardan la configuración de un clúster y eligen qué máquina manda son CP a
  propósito: prefieren dejar de contestar antes que arriesgarse a que dos máquinas crean a la vez
  que son la que manda.
- Una gran tienda en línea diseñó su carrito para seguir disponible durante las particiones:
  mejor que el carrito muestre algo un poco desfasado que dejar al cliente sin poder comprar.

**Ejemplo trabajado: la web del polideportivo con una réplica**

Desde la sesión 3, el polideportivo tiene una base principal y una réplica de lectura. Un día el
servidor de aplicación pierde la conexión con la principal, pero sigue viendo la réplica. Eso es
una partición. Se decide dato a dato:

| Acción | ¿Equivocarse es peor que no contestar? | Elección | Qué ve el vecino |
|---|---|---|---|
| Reservar una pista | Sí: dos reservas para la misma pista | CP | «Ahora no se puede reservar; inténtalo en unos minutos» |
| Pagar con el monedero | Sí: dinero | CP | Un error claro; no se cobra nada |
| Ver horarios y tarifas | No | AP | Los datos de la réplica, sin más |
| Ver pistas libres | No mucho: la reserva la confirma la principal | AP | Los datos de la réplica, con un aviso de que pueden estar atrasados |
| Contador de visitas | No | AP | Se suma en local y se reconcilia al volver |

Y en un día normal, sin partición (PACELC):

- La réplica va unos segundos por detrás de la principal: **coherencia eventual** para las
  lecturas. Para «pistas libres» basta.
- Pero cuando un vecino acaba de reservar, su página «Mis reservas» tiene que enseñarle la
  reserva al momento, o pensará que no ha funcionado y volverá a reservar. Hace falta **leer lo
  que uno escribe**: esa página, justo después de reservar, se lee de la principal.
- Si se quisiera que la réplica nunca fuera por detrás (replicación síncrona), cada reserva
  tardaría más, porque esperaría a la copia. Es el compromiso entre rapidez y coherencia.

Conclusión del ejemplo: igual que en las sesiones 4 y 5, se decide **dato a dato**. La pregunta
clave es la misma de siempre: ¿qué es peor para este dato, equivocarse o no contestar?

**Relación con el manual**

- **Lo confirma**: elegir CP es el **fallar alto y claro** del manual. Mejor un error explícito
  («ahora no se puede reservar») que seguir con datos que pueden estar mal.
- **Lo amplía**: elegir AP obliga a pensar de antemano cómo se reconcilia, y esa regla es una
  invariante más del diseño («si dos lados venden la última unidad, el segundo pedido se
  cancela y se avisa»). Si no se escribe, nadie la cumple.
- **Patrón que se repite** *(observación nuestra)*: las sesiones 4, 5 y 6 terminan en lo mismo.
  No se elige una base, una caché o una coherencia para todo el sistema, sino **para cada dato**,
  según lo que cuesta que esté mal. Probablemente merezca un apartado propio cuando hagamos el
  repaso.
- **Es nuevo**: CAP, PACELC y el abanico de modelos de coherencia.

**Dudas abiertas**

- ¿Cómo se reconcilia en la práctica en un sistema AP cuando los dos lados han cambiado el mismo
  dato? ¿Gana el último, se juntan los cambios o se le pregunta a la persona?
- ¿Cómo detecta una máquina que hay una partición y no que el otro lado simplemente va lento?

### Sesión 7. Replicación y particionado de bases de datos

- **Fecha**: 2026-12-07
- **Fase del manual**: Patrones (escalera de la pereza aplicada a la base de datos) y Modelar
  (la clave de partición sigue a las invariantes)

**Idea central en una frase**

Replicar es copiar los mismos datos en más máquinas, para que más gente lea a la vez y para
sobrevivir a una caída. Particionar es repartir datos distintos entre más máquinas, para poder
escribir y guardar más. Son dos problemas distintos, y los sistemas grandes acaban necesitando
las dos cosas.

**Por qué hace falta saberlo**

- Una sola base de datos tiene un techo de lecturas a la vez y es un único punto de fallo: si
  cae, caen todas las lecturas y escrituras.
- También tiene un techo de datos que puede guardar y de escrituras por segundo que puede
  absorber. Ahí no ayudan las copias: si los datos ya no caben en una máquina, más copias de lo
  mismo no cambian nada.
- Confundir los dos problemas (creer que replicar arregla las escrituras, o que particionar
  arregla la disponibilidad de las lecturas) lleva a atacar el cuello de botella equivocado.

**Una imagen para recordarlo**

Los papeles de un ayuntamiento.

- **Replicar** es el boletín municipal. Solo el ayuntamiento lo redacta (el líder), y cada
  biblioteca de barrio tiene una copia para consultarla (los seguidores). Más copias, más vecinos
  leyendo a la vez, y si una se moja quedan otras. Pero la copia de la biblioteca llega con un
  poco de retraso.
- **Particionar** es repartir los expedientes del padrón entre las oficinas de distrito: cada
  una guarda solo los de su zona. Ninguna oficina tiene todo, así que hay que saber a cuál ir. Y
  una pregunta como «¿cuántos vecinos nacieron en 1990 en toda la ciudad?» obliga a ir a todas.
  Si un barrio nuevo crece mucho, su oficina se colapsa mientras las demás están tranquilas.

**Los conceptos, uno a uno**

1. **Líder y seguidores** (*leader-follower* o *primary-replica*). Una máquina, el líder, acepta
   todas las escrituras. Una o más seguidoras copian sus datos y normalmente atienden lecturas.
   Mejora al momento la capacidad de lectura y da redundancia: si el líder muere, se asciende a
   una seguidora.
2. **Síncrona o asíncrona.**
   - **Síncrona**: el líder espera a que al menos una seguidora confirme antes de dar la
     escritura por buena. Más segura, más lenta.
   - **Asíncrona**: el líder confirma al momento y copia en segundo plano. Más rápida, pero si el
     líder muere antes de copiar, se pierden las últimas escrituras.

   Es el compromiso entre rapidez y coherencia de PACELC (sesión 6).
3. **Réplicas de lectura y su retraso.** Quitan lecturas al líder, y como casi todos los sistemas
   leen mucho más de lo que escriben, funcionan muy bien. Pero una réplica puede ir un poco por
   detrás del líder: es el **retraso de replicación**, una forma de coherencia eventual. La
   aplicación tiene que aguantarlo o esquivarlo en las lecturas que deben estar al día.
4. **Particionar** (*sharding* o partición horizontal). Repartir los datos entre varias bases,
   cada una (una **partición**) con una parte de las filas. Ninguna máquina guarda ni sirve todo.
   A diferencia de las réplicas, las particiones tienen datos distintos, no copias.
5. **Por hash.** Se aplica una función hash a la **clave de partición** (por ejemplo, el id del
   usuario) para decidir en qué partición va cada fila. Reparte de forma pareja y evita puntos
   calientes, pero las consultas por rango («usuarios dados de alta esta semana») salen caras:
   las filas están desperdigadas por todas las particiones.
6. **Por rangos.** Cada partición se queda con un tramo seguido de la clave (ids del 1 al millón
   en la primera, por ejemplo). Las consultas por rango son rápidas y naturales, pero hay riesgo
   de partición caliente si las escrituras se concentran en un tramo: todos los usuarios nuevos
   caen en la partición que tiene los ids más altos.
7. **Por directorio.** Un servicio aparte guarda, clave a clave, en qué partición está cada dato.
   Da total libertad para mover datos sin un esquema fijo de hash o de rangos, pero ese servicio
   se convierte en una pieza crítica nueva que además puede ser un cuello de botella.
8. **Partición caliente** (*hot shard*). Pasa cuando la clave elegida no reparte de verdad el
   tráfico o los datos. Si se particiona por cliente y un cliente es el 40 % del tráfico, su
   partición será el cuello de botella por muchas particiones que haya. Particionar solo ayuda
   si la clave reparte la carga de forma pareja.
9. **Operaciones entre particiones.** Una consulta o transacción que toca datos de más de una
   partición (un JOIN entre particiones, una transacción que cambia a dos usuarios que están en
   particiones distintas) es el precio de verdad del particionado. O es imposible, o exige una
   coordinación repartida complicada, o hay que resolverla en la aplicación. Por eso particionar
   suele ser un paso posterior y más difícil que replicar.

**Replicar frente a particionar**

| | Replicar | Particionar |
|---|---|---|
| Qué hace | Copia los mismos datos | Reparte datos distintos |
| Resuelve | Muchas lecturas y sobrevivir a caídas | Muchos datos y muchas escrituras |
| No resuelve | Las escrituras: solo escribe el líder | Las caídas: cada partición necesita sus propias réplicas |
| Precio | Retraso de replicación (coherencia eventual) | Operaciones entre particiones; elegir bien la clave |
| Cuándo | Primero: es más sencillo y el problema más común | Después, cuando una máquina ya no da para escribir o guardar |

**Las tres formas de particionar**

| | Por hash | Por rangos | Por directorio |
|---|---|---|---|
| Cómo decide | Hash de la clave | Tramo de la clave | Lo consulta en un servicio |
| Reparto | Parejo | Riesgo de partición caliente | El que se quiera |
| Consultas por rango | Caras: hay que ir a todas | Rápidas | Depende de cómo se reparta |
| Mover datos después | Difícil | Posible, partiendo tramos | Fácil |
| Precio | Pierde el orden | Puntos calientes | Una pieza crítica más |

**¿Qué problema tiene de verdad mi base de datos?**

```mermaid
flowchart TD
    A[La base de datos no da abasto] --> B{¿Demasiadas lecturas, o demasiados datos o escrituras?}
    B -- Lecturas --> R[Réplicas de lectura]
    B -- Datos o escrituras --> S[Repartir en particiones]
    S --> C{¿La clave reparte de forma pareja?}
    C -- Sí --> OK[La carga se reparte]
    C -- No --> HOT[Partición caliente: cuello de botella]
```

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| Líder y seguidores (*leader-follower*) | Una máquina escribe; las demás copian y atienden lecturas | El ayuntamiento redacta el boletín; las bibliotecas tienen copias |
| Replicación síncrona / asíncrona | Esperar a la copia antes de confirmar, o confirmar y copiar después | Síncrona: más segura. Asíncrona: más rápida, puede perder lo último |
| Retraso de replicación (*replication lag*) | Lo que tarda una escritura del líder en verse en una seguidora | La copia del boletín llega a la biblioteca al día siguiente |
| Ascender una seguidora (*failover*) | Convertir una seguidora en líder cuando el líder cae | Si el ayuntamiento se inunda, una biblioteca pasa a redactar el boletín |
| Particionar (*sharding*) | Repartir los datos entre varias bases, cada una con una parte | Los expedientes del padrón repartidos por distritos |
| Clave de partición (*shard key*) | El campo que decide en qué partición va cada fila; la decisión más importante del particionado | El distrito del vecino |
| Partición caliente (*hot shard*) | Una partición que recibe mucha más carga que las demás | La oficina del barrio nuevo, colapsada |
| Consulta entre particiones (*cross-shard query*) | Una consulta o transacción que necesita datos de varias particiones | «Vecinos nacidos en 1990 en toda la ciudad» |

**Errores típicos**

- Creer que replicar resuelve las escrituras. Con líder y seguidores, solo escribe el líder: las
  réplicas no añaden capacidad de escritura.
- Leer de una réplica y esperar ver al momento lo que se acaba de escribir en el líder, sin
  contar con el retraso de replicación.
- Elegir la clave de partición por comodidad (un id que se incrementa solo) en vez de por cómo se
  accede a los datos y cómo se reparte el tráfico. Las particiones calientes llegan después.
- Subestimar lo difíciles que se vuelven las consultas y transacciones entre particiones, y
  particionar sin haber probado antes lo sencillo: una máquina más grande o réplicas de lectura.
- Tratar el particionado como una decisión solo técnica. Volver a repartir los datos cuando
  crecen de forma desigual es una migración difícil: es mucho más fácil planearla desde el
  principio que añadirla después.

**Dónde se ve en la práctica**

- Las bases relacionales más usadas traen replicación líder-seguidores de serie, y los servicios
  de bases de datos en la nube ofrecen réplicas de lectura como una opción más.
- Una red social de fotos particionó pronto sus usuarios por id, con un sistema propio que metía
  la partición dentro de cada id generado, para que las escrituras siguieran repartidas al
  crecer a cientos de millones de usuarios.
- Una plataforma de chat pasó sus mensajes a una base de columnas anchas que particiona por hash
  de serie, porque una sola relacional no podía guardar ni servir los mensajes de sus servidores
  más grandes.
- La documentación de una base de documentos muy usada avisa expresamente de las particiones
  calientes cuando la clave es una marca de tiempo que siempre crece: todas las escrituras nuevas
  van a la misma partición.

**Ejemplo trabajado: el polideportivo se convierte en la red de polideportivos de la región**

La web ya no es de un polideportivo, sino de cincuenta. Una sola base con réplicas aguanta las
lecturas, pero no las escrituras ni los datos de diez años de reservas. Toca particionar, y la
pregunta clave es **por qué clave**:

| Clave | Ventaja | Problema | ¿Vale? |
|---|---|---|---|
| Id del vecino, por hash | Reparto parejo | «Pistas libres en mi polideportivo» y la regla «una pista, una reserva por hora» quedan repartidas entre todas las particiones: la base ya no puede impedir dos reservas | No |
| Fecha de la reserva, por rangos | Las consultas por semana son rápidas | Todas las reservas nuevas caen en la partición de la semana actual: partición caliente | No |
| Polideportivo, por directorio | Todo lo de una instalación (pistas, reservas, la regla de unicidad) está en la misma partición | El polideportivo de la capital es el 40 % del tráfico | Sí, con un ajuste |

El ajuste: con el directorio, la capital va a una partición para ella sola y los pueblos
pequeños comparten otra. El directorio se vuelve una pieza crítica, pero cambia muy poco, así que
se guarda en caché (sesión 5) y no se consulta en cada petición.

Además, cada partición tiene su líder y sus seguidoras: particionar no quita la necesidad de
replicar.

Conclusión del ejemplo: la clave de partición no se elige por comodidad, sino por **lo que hay
que consultar y garantizar junto**. Si una regla (una invariante) necesita ver ciertos datos a la
vez, esos datos tienen que caer en la misma partición.

**Relación con el manual**

- **Lo confirma**: la escalera de la pereza, ya completa para la base de datos: primero una
  máquina más grande (sesión 3), después réplicas de lectura y, solo al final, particionar.
- **Lo amplía**: las **invariantes** del manual deciden la clave de partición. Una regla que
  abarca datos de dos particiones deja de poder imponerla la base (sesión 4) y pasa a la
  aplicación, que es mucho más frágil. Diseñar las invariantes antes ayuda a particionar bien
  después.
- **Lo amplía**: el ascenso de una seguidora cuando cae el líder es otro caso de decidir qué
  pasa cuando algo falla (sesión 6).
- **Es nuevo**: líder y seguidores, replicación síncrona y asíncrona, las tres formas de
  particionar, las particiones calientes y el precio de las operaciones entre particiones.

**Dudas abiertas**

- Con particionado por hash, ¿qué pasa al añadir una partición nueva? Si cambia el número de
  particiones, cambia a dónde va cada clave. Seguramente haya una técnica para mover pocos datos.
- Si el líder cae y se asciende una seguidora, ¿qué impide que el líder viejo vuelva y haya dos
  líderes escribiendo a la vez? Parece que esto es lo que resuelven los sistemas CP de
  coordinación de la sesión 6.

### Sesión 8. Colas de mensajes y trabajo asíncrono

- **Fecha**: 2026-12-07
- **Fase del manual**: Estructurar (separar a quien pide de quien hace, aislar los efectos) y
  Blindar (duplicados, mensajes que fallan, desbordes)

**Idea central en una frase**

Una cola permite que la parte del sistema que recibe el trabajo deje de depender, en tiempo
real, de lo rápido que va la parte que lo hace. Es la diferencia entre que un servicio lento
arrastre a todo el sistema y que simplemente se quede un poco atrás.

**Por qué hace falta saberlo**

- Cuando un servicio llama a otro y espera la respuesta (en síncrono), queda atado a él: va tan
  rápido y está tan disponible como el otro. Un servicio de correo lento o caído puede hacer
  lento o imposible darse de alta, aunque el correo de bienvenida no haga falta para que la
  cuenta exista.
- Hay trabajo lento o que llega a rachas: mandar correos en masa, convertir un vídeo, generar un
  informe. Hacer esperar a la persona hasta que termina le hace perder el tiempo en algo que no
  necesita al momento.
- Sin algo que absorba la diferencia entre lo rápido que llega el trabajo y lo rápido que se
  puede hacer, un pico de tráfico (unas rebajas relámpago, algo que se hace viral) o tumba a los
  servicios de detrás o se pierde sin avisar. Las dos cosas son inaceptables si el trabajo tiene
  que hacerse tarde o temprano.

**Una imagen para recordarlo**

El registro de entrada de una administración. Llevas tu solicitud a la ventanilla, te la sellan
con un número de registro y te vas: no te quedas esperando a que la tramiten. Los funcionarios
van sacando expedientes de la bandeja al ritmo que pueden. Si un lunes llegan cien solicitudes,
la bandeja crece, pero ni la ventanilla se bloquea ni la oficina se hunde.

- La ventanilla es el **productor**; los funcionarios, los **consumidores**; la bandeja, la
  **cola**.
- Si llega dos veces la misma solicitud, el número de registro delata el duplicado:
  **idempotencia**.
- Una solicitud ilegible no se queda bloqueando la bandeja: va a una carpeta de incidencias (la
  **cola de mensajes muertos**).
- Si la bandeja se desborda, hay que decidir: dar cita previa (frenar a los productores), poner
  a más funcionarios (escalar consumidores) o atender solo lo urgente (descartar carga). Eso es
  la **contrapresión**.
- Y cuando sale una ley nueva, se publica en el boletín y cada departamento interesado la lee y
  actúa por su cuenta: eso es **publicar y suscribirse**.

**Los conceptos, uno a uno**

1. **La cola separa a productores y consumidores.** El productor publica un mensaje y sigue con
   lo suyo. El consumidor lo recoge cuando puede. Ninguno necesita saber lo rápido que va el
   otro, si está disponible ni cuántas copias del otro hay.
2. **Un consumidor lento o caído no bloquea al productor.** El trabajo se acumula en la cola y
   se procesa cuando el consumidor se recupera, en vez de que la petición del productor falle o
   se quede colgada.
3. **Absorbe los picos** (*load leveling* o *buffering*). Si llegan 10.000 mensajes en un
   segundo y los consumidores solo pueden con 1.000 por segundo, la cola guarda el atasco y los
   consumidores lo van sacando a un ritmo sostenible, en vez de hundirse.
4. **Entrega al menos una vez** (*at-least-once*). La garantía más habitual: cada mensaje llega
   una o más veces. Un consumidor puede ver el mismo mensaje dos veces, por ejemplo si se cae
   después de procesarlo pero antes de confirmarlo. Por eso los consumidores tienen que ser
   **idempotentes**: procesar dos veces el mismo mensaje debe dar el mismo resultado que
   procesarlo una. Lo normal es dar a cada mensaje un id único y apuntar los ya procesados.
5. **Entrega exactamente una vez** (*exactly-once*). Es lo que se querría, pero es muy difícil de
   garantizar en un sistema repartido. Casi todo lo que se vende como «exactamente una vez» es
   en realidad «al menos una vez» más consumidores idempotentes, que en la práctica da el mismo
   resultado.
6. **Contrapresión** (*backpressure*). Pasa cuando los consumidores no dan abasto y la cola se
   acerca a su capacidad. Hace falta una política explícita: frenar a los productores, descartar
   mensajes de menos prioridad, añadir consumidores automáticamente o dejar crecer la cola si
   cabe. No hacer nada solo retrasa el fallo.
7. **El orden no siempre se respeta.** Algunas colas (una sola partición de Kafka, por ejemplo)
   mantienen el orden estricto. Otras, con varios consumidores sacando mensajes a la vez, no
   garantizan ningún orden. Si un caso necesita orden estricto (una serie de cambios en el mismo
   documento), eso cambia qué cola y qué configuración encajan.
8. **Cola de mensajes muertos** (*dead letter queue*). Recoge los mensajes que fallan una y otra
   vez (uno mal formado que ningún consumidor sabe procesar) y los aparta, en vez de que un
   mensaje envenenado se reintente para siempre y bloquee la cola entera.
9. **Publicar y suscribirse** (*pub/sub*). Un patrón parecido pero distinto: en vez de que un
   mensaje lo saque un solo consumidor, se difunde a todos los suscriptores de ese tema. Sirve
   cuando varios sistemas independientes tienen que reaccionar al mismo evento. Por ejemplo,
   «pedido realizado» lanza a la vez existencias, facturación y avisos.

**Síncrono frente a asíncrono con una cola**

| | Síncrono | Asíncrono, con cola |
|---|---|---|
| Quien llama | Espera la respuesta | Publica y sigue |
| Disponibilidad | Atada a la del servicio llamado | Independiente: el trabajo espera en la cola |
| Picos | Los sufre el servicio de detrás | Los absorbe la cola |
| Precio | Si el de detrás va lento o cae, cae también quien llama | Retraso, consumidores idempotentes y más piezas que vigilar |
| Encaja con | Lo que la persona necesita saber ya | Lo que puede pasar «en un rato» |

**Cola frente a publicar y suscribirse**

| | Cola | Publicar y suscribirse |
|---|---|---|
| Quién recibe cada mensaje | Un solo consumidor | Todos los suscriptores del tema |
| Para qué | Repartir trabajo entre varios trabajadores | Que varios sistemas reaccionen al mismo evento |
| Ejemplo | Mandar cada correo pendiente | «Reserva hecha» avisa a correo, facturación y estadísticas |

**Qué le pasa a un mensaje cuando un consumidor lo saca**

```mermaid
flowchart TD
    A[Se saca el mensaje de la cola] --> B[El consumidor lo procesa]
    B --> C{¿Ha ido bien?}
    C -- Sí --> D[Confirmar y quitarlo de la cola]
    C -- No --> E{¿Se acabaron los reintentos?}
    E -- No --> F[Devolverlo a la cola para otro intento]
    E -- Sí --> G[Mandarlo a la cola de mensajes muertos]
```

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| Productor (*producer*) | Quien crea el trabajo y lo publica en la cola sin esperar a que se haga | La ventanilla de registro |
| Consumidor (*consumer*) | Quien saca mensajes de la cola y los procesa a su ritmo | Los funcionarios que tramitan |
| Cola de mensajes (*message queue*) | Donde esperan los mensajes hasta que alguien los procesa | La bandeja de expedientes |
| Confirmar (*acknowledge*) | Avisar a la cola de que un mensaje ya está procesado y se puede quitar | Poner el sello de «tramitado» |
| Entrega al menos una vez (*at-least-once*) | Cada mensaje llega una o más veces; puede haber duplicados | Una solicitud entregada por duplicado |
| Idempotencia (*idempotency*) | Procesar algo dos veces da lo mismo que una | Mirar el número de registro antes de tramitar |
| Contrapresión (*backpressure*) | Los consumidores no dan abasto; hace falta una política | Cita previa cuando la bandeja se desborda |
| Cola de mensajes muertos (*dead letter queue*) | Donde van los mensajes que fallan una y otra vez | La carpeta de incidencias |
| Publicar y suscribirse (*pub/sub*) | Un mensaje llega a todos los interesados en un tema | Una ley publicada en el boletín |

**Errores típicos**

- Dar por hecho que la tecnología de colas garantiza «exactamente una vez», en vez de diseñar
  consumidores idempotentes contra el «al menos una vez» real.
- Usar una cola para trabajo que necesita una respuesta inmediata: se añaden retraso y
  complejidad donde la persona de verdad tiene que esperar la respuesta.
- No planear la contrapresión y dejar que una cola sin límite crezca para siempre durante un
  pico largo, sin una política para cuando los consumidores se quedan atrás.
- Olvidar que casi ninguna configuración garantiza el orden por defecto, y escribir lógica que
  supone sin decirlo que los mensajes llegan en el orden en que se mandaron.
- No tener cola de mensajes muertos (o algo equivalente) y dejar que un mensaje mal formado se
  reintente para siempre y atasque a todos los consumidores.

**Dónde se ve en la práctica**

- Las aplicaciones de viajes en coche con conductor publican cada evento (la posición del
  conductor, un viaje terminado) para que precios, emparejamiento y análisis reaccionen sin
  depender de quien lo generó.
- Las tiendas en línea separan con una cola el momento de pagar de los pasos de después
  (almacén, envío), para que un almacén lento no bloquee la compra.
- Las aplicaciones de mensajería de empresa ponen en cola los avisos: un mensaje en un canal
  puede avisar a miles de personas sin que el envío espere a todos los avisos.
- Las plataformas de vídeo ponen en cola cada vídeo subido para convertirlo a varias
  resoluciones: la subida termina al momento y la conversión se hace después.

**Ejemplo trabajado: qué pasa al reservar una pista**

Cuando un vecino reserva, ¿qué tiene que pasar ya y qué puede pasar en un rato?

| Tarea | ¿La necesita ya el vecino? | Cómo |
|---|---|---|
| Comprobar que la pista está libre y guardar la reserva | Sí: necesita saber si la tiene | Síncrono, contra la base de datos (sesiones 4 y 6) |
| Cobrar del monedero | Sí: forma parte de la reserva | Síncrono, en la misma transacción |
| Correo de confirmación | No | Asíncrono, por cola |
| Factura en PDF | No | Asíncrono, por cola |
| Estadísticas de uso | No | Asíncrono |
| Aviso al monitor de la pista | No | Asíncrono |

Como las cuatro últimas reaccionan al mismo hecho, la web publica un solo evento, «reserva
hecha», y cada sistema se suscribe (publicar y suscribirse). Si mañana hay que avisar también al
servicio de limpieza, se añade un suscriptor sin tocar el código de reservar.

Lo que se blinda:

- **El lunes a las 9** llegan miles de reservas en un minuto. Los correos se acumulan en la cola
  y salen en los minutos siguientes, sin tumbar el servidor de correo ni hacer esperar a nadie.
- **Duplicados.** Si el consumidor de correo se cae justo después de mandar uno y antes de
  confirmarlo, el mensaje vuelve a la cola. Antes de mandar, mira si ya hay un correo enviado
  para esa reserva (el id de la reserva hace de número de registro). Así el vecino no recibe dos.
- **Orden.** El vecino reserva y cancela al minuto. Si «cancelada» se procesa antes que
  «hecha», podría llegarle el recordatorio de una reserva cancelada. Solución: al procesar, mirar
  el estado actual de la reserva en la base de datos en vez de fiarse del orden de los mensajes.
- **Mensajes muertos.** Un vecino escribió mal su correo y el envío falla siempre. Tras tres
  intentos, el mensaje va a la cola de mensajes muertos, y alguien la revisa. El resto de
  correos sigue saliendo.
- **Contrapresión.** Si la cola de correos pasa de cierto tamaño, se añaden consumidores. Y si
  aun así no da abasto, los recordatorios (que pueden esperar) ceden paso a las confirmaciones.

Conclusión del ejemplo: lo que la persona necesita saber ya va en síncrono; lo demás, a la cola.
Y todo lo que sale de la cola tiene que aguantar duplicados, desorden y fallos repetidos.

**Relación con el manual**

- **Lo confirma**: en el manual, mandar un correo o generar un PDF son **efectos**, y la lógica
  no debe depender de ellos. La cola lleva esa idea al nivel de sistema: reservar no depende de
  que el correo funcione.
- **Lo confirma**: la cola de mensajes muertos es **fallar alto y claro**. El mensaje que falla
  no se traga en silencio ni bloquea a los demás: queda apartado y a la vista para que alguien lo
  mire.
- **Lo amplía**: la idempotencia es una invariante nueva que hay que diseñar a propósito («cada
  reserva genera como mucho un correo de confirmación»), con un dato que la haga cumplir (el id
  de la reserva).
- **Lo amplía**: publicar y suscribirse aplica la regla de la flecha. Quien reserva no conoce a
  quién le interesa la reserva; son los interesados los que dependen del evento.
- **Es nuevo**: entrega al menos una vez, contrapresión, garantías de orden, colas de mensajes
  muertos y la diferencia entre cola y publicar y suscribirse.

**Dudas abiertas**

- Si la web guarda la reserva en la base de datos y justo después se cae sin publicar el evento,
  el vecino no recibe correo. Y si publica primero y la reserva falla, recibe un correo de una
  reserva que no existe. ¿Cómo se hacen las dos cosas «a la vez»?
- Cuando el trabajo asíncrono termina (la factura ya está), ¿cómo se entera la persona? ¿Mira
  ella de vez en cuando o se le avisa?

### Sesión 9. Diseño de APIs: REST, GraphQL y gRPC

- **Fecha**: 2026-12-07
- **Fase del manual**: Modelar (el contrato con tipos) y Blindar (la API es la frontera);
  desarrolla el paso 4 del marco de la sesión 1

**Idea central en una frase**

REST, GraphQL y gRPC no compiten en calidad: cada uno está hecho para una forma de problema.
REST, para recursos que se consultan y se modifican. GraphQL, para consultas flexibles sobre una
red de datos relacionados. gRPC, para llamadas rápidas y con tipos entre servicios internos.
Elegir uno es elegir para qué cliente se optimiza.

**Por qué hace falta saberlo**

- Un equipo usa REST para todo porque es lo que conoce, y descubre que su app de móvil hace seis
  viajes de ida y vuelta para montar una sola pantalla, porque ningún endpoint devuelve justo lo
  que esa pantalla necesita.
- Otro equipo conecta dos servicios internos con JSON sobre HTTP hecho a mano, y pierde tiempo en
  errores al convertir los datos y en lecturas lentas que un protocolo binario con tipos habría
  evitado desde el principio.
- Sin saber para qué sirve cada estilo, se discute cuál es «mejor» en abstracto. La pregunta real
  es siempre: quién llama, por qué red y cada cuánto cambia la forma de lo que pide.

**Una imagen para recordarlo**

Tres formas de conseguir ropa en una tienda grande.

- **REST** son los productos ya empaquetados en las estanterías: coges el paquete «camiseta
  básica, talla M» y te llevas exactamente lo que trae, ni más ni menos. Si quieres otra cosa,
  coges otro paquete. Todo el mundo sabe comprar así, y la tienda puede tener los paquetes ya
  preparados.
- **GraphQL** es un asesor de compras: le dices exactamente qué quieres («la camiseta en azul,
  los pantalones a juego en mi talla y solo un cinturón») y te lo trae todo en un viaje. A cambio,
  la tienda tiene que poder atender cualquier combinación, y hay que ponerle límites: alguien
  podría pedirle «todo el almacén en todas las tallas».
- **gRPC** es el pedido interno entre la tienda y su almacén, con un formulario de códigos que
  los dos conocen de memoria. Rapidísimo y sin malentendidos, pero un cliente de la calle no
  sabría rellenarlo.

**Los conceptos, uno a uno**

1. **REST: recursos y verbos.** El sistema se modela como **recursos**, sustantivos como
   `/usuarios/42` o `/pedidos/17`, y se actúa sobre ellos con los verbos de HTTP (GET, POST, PUT,
   DELETE). La estructura de la URL y los códigos de estado tienen significado. Por eso REST es
   fácil de cachear, fácil de razonar y lo entiende prácticamente cualquier cliente y herramienta
   HTTP.
2. **Su punto débil: respuestas de forma fija.** Cada endpoint devuelve unos campos fijos. Un
   cliente que necesita datos de tres recursos hace tres peticiones, o el servidor crea un
   endpoint especial para esa pantalla. Ese patrón se repite hasta llenar la API de endpoints de
   un solo uso.
3. **GraphQL: un endpoint y un esquema.** Un solo endpoint, respaldado por un **esquema** que
   describe todos los tipos y relaciones de los datos. El cliente manda una consulta con
   exactamente los campos que quiere, anidados a través de las relaciones, en un solo viaje. Se
   acaban a la vez el **exceso de datos** (recibir campos que no hacen falta) y la **falta de
   datos** (tener que hacer otra petición para lo relacionado).
4. **GraphQL lleva la complejidad al servidor.** Resolver una consulta muy anidada puede lanzar
   sin que se note muchas consultas caras a la base de datos (el **problema N+1**) si el
   servidor no las agrupa a propósito. Y a un servidor GraphQL ingenuo se le puede pedir una
   consulta tan grande que lo tumbe. Por eso analizar el coste de las consultas y limitar su
   profundidad no son extras opcionales.
5. **gRPC: llamar a una función remota como si fuera local.** Usa **Protocol Buffers** (un
   formato binario compacto con esquema estricto) y HTTP/2 para llamar, por ejemplo, a
   `cliente.getUsuario(id)` en vez de montar una URL y leer texto JSON. La codificación binaria y
   la multiplexación de HTTP/2 (sesión 2) lo hacen bastante más rápido y ligero que JSON sobre
   HTTP cuando hay muchísimas llamadas entre servicios.
6. **El esquema de gRPC se comprueba al compilar.** El archivo `.proto` se impone al compilar,
   en el cliente y en el servidor, así que los tipos que no encajan se detectan antes de
   desplegar, no en marcha como en una API JSON sin tipos. A cambio, es poco amigable para un
   navegador que quiera llamarlo directamente y casi ilegible al depurar con una herramienta de
   texto.
7. **REST encaja con APIs públicas y de socios**, donde importan más la compatibilidad, la caché
   y la sencillez que arañar el último milisegundo. Por ejemplo, una API de pagos o un catálogo
   público que usan muchos clientes que no tienen nada que ver entre sí.
8. **GraphQL encaja con productos que tienen clientes de muchas formas** sacando datos de la
   misma red: una app de móvil y una web que necesitan trozos distintos de los mismos usuarios,
   publicaciones y comentarios, y un equipo de interfaz que quiere avanzar sin esperar a que se
   cambien los endpoints.
9. **gRPC encaja con llamadas internas entre servicios** de la misma organización, donde los dos
   lados son tuyos, el esquema cambia a la vez en ambos y el volumen y la rapidez de las llamadas
   importan de verdad. No con llamadas de desarrolladores externos cualesquiera.

**Los tres estilos, frente a frente**

| | REST | GraphQL | gRPC |
|---|---|---|---|
| Cómo se piensa | Recursos y verbos HTTP | Una red de tipos; el cliente elige campos | Funciones remotas |
| Endpoints | Muchos, uno por recurso | Uno | Servicios y métodos del `.proto` |
| Formato | Normalmente JSON | JSON | Binario (Protocol Buffers) |
| Contrato | Más suelto | Esquema obligatorio | Esquema obligatorio, comprobado al compilar |
| Caché HTTP | Fácil | Difícil: todo va al mismo endpoint | No aplica |
| Punto débil | Exceso y falta de datos; endpoints de un solo uso | N+1 y consultas abusivas | Mal para navegadores y para externos |
| Encaja con | APIs públicas y de socios | Varias interfaces sobre los mismos datos | Servicios internos con mucho tráfico |

**El mismo dato con REST y con GraphQL**: el perfil de un usuario con sus tres últimas
publicaciones.

| REST | GraphQL |
|---|---|
| `GET /usuarios/42` devuelve el usuario | Una consulta: `usuario(id: 42) { nombre, publicaciones(limite: 3) { titulo } }` |
| `GET /usuarios/42/publicaciones?limite=3`: un segundo viaje | Un solo viaje, con exactamente esos campos |
| El servidor decide la forma de la respuesta | El servidor resuelve la relación por dentro |

**¿Qué estilo encaja con quien llama?**

```mermaid
flowchart TD
    A[¿Quién llama a esta API?] --> B{¿Un servicio interno que controlas?}
    B -- Sí --> G[gRPC: rápido, con tipos, binario]
    B -- No --> C{¿Los clientes piden formas muy distintas?}
    C -- Sí, muchas apps y pantallas --> Q[GraphQL: el cliente elige los campos]
    C -- No, recursos fijos --> R[REST: cacheable y universal]
```

**Se combinan.** Un sistema real puede usar los tres a la vez: una pasarela GraphQL para las
apps, que por dentro llama por gRPC a los servicios internos, y una API REST pública para los
socios.

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| Recurso (*resource*) | En REST, un sustantivo con URL estable sobre el que se actúa con verbos HTTP | `/pistas/3`, `/reservas/981` |
| Código de estado (*status code*) | Número de la respuesta HTTP que dice cómo ha ido | 201 creado; 404 no existe; 409 conflicto, la pista ya está reservada |
| Exceso de datos (*over-fetching*) | Recibir más campos de los que hacen falta | Pedir el perfil completo para enseñar solo el nombre |
| Falta de datos (*under-fetching*) | No recibir bastante y tener que hacer más peticiones | Pedir la reserva y después, aparte, la pista y el monitor |
| Problema N+1 | Una consulta para la lista y otra más por cada elemento, en vez de una agrupada | 1 consulta para 50 reservas + 50 consultas, una por pista |
| Protocol Buffers (*protobuf*) | El formato binario con tipos estrictos de gRPC, definido en un `.proto` común | `message Reserva { int64 id = 1; int32 pista = 2; }` |
| Esquema primero (*schema-first*) | Definir el contrato (tipos, campos, operaciones) antes de programar | Escribir el `.proto` o el esquema GraphQL antes del servidor |
| Pasarela (*gateway*) | Una puerta de entrada única que reparte las peticiones a los servicios de detrás | La pasarela GraphQL delante de los servicios internos |

**Errores típicos**

- Plantearlo como un debate sobre «el mejor estilo» en vez de elegir según quién llama y cada
  cuánto cambia la forma de lo que pide.
- Adoptar GraphQL sin límites de profundidad ni análisis de coste, y dejar el servidor expuesto a
  que una sola consulta anidada tumbe la base de datos.
- Usar gRPC para una API pública a la que tienen que llamar desarrolladores externos o
  navegadores, que casi nunca pueden usarlo con facilidad.
- Llenar una API REST de docenas de endpoints para pantallas concretas para esquivar las
  respuestas de forma fija, cuando ese dolor es justo la señal de que GraphQL podría encajar.
- Dar por hecho que GraphQL es más rápido que REST: una consulta GraphQL mal resuelta puede ir
  mucho más lenta que un endpoint REST bien cacheado con los mismos datos.

**Dónde se ve en la práctica**

- GraphQL nació en una gran red social para resolver el exceso y la falta de datos en sus apps de
  móvil, que sacaban trozos muy distintos de la misma red de datos.
- Las grandes APIs públicas de pagos son REST a propósito: millones de desarrolladores sin
  relación entre sí las integran, y que sea universal, cacheable y fácil de entender pesa mucho
  más que ganar unos milisegundos.
- gRPC nació en un gran buscador para sus llamadas internas entre servicios, donde quien llama y
  quien responde son suyos y se actualizan a la vez.
- Las plataformas de vídeo bajo demanda usan gRPC entre sus cientos de servicios internos por lo
  mismo: muchísimas llamadas, los dos lados bajo control y necesidad de rapidez y tipos
  estrictos.

**Ejemplo trabajado: las APIs de la red de polideportivos**

La red de polideportivos (sesión 7) tiene tres tipos de cliente:

| Quién llama | Qué necesita | Estilo |
|---|---|---|
| Apps de terceros: agendas deportivas, webs de ayuntamientos | Consultar instalaciones y horarios y reservar, de forma estable y bien documentada | REST |
| La app de los vecinos, con la pantalla «Mi semana» | Sus reservas, cada pista, el monitor y el estado del pago, todo en una pantalla | REST con un endpoint para esa pantalla, o GraphQL si las pantallas se multiplican |
| El servicio de reservas llamando al de pagos | Muchas llamadas internas, rápidas, entre servicios propios | gRPC, si de verdad son servicios separados |

La API pública REST:

- `GET /instalaciones/12/pistas`: las pistas de una instalación. Cambia poco, así que se
  cachea en la CDN (sesión 5).
- `GET /pistas/3/huecos?fecha=2026-12-14`: los huecos libres de una pista ese día.
- `POST /reservas`: crear una reserva. Devuelve **201** si ha ido bien y **409** si la pista ya
  está cogida (la restricción de unicidad de la sesión 4 llega hasta el cliente como un error
  claro).
- `DELETE /reservas/981`: cancelarla.

La pantalla «Mi semana», hecha solo con REST, necesita cuatro peticiones (reservas, pistas,
monitores y pagos): **falta de datos**. Hay dos salidas:

- Mientras haya una sola app, un endpoint `GET /yo/semana` hecho para esa pantalla es lo más
  sencillo. *(Esta salida es nuestra: la escalera de la pereza.)*
- Si llegan una web, una app de monitores y otra de administración, cada una con sus pantallas, y
  los endpoints de un solo uso se multiplican, esa es la señal para pasar a GraphQL. Entonces hay
  que vigilar el **N+1**: listar las reservas de la semana con el nombre de cada pista debe hacer
  una consulta agrupada para las pistas, no una por reserva. Y hay que **limitar la
  profundidad**, para que nadie pueda pedir «instalaciones → pistas → reservas → vecinos →
  reservas...».

Conclusión del ejemplo: no hay un estilo para todo el sistema. Se elige **para cada cliente**,
igual que en las sesiones 4 a 6 se elegía para cada dato.

**Relación con el manual**

- **Lo confirma**: la API es la **frontera** del sistema. Todo lo que entra se valida ahí, y los
  errores se devuelven claros y con significado (409, no un 500 genérico): es fallar alto y
  claro en el contrato.
- **Lo amplía**: los esquemas de GraphQL y gRPC son la **escalera de tipos** del manual aplicada
  a la frontera. Cuanto más estricto es el contrato, antes se detectan los errores: al compilar
  mejor que en marcha, y en marcha mejor que en los datos guardados.
- **Lo amplía**: los límites de profundidad y de coste de GraphQL son **blindar** la frontera
  contra el abuso, igual que se valida la entrada de datos.
- **Lo amplía**: desarrolla el paso 4 del marco (sesión 1): definir la API antes de decidir cómo
  se guarda o se sirve.
- **Es nuevo**: los tres estilos, el exceso y la falta de datos, el problema N+1 y Protocol
  Buffers.

**Dudas abiertas**

- ¿Cómo se cambia una API sin romper a los clientes que ya la usan? ¿Versiones en la URL
  (`/v2/...`), campos nuevos opcionales...? La lección no lo trata.
- REST también puede tener un esquema escrito (por ejemplo, con OpenAPI). ¿Eso le da las mismas
  ventajas de «esquema primero» que a GraphQL y gRPC? *(Pregunta nuestra.)*
- Si una app de móvil reintenta un `POST /reservas` porque se cortó la conexión, ¿cómo se evita
  crear dos reservas? Parece la misma idempotencia de la sesión 8, pero en la API.
  *(Pregunta nuestra.)*

### Sesión 10. Limitar el ritmo de peticiones

- **Fecha**: 2026-12-07
- **Fase del manual**: Blindar (proteger la frontera y avisar claro cuando se corta)

**Idea central en una frase**

Limitar el ritmo pone un tope a cuántas veces puede llamar un cliente al sistema en un periodo
de tiempo. El algoritmo que se elija decide cuánto se toleran las rachas, no solo cuál acaba
siendo el ritmo medio.

**Por qué hace falta saberlo**

- Un solo cliente que se porta mal, sea un bucle de reintentos con un fallo o alguien que
  descarga datos a propósito, puede mandar peticiones tan deprisa que se coma la capacidad que
  necesitan todos los demás. El error de uno se convierte en una caída para todos.
- Sin límite, un pico de tráfico legítimo (unas rebajas, algo que se hace viral) puede tumbar
  las bases de datos y los servicios de detrás, dimensionados para la carga normal, y provocar
  fallos en cadena mucho más allá del endpoint que recibió el golpe.
- Las APIs que cobran por petición o tienen planes por niveles no pueden imponer esos niveles,
  ni garantizar su parte de capacidad a quien paga, sin algo que cuente y limite el uso de cada
  cliente.

**Una imagen para recordarlo**

Las normas de uso de los servicios de un barrio. Cada algoritmo se parece a una norma conocida:

- **Cubo de fichas**: el bono de la piscina te da una entrada por día, acumulable hasta cinco.
  Si llevas días sin ir, puedes entrar con cuatro amigos de golpe; después, solo una al día.
- **Cubo con fuga**: la charcutería con números. Da igual cuánta gente llegue a la vez: se
  atiende a uno cada dos minutos, y el resto espera su turno.
- **Ventana fija**: «como mucho, diez fotocopias por hora», con el contador a cero a cada hora
  en punto. Quien haga diez a las 9:59 y otras diez a las 10:00 saca veinte en dos minutos.
- **Ventana deslizante**: «como mucho, diez fotocopias en los últimos sesenta minutos», contando
  hacia atrás desde ahora mismo. Ya no hay truco del cambio de hora.

**Los conceptos, uno a uno**

1. **Cubo de fichas** (*token bucket*). Un cubo guarda hasta N fichas y se rellena a un ritmo
   fijo. Cada petición gasta una ficha, y cuando el cubo está vacío se rechazan las peticiones.
   Permite rachas cortas de hasta N peticiones y mantiene un ritmo medio fijo a la larga. Por eso
   es el algoritmo más usado.
2. **Cubo con fuga** (*leaky bucket*). Las peticiones entran en una cola (el cubo) y salen, se
   procesan, a un ritmo estrictamente constante, lleguen como lleguen. Convierte las rachas en un
   flujo regular y protege a los sistemas de detrás que de verdad no aguantan picos. A cambio,
   durante una racha las peticiones esperan en la cola.
3. **Ventana fija** (*fixed window counter*). Se cuentan las peticiones en un periodo fijo («este
   minuto») y el contador vuelve a cero en cada cambio de periodo. Es fácil de programar y de
   razonar, pero tiene un problema en los bordes: un cliente puede gastar el límite entero justo
   al final de una ventana y otra vez justo al principio de la siguiente, y durante un momento va
   al doble del ritmo.
4. **Ventana deslizante** (*sliding window*). En vez de reiniciar de golpe, la ventana avanza de
   forma continua. Hay dos formas: guardar la hora de cada petición (*sliding log*) o calcular
   una mezcla entre la ventana fija actual y la anterior (*sliding window counter*). Se acaba el
   problema del doble en el borde, a cambio de más memoria (la primera) o de un pequeño error de
   aproximación (la segunda).
5. **Protege dos cosas a la vez**: el servidor, para que no reciba más de lo que puede aguantar,
   y a los demás clientes, para que uno ruidoso o abusivo no les quite su parte justa. Un límite
   pensado solo en la CPU del servidor puede seguir dejando que un cliente acapare la cola.
6. **A quién se le aplica el límite.**
   - **Por IP**: fácil, pero falla cuando muchas personas reales comparten una dirección (detrás
     de un router o de la red de una empresa).
   - **Por clave de API o por cuenta**: más preciso, pero exige que la autenticación ya esté
     hecha antes de aplicar el límite.
7. **Un buen limitador avisa claro**, no descarta en silencio. Devuelve el código HTTP **429**
   (*Too Many Requests*) y cabeceras como `Retry-After` (cuándo volver a intentarlo) o
   `X-RateLimit-Remaining` (cuántas peticiones quedan). Así un cliente bien hecho sabe que le
   han frenado y cuándo puede volver, en vez de adivinar y reintentar a ciegas.
8. **Límite repartido** (*distributed rate limiting*). Si hay varios servidores de API, el límite
   tiene que valer para todos juntos. Hace falta un almacén compartido y rápido, como Redis,
   para llevar la cuenta en un solo sitio. Si cada servidor lleva su propia cuenta, un cliente
   multiplica su límite por el número de servidores.
9. **Por capas.** Un límite grueso en el borde (CDN o pasarela de API) para el abuso evidente,
   barato y antes de llegar a los servidores. Y otro más fino, por endpoint o por usuario, más
   adentro, que protege más las operaciones caras (una búsqueda, subir un archivo) que las
   baratas (comprobar que el servicio está vivo).

**Los cuatro algoritmos, frente a frente**

| | Cubo de fichas | Cubo con fuga | Ventana fija | Ventana deslizante |
|---|---|---|---|---|
| Rachas | Las permite, hasta el tamaño del cubo | Las aplana: salida constante | Permite el doble en el borde | Las limita bien |
| Lo que sobra | Se rechaza | Espera en la cola | Se rechaza | Se rechaza |
| Coste | Dos números por cliente | Una cola por cliente | Un contador por cliente | Más memoria, o una pequeña aproximación |
| Encaja con | Uso general | Proteger algo que no aguanta picos | Límites sencillos donde el borde no importa | Cuando el borde sí importa |

**Cubo de fichas, petición a petición**

```mermaid
flowchart TD
    A[Llega una petición] --> B{¿Queda alguna ficha?}
    B -- Sí --> C[Gastar una ficha y dejar pasar]
    B -- No --> D[Rechazar: 429 y Retry-After]
    E[El cubo se rellena con el tiempo] -.-> B
```

**Un limitador por capas**

```mermaid
flowchart LR
    C[Cliente] --> E[CDN o borde: límite grueso]
    E --> G[Pasarela de API: límite por cliente]
    G <--> R[(Redis: contadores y fichas)]
    G --> S[Servidor de aplicación]
```

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| Limitar el ritmo (*rate limiting*) | Poner tope a cuántas peticiones hace un cliente por periodo | Diez reservas por minuto por vecino |
| Cubo de fichas (*token bucket*) | Fichas que se rellenan a ritmo fijo; cada petición gasta una; permite rachas hasta el tamaño del cubo | El bono de la piscina acumulable |
| Cubo con fuga (*leaky bucket*) | Cola que deja salir peticiones a ritmo constante | La charcutería con números |
| Ventana fija (*fixed window counter*) | Contar por periodos fijos y reiniciar en cada borde | Diez fotocopias por hora en punto |
| Ventana deslizante (*sliding window*) | Contar en un periodo que avanza con el reloj | Diez fotocopias en los últimos sesenta minutos |
| 429 *Too Many Requests* | Código HTTP de «has superado el límite», mejor con `Retry-After` | «Vuelve a intentarlo dentro de 30 segundos» |
| Límite repartido (*distributed rate limiting*) | Un mismo límite para varios servidores, contado en un almacén común | Los contadores en Redis, no en cada servidor |
| Reparto justo (*fairness*) | Que ningún cliente se quede con la parte de los demás | Un ayuntamiento con mucho tráfico no deja sin servicio a los otros |

**Errores típicos**

- Programar una ventana fija ingenua sin darse cuenta de que deja pasar casi el doble justo en el
  borde.
- Limitar solo por IP: se frena injustamente a muchas personas legítimas que comparten
  dirección, y apenas se frena a un atacante repartido en muchas IP.
- Llevar la cuenta en cada servidor por separado: el límite real de un cliente se multiplica por
  el número de servidores que reciben sus peticiones.
- Rechazar sin `Retry-After` ni información de lo que queda, y dejar que los clientes bien hechos
  reintenten a ciegas.
- Un único límite para todos los endpoints, en vez de límites más estrictos para lo caro
  (buscar, subir archivos) y más holgados para lo barato.

**Dónde se ve en la práctica**

- Las APIs de pagos más conocidas limitan por cuenta y devuelven 429 claros, con la forma
  correcta de reintentar documentada.
- Las plataformas de alojamiento de código limitan sus APIs según cómo te identificas y devuelven
  en cada respuesta cuántas peticiones te quedan.
- Las CDN venden la limitación como servicio en el borde, para frenar el abuso antes de que
  llegue al servidor de origen.
- Las redes sociales llevan años con límites estrictos por endpoint en sus APIs, y eso ha marcado
  cómo se construyen los clientes y los bots de terceros.

**Ejemplo trabajado: límites en la red de polideportivos**

El lunes a las 9, alguien con un script reserva en un segundo las mejores pistas de la semana. Y
un fallo en la app de un ayuntamiento reintenta en bucle y llena los servidores. Se ponen límites
por capas, distintos según lo que cuesta cada operación:

| Dónde y qué | A quién | Algoritmo y límite | Por qué |
|---|---|---|---|
| Borde (CDN), todo | Por IP | Grueso: unas cientos de peticiones por minuto | Parar el abuso evidente antes de que cueste nada |
| `POST /reservas` | Por cuenta de vecino | Cubo de fichas: 5 de golpe, 1 más por minuto | Reservar varias pistas seguidas es normal; cien no |
| `GET /pistas/.../huecos` | Por cuenta o por IP | Cubo de fichas holgado | Es barato y además tiene caché (sesión 5) |
| Inicio de sesión | Por IP y por cuenta | Ventana deslizante estricta: 5 intentos en 15 minutos | Frenar a quien prueba contraseñas; aquí el doble en el borde sí importa |
| API para terceros | Por clave de API | Cubo de fichas según el plan de cada ayuntamiento | Reparto justo: uno no deja sin servicio a los demás |
| Envío de correos (sesión 8) | Hacia el proveedor de correo | Cubo con fuga: ritmo constante | El proveedor no acepta picos |

Detalles que se blindan:

- Hay tres servidores (sesión 3), así que los contadores van en **Redis**. Si no, el script
  tendría quince reservas de golpe en vez de cinco.
- Al que se pasa se le responde **429** con `Retry-After: 60`. La app de los vecinos lo enseña
  como «Has hecho muchas reservas seguidas. Espera un minuto», no como un error sin explicación.
- El bucle de la app del ayuntamiento ya no tumba a nadie: consume sus fichas, recibe 429 y el
  resto de clientes sigue funcionando.

*(Observación nuestra.)* Limitar el ritmo frena el abuso, pero no hace justo el lunes a las 9:
quien tiene mejor conexión sigue llegando antes. Repartir de forma justa un recurso escaso (por
ejemplo, con una cola de espera virtual o un sorteo) es una decisión del negocio, no del
limitador.

Conclusión del ejemplo: no hay un límite para todo el sistema. Se elige **para cada operación**,
según lo que cuesta y lo que se quiere proteger, y siempre avisando claro de cuándo se puede
volver.

**Relación con el manual**

- **Lo confirma**: limitar el ritmo es **blindar la frontera**. Igual que se valida lo que entra,
  se controla cuánto entra.
- **Lo confirma**: un 429 con `Retry-After` es **fallar alto y claro**. Descartar en silencio
  dejaría al cliente adivinando.
- **Lo amplía**: el límite es una invariante del sistema escrita en números («un vecino no hace
  más de cinco reservas seguidas»). Si no se escribe en el diseño, el límite acaba siendo
  arbitrario.
- **Lo amplía**: el cubo con fuga es una cola (sesión 8) con salida a ritmo fijo. La
  contrapresión de la sesión 8 miraba hacia dentro; el 429 es contrapresión hacia fuera, hacia el
  cliente.
- **Es nuevo**: los cuatro algoritmos, límites por IP frente a por cuenta, límites repartidos y
  por capas.

**Dudas abiertas**

- Si se cae Redis, ¿qué hace el limitador: deja pasar todo (sigue disponible, pero sin
  protección) o rechaza todo (protegido, pero caído)? Parece el dilema de la sesión 6 aplicado al
  limitador. *(Pregunta nuestra.)*
- ¿Cómo se eligen los números (cinco fichas, una por minuto) sin adivinar? Seguramente midiendo
  el uso normal y dejando margen.

### Sesión 11. Redes de distribución de contenido (CDN)

- **Fecha**: 2026-12-07
- **Fase del manual**: Patrones (una caché más, puesta donde duele) y Blindar (primera línea
  contra picos y ataques)

**Idea central en una frase**

Una CDN pone copias del contenido cerca de quien lo pide. Funciona de maravilla con lo que es
igual para todo el mundo y casi no ayuda con lo que es distinto en cada petición.

**Por qué hace falta saberlo**

- Un único servidor de origen, por potente que sea, está lejos de la mayoría de sus usuarios. La
  velocidad de la luz pone un mínimo a lo que tarda un viaje de ida y vuelta, y ningún ajuste del
  servidor arregla la distancia.
- Un vídeo popular o una imagen viral provocan una avalancha de peticiones de exactamente los
  mismos bytes. Servirlas todas desde el origen gasta ancho de banda y cálculo en repetir un
  trabajo que ya se hizo una vez.
- Un único origen es también un único punto de fallo y un cuello de botella en los picos: un
  lanzamiento, un evento en directo o un ataque de denegación de servicio contra ese servidor
  dejan sin servicio a todo el mundo a la vez.

**Una imagen para recordarlo**

El periódico y los quioscos. El periódico no se imprime en una sola ciudad para que cada lector
lo pida por correo: se reparten copias por los quioscos de todos los pueblos, y cada lector lo
compra en el de su esquina.

- Una revista poco vendida, el quiosco la pide solo cuando el primer cliente la encarga. Ese
  cliente espera; los siguientes ya la tienen (**traer desde el origen**).
- El periódico del domingo se manda a todos los quioscos antes del amanecer, porque se sabe que
  se va a vender en todas partes (**enviar desde el origen**).
- Cada edición lleva la fecha en la portada: nadie confunde el de hoy con el de ayer (**nombres
  de archivo con hash**).
- Pero una carta del banco con tu saldo no puede estar en el quiosco: solo la puede preparar el
  banco, para ti (**contenido personalizado**).

**Los conceptos, uno a uno**

1. **Qué es una CDN.** Una red de servidores de borde (*edge servers* o puntos de presencia,
   *PoP*) repartidos por muchas regiones. Cada uno guarda copias del contenido cerca de los
   usuarios de su zona, para que la petición se sirva desde un nodo cercano en vez de cruzar el
   mundo hasta el origen.
2. **Traer desde el origen** (*origin pull*, caché perezosa). La CDN no tiene el contenido hasta
   que llega la primera petición a un nodo. Esa primera petición se reenvía al origen, la
   respuesta se guarda en el borde y las siguientes de esa región se sirven desde la caché hasta
   que caduca. No hace falta preparar nada, pero el primer usuario de cada región paga la espera
   completa hasta el origen.
3. **Enviar desde el origen** (*origin push*, precarga). El origen sube el contenido a los nodos
   antes de que nadie lo pida, y todo el mundo recibe una respuesta rápida desde la primera
   petición. Encaja con contenido que se sabe de antemano que va a ser popular en todas partes,
   como un gran estreno programado. A cambio, se mandan datos a regiones que quizá nunca los
   pidan.
4. **Archivos estáticos: el mejor caso.** Imágenes, CSS, paquetes de JavaScript, archivos para
   descargar. Los mismos bytes valen para todo el mundo, así que una copia en el borde atiende
   peticiones sin límite hasta que el archivo cambia. La tasa de aciertos es casi perfecta.
5. **Vídeo: el mismo caso, a lo grande.** Los vídeos pesan mucho y los populares los piden
   muchísimas personas. Las CDN suelen partir el vídeo en trozos pequeños, y el reproductor pide
   solo los próximos segundos al nodo más cercano, adaptando la calidad sin volver a descargar el
   archivo entero.
6. **Contenido personalizado o dinámico: el peor caso.** El panel de tu cuenta, el resultado de
   tu búsqueda, una llamada autenticada a la API. La respuesta depende de quién pregunta y de qué
   pregunta, así que no hay nada compartido que guardar. Casi todas esas peticiones siguen
   llegando al origen, y la CDN añade un salto de red sin añadir aciertos.
7. **TTL e invalidación, también en el borde.** Igual que en cualquier caché (sesión 5): con un
   TTL largo, un archivo viejo (un CSS antiguo después de desplegar) se puede seguir sirviendo un
   tiempo. Por eso los archivos estáticos se despliegan con **nombres con hash del contenido**:
   si el archivo cambia, cambia su nombre, es una URL nueva y nunca choca con una copia vieja.
8. **Primera línea de defensa.** Como absorben la inmensa mayoría de peticiones repetidas en el
   borde, solo una pequeña parte del tráfico llega al origen. Eso reduce la carga en los picos
   normales y amortigua muchos ataques de denegación de servicio.
9. **Cálculo en el borde** (*edge compute*). Algunas CDN ejecutan trocitos de lógica en el propio
   nodo, en vez de en el origen. Sirven para trabajo barato en cada petición, como repartir
   visitantes entre dos versiones de una página o reescribir cabeceras. Es una porción pequeña de
   lógica, no un sustituto del servidor que procesa lo personalizado.

**Qué gana con una CDN y qué no**

| Encaja muy bien | Encaja mal |
|---|---|
| Archivos estáticos: imágenes, CSS, JavaScript, fuentes | Paneles y páginas de cuenta, distintos para cada usuario |
| Vídeo y audio, en trozos cacheados | Resultados de búsqueda y respuestas de API para cada consulta |
| Contenido igual para todos, como una página pública de inicio | Todo lo que necesita autenticación o estado nuevo en cada petición |

**Traer frente a enviar desde el origen**

| | Traer (*origin pull*) | Enviar (*origin push*) |
|---|---|---|
| Cuándo llega al borde | Con la primera petición de cada región | Antes de que nadie lo pida |
| Primer usuario de cada región | Espera hasta el origen | Rápido |
| Preparación | Ninguna | Hay que subirlo a todos los nodos |
| Desperdicio | Ninguno | Copias en regiones que quizá no lo pidan |
| Encaja con | Casi todo | Lo que se sabe que será popular en todas partes |

**Traer desde el origen: un fallo y después un acierto**

```mermaid
sequenceDiagram
    participant U1 as Usuario de la región A
    participant E as Nodo de borde
    participant O as Origen
    participant U2 as Otro usuario de la región A, después
    U1->>E: Pide el archivo
    E->>O: No lo tengo: lo pido al origen
    O-->>E: El archivo
    E-->>U1: El archivo (y me lo guardo)
    U2->>E: Pide el mismo archivo
    E-->>U2: Desde la caché, sin ir al origen
```

**La distancia pone un mínimo.** La luz en la fibra recorre unos 200 km por milisegundo. Un viaje
de ida y vuelta entre dos puntos a 10.000 km tarda como mínimo unos 100 ms, y en la práctica
bastante más por los rodeos de la red. Ningún servidor más rápido baja de ese mínimo; solo
acercarse lo consigue.

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| CDN (*content delivery network*) | Red de servidores repartidos por el mundo que guardan copias cerca de los usuarios | Los quioscos de todos los pueblos |
| Servidor de borde, punto de presencia (*edge server*, *PoP*) | Un nodo de la CDN cerca de los usuarios | El quiosco de tu esquina |
| Origen (*origin*) | El servidor que tiene el contenido de verdad | La imprenta del periódico |
| Traer desde el origen (*origin pull*) | El borde pide el contenido la primera vez que alguien lo quiere | La revista que se encarga cuando la pide el primer cliente |
| Enviar desde el origen (*origin push*) | El origen sube el contenido al borde antes de que lo pidan | El periódico del domingo, repartido antes del amanecer |
| Tasa de aciertos (*cache hit ratio*) | Qué parte de las peticiones se sirve desde el borde sin ir al origen | 98 de cada 100 peticiones de imágenes no llegan al origen |
| Nombre con hash del contenido (*content-hashed filename*) | El nombre del archivo incluye un resumen de su contenido; si cambia, cambia el nombre | `estilos.3f9a2c.css` pasa a `estilos.b71e04.css` |
| Cálculo en el borde (*edge compute*) | Lógica pequeña que se ejecuta en el nodo de la CDN | Mandar a la mitad de los visitantes a la página de reservas nueva |

**Errores típicos**

- Creer que una CDN lo acelera todo y sorprenderse de que un endpoint personalizado no mejore
  nada después de ponerlo detrás de una.
- Poner un TTL largo a los archivos sin nombres con hash: después de desplegar, la gente ve una
  versión vieja y rota hasta que caduca el TTL.
- Tratar traer y enviar desde el origen como intercambiables, cuando enviar solo compensa con
  contenido que seguro que se va a pedir en muchas partes.
- Olvidar que, al traer desde el origen, la primera petición de cada región sigue pagando la
  espera completa, y extrañarse de que un archivo nuevo no vaya rápido al momento en todas
  partes.
- Usar la CDN como excusa para no planificar la capacidad del origen. Un pico de tráfico
  dinámico, que no se puede cachear, sigue llegando entero al origen.

**Dónde se ve en la práctica**

- Las grandes CDN comerciales sirven buena parte de los archivos estáticos, las imágenes y hasta
  parte del tráfico de API de millones de webs, y absorben tráfico que si no llegaría a cada
  servidor de origen.
- Una plataforma de vídeo bajo demanda construyó su propia CDN, con aparatos de caché dentro de
  las redes de los proveedores de internet, para que el vídeo recorra el camino más corto posible
  hasta quien lo ve.
- Las grandes plataformas de vídeo sirven los trozos de cada vídeo desde nodos cercanos a quien
  lo ve: un vídeo que se sube una vez lo ven millones sin que cada visualización vuelva al mismo
  centro de datos.
- Las tiendas en línea y los medios de comunicación usan CDN para los archivos estáticos y, a
  veces, para acelerar parte del tráfico dinámico, y así reducen lo que tarda en cargar la
  página.

**Ejemplo trabajado: la CDN de la red de polideportivos**

Casi todos los usuarios viven en la misma región, así que la CDN apenas acorta la distancia. Su
valor aquí es otro: **absorber el pico del lunes a las 9** y aguantar ataques. Se decide
contenido a contenido:

| Contenido | ¿Igual para todos? | Decisión |
|---|---|---|
| CSS, JavaScript, logotipos, fotos de las instalaciones | Sí | CDN con nombres con hash y TTL de un año: cada despliegue crea URLs nuevas |
| Horarios, tarifas y normas (`GET /instalaciones/12/pistas`) | Sí | CDN con TTL de un día e invalidación explícita al publicar cambios (sesión 5) |
| PDF del programa de cursos de verano, que se publica un lunes a las 9 | Sí, y se sabe que lo van a pedir miles a la vez | Enviar desde el origen antes de publicarlo |
| Vídeos de ejercicios para hacer en casa | Sí | CDN, en trozos |
| Huecos libres de una pista un día concreto | Sí, pero cambian con cada reserva | Como mucho, unos segundos en el borde *(idea nuestra)*; la reserva siempre la confirma la base de datos |
| «Mi semana» de cada vecino | No | Sin CDN: va al origen |
| `POST /reservas` | No | Sin CDN: va al origen, con el límite de ritmo en el borde (sesión 10) |

Detalles:

- **El despliegue del lunes.** Se cambia el diseño de la página de reservas. Como el CSS nuevo se
  llama `estilos.b71e04.css` y el HTML apunta a él, nadie ve la página nueva con el CSS viejo,
  aunque el viejo siga en caché un año.
- **Cálculo en el borde.** Para probar la página de reservas nueva con la mitad de los vecinos,
  el nodo de borde decide a qué versión va cada uno, sin tocar el origen.
- **Lo que la CDN no salva.** Las reservas del lunes a las 9 son dinámicas y llegan todas al
  origen. La CDN quita de en medio las imágenes y los horarios, pero la capacidad para reservar
  hay que planificarla igual (sesiones 3 y 7).

Conclusión del ejemplo: la CDN es una caché más (sesión 5) y se decide **para cada contenido**,
según si es igual para todos. Lo que es distinto para cada persona sigue yendo al origen.

**Relación con el manual**

- **Lo confirma**: una CDN es un **patrón por dolor**. Si los usuarios están cerca y no hay
  picos, quizá no haga falta. Aquí se justifica por el pico del lunes, no por la distancia.
- **Lo confirma**: las reglas de la sesión 5 valen igual. El origen es la fuente de verdad y la
  CDN es solo una copia; las decisiones importantes nunca se toman con la copia.
- **Lo amplía**: los nombres con hash resuelven la invalidación sin invalidar nada. Si un archivo
  nunca cambia (cada versión es un archivo nuevo), su copia nunca está vieja.
- **Lo amplía**: la CDN es la capa más externa de **blindar**. Absorbe picos y ataques antes de
  que lleguen a la frontera de la aplicación, y es buen sitio para el límite grueso de la sesión
  10.
- **Es nuevo**: puntos de presencia, traer y enviar desde el origen, vídeo en trozos y cálculo en
  el borde.

**Dudas abiertas**

- Si el contenido cambia mucho pero es igual para todos durante unos segundos (los huecos libres,
  un marcador en directo), ¿compensa una caché tan corta en el borde? *(Pregunta nuestra.)*
- ¿Cómo se invalida algo en todos los nodos del mundo a la vez cuando hay que retirarlo ya (un
  precio equivocado, un contenido que no debía publicarse)?

### Sesión 12. Microservicios o monolito

- **Fecha**: 2026-12-07
- **Fase del manual**: Estructurar (dónde se trazan las fronteras entre piezas) y Patrones
  (separar solo cuando duele)

**Idea central en una frase**

La decisión no es entre lo viejo y lo moderno. Es si se necesitan tanto el despliegue
independiente y las fronteras entre equipos como para pagarlos en complejidad de operación y en
convertir lo que era una llamada a una función en una llamada por red.

**Por qué hace falta saberlo**

- Una organización que crece y comparte un único código monolítico descubre que los cambios de
  todos los equipos se prueban, se publican y se deshacen juntos. El cambio arriesgado de un
  equipo bloquea o rompe la publicación de los demás, aunque el código que tocaron no tenga nada
  que ver.
- Un equipo que salta a microservicios sin un motivo real, por la etiqueta de «moderno» y no por
  un dolor de la organización, descubre que lo que era una llamada a una función dentro del
  programa es ahora una llamada por red que puede caducar, fallar a medias y necesitar sus
  propios reintentos y su propia vigilancia.
- Sin tener claro qué resuelve cada enfoque, o se sigue con el monolito mucho después de que la
  coordinación duela de verdad, o se parte en microservicios mucho antes de tener la madurez de
  operación necesaria (descubrimiento de servicios, trazas repartidas, bases de datos propias).

**Una imagen para recordarlo**

Un piso compartido frente a un bloque de apartamentos.

- El **piso compartido** (monolito): una cocina, una nevera, una factura de la luz. Organizar una
  cena es facilísimo. Pero si uno hace obras en el pasillo molesta a todos, y meter a ocho
  personas en un piso pensado para tres es un caos.
- El **bloque de apartamentos** (microservicios): cada uno con su cocina, su contador y sus
  horarios. Una avería en un piso no afecta a los demás, y cada vecino reforma el suyo cuando
  quiere. Pero para cenar juntos hay que coordinarse por mensajes, y alguien puede no contestar.
  Si uno compra la carne y el del vino falla, hay que devolver la carne (una **saga**). Además,
  hace falta una comunidad: buzones con nombres para saber quién vive dónde (descubrimiento de
  servicios), un administrador de fincas, juntas de vecinos.
- El **piso grande con habitaciones con llave y normas claras de cocina** (monolito modular):
  casi todo el orden del bloque, sin pagar el edificio.

**Los conceptos, uno a uno**

1. **Monolito.** Una sola unidad que se despliega: un código, una compilación, un despliegue,
   aunque por dentro esté organizado en módulos o capas. Su fuerza es la sencillez: las llamadas
   entre partes son llamadas a funciones, rápidas y fiables; una transacción puede abarcar todo
   el sistema de forma atómica, y solo hay una cosa que desplegar, vigilar y depurar.
2. **Microservicios.** El sistema se parte en servicios que se despliegan por separado, cada uno
   normalmente con su propia base de datos, y que se comunican por red (a menudo REST o gRPC,
   sesión 9). La ventaja de fondo es la independencia: un equipo despliega su servicio sin
   coordinarse con los demás, y un servicio se puede escalar o incluso reescribir sin tocar el
   resto.
3. **El precio: la función se vuelve red.** Una llamada a una función dentro del monolito es
   rápida y casi nunca falla por sí sola. Entre microservicios es una llamada por red: más lenta,
   puede caducar, puede fallar a medias, y necesita reintentos, tiempos máximos de espera,
   cortacircuitos y vigilancia que el monolito nunca necesitó.
4. **La coherencia de los datos se complica.** Un monolito puede envolver un cambio de varios
   pasos en una sola transacción. Repartido entre servicios con bases distintas, la misma
   operación necesita un patrón repartido, como una **saga** o la coherencia eventual (sesión 6).
   Se renuncia a «o todo o nada» a cambio de que cada servicio tenga sus datos por separado.
5. **El beneficio de verdad es de organización.** Cuando muchos equipos trabajan en un sistema,
   los microservicios dejan que cada uno sea dueño de su parte, la despliegue y la escale a su
   ritmo, sin un «tren de publicación» que obliga a todos a desplegar juntos.
6. **El coste de verdad es la operación.** En vez de vigilar y depurar un proceso, hacen falta:
   - **descubrimiento de servicios**: cómo encuentra un servicio la dirección actual de otro;
   - **trazas repartidas**: seguir una petición a través de una docena de servicios para ver
     dónde se ralentizó o falló;
   - infraestructura para desplegar, versionar y deshacer muchos servicios independientes.
7. **Un equipo pequeño o un producto que empieza casi siempre gana con un monolito.** Todavía no
   hay problema de coordinación entre equipos (es un solo equipo), y el coste de operar muchos
   servicios superaría una independencia que aún no hace falta.
8. **Monolito modular: el término medio.** Un solo código que se despliega entero, pero
   organizado en módulos con fronteras estrictas e interfaces claras. Da buena parte de la
   disciplina de organización de los microservicios sin pagar las llamadas por red ni los datos
   repartidos. A menudo es la elección correcta antes de necesitar servicios independientes de
   verdad.
9. **Separar un servicio debe seguir a un dolor real**: «este equipo no puede desplegar sin
   esperar a aquel», «este componente tiene que escalar 100 veces más que el resto». No se decide
   por adelantado en un sistema del que nadie tiene datos de escala todavía.

**Monolito frente a microservicios**

| | Monolito | Monolito modular | Microservicios |
|---|---|---|---|
| Despliegue | Uno | Uno | Uno por servicio |
| Llamadas entre partes | Funciones | Funciones, a través de interfaces claras | Por red |
| Transacciones | Atómicas en todo el sistema | Atómicas en todo el sistema | Sagas o coherencia eventual |
| Equipos | Acoplados: publican juntos | Acoplados al publicar, separados en el código | Independientes |
| Operación | Sencilla | Sencilla | Descubrimiento, trazas, muchas piezas |
| Encaja con | Un equipo pequeño, producto que empieza | Antes de necesitar independencia real | Muchos equipos, partes con escalas muy distintas |

**¿Separo este servicio?**

```mermaid
flowchart TD
    A[¿Pensando en microservicios?] --> B{¿Hay hoy un dolor real de despliegue o de escala?}
    B -- No --> M[Seguir con el monolito, mejor modular]
    B -- Sí --> C{¿Tenemos descubrimiento de servicios y trazas?}
    C -- No --> T[Montar primero esas herramientas]
    C -- Sí --> S[Separar solo la pieza que duele]
```

**La misma operación, de una función a varias llamadas por red**

- En el monolito, «finalizar compra» llama al módulo de pedidos, al de pagos y al de existencias,
  y todo va en una transacción contra una sola base de datos.
- Con microservicios, el servicio de pedidos llama por red al de pagos y al de existencias, cada
  uno con su base. Si el pago va bien y las existencias fallan, no hay transacción que lo deshaga
  sola: hay que devolver el pago a mano (la acción compensatoria de la saga).

**Vocabulario**

| Término | Qué significa | Ejemplo propio |
|---|---|---|
| Monolito (*monolith*) | Un sistema que se construye y despliega como una sola unidad; sus partes se llaman con funciones | El piso compartido |
| Microservicio (*microservice*) | Un servicio que se despliega por separado, con sus datos, y se comunica por red | Cada apartamento del bloque |
| Monolito modular (*modular monolith*) | Un solo despliegue organizado en módulos con fronteras estrictas | El piso con habitaciones con llave y normas de cocina |
| Saga (*saga*, transacción repartida) | Una operación de varios pasos en servicios distintos: cada paso es una transacción local y, si uno falla, se deshacen los anteriores con acciones compensatorias | La cena a escote: si falla el vino, se devuelve la carne |
| Acción compensatoria (*compensating action*) | Lo que deshace un paso ya hecho cuando falla uno posterior | Devolver el dinero de una reserva que no se pudo confirmar |
| Descubrimiento de servicios (*service discovery*) | Cómo encuentra un servicio la dirección actual de otro | Los buzones con nombre del portal |
| Trazas repartidas (*distributed tracing*) | Seguir una petición por todos los servicios por los que pasa | Ver que la reserva tardó 3 segundos y 2,8 fueron del servicio de pagos |
| Cortacircuitos (*circuit breaker*) | Dejar de llamar un rato a un servicio que está fallando, en vez de insistir | Si pagos no contesta, no se le llama durante 30 segundos |
| Tren de publicación (*release train*) | Todos los equipos publican juntos en fechas fijas | Nadie publica hasta que todos han terminado |

**Errores típicos**

- Pasarse a microservicios porque parece moderno o queda bien en el currículum, sin un dolor real
  de organización o de escala que el monolito estuviera causando.
- Subestimar lo difícil que se vuelve la coherencia de los datos cuando cada servicio tiene su
  base, y descubrir que hacían falta sagas o coherencia eventual después de un fallo en
  producción.
- Partir por las fronteras equivocadas, de forma que casi cada funcionalidad toque tres o cuatro
  servicios a la vez: se mantiene el coste de coordinación del monolito y se añade el de la red.
- Ignorar lo que hace falta para operar (descubrimiento, vigilancia, trazas) y saltar a
  microservicios sin tener esas herramientas.
- Tratar la decisión como definitiva y de blanco o negro, en vez de ver que un monolito modular
  puede convertirse en microservicios más tarde, cuando aparezca el dolor de verdad.

**Dónde se ve en la práctica**

- Una gran tienda en línea pasó a principios de los 2000 de un gran monolito a servicios para que
  cientos de equipos pudieran desplegar sin coordinarse. Fue un problema de organización, no solo
  técnico.
- Una plataforma de vídeo bajo demanda tiene una de las arquitecturas de microservicios más
  conocidas, con cientos de servicios, por la necesidad real de escalar partes distintas por
  separado y de que muchos equipos publiquen sin esperar a los demás.
- Hay plataformas de comercio electrónico y herramientas de gestión de proyectos muy conocidas que
  son monolitos grandes y exitosos, y que defienden en público que los microservicios les habrían
  añadido complejidad sin resolver ningún problema que tuvieran.
- Una empresa de datos contó en público cómo volvió de los microservicios a una arquitectura más
  unida, porque el coste de operar muchos servicios pequeños superaba la independencia para el
  tamaño real de su equipo.

**Ejemplo trabajado: la arquitectura de la red de polideportivos**

*Al principio*, tres personas hacen la web. **Monolito modular**: un solo despliegue con los
módulos `instalaciones`, `reservas`, `pagos` y `avisos`, cada uno con su interfaz y sin tocar los
datos de los otros. Reservar y cobrar van en la misma transacción: o se reserva y se cobra, o
nada.

*Años después*, la red tiene cincuenta polideportivos y cuatro equipos. Aparecen dolores reales:

| Pieza | ¿Hay dolor real? | Decisión |
|---|---|---|
| `avisos` (correos, PDF) | Ya está desacoplada por la cola (sesión 8) y su carga va a rachas | Primera candidata a separar: casi gratis, porque ya habla por eventos |
| `pagos` | Un equipo propio con normas de seguridad estrictas, que quiere desplegar a su ritmo y auditar su código por separado | Separar, pagando el precio de abajo |
| `instalaciones` y `reservas` | Casi cada cambio toca las dos, y la regla «una pista, una reserva por hora» necesita ver pistas y reservas juntas | **No separar**: sería partir por la frontera equivocada |

El precio de separar `pagos`: reservar y cobrar ya no caben en una transacción. Pasa a ser una
**saga**:

1. `reservas` guarda la reserva como «pendiente de pago».
2. Llama a `pagos` para cobrar (con un id de operación, para que reintentar no cobre dos veces;
   sesiones 8 y 9).
3. Si el cobro va bien, la reserva pasa a «confirmada».
4. Si falla, o `pagos` no contesta a tiempo, la reserva se cancela (**acción compensatoria**) y
   la pista vuelve a quedar libre.

Además, hace falta lo que antes no: descubrimiento de servicios, trazas para saber si una reserva
lenta es culpa de `reservas` o de `pagos`, y un cortacircuitos para que, si `pagos` cae, las
reservas den un error claro en vez de quedarse colgadas.

Conclusión del ejemplo: las fronteras entre servicios se trazan donde **no se rompe ninguna
invariante**, igual que la clave de partición de la sesión 7. Lo que una regla necesita ver junto
se queda en el mismo servicio. Y se separa pieza a pieza, cuando duele, empezando por lo que ya
está desacoplado.

**Relación con el manual**

- **Lo confirma**: el monolito modular es aplicar los **cuatro roles y la regla de la flecha** a
  nivel de módulos: fronteras claras, dependencias que van en un solo sentido, nadie toca los
  datos de otro. Un monolito bien estructurado así es fácil de partir después; uno enredado, no.
- **Lo confirma**: separar servicios es un **patrón por dolor**. Sin un dolor medido (equipos que
  se bloquean, escalas muy distintas), la escalera de la pereza dice que no.
- **Lo amplía**: **acoplamiento y cohesión** deciden las fronteras. Si casi todo cambio toca dos
  servicios a la vez, están acoplados y deberían ser uno.
- **Lo amplía**: las **invariantes** vuelven a decidir dónde cortar. Una regla que cruza dos
  servicios deja de poder imponerse con una transacción y pasa a una saga, mucho más frágil.
- **Es nuevo**: microservicios, sagas, descubrimiento de servicios, trazas repartidas y
  cortacircuitos.

**Dudas abiertas**

- En la saga, ¿qué ve el vecino mientras la reserva está «pendiente de pago»? ¿Y qué pasa si
  falla también la acción compensatoria?
- ¿Cómo se prueba un sistema de microservicios entero si cada servicio se despliega por su
  cuenta? *(Pregunta nuestra.)*

---

## Cierre de la parte básica

Las doce sesiones forman el bloque de información básica de la formación. Este apartado junta
lo que se repite entre ellas, para que el repaso (y más adelante el encaje con Grasp) no tenga
que releerlo todo.

### Las ideas que se repiten

1. **No hay una respuesta para todo el sistema: se decide pieza a pieza.** La base de datos y su
   coherencia se eligen dato a dato (sesiones 4 y 6). La caché, dato a dato y contenido a
   contenido (5 y 11). El estilo de API, para cada cliente (9). El límite de ritmo, para cada
   operación (10). Las fronteras de servicio, para cada pieza (12). La pregunta de fondo es
   siempre la misma: **¿qué cuesta que esto vaya mal, y qué es peor, equivocarse o no
   contestar?**
2. **Lo sencillo primero, y lo complicado solo cuando duele y se ha medido.** Es la escalera de
   la pereza del manual, y aparece en todas partes: una máquina más grande antes que muchas
   (sesión 3), una base relacional antes que varias (4), caché solo si la base no da abasto (5),
   réplicas antes que particiones (7), un endpoint para una pantalla antes que GraphQL (9), CDN
   solo si hay distancia o picos (11), monolito modular antes que microservicios (12). Para
   saber si duele hay que medir antes de culpar (2).
3. **Una sola fuente de verdad; las copias nunca deciden.** Cachés, CDN y réplicas son copias que
   pueden ir atrasadas (5, 7, 11). Lo importante (reservas, dinero) se decide siempre contra la
   fuente de verdad, con sus restricciones (4).
4. **Las invariantes deciden dónde se puede cortar.** Lo que una regla necesita ver junto tiene
   que quedarse junto: en la misma base con restricciones (4), en la misma partición (7), en el
   mismo servicio (12). Cortar por en medio de una invariante la saca de la base y la lleva a la
   aplicación, mucho más frágil.
5. **Dónde vive el estado decide si se puede crecer.** Un servidor sin estado se puede
   multiplicar; uno con estado, no (2 y 3). Sacar el estado a un sitio compartido es el paso
   previo a crecer en horizontal, y también lo que permite un límite de ritmo común (10).
6. **La red es lenta y falla, y hay que diseñar contando con ello.** Cada llamada por red tiene
   coste (2) y puede fallar, repetirse o llegar desordenada. De ahí salen la idempotencia (8 y
   9), los reintentos con `Retry-After` (10), CP o AP ante una partición (6), las sagas y los
   cortacircuitos (12).
7. **Fallar alto y claro, también entre sistemas.** Un error con significado vale más que una
   respuesta dudosa: CP en vez de datos viejos (6), la cola de mensajes muertos en vez de
   reintentar para siempre (8), un 409 en vez de un 500 (9), un 429 con `Retry-After` en vez de
   descartar en silencio (10).
8. **Nombrar el compromiso.** Todo diseño no trivial gana algo y pierde algo. Decir qué se elige,
   qué se pierde y por qué compensa en este sistema es lo que más vale (1), y así se ha hecho en
   cada ejemplo trabajado.

### El hilo conductor: la red de polideportivos

El ejemplo del polideportivo ha crecido de sesión en sesión y sirve de caso completo:

| Sesión | Qué se le añadió |
|---|---|
| 3 | De una máquina a tres servidores sin estado; sesiones en una caché compartida |
| 4 | Base relacional; la regla «una pista, una reserva por hora» como restricción |
| 5 | Cachés según cuánto se lee, cuánto cambia y cuánto cuesta un dato viejo; la estampida del lunes |
| 6 | Qué hace cada acción si se pierde la base principal; leer lo que uno escribe en «Mis reservas» |
| 7 | Cincuenta polideportivos: particionado por instalación con directorio |
| 8 | Lo que va en síncrono y lo que va por cola al reservar; el evento «reserva hecha» |
| 9 | API REST pública, «Mi semana» y cuándo pasar a GraphQL |
| 10 | Límites de ritmo por capas contra scripts y bucles |
| 11 | Qué va por CDN y qué no |
| 12 | Monolito modular primero; separar `avisos` y `pagos`, no `reservas` |

### Dudas abiertas que siguen pendientes

| Sesión | Duda |
|---|---|
| 1 | Cómo repartir el tiempo entre los pasos del marco sin alguien que marque el ritmo |
| 3 | Almacén de sesiones compartido o token que lleva el cliente |
| 4 | Hasta dónde sirven las columnas JSON en una base relacional |
| 5 | La carrera entre leer de la base y guardar en la caché; borrar o actualizar la entrada al escribir |
| 6 | Cómo se reconcilia cuando los dos lados cambiaron el mismo dato; cómo se distingue una partición de una red lenta |
| 7 | Qué pasa al añadir una partición con hash; cómo se evitan dos líderes a la vez |
| 8 | Cómo guardar en la base y publicar el evento «a la vez»; cómo se entera la persona de que terminó el trabajo asíncrono |
| 9 | Cómo cambiar una API sin romper a sus clientes; esquemas en REST; reintentos de un `POST` sin duplicar |
| 10 | Qué hace el limitador si se cae su almacén; cómo elegir los números del límite |
| 11 | Cachés de segundos en el borde; retirar algo de todos los nodos a la vez |
| 12 | Qué ve el vecino durante la saga y qué pasa si falla la compensación; cómo probar microservicios |

Las dudas de la sesión 2 y las ideas para Grasp de las sesiones 1 y 2 se quedan para el repaso
de Grasp.

---

## Bandeja de mejoras para Grasp

Todas las propuestas de las sesiones, en un solo sitio. Cuando una se convierta en plan o en
cambio, se marca aquí con el commit o el documento donde quedó.

*Las propuestas de las sesiones 1 y 2, junto con las de toda la parte básica, están ya ordenadas en
`docs/evaluacion-grasp-formacion.md`.*

| Mejora | Sale de | Afecta a (prompts, proceso de diseño, vistas, editor...) | Estado |
|---|---|---|---|
| Marcar el requisito no funcional que manda y qué decisión sale de él | Sesión 1 | prompts/process.py, parte Requisitos | pendiente |
| Compromisos con lo que se gana, lo que se pierde y por qué compensa | Sesión 1 | prompts/process.py, parte Requisitos | pendiente |
| Abrir la inmersión eligiendo la parte más difícil | Sesión 1 | proceso de diseño (inmersión) | pendiente |
| Escala local: preguntar por el recurso escaso | Sesión 1 | prompts/process.py, parte Escala | pendiente |
| Aclarar: una pregunta que no cambia nada sobra | Sesión 1 | prompts/process.py, parte Aclarar | pendiente |
| Arquitectura en red: dónde vive el estado y qué pasa con dos servidores | Sesión 2 | prompts/process.py, parte Arquitectura | pendiente |
| Secuencia en red: contar las llamadas por red y cuáles se pueden ahorrar | Sesión 2 | prompts/process.py, parte Secuencia | pendiente |
| Stack con base de datos: decir si hay reserva de conexiones | Sesión 2 | prompts/process.py, parte Arquitectura | pendiente |
| Seguridad en red: HTTPS en todo lo que viaja por la red | Sesión 2 | prompts/process.py, parte Requisitos | pendiente |
| Cuellos de botella: decir dónde se va el tiempo antes de proponer mejoras | Sesión 2 | prompts/process.py, parte Cuellos | pendiente |
