// Funcionalidades y reestructuraciones, cada una en su archivo de cambios/ (app/work.py). Encima del chat, una barra
// para elegir o crear el cambio, abrir el formulario de la parte actual (forms.js) e integrarlo en DISEÑO.md.
import { $, el } from "./dom.js";
import { call, openForms } from "./forms.js";
import { bubble } from "./messages.js";

const WORK_CYCLES = { funcionalidad: "funcionalidad", reestructurar: "reestructuración" };
const NEW = "";  // la opción «Nueva…» del selector
const chosen = {};  // tipo → el último cambio elegido de ese tipo
let items = [], shownKey = "";

const chosenItem = () => items.find((i) => i.slug === $("work").value);

async function refreshWork() {
  const kind = $("cycle").value;
  $("workBar").hidden = !(kind in WORK_CYCLES);
  if ($("workBar").hidden) return;
  try { items = (await call("GET", "/work")).items; } catch { items = []; }
  const mine = items.filter((i) => i.kind === kind);
  const keep = chosen[kind] ?? (mine.find((i) => i.status === "en curso") || {}).slug ?? NEW;
  const key = kind + JSON.stringify(mine);
  if (key === shownKey) return;  // se refresca cada pocos segundos: sin cambios, no se rehace la lista
  shownKey = key;
  $("work").replaceChildren(...mine.map((i) => el("option", { value: i.slug,
    textContent: i.name + (i.status === "integrado" ? " (integrado)" : "") })),
    el("option", { value: NEW, textContent: `Nueva ${WORK_CYCLES[kind]}…` }));
  $("work").value = mine.some((i) => i.slug === keep) ? keep : NEW;
  showChosen();
}

function showChosen() {
  const item = chosenItem();
  chosen[$("cycle").value] = item ? item.slug : NEW;
  $("workNew").hidden = !!item;
  $("workForm").hidden = !item || item.status === "integrado";
  $("workIntegrate").hidden = !item || item.current !== null || item.status === "integrado";
  if (!item) { $("workText").textContent = "Ponle un nombre: se guardará en su propio archivo de cambios/."; return; }
  const part = item.parts.find((p) => p.key === item.current);
  $("workText").textContent = item.status === "integrado" ? "Integrado en DISEÑO.md: sus pasos están en el plan."
    : part ? `Parte ${item.number} de ${item.total}: ${part.heading}.` : "Todas las partes hechas: revisa el conjunto e intégralo.";
}

// Cómo carga, previsualiza y guarda el panel de formularios las partes de este cambio
function source(slug) {
  return {
    load: (part) => call("GET", `/work/${slug}` + (part ? "?part=" + part : "")),
    preview: (part, answers) => call("POST", `/work/${slug}/preview`, { part, answers }),
    save: (part, answers) => call("POST", `/work/${slug}/save`, { part, answers }),
    undo: () => call("POST", "/work/undo"),
    saved: refreshWork,
    allDone: "Todas las partes están hechas: revisa el conjunto y pulsa «Integrar en DISEÑO.md».",
  };
}

async function openForm() {
  const item = chosenItem();
  if (!item) return;
  const problem = await openForms(source(item.slug));
  if (problem) $("workText").textContent = problem;
}

async function createWork() {
  const name = $("workName").value.trim();
  if (!name) { $("workName").focus(); return; }
  try {
    const item = await call("POST", "/work", { name, kind: $("cycle").value });
    chosen[item.kind] = item.slug;
    $("workName").value = "";
    await refreshWork();
    document.dispatchEvent(new Event("workspace-changed"));
    openForm();
  } catch (err) {
    $("workText").textContent = err.message;
  }
}

async function integrateWork() {
  const item = chosenItem();
  if (!item) return;
  try {
    await call("POST", `/work/${item.slug}/integrate`);
    bubble("assistant", `Integrado «${item.name}» en \`DISEÑO.md\`: las fichas, los contratos y los pasos están ya en el proyecto, `
      + `y queda una línea en «Historial de cambios». Para programarlo, elige «Paso del plan».`);
    document.dispatchEvent(new Event("workspace-changed"));  // el plan tiene pasos nuevos
    refreshWork();
  } catch (err) {
    bubble("assistant", err.message);
  }
}

$("cycle").addEventListener("change", refreshWork);
document.addEventListener("cycle-changed", refreshWork);
document.addEventListener("workspace-changed", refreshWork);
$("work").addEventListener("change", showChosen);
$("workCreate").onclick = createWork;
$("workName").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); createWork(); } });
$("workForm").onclick = openForm;
$("workIntegrate").onclick = integrateWork;
