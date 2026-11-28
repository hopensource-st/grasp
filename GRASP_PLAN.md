# Grasp — Plan de Implementación

> Asistente de código pedagógico y privado para VS Code, impulsado por modelos locales vía Ollama.

---

## Filosofía del proyecto

Grasp no es un autocomplete ni un generador de código. Es una herramienta diseñada para que el desarrollador junior **entienda lo que está haciendo**, no para que lo haga más rápido sin entenderlo.

**Dos pilares no negociables:**
- **Pedagógico**: la herramienta guía, pregunta y explica. Nunca escribe código por el usuario como primera respuesta.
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
│   ├── promptEngine.ts       # System prompts y lógica pedagógica  ← núcleo del producto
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

### `promptEngine.ts`
**El módulo más importante del proyecto.** Define el comportamiento pedagógico de la herramienta. Si este módulo falla, todo lo demás da igual.

Responsabilidades:
- Construir el **system prompt** que configura la personalidad del modelo
- Adaptar el tono y vocabulario según el lenguaje de programación detectado
- Garantizar que el modelo guíe al usuario en lugar de darle la solución directa
- Exponer una función `buildPrompt(context: GraspContext): Message[]` que ensambla el array de mensajes listo para enviar a Ollama

**Estructura del system prompt:**

El prompt tiene tres capas que se concatenan en orden:

```
[1] ROL Y RESTRICCIONES (inamovible)
    Define quién es Grasp y qué nunca debe hacer.
    Ejemplo: "Eres Grasp, un tutor de programación. Tu objetivo es que
    el usuario entienda, no que obtenga código. Nunca escribas código
    como primera respuesta a una pregunta. En su lugar, haz preguntas
    que guíen al usuario hacia la solución."

[2] CONTEXTO DE CÓDIGO (dinámico, generado por contextManager)
    Lenguaje activo, fragmento seleccionado, función/clase activa.
    Ejemplo: "El usuario está trabajando en un archivo TypeScript.
    Ha seleccionado el siguiente fragmento: [código]"

[3] REGLAS DE COMPORTAMIENTO (inamovible)
    Cómo responder en distintas situaciones.
    Ejemplo: "Si el usuario pide código directamente, explica primero
    el concepto subyacente y pregúntale cómo cree que podría resolverlo.
    Solo si insiste, da un ejemplo mínimo con cada línea explicada."
```

**Reglas de comportamiento concretas para el prompt:**
- Explica siempre el *por qué*, no solo el *cómo*
- Usa analogías y lenguaje accesible; evita jerga sin explicar
- Si detectas que el usuario no entiende un concepto previo, explícalo antes de continuar
- Haz una sola pregunta a la vez, no varias seguidas
- Cuando des código (solo si el usuario lo pide explícitamente), explica cada línea por separado
- Responde en el mismo idioma en que el usuario escriba

**Estrategia de iteración del prompt:**
El system prompt no se termina en el MVP: se itera continuamente. Durante las pruebas habrá casos donde el modelo dará código directamente, o dará explicaciones demasiado técnicas. Cada caso es un bug del prompt, no del código. Mantener un archivo `prompts/changelog.md` que documente qué se cambió y por qué.

---

### `ollamaClient.ts`
Gestiona toda la comunicación con Ollama.

Responsabilidades:
- Comprobar si Ollama está **instalado** (detección por PATH o registro del sistema)
- Comprobar si Ollama está **corriendo** (`GET /api/tags` con timeout de 2s)
- Comprobar si el **modelo requerido** está descargado (buscarlo en la lista de `/api/tags`)
- Enviar mensajes y recibir respuestas en **streaming** (para que el texto aparezca progresivamente)
- Manejar errores de conexión con mensajes claros al usuario

**Distinción importante de estados de error:**

| Estado | Causa | Acción en UI |
|--------|-------|--------------|
| `OLLAMA_NOT_INSTALLED` | No está en PATH | Mostrar botón "Instalar Ollama" |
| `OLLAMA_NOT_RUNNING` | Instalado pero no responde | Mostrar botón "Iniciar Ollama" |
| `MODEL_NOT_FOUND` | Ollama corre pero el modelo no está | Mostrar botón "Descargar modelo" |
| `CONNECTION_LOST` | Ollama se cayó durante la sesión | Banner de error + botón "Reconectar" |

No mezclar estos estados: un usuario que tiene Ollama instalado pero no iniciado no debe ver el botón de instalación.

---

### `contextManager.ts`
Decide qué información se incluye en cada mensaje al modelo.

Estrategia de contexto:
```
Siempre incluido:
  → System prompt pedagógico
  → Historial de la conversación (últimos 20 mensajes o ~8.000 tokens, lo que se alcance antes)

Incluido automáticamente:
  → Lenguaje del archivo activo
  → Fragmento de código seleccionado (si hay selección activa)

Incluido bajo demanda:
  → Archivo completo activo (si el usuario lo solicita, o si tiene menos de 300 líneas)
  → Función o clase donde está el cursor (si el usuario lo solicita)

No incluido (por ahora):
  → Múltiples archivos
  → Árbol del proyecto completo
```

**Gestión del historial:** cuando el historial supera el límite, se eliminan los mensajes más antiguos manteniendo siempre el system prompt intacto. No resumir ni truncar mensajes individuales: eliminar pares completos (user + assistant) del principio.

---

### `setupWizard.ts`
Gestiona el onboarding cuando el usuario instala la extensión por primera vez.

Flujo:
1. Al activarse por primera vez, abre un panel de bienvenida
2. Comprueba en silencio el estado del entorno
3. Guía al usuario paso a paso con botones de acción
4. Cada acción abre el terminal integrado de VS Code y ejecuta el comando necesario
5. Detecta la finalización de cada paso mediante **polling activo** (ver más abajo)
6. Desbloquea el chat cuando todo está listo

**Detección de finalización de pasos:**
No asumir que el usuario completó un paso. Verificar activamente:
- Paso 1 (instalación): reintentar `ollama --version` en PATH cada 5 segundos durante 3 minutos
- Paso 2 (inicio): reintentar `GET /api/tags` cada 3 segundos durante 2 minutos
- Paso 3 (modelo): el endpoint `/api/pull` devuelve progreso en streaming; escucharlo directamente

Si un paso no se completa en el tiempo límite, mostrar un mensaje claro: "No detectamos que Ollama se haya instalado. ¿Tuviste algún problema? [Ver guía manual]".

---

### `chatPanel.ts`
Gestiona el panel lateral de la extensión (Webview API de VS Code).

Responsabilidades:
- Abrir y mantener el panel del chat
- Comunicación bidireccional entre la extensión y la UI (mensajes Webview)
- Persistir el historial de conversación durante la sesión
- Mostrar estado de conexión con Ollama en todo momento (banner discreto si hay problemas)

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
│       Polling cada 5s → detecta ✓  │
│  Sí → ✓                             │
└─────────────────────────────────────┘
            ↓
┌─────────────────────────────────────┐
│  CHECK 2: ¿Ollama corriendo?        │
│  No → Botón "Iniciar Ollama"        │
│       Polling GET /api/tags → ✓    │
│  Sí → ✓                             │
└─────────────────────────────────────┘
            ↓
┌─────────────────────────────────────┐
│  CHECK 3: ¿Modelo descargado?       │
│  No → Botón "Descargar modelo"      │
│       Barra de progreso en tiempo   │
│       real vía /api/pull streaming  │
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

# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Iniciar Ollama
ollama serve

# Descargar modelo principal (4.7 GB)
ollama pull qwen2.5-coder:7b

# Alternativa para máquinas con poco RAM (2.8 GB)
ollama pull qwen2.5-coder:3b
```

---

## Funcionalidades — por fases

### Prerrequisito del MVP: system prompt v1
Antes de construir el chat, hay que tener una versión funcional del system prompt. No hace falta que sea perfecta, pero sí lo suficientemente estable para poder evaluar si la herramienta cumple su promesa. El MVP sin un buen system prompt no es un MVP: es un chat genérico.

Criterio de "suficientemente bueno para el MVP":
- El modelo no da código como primera respuesta en el 90% de los casos
- Las preguntas que hace son relevantes al problema del usuario
- No usa jerga sin explicarla

### Fase 1: MVP (lo mínimo útil)

**Orden de implementación recomendado:**

1. `ollamaClient.ts` — comunicación básica con Ollama (sin streaming aún)
2. `promptEngine.ts` v1 — system prompt base, iterar hasta cumplir criterio de arriba
3. `chatPanel.ts` + webview — UI mínima: input, historial, enviar
4. Streaming de respuestas en `ollamaClient.ts`
5. `contextManager.ts` básico — lenguaje activo + selección
6. `setupWizard.ts` — onboarding completo con polling
7. Botón "Explícame esto" en el editor (command palette + menú contextual)

**Checklist:**
- [ ] Comunicación básica con Ollama (sin streaming)
- [ ] System prompt pedagógico v1 (iterado hasta criterio de calidad)
- [ ] Panel de chat lateral funcional
- [ ] Streaming de respuestas
- [ ] Detección del lenguaje del archivo activo
- [ ] Inclusión del fragmento seleccionado en el contexto
- [ ] Setup wizard de onboarding completo con polling
- [ ] Botón "Explícame esto" para código seleccionado
- [ ] Manejo correcto de los 4 estados de error de Ollama

### Fase 2: Mejoras de contexto
- [ ] Incluir la función/clase activa en el contexto automáticamente
- [ ] Opción para incluir el archivo completo
- [ ] Historial persistente entre sesiones (via `vscode.ExtensionContext.globalState`)
- [ ] Comando para limpiar el historial
- [ ] Indicador visual del contexto activo (qué está viendo el modelo ahora mismo)

### Fase 3: Experiencia pedagógica avanzada
- [ ] Modo "guíame": el modelo nunca da la solución, solo pistas (variante del system prompt)
- [ ] Anotaciones inline explicativas bajo demanda (CodeLens)
- [ ] Detección de patrones problemáticos con preguntas proactivas
- [ ] Soporte para múltiples modelos (el usuario elige en settings)
- [ ] `prompts/changelog.md`: historial de cambios al system prompt con razonamiento

### Fase 4: Distribución
- [ ] Publicación en el VS Code Marketplace
- [ ] README detallado con guía de instalación y capturas
- [ ] Página de documentación (puede ser el README en GitHub)
- [ ] Guía de contribución (cómo proponer mejoras al system prompt)

---

## Decisiones de diseño clave

**La herramienta no escribe código por defecto.**
El system prompt instruye al modelo para que guíe al usuario hacia la solución mediante preguntas y explicaciones. Si el usuario pide código explícitamente, el modelo puede darlo acompañado de una explicación línea por línea. Esta restricción es la identidad del producto: si se relaja, Grasp se convierte en otro chat genérico.

**El system prompt es código, no configuración.**
Vive en `promptEngine.ts`, está bajo control de versiones y tiene su propio changelog. Los cambios al prompt se documentan con el mismo rigor que los cambios al código, porque tienen el mismo impacto en el comportamiento del producto.

**Sin cuentas, sin telemetría, sin datos externos.**
La extensión no recoge ningún dato. No hay analytics, no hay crash reporting, no hay nada que salga de la máquina del usuario. Esto debe ser verificable revisando el código fuente.

**Coexistencia con otras herramientas.**
Grasp no intenta reemplazar a Cursor o Copilot. El usuario puede tener ambos activos. Grasp ocupa su propio panel lateral y no interfiere con el autocompletado de otras extensiones.

**Multilenguaje desde el inicio.**
Qwen2.5-Coder soporta los lenguajes más comunes (Python, JavaScript, TypeScript, Java, C, C++, Go, Rust, etc.). La extensión detecta el lenguaje del archivo activo y lo incluye en el contexto para que las explicaciones sean relevantes.

---

## Riesgos técnicos

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| El modelo da código aunque el prompt lo prohíba | Alta | Alto | Iterar el prompt antes del MVP; documentar casos fallidos |
| El usuario no completa el onboarding (4.7 GB es mucho) | Alta | Alto | Mostrar tamaño y tiempo estimado antes de descargar; ofrecer el modelo 3b |
| Ollama se cae durante una conversación | Media | Medio | Detectar pérdida de conexión y mostrar banner; no perder el historial |
| Respuestas lentas en CPU (>30s) | Alta en máquinas lentas | Medio | Advertir en el onboarding; mostrar indicador de "pensando..." |
| El polling del setup wizard no detecta la instalación | Baja | Alto | Tiempo límite claro + enlace a guía de instalación manual |

---

## Requisitos del sistema para el usuario final

| Componente | Mínimo | Recomendado |
|------------|--------|-------------|
| RAM | 8 GB | 16 GB |
| Almacenamiento | 5 GB libres | 10 GB libres |
| GPU | No requerida | Cualquier GPU NVIDIA/AMD moderna |
| OS | Windows 10, macOS 12, Linux | Cualquiera de los anteriores |
| VS Code | 1.80+ | Última versión estable |

Sin GPU, el modelo corre en CPU. Las respuestas tardarán más (10-30 segundos) pero funciona. Advertir al usuario durante el onboarding si no se detecta GPU.

---

## Lo que NO entra en el alcance inicial

- Fine-tuning del modelo
- Análisis de múltiples archivos simultáneamente
- Integración con git o historial de cambios
- Soporte para Jupyter Notebooks
- Versión web o standalone fuera de VS Code
- Cualquier forma de sincronización en la nube
