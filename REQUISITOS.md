# Grasp

Qué tiene que hacer Grasp y por qué. El cómo está en [DISEÑO.md](DISEÑO.md); el rumbo y las fuentes, en [GRASP_PLAN.md](GRASP_PLAN.md).

## Aclarar

**El problema con nuestras palabras:** con la IA escribiendo cada vez más código, lo que cuesta aprender (y lo que distingue a una ingeniera de software) es diseñar: entender qué hace falta, repartir responsabilidades, elegir con criterio y prever qué se rompe. Grasp tiene que enseñar eso, no escribir el código.

Preguntas que cambiaban el diseño, y sus respuestas:

| Pregunta | Respuesta | Qué cambia |
|---|---|---|
| ¿Quién lo usa? | Personas que aprenden a programar; la primera, su autora | Todo se explica desde cero, con su porqué |
| ¿Escribe código? | Solo arreglos pequeños; lo demás lo escribe la persona o su IA | El modo Editar se limita; aparece el «encargo para tu IA» |
| ¿Dónde funciona? | En el ordenador de la persona (Ollama) o con su clave de una IA de internet | Cada mensaje tiene que caber en la memoria de un modelo pequeño |
| ¿Cuántas personas por instalación? | Una | Sin usuarios ni servidor compartido: SQLite y archivos bastan |
| ¿Qué proyectos? | Aplicaciones MVC (Python, Java), Android (Kotlin/Java + XML), Unity (C#) y análisis de datos | Perfiles por tipo de proyecto, con los mismos cuatro roles debajo |

## Objetivo

Que quien aprende sepa diseñar software bien pensado, eficaz y seguro, a nivel de sistema y a nivel de objetos, siguiendo un proceso que se repite: aclarar, requisitos, escala, contratos, arquitectura, datos, inmersión en lo difícil, evaluación y plan.

## Usuarios

- **Persona que aprende**: quiere construir su aplicación y entender por qué se diseña así. Necesita preguntas que le hagan pensar, diagramas que pueda crear y entender, y correcciones con su porqué.

## Requisitos funcionales

Cada uno como frase completa: quién, cuándo, qué hace el sistema, qué produce y por qué (el dolor que resuelve).

- **Diseñar por partes.** La persona necesita que, cuando empieza una aplicación o una funcionalidad nueva, Grasp le guíe parte por parte (primero le pregunta, después corrige y completa) y guarde lo acordado en `REQUISITOS.md` y `DISEÑO.md`, porque si recibe el diseño entero de golpe lo lee pero no aprende a hacerlo.
- **Dos niveles de proceso.** La persona necesita que, cuando el cambio es pequeño, Grasp le pida solo la frase completa, las fichas afectadas y blindar, porque el ciclo entero para corregir un detalle sería burocracia y dejaría de usarlo.
- **Crear diagramas.** La persona necesita que, cuando añade una clase, una relación, una tabla o un paso en el editor de diseño, Grasp lo valide, redibuje el diagrama al momento, le explique qué significa cada elemento y lo guarde en `DISEÑO.md`, porque un diseño en texto suelto no deja ver los fallos hasta que se programa.
- **Modelo de datos.** La persona necesita que, cuando la aplicación guarda datos, Grasp le ayude a elegir entre relacional y no relacional y a diseñar las tablas o los documentos (claves, normalización, restricciones, índices), porque un modelo de datos mal hecho es lo más caro de cambiar después.
- **Evaluar sin IA.** La persona necesita que, cuando cambia su diseño o su código, Grasp le avise de los fallos que se pueden calcular (poca cohesión, mucho acoplamiento, flecha rota, herencia mal usada, tablas sin clave…) con su porqué, porque un modelo pequeño se los salta y esos avisos son siempre exactos.
- **Leer el proyecto.** La persona necesita que, cuando abre su carpeta, Grasp entienda el código y los XML, los clasifique por roles (dominio, lógica, frontera, efectos) y lo resuma en `ARQUITECTURA.md`, porque sin eso el tutor responde sobre un proyecto que no conoce.
- **Leer el diseño antes de proponer.** La persona necesita que, cuando pide cambiar o mejorar algo, Grasp diga primero qué partes del diseño toca y si respeta las decisiones del proyecto, porque si no el código y el diseño se separan.
- **Encargo para su IA.** La persona necesita que, cuando el diseño de una funcionalidad está listo, Grasp lo convierta en un texto para pegar en la IA con la que programa, porque así la IA escribe lo diseñado y no lo que se le ocurra.
- **Revisar contra el diseño.** La persona necesita que, cuando trae código (suyo o de su IA), Grasp compruebe que respeta las fichas, las relaciones, los invariantes, la flecha y las decisiones, porque el código que «funciona» puede romper el diseño sin que se note.
- **Arreglos pequeños.** La persona necesita que, cuando hay un fallo pequeño (un error, una coma, una sintaxis), Grasp proponga el arreglo y solo lo escriba si lo aprueba, porque cambiar de herramienta para una línea corta el ritmo.
- **Paso a paso con cierre.** La persona necesita que, en cada paso del plan, Grasp le pida predecir el resultado antes de «Comprobar», ejecute sus tests y repase el checklist de cierre antes de «Paso hecho», porque se aprende de la diferencia entre lo que esperaba y lo que pasa.
- **Depurar con método.** La persona necesita que, cuando pega un error, Grasp le guíe por los seis pasos (leer, reproducir con un test, acotar, hipótesis, arreglar la causa, limpiar), porque adivinar parchea el síntoma.
- **Datos y estadística.** La persona necesita que, cuando pregunta cómo analizar datos, Grasp le dé la técnica, sus supuestos, la fórmula y cómo leer el resultado, porque elegir mal la técnica invalida la conclusión.

## Requisitos no funcionales

- **Cabe en un modelo pequeño.** Todo lo que se envía en un mensaje cabe en la memoria del modelo elegido (9216 tokens en el modelo local «Potente», 14b) dejando sitio a la respuesta. *Por qué:* si no cabe, el modelo olvida el principio, que es justo donde están las instrucciones.
- **Diagramas al momento.** El editor redibuja en menos de medio segundo tras cada cambio, sin llamar a la IA. *Por qué:* si dibujar espera a la IA, el editor deja de ser una herramienta para pensar.
- **Nada sin permiso.** Ningún archivo del proyecto se escribe sin que la persona lo apruebe, y siempre se puede deshacer. Un arreglo de código toca como mucho unas 10 líneas por archivo y no crea archivos de código. *Por qué:* es su proyecto, y Grasp enseña a diseñar, no a delegar.
- **Privado.** Con Ollama, el código no sale del ordenador. *Por qué:* hay proyectos que no se pueden compartir.
- **Fácil de instalar.** Un único `Grasp.exe` sin instalación. *Por qué:* quien aprende no debería pelearse con entornos para empezar.
- **Comprobable.** Toda la lógica sin IA tiene tests, y la regla de la flecha de Grasp también es un test. *Por qué:* es la red de seguridad para cambiar la arquitectura sin romper nada.

## Compromisos

- **Calidad de respuesta frente a privacidad y coste:** se elige local por defecto; la IA de internet es una opción con mejor razonamiento.
- **Fiabilidad frente a flexibilidad:** lo que se puede calcular (diagramas, evaluación, cuentas de escala, rutas) lo hace Grasp sin IA, aunque sea menos flexible que pedírselo al modelo.
- **Profundidad del proceso frente a fricción:** dos niveles (ciclo completo para lo nuevo, corto para los cambios), y cada parte pesa según el proyecto (una app local no estima millones de peticiones).
- **Editor por formularios frente a lienzo de arrastrar:** primero formularios con vista en vivo (robusto y sin librerías nuevas); el lienzo, si hace falta después.

## Escala

- **Usuarios:** 1 por instalación.
- **Mensajes:** del orden de 100 a 300 al día en una sesión intensa; cada uno, una llamada al modelo (más una corta para elegir archivos).
- **Proyecto:** hasta 2000 archivos listados; el mapa describe cada archivo una sola vez y lo recuerda mientras no cambie.
- **Datos guardados:** conversaciones y descripciones en SQLite, del orden de megabytes al año.
- **Cuello de botella:** la memoria del modelo (tokens por mensaje), no las peticiones ni el disco. `REQUISITOS.md`, `DISEÑO.md` y el mapa crecen con el proyecto: no se pueden enviar enteros siempre.

## Seguridad

- **Rutas:** nada se lee ni se escribe fuera de la carpeta del proyecto abierta.
- **Servidor local:** la página solo atiende en el propio ordenador.
- **Claves de API:** se guardan en la carpeta de datos de Grasp, nunca en el proyecto ni en el repositorio.
- **Ejecutar código:** Grasp solo ejecuta los tests del proyecto, y solo al pulsar «Comprobar».
- **Material de terceros:** los apuntes de cursos van en `referencias/`, que Git ignora; Grasp usa sus ideas con palabras propias.

## Fuera de alcance

- Generar aplicaciones completas o funcionalidades grandes de código, o sustituir a la IA con la que la persona programa.
- Varias personas o acceso desde el móvil.
- Ejercicios de diseño y modo entrevista (aplazados).
- Lienzo de arrastrar para los diagramas (fase B del editor).
- Unreal (C++), y «Comprobar» con JUnit, Gradle o el Test Runner de Unity.
