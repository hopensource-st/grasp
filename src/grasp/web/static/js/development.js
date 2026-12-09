// «Desarrollo nuevo»: el selector junto al modo y la barra con la parte en que estás, «Parte hecha» y, si lo
// acordado está en el borrador de la conversación y hay carpeta abierta, «Guardar en esta carpeta».
import { $, api } from "./dom.js";
import { call, openForms } from "./forms.js";
import { bubble } from "./messages.js";
import { state } from "./state.js";

const WITH_PLAN = ["paso", "funcionalidad", "reestructurar", "arreglo", "cambio", "suelta"];
const WITHOUT_PLAN = ["suelta", "nuevo"];
let shownWithPlan = null;  // qué opciones se enseñan ahora: al cambiar, se elige la de por defecto

// Sin plan: «Pregunta suelta» por defecto, salvo que la carpeta ya tenga documentos del proceso a medias
export function setCycleOptions(hasPlan, hasDocuments = false) {
  const allowed = hasPlan ? WITH_PLAN : WITHOUT_PLAN;
  for (const option of $("cycle").options) option.hidden = !allowed.includes(option.value);
  if (shownWithPlan !== hasPlan || !allowed.includes($("cycle").value)) {
    $("cycle").value = hasPlan ? "paso" : hasDocuments ? "nuevo" : "suelta";
  }
  shownWithPlan = hasPlan;
  refreshDevelopment();
  document.dispatchEvent(new Event("cycle-changed"));  // la barra del cambio (work.js) se pone al día
}

export async function refreshDevelopment() {
  const query = state.currentId === null ? "" : "?conversation=" + state.currentId;
  let status;
  try { status = await (await api("GET", "/process" + query)).json(); } catch { return; }
  if (!status.has_plan && status.draft && $("cycle").value === "suelta") $("cycle").value = "nuevo";  // conversación con borrador
  const show = $("cycle").value === "nuevo" && status.part !== null;
  $("devBar").hidden = !show;
  if (!show) return;
  const p = status.part;
  const inside = p.label !== String(p.number);  // dentro de la inmersión: «parte 7.2 de 9: Relaciones»
  $("devText").textContent = `Desarrollo nuevo, parte ${p.label} de 9: ${inside ? p.heading : p.name}.` +
    (status.draft && !status.can_save ? " Se guarda en el borrador de esta conversación: abre una carpeta para pasarlo a sus documentos." : "");
  $("partDone").title = `Guarda la sección «${p.heading}» de la última respuesta del tutor en ${status.draft || state.currentId === null ? "el borrador" : p.document} y pasa a la parte siguiente`;
  $("partDone").disabled = state.currentId === null;
  $("saveDraft").hidden = !status.can_save;
}

async function partDone() {
  const resp = await fetch("/conversations/" + state.currentId + "/part-done", { method: "POST" });
  const data = await resp.json();
  if (!resp.ok) { bubble("assistant", data.detail); return; }
  const next = data.part ? ` Seguimos con la parte ${data.part.number}: ${data.part.name}. Escribe lo que pienses de ella y el tutor te guía.` : " El plan está hecho: ya puedes seguirlo paso a paso.";
  bubble("assistant", `Guardada la sección «${data.saved}» en ${data.where === "borrador" ? "el borrador de esta conversación" : "`" + data.where + "`"}.` + next
    + (data.warning ? "\n\n" + data.warning : ""));  // restos de la plantilla, si los hay
  document.dispatchEvent(new Event("workspace-changed"));  // con carpeta, los documentos han cambiado
  refreshDevelopment();
}

async function saveDraft() {
  const resp = await fetch("/conversations/" + state.currentId + "/draft/save", { method: "POST" });
  const data = await resp.json();
  if (!resp.ok) { bubble("assistant", data.detail); return; }
  bubble("assistant", "Borrador guardado en la carpeta: " + data.saved.map((d) => "`" + d + "`").join(" y ") + ". Desde ahora se sigue desde esos documentos.");
  document.dispatchEvent(new Event("workspace-changed"));
  refreshDevelopment();
}

// Cómo carga, previsualiza y guarda el panel de formularios (forms.js) las partes del proceso: con carpeta, en
// REQUISITOS.md y DISEÑO.md; sin carpeta, en el borrador de la conversación (app/new_development.py)
function partSource() {
  const query = () => (state.currentId === null ? "" : "?conversation=" + state.currentId);
  return {
    load: (part) => call("GET", "/process/form" + query() + (part ? (query() ? "&" : "?") + "part=" + part : "")),
    preview: (part, answers) => call("POST", "/process/form/preview" + query(), { part, answers }),
    save: async (part, answers) => {
      if (state.currentId === null) state.currentId = (await (await api("POST", "/conversations")).json()).id;  // el borrador vive en una conversación
      return call("POST", "/process/form/save" + query(), { part, answers });
    },
    undo: () => call("POST", "/process/form/undo"),
    saved: refreshDevelopment,
    allDone: "Todas las partes están hechas: el plan está en DISEÑO.md y ya puedes seguirlo paso a paso.",
  };
}

async function partForm() {
  const problem = await openForms(partSource());
  if (problem) bubble("assistant", problem);
}

$("cycle").addEventListener("change", refreshDevelopment);
$("partForm").onclick = partForm;
$("partDone").onclick = partDone;
$("saveDraft").onclick = saveDraft;
