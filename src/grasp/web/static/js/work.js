// Funcionalidades y reestructuraciones, cada una en su archivo de cambios/ (app/work.py). Encima del chat, una barra
// para elegir o crear el cambio; el botón «Formulario» abre la parte actual como la calculadora de escala: a la
// izquierda, «Para qué sirve» y los campos con su ayuda; a la derecha, cómo queda la sección y los avisos, al momento
// y sin IA. Al guardar se escribe la sección; «Guardar y pedir revisión» pide además al tutor que la revise.
import { $, el } from "./dom.js";
import { ask } from "./chat.js";
import { bubble } from "./messages.js";
import { drawDiagrams, render } from "./render.js";

const WORK_CYCLES = { funcionalidad: "funcionalidad", reestructurar: "reestructuración" };
const SKIP = "_no_hace_falta";
const NEW = "";  // la opción «Nuevo…» del selector
const chosen = {};  // tipo → el último cambio elegido de ese tipo
let items = [], data = null, timer = null, shownKey = "";

async function call(method, url, body) {
  const resp = await fetch(url, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body) });
  const json = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(json.detail || "No se ha podido hacer.");
  return json;
}

const hideAnswers = (md) => (md || "").replace(/<!-- grasp-formulario:[\s\S]*?-->/g, "");
const chosenItem = () => items.find((i) => i.slug === $("work").value);

// --- la barra encima del chat ---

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
  showSelected();
}

function showSelected() {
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

// --- el panel del formulario ---

async function openForm(part = null, note = "") {
  const item = chosenItem();
  if (!item) return;
  try {
    data = await call("GET", `/work/${item.slug}` + (part ? "?part=" + part : ""));
  } catch (err) {
    $("workText").textContent = err.message;
    return;
  }
  $("workPanel").hidden = false;
  showForm(note);
}

function closeForm() { $("workPanel").hidden = true; data = null; }

function partTabs() {
  $("workTitle").textContent = data.name;
  $("workParts").replaceChildren(...data.parts.map((p, i) => el("button", {
    type: "button", textContent: `${i + 1}. ${p.heading}`,
    className: "ghost " + (p.key === data.form.part ? "active " : "") + (p.skipped ? "skipped" : p.done ? "done" : "pending"),
    title: p.skipped ? "No hace falta (con su motivo)" : p.done ? "Hecha: pulsa para revisarla" : "Aún sin hacer",
    onclick: () => openForm(p.key) })));
}

function input(f, value) {
  if (f.kind === "opcion") {
    const select = el("select", {}, ...f.options.map((o) => el("option", { value: o, textContent: o })));
    select.value = value || f.options[0];
    return select;
  }
  return f.kind === "area" ? el("textarea", { rows: 3, value: value || "" }) : el("input", { value: value || "" });
}

function fieldBox(f, value) {
  const control = input(f, value);
  control.dataset.key = f.key;
  return el("label", { className: "field" }, el("span", { textContent: f.label + (f.required ? "" : " (opcional)") }),
    control, f.help ? el("small", { textContent: f.help }) : null);
}

function groupBox(g, rows) {
  const list = el("div");
  const addRow = (values = {}) => {
    const row = el("div", { className: "row" });
    row.append(el("div", { className: "row-head" }, el("span"),
      el("button", { type: "button", className: "ghost", textContent: "Quitar", onclick: () => { row.remove(); number(); preview(); } })),
      ...g.fields.map((f) => fieldBox(f, values[f.key])));
    list.append(row);
    number();
  };
  const number = () => list.querySelectorAll(".row-head span").forEach((s, i) => { s.textContent = `${g.label}: ${i + 1}`; });
  (rows && rows.length ? rows : [{}]).forEach(addRow);
  const box = el("fieldset", { className: "group" }, el("legend", { textContent: g.label }),
    el("small", { textContent: g.help }), list,
    el("button", { type: "button", className: "ghost add", textContent: g.add, onclick: () => { addRow(); preview(); } }));
  box.dataset.group = g.key;
  return box;
}

// Lo escrito en el formulario, con la misma forma que espera el servidor (logic/part_forms.py)
function collect(form) {
  if (form.querySelector(".skip input")?.checked) return { [SKIP]: form.querySelector(".skip-reason input").value };
  const answers = {};
  for (const node of form.querySelector(".items").children) {
    if (node.dataset.group) {
      answers[node.dataset.group] = [...node.querySelectorAll(".row")].map((row) =>
        Object.fromEntries([...row.querySelectorAll("[data-key]")].map((c) => [c.dataset.key, c.value])));
    } else {
      const control = node.querySelector("[data-key]");
      if (control) answers[control.dataset.key] = control.value;
    }
  }
  return answers;
}

let preview = () => {};

function showForm(note = "") {
  partTabs();
  const f = data.form, answers = data.answers || {};
  const form = el("form", { className: "design-form" });
  const itemsBox = el("div", { className: "items", style: "display:grid; gap:12px" },
    ...f.items.map((item) => item.group ? groupBox(item, answers[item.key]) : fieldBox(item, answers[item.key])));
  if (f.skippable) {
    const skip = el("input", { type: "checkbox", checked: SKIP in answers });
    const reason = fieldBox({ key: "_reason", label: "Por qué no hace falta", help: f.skip_help, required: true }, answers[SKIP]);
    reason.classList.add("skip-reason");
    const toggle = () => { itemsBox.hidden = skip.checked; reason.hidden = !skip.checked; };
    skip.onchange = () => { toggle(); preview(); };
    form.append(el("label", { className: "skip" }, skip, el("span", { textContent: "Este cambio no lo necesita" })), reason);
    toggle();
  }
  form.append(itemsBox);  // la casilla de saltar va antes: es lo primero que conviene decidir
  const error = el("p", { className: "form-error" });
  const saveButton = el("button", { type: "submit", textContent: "Guardar", title: `Escribe la sección «${f.heading}» en ${data.path}. Se puede deshacer` });
  const reviewButton = el("button", { type: "button", className: "ghost", textContent: "Guardar y pedir revisión",
    title: "Guarda y pide al tutor que revise lo que has escrito: qué está bien, qué falta y por qué" });
  const undoButton = el("button", { type: "button", className: "ghost", textContent: "Deshacer", disabled: !data.can_undo,
    title: "Deshace el último guardado" });
  form.append(error, el("div", { className: "form-buttons" }, saveButton, reviewButton, undoButton));

  const shown = el("div", { className: "work-preview" });
  const missingList = el("ul", { className: "missing" }), hintsList = el("ul", { className: "hints" });
  preview = () => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      try {
        const result = await call("POST", `/work/${data.slug}/preview`, { part: f.part, answers: collect(form) });
        missingList.replaceChildren(...result.missing.map((m) => el("li", { textContent: m })));
        hintsList.replaceChildren(...result.hints.map((h) => el("li", { textContent: h })));
        shown.innerHTML = render(result.markdown);
        drawDiagrams(shown);
      } catch (err) {
        error.textContent = err.message;
      }
    }, 250);
  };
  form.addEventListener("input", preview);

  const save = async (review) => {
    error.textContent = "";
    try {
      const saved = await call("POST", `/work/${data.slug}/save`, { part: f.part, answers: collect(form) });
      document.dispatchEvent(new Event("workspace-changed"));
      await refreshWork();
      if (review) {
        closeForm();
        ask(`He rellenado la parte «${f.heading}» de «${saved.name}». Revísala.`, "tutor");
        return;
      }
      const next = saved.parts.find((p) => p.key === saved.current);
      if (next && next.key !== f.part) {
        await openForm(next.key, `Guardada «${f.heading}». Sigue con «${next.heading}».`);
      } else {
        data = saved;
        showForm(`Guardada «${f.heading}».` + (next ? "" : " Todas las partes están hechas: revisa el conjunto y pulsa «Integrar en DISEÑO.md»."));
      }
    } catch (err) {
      error.textContent = err.message;
    }
  };
  form.addEventListener("submit", (e) => { e.preventDefault(); save(false); });
  reviewButton.onclick = () => save(true);
  undoButton.onclick = async () => {
    try {
      await call("POST", "/work/undo");
      document.dispatchEvent(new Event("workspace-changed"));
      await refreshWork();
      openForm(f.part);
    } catch (err) { error.textContent = err.message; }
  };

  const purpose = el("div", { className: "purpose" });
  purpose.innerHTML = render(f.purpose);
  const current = el("div");
  current.innerHTML = `<h3>Lo que pone ahora ${data.path}</h3>` + render(data.section ? `## ${f.heading}\n\n` + hideAnswers(data.section)
    : "*Aún no está escrita.*");
  $("workBody").replaceChildren(
    note ? el("p", { className: "saved-note", textContent: note }) : "",
    purpose,
    el("div", { className: "design-edit" },
      el("div", {}, el("h3", { textContent: f.heading }), form),
      el("div", { className: "design-preview" }, el("h3", { textContent: "Cómo queda" }), missingList, hintsList, shown)),
    el("hr"), current);
  drawDiagrams(current);
  $("workBody").scrollTop = 0;
  preview();
}

$("cycle").addEventListener("change", refreshWork);
document.addEventListener("cycle-changed", refreshWork);
document.addEventListener("workspace-changed", refreshWork);
$("work").addEventListener("change", showSelected);
$("workCreate").onclick = createWork;
$("workName").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); createWork(); } });
$("workForm").onclick = () => openForm();
$("workIntegrate").onclick = integrateWork;
$("workClose").onclick = closeForm;
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("workPanel").hidden) closeForm(); });
