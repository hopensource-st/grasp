// La carpeta del proyecto: archivos, mapa de arquitectura, plan de pasos y «Comprobar».
import { ask } from "./chat.js";
import { $, api, el, send } from "./dom.js";
import { setCycleOptions } from "./development.js";
import { bubble } from "./messages.js";
import { showProposal } from "./proposals.js";
import { render } from "./render.js";
import { state } from "./state.js";

// --- carpeta del proyecto (solo lectura) ---
let projectFiles = [], hasMap = false, lastWorkspace = "";
const MAP_STATUS = {
  generated: "El mapa se actualiza solo tras cada cambio en el código.",
  manual: "ARQUITECTURA.md escrito a mano: Grasp lo usa pero no lo modifica.",
};

function showWorkspace(ws) {
  const json = JSON.stringify(ws);
  if (json === lastWorkspace) return;  // nada nuevo: no redibujar (se perdería el scroll de la lista)
  lastWorkspace = json;
  const open = ws.root !== null;
  $("openFolder").hidden = open;
  document.querySelector(".folder").hidden = !open;
  document.querySelector(".map-actions").hidden = !open;
  $("filter").hidden = !open;
  $("profileName").hidden = !open;
  $("autoFilesRow").hidden = !open;
  $("profileName").textContent = open ? ws.profile : "";
  $("folderName").textContent = open ? ws.name : "";
  $("folderName").title = open ? ws.root : "";
  if ($("folderName").dataset.root !== ws.root) { state.selected.clear(); $("filter").value = ""; }  // otra carpeta: empezar de cero
  $("folderName").dataset.root = ws.root ?? "";
  projectFiles = open ? ws.files : [];
  hasMap = open && ws.map !== "none";
  $("viewMap").hidden = !hasMap;
  $("genMap").hidden = hasMap;  // con mapa ya no hace falta: se actualiza solo
  $("mapStatus").hidden = !hasMap;
  $("mapStatus").textContent = MAP_STATUS[ws.map] || "";
  $("arrowTest").hidden = !(open && ws.arrow_test);
  for (const f of [...state.selected]) if (!projectFiles.includes(f)) state.selected.delete(f);
  renderFiles();
  showPlan(open ? ws.plan : null);
}

// Barra del plan: sale de las casillas "- [ ] paso" de REQUISITOS.md
function showPlan(plan) {
  $("steps").hidden = !plan;
  // con plan: el paso, funcionalidad nueva, cambio pequeño o pregunta suelta; sin plan: pregunta suelta o desarrollo nuevo
  setCycleOptions(!!plan, projectFiles.includes("REQUISITOS.md") || projectFiles.includes("DISEÑO.md"));
  if (!plan) return;
  const total = plan.steps.length, done = plan.steps.filter((s) => s.done).length;
  $("stepsBar").max = total; $("stepsBar").value = done;
  const current = plan.current === null ? null : plan.steps[plan.current];
  $("stepText").textContent = current ? "Paso " + (plan.current + 1) + " de " + total + ": " + current.text : "Plan completado";
  $("stepText").title = plan.steps.map((s) => (s.done ? "[x] " : "[ ] ") + s.text).join("\n");
  $("stepDone").hidden = !current;
  $("check").hidden = !current;
}

// El test de las flechas: Grasp lo prepara y se enseña como cualquier cambio propuesto (se aprueba antes de escribirse)
async function proposeArrowTest() {
  if (state.currentId === null) state.currentId = (await (await api("POST", "/conversations")).json()).id;
  const resp = await fetch("/conversations/" + state.currentId + "/arrow-test", { method: "POST" });
  if (!resp.ok) { bubble("assistant", (await resp.json()).detail); return; }
  await showProposal(state.currentId, ask);
}

// «Paso hecho»: antes, el checklist de cierre del manual. Lo que Grasp comprueba sin IA sale ya marcado o con lo
// que falla; el resto lo marca la persona. Si queda algo sin marcar, avisa pero deja cerrar el paso igualmente.
async function completeStep() {
  const resp = await fetch("/workspace/closing");
  const data = await resp.json();
  if (!resp.ok) { bubble("assistant", data.detail); return; }
  const box = el("div", { className: "msg assistant closing" },
    el("p", { innerHTML: render("**Antes de cerrar el paso: el checklist de cierre.** Lo que Grasp ha podido comprobar sin IA ya está marcado; el resto lo juzgas tú.") }));
  const boxes = data.items.map((item) => {
    const check = el("input", { type: "checkbox", checked: item.auto === "ok" });
    const verdict = item.auto === "ok" ? "Comprobado por Grasp" : item.auto === "aviso" ? "Grasp ha visto algo" : null;
    box.append(el("label", { className: "closing-item" + (item.auto === "aviso" ? " warning" : "") }, check,
      el("span", {}, item.text,
        verdict ? el("small", { textContent: " " + verdict + (item.details.length ? ": " : ".") }) : null,
        item.details.length ? el("small", { innerHTML: render(item.details.join("; ")).replace(/^<p>|<\/p>$/g, "") }) : null)));
    return check;
  });
  const missing = el("p", { className: "muted" });
  const close = el("button", { type: "button" });
  const cancel = el("button", { type: "button", className: "ghost", textContent: "Aún no", onclick: () => box.remove() });
  const update = () => {
    const left = boxes.filter((b) => !b.checked).length;
    missing.textContent = left ? `Quedan ${left} punto(s) sin marcar. Puedes cerrar el paso igualmente, pero piénsalos antes.` : "";
    close.textContent = left ? "Cerrar de todas formas" : "Cerrar el paso";
  };
  boxes.forEach((b) => (b.onchange = update));
  close.onclick = async () => {
    close.disabled = true;
    const done = await fetch("/workspace/plan/step-done", { method: "POST" });
    const result = await done.json();
    box.remove();
    if (!done.ok) { bubble("assistant", result.detail); return; }
    await refreshWorkspace();  // el plan ha cambiado: la barra pasa al siguiente paso
  };
  update();
  box.append(missing, el("div", { className: "form-buttons" }, close, cancel));
  $("log").append(box);
  $("log").scrollTop = $("log").scrollHeight;
}

// --- «Comprobar»: primero la predicción, luego los tests; si fallan, la depuración en seis pasos ---
const CHECK_MESSAGES = {
  verde: "Todos los tests pasan. Si el paso está terminado, pulsa «Paso hecho».",
  sin_tests: "No he encontrado tests. Escribe un test por cada criterio del paso en archivos `test_*.py` (con funciones `test_...`).",
  sin_pytest: "Falta pytest en el Python del proyecto. Instálalo en la terminal de tu editor con `pip install pytest` y vuelve a pulsar «Comprobar».",
  sin_python: "No encuentro Python para ejecutar los tests. Crea un entorno virtual en el proyecto (`python -m venv .venv`) o instala Python.",
};
// los atajos: qué resultado esperaba cada uno (null: no se puede comparar)
const PREDICTIONS = [["Pasan todos", "verde"], ["Falla alguno", "rojo"], ["No lo sé", null]];

// Predice antes de ejecutar (manual, «Pensar»): una línea con lo que esperas. Es obligatoria, con tres atajos.
function predictBeforeCheck() {
  if (send.disabled || $("check").disabled) return;
  document.querySelector(".prediction")?.remove();
  const input = el("input", { placeholder: "Por ejemplo: pasa el test nuevo, pero falla el de la lista vacía" });
  const go = (text, expected) => { box.remove(); runChecks(text, expected); };
  const run = el("button", { type: "submit", textContent: "Ejecutar" });
  const box = el("form", { className: "msg assistant prediction" },
    el("p", { innerHTML: render("**¿Qué esperas que pase?** Dilo en una línea antes de ejecutar los tests. Si no coincide, ahí está lo que vas a aprender.") }),
    el("div", { className: "form-buttons" }, ...PREDICTIONS.map(([label, expected]) =>
      el("button", { type: "button", className: "ghost", textContent: label, onclick: () => go(label, expected) }))),
    el("div", { className: "prediction-own" }, input, run));
  box.onsubmit = (e) => { e.preventDefault(); if (input.value.trim()) go(input.value.trim(), undefined); else input.focus(); };
  $("log").append(box);
  $("log").scrollTop = $("log").scrollHeight;
  input.focus();
}

// Lo que dijiste y lo que ha pasado, juntos. Con un atajo, Grasp dice si coincide; con tu frase, lo juzgas tú.
function predictionNote(prediction, expected, status) {
  const said = `Tu predicción: «${prediction}». `;
  if (expected === null) return said + "Ahora ya lo sabes: la próxima vez, intenta decir qué esperas.";
  if (expected === undefined) return said + "¿Coincide con lo que ha pasado? Si no, no fuerces la hipótesis: ahí está el aprendizaje.";
  return expected === status ? said + "Coincide: entiendes lo que hace tu código."
    : said + "No coincide. No fuerces la hipótesis: ahí está el aprendizaje. ¿Qué creías que hacía el código y qué hace?";
}

async function runChecks(prediction, expected) {
  $("check").disabled = true;
  const out = bubble("assistant", "Ejecutando los tests…");
  try {
    const resp = await fetch("/workspace/check", { method: "POST" });
    const data = await resp.json();
    if (!resp.ok) { out.textContent = data.detail; return; }
    state.debugSteps = data.debug_steps;
    const note = data.status === "verde" || data.status === "rojo" ? "\n\n*" + predictionNote(prediction, expected, data.status) + "*" : "";
    if (data.status !== "rojo") {
      const fixed = data.status === "verde" && state.debugStep !== null && state.debugStep < 6;
      out.innerHTML = render((data.status ? CHECK_MESSAGES[data.status] : "Por ahora «Comprobar» solo sabe ejecutar tests de Python (pytest).") + note
        + (fixed ? "\n\nLos tests ya pasan: queda el último paso de la depuración, limpiar." : ""));
      if (fixed) showDebug(6);
      return;
    }
    out.innerHTML = render("Fallan los tests." + note);
    if (state.debugStep === null) showDebug(1);  // empieza la depuración; si ya estaba en marcha, sigue en su paso
    ask("He pulsado «Comprobar» y fallan los tests. Esperaba: «" + prediction + "». Ayúdame con el paso en que estoy, sin darme el arreglo:\n\n```\n" + data.output + "\n```", "tutor");
  } catch (err) {
    out.textContent = "No se pudo contactar con el servidor (" + err.message + ").";
  } finally {
    $("check").disabled = false;
  }
}

// La barra de la depuración: en qué paso estás y qué hay que conseguir. null la cierra.
function showDebug(step) {
  state.debugStep = step && step <= state.debugSteps.length ? step : null;
  $("debugBar").hidden = state.debugStep === null;
  if (state.debugStep === null) return;
  const s = state.debugSteps[state.debugStep - 1];
  $("debugTitle").textContent = `Depuración, paso ${state.debugStep} de ${state.debugSteps.length}: ${s.title}.`;
  $("debugGoal").textContent = s.goal;
  $("debugGoal").title = "Está hecho cuando: " + s.done;
  $("debugNext").hidden = state.debugStep === state.debugSteps.length;
  $("debugEnd").textContent = state.debugStep === state.debugSteps.length ? "Hecho" : "Terminar";
  bubble("assistant", `**Paso ${state.debugStep} de ${state.debugSteps.length}: ${s.title}.** ${s.goal}\n\n*Está hecho cuando:* ${s.done}`);
}

async function viewMap() {
  const { content } = await (await api("GET", "/workspace/map")).json();
  if (content) bubble("assistant", content);
  document.body.classList.remove("menu");
}

async function generateMap() {
  $("genMap").disabled = true;
  const out = bubble("assistant", "Analizando el proyecto…");
  try {
    const resp = await api("POST", "/workspace/map");
    const reader = resp.body.getReader(), decoder = new TextDecoder();
    let progress = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      progress += decoder.decode(value, { stream: true });
      // los errores llegan en *cursiva*: si hay alguno se muestra todo; si no, solo la última línea de progreso
      const failed = progress.includes("*");
      out.innerHTML = render(failed ? progress : progress.trim().split("\n").pop());
    }
    if (progress.includes("*")) return;  // hubo un error: se queda visible
    out.remove();
    showWorkspace(await (await api("GET", "/workspace")).json());
    await viewMap();
  } catch (err) {
    out.textContent = "No se pudo generar el mapa (" + err.message + ").";
  } finally {
    $("genMap").disabled = false;
  }
}

function renderFiles() {
  const q = $("filter").value.toLowerCase();
  $("files").replaceChildren(...projectFiles.filter((f) => f.toLowerCase().includes(q)).slice(0, 300).map((f) => {
    const li = document.createElement("li"), label = document.createElement("label"), box = document.createElement("input");
    box.type = "checkbox"; box.checked = state.selected.has(f);
    box.onchange = () => { box.checked ? state.selected.add(f) : state.selected.delete(f); renderContext(); };
    label.append(box, f);
    li.append(label);
    return li;
  }));
  renderContext();
}

function renderContext() {
  const ctx = $("context");
  ctx.hidden = !state.selected.size && !hasMap;
  const mapChip = document.createElement("span");
  mapChip.className = "chip map"; mapChip.textContent = "Mapa del proyecto";
  mapChip.title = "ARQUITECTURA.md se envía siempre al tutor como resumen del proyecto";
  ctx.replaceChildren(...(hasMap ? [mapChip] : []), ...[...state.selected].map((f) => {
    const chip = document.createElement("span"), x = document.createElement("button");
    chip.className = "chip"; chip.textContent = f.split("/").pop(); chip.title = f;
    x.type = "button"; x.textContent = "×"; x.setAttribute("aria-label", "Quitar " + f);
    x.onclick = () => { state.selected.delete(f); renderFiles(); };
    chip.append(x);
    return chip;
  }));
}

async function openFolder() {
  // en la app de escritorio, diálogo nativo de Windows; en el navegador (Docker), escribir la ruta
  const path = window.pywebview?.api ? await window.pywebview.api.pick_folder()
                                     : prompt("Ruta de la carpeta del proyecto:");
  if (!path) return;
  const resp = await fetch("/workspace", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path }) });
  const data = await resp.json();
  if (!resp.ok) { alert(data.detail || "No se pudo abrir la carpeta."); return; }
  showWorkspace(data);
  if (data.map === "none" && confirm("¿Crear ARQUITECTURA.md en «" + data.name + "»?\n\n" +
      "Es un resumen del proyecto: capas MVC, qué hace cada archivo y cómo se conectan. " +
      "Grasp lo guardará en la carpeta y lo mantendrá actualizado tras cada cambio en el código.")) {
    generateMap();
  }
}

async function closeFolder() {
  showWorkspace(await (await api("DELETE", "/workspace")).json());
}

export const refreshWorkspace = () => api("GET", "/workspace").then((r) => r.json()).then(showWorkspace).catch(() => {});

document.addEventListener("workspace-changed", refreshWorkspace);  // «Parte hecha» o el borrador han escrito documentos
$("openFolder").onclick = openFolder;
$("closeFolder").onclick = closeFolder;
$("filter").oninput = renderFiles;
$("genMap").onclick = generateMap;
$("arrowTest").onclick = proposeArrowTest;
$("viewMap").onclick = viewMap;
$("stepDone").onclick = completeStep;
$("check").onclick = predictBeforeCheck;
$("debugNext").onclick = () => showDebug(state.debugStep + 1);
$("debugEnd").onclick = () => showDebug(null);
