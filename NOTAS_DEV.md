# Notas de desarrollo — Grasp

> Este archivo documenta qué se construyó en cada paso, por qué se tomaron ciertas decisiones, y qué conceptos nuevos aparecen. Está escrito para alguien que está aprendiendo JavaScript/TypeScript mientras construye el proyecto.

---

## Paso 0 — Scaffolding: la estructura base

### ¿Qué es el scaffolding?

"Scaffolding" (andamiaje) es el esqueleto inicial de un proyecto: los archivos de configuración que le dicen a las herramientas cómo compilar, qué permisos tiene la extensión, y cómo está organizado el código. Sin esto, nada funciona.

En este paso no se escribió lógica real todavía. Se crearon solo los archivos necesarios para que VS Code reconozca el proyecto como una extensión válida y para que TypeScript sepa cómo compilarlo.

---

### Archivos creados

#### `package.json`

En proyectos JavaScript/TypeScript, `package.json` es el archivo más importante de la raíz. Tiene dos roles distintos que conviene separar mentalmente:

**Rol 1 — Manifiesto de la extensión (específico de VS Code)**
VS Code lee ciertos campos de este archivo para saber qué hace la extensión:

```json
"engines": { "vscode": "^1.80.0" }
```
Le dice a VS Code: "esta extensión requiere VS Code 1.80 o superior". El `^` significa "esta versión o cualquier superior".

```json
"main": "./out/extension.js"
```
Le dice a VS Code dónde está el archivo compilado que debe cargar cuando la extensión se activa. Nota que apunta a `out/`, no a `src/`: TypeScript compila el código y lo deposita en `out/`.

```json
"activationEvents": []
```
Lista de eventos que activan la extensión. Está vacío porque VS Code moderno detecta automáticamente los comandos registrados en `contributes.commands` y activa la extensión cuando se usan.

**Rol 2 — Configuración de dependencias y scripts (estándar de npm)**

```json
"scripts": {
  "compile": "tsc -p ./",
  "watch": "tsc -watch -p ./"
}
```
Son atajos de terminal. `npm run compile` compila TypeScript a JavaScript una vez. `npm run watch` lo hace automáticamente cada vez que guardas un archivo.

```json
"devDependencies": {
  "@types/vscode": "^1.80.0",
  "@types/node": "^20.0.0",
  "typescript": "^5.0.0"
}
```
Son dependencias solo para desarrollo (no se incluyen en la extensión final):
- `@types/vscode`: definiciones de tipos de la API de VS Code. Sin esto, TypeScript no sabe qué son `vscode.window`, `vscode.commands`, etc.
- `@types/node`: definiciones de tipos de Node.js (el entorno donde corre el código).
- `typescript`: el compilador de TypeScript.

**¿Qué hay en `contributes`?**

```json
"contributes": {
  "commands": [...],
  "menus": {...},
  "viewsContainers": {...},
  "views": {...}
}
```

Este bloque le dice a VS Code qué aporta la extensión:
- `commands`: los comandos que aparecen en la paleta de comandos (`Ctrl+Shift+P`).
- `menus.editor/context`: qué comandos aparecen en el menú del clic derecho del editor (configurado para aparecer solo cuando hay texto seleccionado: `"when": "editorHasSelection"`).
- `viewsContainers` + `views`: registran el panel lateral de Grasp en la barra de actividad (los iconos de la izquierda de VS Code).

---

#### `tsconfig.json`

Le dice al compilador de TypeScript cómo hacer su trabajo:

```json
"module": "commonjs"
```
El formato de módulos que usa Node.js. VS Code corre en Node.js, así que usamos este formato.

```json
"target": "ES2020"
```
A qué versión de JavaScript compilar. ES2020 es compatible con Node.js moderno y tiene todas las funciones que necesitamos.

```json
"outDir": "./out",
"rootDir": "./src"
```
Los archivos `.ts` viven en `src/`. Cuando se compilan, los `.js` resultantes van a `out/`. Esta separación mantiene el código fuente limpio.

```json
"strict": true
```
Activa todas las comprobaciones de TypeScript. Hace que el compilador sea exigente: si algo puede ser `null` o `undefined`, obliga a manejarlo explícitamente. Más trabajo al principio, menos bugs en producción.

```json
"sourceMap": true
```
Genera archivos `.map` que permiten que el debugger muestre el código TypeScript original aunque el código que corre sea JavaScript compilado.

---

#### `src/extension.ts`

El punto de entrada de la extensión. VS Code lo carga automáticamente al activarse.

**Concepto: módulos en TypeScript**
```typescript
import * as vscode from 'vscode';
```
Importa todo lo que ofrece la librería `vscode` y lo pone bajo el nombre `vscode`. A partir de aquí, `vscode.window`, `vscode.commands`, etc. están disponibles.

**Concepto: `export`**
```typescript
export function activate(...) { }
export function deactivate() { }
```
`export` significa que estas funciones son visibles desde fuera del archivo. VS Code busca específicamente dos funciones exportadas con estos nombres exactos: `activate` y `deactivate`. Son el contrato entre VS Code y la extensión.

**La función `activate`**
```typescript
export function activate(context: vscode.ExtensionContext) {
```
`context` es un objeto que VS Code nos pasa con utilidades importantes:
- `context.subscriptions`: un array donde registramos recursos que deben limpiarse al desactivar la extensión.
- `context.globalState`: almacenamiento persistente entre sesiones (lo usaremos en Fase 2).
- `context.extensionUri`: la ruta donde está instalada la extensión (necesario para la webview).

**Registrar un comando**
```typescript
const openChatCommand = vscode.commands.registerCommand('grasp.openChat', () => {
    vscode.window.showInformationMessage('...');
});
context.subscriptions.push(openChatCommand);
```
Tres partes:
1. `registerCommand('grasp.openChat', callback)`: registra el comando con el ID `grasp.openChat`. Este ID debe coincidir exactamente con lo declarado en `package.json`.
2. El segundo argumento es una función flecha (`() => { ... }`) que se ejecuta cuando el usuario activa el comando.
3. `.push(openChatCommand)` en subscriptions: asegura que el comando se desregistra cuando la extensión se desactiva. Si no hiciéramos esto, habría una fuga de memoria.

**¿Por qué los comandos son placeholders por ahora?**
Porque los comandos reales dependen de módulos que aún no existen (`chatPanel.ts`, etc.). Es mejor tener comandos que funcionan (aunque hagan poco) que código que no compila. En cada paso siguiente se reemplazará el contenido del callback por la lógica real.

---

#### `.vscodeignore`

Cuando la extensión se empaqueta para distribuir (`.vsix`), este archivo le dice qué NO incluir. El código fuente TypeScript (`src/`) no se incluye porque el usuario final no lo necesita: solo necesita el JavaScript compilado en `out/`.

#### `.gitignore`

Le dice a git qué archivos no rastrear:
- `out/`: código compilado. Se puede regenerar en cualquier momento con `npm run compile`, no tiene sentido guardarlo en git.
- `node_modules/`: las dependencias descargadas por npm. Pesan mucho y cualquiera puede instalarlas con `npm install`.
- `*.vsix`: paquetes de distribución de la extensión.

---

### Cómo compilar y probar este scaffolding

1. Abre una terminal en la raíz del proyecto.
2. Instala las dependencias: `npm install`
3. Compila: `npm run compile`
4. Presiona `F5` en VS Code para abrir una ventana de desarrollo con la extensión cargada.
5. En esa ventana, presiona `Ctrl+Shift+P` y escribe "Grasp" — deberías ver los dos comandos registrados.

Si todo funciona, el scaffolding es válido.

---

### Lo que falta (próximos pasos)

| Paso | Módulo | Qué agrega |
|------|--------|------------|
| 1 | `src/ollamaClient.ts` | Comunicación HTTP con Ollama |
| 2 | `src/promptEngine.ts` | System prompt pedagógico |
| 3 | `src/chatPanel.ts` + `webview/` | UI del chat |
| 4 | Streaming en `ollamaClient.ts` | Respuestas progresivas |
| 5 | `src/contextManager.ts` | Qué código se le pasa al modelo |
| 6 | `src/setupWizard.ts` | Onboarding con detección de Ollama |
| 7 | Comando "Explícame esto" | Integración con el editor |

---

### Preguntas abiertas / cosas a evaluar

> Esta sección se irá llenando con dudas que surjan durante el desarrollo y observaciones sobre qué explicaciones funcionaron bien.

- [ ] ¿El nivel de detalle de estas notas es útil, o sobra/falta información?
- [ ] ¿Las analogías usadas (contrato, andamiaje) ayudan o confunden?

---

*Última actualización: Paso 0 — Scaffolding*
