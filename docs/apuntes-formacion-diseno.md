# Apuntes de la formación en diseño de software

Resumen, con nuestras palabras, de lo que se va viendo en la formación. Sigue la idea del
*Manual de Referencia de Diseño de Software Orientado a Objetos* (`docs/manual-diseno-orientado-a-objetos.pdf`):
no es una transcripción del curso, sino lo que hace falta para pensar y diseñar mejor.

Tiene dos usos:

1. **Repaso**: volver a una idea sin tener que rehacer la sesión.
2. **Mejorar cómo diseña Grasp**: cada sesión termina con lo que cambiaría en Grasp. Esas
   propuestas se juntan en la bandeja del final y no se tocan en el código hasta tener un plan
   aprobado.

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
| Estructurar (cuatro roles, regla de la flecha) | |
| Modelar (escalera de tipos, invariantes) | |
| Blindar (fronteras, fallar en voz alta) | |
| Patrones (por dolor, escalera de la pereza) | |
| Cierre (checklist, depuración metódica) | |
| Fuera del manual (ideas nuevas) | 1 (escala, compromisos nombrados) |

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

**Qué cambiaría en Grasp**

-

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
