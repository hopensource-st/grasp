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
| Pensar (frase completa, entender el problema) | 1 (nivel de sistema) |
| Estructurar (cuatro roles, regla de la flecha) | 2 (la red como efecto), 3 (dónde vive el estado) |
| Modelar (escalera de tipos, invariantes) | |
| Blindar (fronteras, fallar en voz alta) | 2 (cada petición llega como un desconocido) |
| Patrones (por dolor, escalera de la pereza) | 3 (primero vertical, después horizontal) |
| Cierre (checklist, depuración metódica) | |
| Fuera del manual (ideas nuevas) | 1 (escala, compromisos nombrados), 2 (cadena de una petición, estado del servidor), 3 (escalado, elasticidad) |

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

---

## Bandeja de mejoras para Grasp

Todas las propuestas de las sesiones, en un solo sitio. Cuando una se convierta en plan o en
cambio, se marca aquí con el commit o el documento donde quedó.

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
