# Grasp — Plan de Implementación

> Asistente de código pedagógico y privado para VS Code, impulsado por modelos locales vía Ollama.

---

## Filosofía del proyecto

Grasp no es un autocomplete ni un generador de código. Es una herramienta diseñada para que el desarrollador junior **entienda lo que está haciendo**, no para que lo haga más rápido sin entenderlo.

**Dos pilares no negociables:**
- **Pedagógico**: la herramienta guía, pregunta y explica. Nunca escribe código por el usuario.
- **Privado**: el código del usuario nunca sale de su máquina. Sin APIs externas, sin cuentas, sin telemetría.

Grasp puede coexistir con herramientas como Cursor o Copilot. Su propósito es complementario: mientras otras herramientas producen código rápido, Grasp ayuda a entender qué está pasando y por qué.

---

## Público objetivo

Desarrolladores junior que quieren aprender y entender el código que están escribiendo, no solo producirlo. Usuarios que valoran su privacidad y no quieren depender de suscripciones ni compartir su código con terceros.

---

## Stack tecnológico

| Componente | Tecnología | Motivo |
|------------|-----------|--------|
| Extensión | TypeScript | Estándar de VS Code, tipado, ecosistema maduro |
| UI del chat | HTML + CSS + JS vanilla | Sin dependencias innecesarias, ligero |
| Modelo | Qwen2.5-Coder:7b | 128K contexto, multilenguaje, bueno explicando |
| Modelo alternativo | Qwen2.5-Coder:3b | Para máquinas con menos de 8GB RAM |
| Runtime del modelo | Ollama | Gratuito, local, fácil de usar |
| Comunicación | HTTP REST a localhost:11434 | API de Ollama, sin librerías extra |

---

## Arquitectura de la extensión

```
grasp/
├── src/
│   ├── extension.ts          # Punto de entrada, registro de comandos
│   ├── ollamaClient.ts       # Comunicación con Ollama (HTTP)
│   ├── contextManager.ts     # Gestión del contexto de código
│   ├── promptEngine.ts       # System prompts y lógica pedagógica
│   ├── setupWizard.ts        # Onboarding y detección del entorno
│   └── chatPanel.ts          # Gestión del panel Webview
├── webview/
│   ├── index.html            # UI del chat
│   ├── style.css
│   └── chat.js               # Lógica del frontend del chat
├── package.json              # Manifiesto de la extensión
└── tsconfig.json
```

---

## Módulos principales

### `ollamaClient.ts`
Gestiona toda la comunicación con Ollama.

Responsabilidades:
- Comprobar si Ollama está instalado y corriendo (`GET /api/tags`)
- Comprobar si el modelo requerido está descargado
- Enviar mensajes y recibir respuestas en **streaming** (para que el texto aparezca progresivamente)
- Manejar errores de conexión con mensajes claros al usuario

### `promptEngine.ts`
El módulo más importante del proyecto. Define el comportamiento pedagógico de la herramienta.

Responsabilidades:
- Construir el **system prompt** que configura la personalidad del modelo
- Adaptar el tono y vocabulario según el lenguaje de programación detectado
- Garantizar que el modelo nunca dé código directamente como primera respuesta
- Incluir instrucciones para que el modelo haga preguntas antes de responder

**Principios del system prompt:**
- Explica siempre el *por qué*, no solo el *cómo*
- Usa analogías y lenguaje accesible
- Si el usuario no entiende algo básico, explica ese concepto primero
- Haz preguntas para guiar al usuario hacia la solución
- Cuando des código, explica cada línea

### `contextManager.ts`
Decide qué información se incluye en cada mensaje al modelo.

Estrategia de contexto:
```
Siempre incluido:
  → System prompt pedagógico
  → Historial de la conversación (últimos N mensajes)

Incluido automáticamente:
  → Lenguaje del archivo activo
  → Fragmento de código seleccionado (si hay selección)

Incluido bajo demanda:
  → Archivo completo activo (si el usuario lo solicita o es pequeño)
  → Función o clase donde está el cursor

No incluido (por ahora):
  → Múltiples archivos
  → Árbol del proyecto completo
```

### `setupWizard.ts`
Gestiona el onboarding cuando el usuario instala la extensión por primera vez.

Flujo:
1. Al activarse por primera vez, abre un panel de bienvenida
2. Comprueba en silencio el estado del entorno
3. Guía al usuario paso a paso con botones de acción
4. Cada acción abre el terminal integrado de VS Code y ejecuta el comando necesario
5. Detecta automáticamente cuando cada paso se completa
6. Desbloquea el chat cuando todo está listo

### `chatPanel.ts`
Gestiona el panel lateral de la extensión (Webview API de VS Code).

Responsabilidades:
- Abrir y mantener el panel del chat
- Comunicación bidireccional entre la extensión y la UI (mensajes Webview)
- Persistir el historial de conversación durante la sesión

---

## Flujo de onboarding

```
Usuario instala Grasp desde el Marketplace
            ↓
Primera activación → Panel de bienvenida
            ↓
┌─────────────────────────────────────┐
│  CHECK 1: ¿Ollama instalado?        │
│  No → Botón "Instalar Ollama"       │
│       (abre terminal + comando)     │
│  Sí → ✓                             │
└─────────────────────────────────────┘
            ↓
┌─────────────────────────────────────┐
│  CHECK 2: ¿Ollama corriendo?        │
│  No → Botón "Iniciar Ollama"        │
│  Sí → ✓                             │
└─────────────────────────────────────┘
            ↓
┌─────────────────────────────────────┐
│  CHECK 3: ¿Modelo descargado?       │
│  No → Botón "Descargar modelo"      │
│       (muestra progreso)            │
│  Sí → ✓                             │
└─────────────────────────────────────┘
            ↓
        Chat listo ✓
```

**Comandos que se ejecutan en el terminal integrado:**

```bash
# Windows
winget install Ollama.Ollama

# macOS
brew install ollama

# Iniciar Ollama
ollama serve

# Descargar modelo principal (4.7GB)
ollama pull qwen2.5-coder:7b

# Alternativa para máquinas con poco RAM (2.8GB)
ollama pull qwen2.5-coder:3b
```

---

## Funcionalidades — por fases

### Fase 1: MVP (lo mínimo útil)
- [ ] Setup wizard de onboarding completo
- [ ] Detección automática de Ollama y el modelo
- [ ] Panel de chat lateral funcional
- [ ] Envío de mensajes con respuesta en streaming
- [ ] System prompt pedagógico base
- [ ] Detección del lenguaje del archivo activo
- [ ] Botón "Explícame esto" para código seleccionado

### Fase 2: Mejoras de contexto
- [ ] Incluir la función/clase activa en el contexto automáticamente
- [ ] Opción para incluir el archivo completo
- [ ] Historial persistente entre sesiones
- [ ] Comando para limpiar el historial

### Fase 3: Experiencia pedagógica avanzada
- [ ] Modo "guíame": el modelo nunca da la solución, solo pistas
- [ ] Anotaciones inline explicativas bajo demanda
- [ ] Detección de patrones problemáticos con preguntas proactivas
- [ ] Soporte para múltiples modelos (el usuario elige)

### Fase 4: Distribución
- [ ] Publicación en el VS Code Marketplace
- [ ] Página de documentación
- [ ] README detallado con guía de instalación

---

## Decisiones de diseño clave

**La herramienta no escribe código por defecto.**
El system prompt instruye al modelo para que guíe al usuario hacia la solución mediante preguntas y explicaciones. Si el usuario explícitamente pide un ejemplo de código, el modelo puede darlo acompañado de una explicación detallada línea por línea.

**Sin cuentas, sin telemetría, sin datos externos.**
La extensión no recoge ningún dato. No hay analytics, no hay crash reporting, no hay nada que salga de la máquina del usuario. Esto debe ser verificable revisando el código fuente.

**Coexistencia con otras herramientas.**
Grasp no intenta reemplazar a Cursor o Copilot. El usuario puede tener ambos activos. Grasp ocupa su propio panel lateral y no interfiere con el autocompletado de otras extensiones.

**Multilenguaje desde el inicio.**
Qwen2.5-Coder soporta los lenguajes más comunes (Python, JavaScript, TypeScript, Java, C, C++, Go, Rust, etc.). La extensión detecta el lenguaje del archivo activo y lo incluye en el contexto para que las explicaciones sean relevantes.

---

## Requisitos del sistema para el usuario final

| Componente | Mínimo | Recomendado |
|------------|--------|-------------|
| RAM | 8 GB | 16 GB |
| Almacenamiento | 5 GB libres | 10 GB libres |
| GPU | No requerida | Cualquier GPU NVIDIA/AMD moderna |
| OS | Windows 10, macOS 12, Linux | Cualquiera de los anteriores |
| VS Code | 1.80+ | Última versión estable |

Sin GPU, el modelo corre en CPU. Las respuestas tardarán más (10-30 segundos) pero funciona.

---

## Lo que NO entra en el alcance inicial

- Fine-tuning del modelo
- Análisis de múltiples archivos simultáneamente
- Integración con git o historial de cambios
- Soporte para Jupyter Notebooks
- Versión web o standalone fuera de VS Code
- Cualquier forma de sincronización en la nube
