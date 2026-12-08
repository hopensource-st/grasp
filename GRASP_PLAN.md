# Grasp: rumbo

> Grasp enseña a diseñar y a pensar como una ingeniera de software. El código lo escribe la persona o su IA; Grasp le ayuda a decidir qué construir, cómo repartirlo y qué se rompe, y revisa el resultado contra lo diseñado.

Este documento dice **hacia dónde va** Grasp y **de dónde salen sus ideas**. El detalle está en:

- [REQUISITOS.md](REQUISITOS.md): qué tiene que hacer y por qué.
- [DISEÑO.md](DISEÑO.md): cómo se construye, sus decisiones y el plan de la versión en curso.
- [NOTAS_DEV.md](NOTAS_DEV.md): qué se ha hecho, paso a paso, con el porqué de cada decisión.

(El plan original, de cuando Grasp iba a ser una extensión de VS Code en TypeScript, está en el historial de Git.)

## Fuentes

| Fuente | Qué aporta | Dónde |
|---|---|---|
| Manual de diseño orientado a objetos (de la autora, basado en el curso) | El método práctico: frase completa, cuatro roles, regla de la flecha, escalera de tipos, invariantes, blindar, patrones por dolor, escalera de la pereza, checklist de cierre, depuración | `docs/manual-diseno-orientado-a-objetos.pdf` |
| Curso «Object-Oriented Design» (Universidad de Alberta) | Proceso (requisitos, diseño conceptual con fichas CRC, diseño técnico con UML), calidades y compromisos, abstracción, encapsulación, descomposición y generalización, acoplamiento, cohesión, separación de responsabilidades, ocultación de información, integridad conceptual, diagramas de secuencia y de estados | `referencias/` (solo en local: tiene derechos de terceros; Grasp usa sus ideas con palabras propias) |
| Marco de entrevistas de diseño de sistemas | Nivel de sistema: aclarar, requisitos funcionales y no funcionales, estimar la escala, contratos, arquitectura de alto nivel, inmersión en lo difícil, cuellos de botella | Conocimiento común de la industria |

## El proceso que enseña Grasp

**Una vez por aplicación** (cada parte pesa según el proyecto: en una aplicación local de una persona, escala, arquitectura y cuellos de botella son una línea):

1. **Aclarar:** reformular el problema y hacerse 3 a 5 preguntas que cambien el diseño.
2. **Requisitos:** funcionales como frases completas con su dolor; no funcionales medibles; compromisos con nombre; seguridad; fuera de alcance.
3. **Escala:** usuarios, peticiones por segundo, datos al año, lecturas frente a escrituras (Grasp hace las cuentas).
4. **Contratos:** qué entra y qué sale (endpoints u operaciones públicas) antes de decidir cómo se guarda.
5. **Arquitectura de alto nivel:** diagrama del sistema y stack con su porqué.
6. **Datos:** relacional o no relacional, y su diseño (claves, normalización, restricciones, índices).
7. **Inmersión:** la parte más difícil, a fondo, con el diseño de objetos: fichas CRC, simulación, diseño técnico (tipos, invariantes, visibilidad, relaciones), secuencia, estados y blindar.
8. **Cuellos de botella y evaluación:** qué se rompe con 10 veces más carga; acoplamiento, cohesión e integridad.
9. **Plan:** pasos pequeños con sus criterios «Comprueba:».

**Por cada funcionalidad nueva:** frase completa, ¿cambia algún contrato o la arquitectura?, fichas, diseño técnico y comportamiento, blindar, evaluar y comprobaciones.

**Por cada cambio pequeño:** frase completa, fichas afectadas y blindar.

En cada parte, primero piensa la persona (con una pregunta de Grasp) y después Grasp corrige y completa.

## Versiones

- **0.6.0 (pasos hechos):** perfil Android, reorganización de Grasp por roles, el proceso nuevo, `DISEÑO.md` con diagramas y editor, evaluación automática del diseño y de los datos, cierre con predicción, modo Editar que escribe código siguiendo el diseño, con el interruptor «Lo escribo yo», y el manual en el repositorio como guía de consulta. Pasos en el plan de [DISEÑO.md](DISEÑO.md).
- **Después, si hace falta:** lienzo para arrastrar fichas y clases (fase B del editor).

## Aplazado

- Ejercicios de diseño sin código y modo entrevista con tiempo.
- Varias personas y acceso desde el móvil.
- Unreal (C++), y «Comprobar» con JUnit, Gradle o el Test Runner de Unity.
