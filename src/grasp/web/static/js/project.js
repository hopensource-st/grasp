// La carpeta del proyecto: archivos, mapa de arquitectura, plan de pasos y «Comprobar».
import { ask } from "./chat.js";
import { $, api, send } from "./dom.js";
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
  $("cycle").hidden = !plan;  // con plan, la persona elige: seguir el paso, funcionalidad nueva o cambio pequeño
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

async function completeStep() {
  const resp = await fetch("/workspace/plan/step-done", { method: "POST" });
  const data = await resp.json();
  if (!resp.ok) { bubble("assistant", data.detail); return; }
  await refreshWorkspace();  // el plan ha cambiado: la barra pasa al siguiente paso
}

// «Comprobar»: pasa los tests; si fallan, el fallo va al chat y el tutor enseña a depurarlo (no lo arregla)
const CHECK_MESSAGES = {
  verde: "Todos los tests pasan. Si el paso está terminado, pulsa «Paso hecho».",
  sin_tests: "No he encontrado tests. Escribe un test por cada criterio del paso en archivos `test_*.py` (con funciones `test_...`).",
  sin_pytest: "Falta pytest en el Python del proyecto. Instálalo en la terminal de tu editor con `pip install pytest` y vuelve a pulsar «Comprobar».",
  sin_python: "No encuentro Python para ejecutar los tests. Crea un entorno virtual en el proyecto (`python -m venv .venv`) o instala Python.",
};
async function runChecks() {
  if (send.disabled) return;
  $("check").disabled = true;
  const out = bubble("assistant", "Ejecutando los tests…");
  try {
    const resp = await fetch("/workspace/check", { method: "POST" });
    const data = await resp.json();
    if (!resp.ok) { out.textContent = data.detail; return; }
    if (data.status !== "rojo") {
      out.innerHTML = render(data.status ? CHECK_MESSAGES[data.status] : "Por ahora «Comprobar» solo sabe ejecutar tests de Python (pytest).");
      return;
    }
    out.remove();
    ask("He pulsado «Comprobar» y fallan los tests. Ayúdame a entender por qué, sin darme el arreglo:\n\n```\n" + data.output + "\n```", "tutor");
  } catch (err) {
    out.textContent = "No se pudo contactar con el servidor (" + err.message + ").";
  } finally {
    $("check").disabled = false;
  }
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

$("openFolder").onclick = openFolder;
$("closeFolder").onclick = closeFolder;
$("filter").oninput = renderFiles;
$("genMap").onclick = generateMap;
$("arrowTest").onclick = proposeArrowTest;
$("viewMap").onclick = viewMap;
$("stepDone").onclick = completeStep;
$("check").onclick = runChecks;
