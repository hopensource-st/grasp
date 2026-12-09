// El panel de formularios, como la calculadora de escala: a la izquierda, «Para qué sirve» y los campos con su ayuda;
// a la derecha, cómo queda la sección y los avisos, al momento y sin IA (el servidor monta la sección: logic/part_forms.py).
// Lo usan las partes de «Desarrollo nuevo» (development.js) y las de cada cambio de cambios/ (work.js): cada uno le da
// su «fuente», con cómo cargar, previsualizar, guardar y deshacer.
import { $, el } from "./dom.js";
import { ask } from "./chat.js";
import { drawDiagrams, render } from "./render.js";

const SKIP = "_no_hace_falta";
let source = null, data = null, timer = null, preview = () => {};

export async function call(method, url, body) {
  const resp = await fetch(url, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body) });
  const json = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(json.detail || "No se ha podido hacer.");
  return json;
}

const hideAnswers = (md) => (md || "").replace(/<!-- grasp-formulario:[\s\S]*?-->/g, "");

// source: { load(part), preview(part, answers), save(part, answers), undo(), saved() }
// Abre el panel en una parte (la actual si es null). Devuelve el error, si no se ha podido abrir.
export async function openForms(newSource, part = null, note = "") {
  source = newSource;
  try {
    data = await source.load(part);
  } catch (err) {
    return err.message;
  }
  $("formPanel").hidden = false;
  showForm(note);
  return null;
}

function closeForms() { $("formPanel").hidden = true; data = null; }

function partTabs() {
  $("formTitle").textContent = data.name;
  $("formParts").replaceChildren(...data.parts.map((p, i) => el("button", {
    type: "button", textContent: `${p.number ?? i + 1}. ${p.heading}`,
    className: "ghost " + (p.key === data.form.part ? "active " : "") + (p.skipped ? "skipped" : p.done ? "done" : "pending"),
    title: p.skipped ? "No hace falta (con su motivo)" : p.done ? "Hecha: pulsa para revisarla" : "Aún sin hacer",
    onclick: () => openForms(source, p.key) })));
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
  return el("label", { className: "field" }, el("span", { textContent: f.label + (f.note ?? (f.required ? "" : " (opcional)")) }),
    control, f.help ? el("small", { textContent: f.help }) : null);
}

function groupBox(g, rows) {
  const list = el("div");
  const number = () => list.querySelectorAll(".row-head span").forEach((s, i) => { s.textContent = g.item ? `${g.item} ${i + 1}` : `${g.label}: ${i + 1}`; });
  const addRow = (values = {}) => {
    const row = el("div", { className: "row" });
    row.append(el("div", { className: "row-head" }, el("span"),
      el("button", { type: "button", className: "ghost", textContent: "Quitar", onclick: () => { row.remove(); number(); preview(); } })),
      ...g.fields.map((f) => fieldBox(f, values[f.key])));
    list.append(row);
    number();
  };
  (rows && rows.length ? rows : [{}]).forEach(addRow);
  const box = el("fieldset", { className: "group" }, el("legend", { textContent: g.label }),
    el("small", { textContent: g.help }), list,
    el("button", { type: "button", className: "ghost add", textContent: g.add, onclick: () => { addRow(); preview(); } }));
  box.dataset.group = g.key;
  return box;
}

// Lo escrito en el formulario, con la misma forma que espera el servidor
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

function showForm(note = "") {
  partTabs();
  const f = data.form;
  const answers = Object.keys(data.answers || {}).length ? data.answers : (f.initial || {});  // p. ej. las preguntas guía
  const form = el("form", { className: "design-form" });
  const itemsBox = el("div", { className: "items" },
    ...f.items.map((item) => item.group ? groupBox(item, answers[item.key]) : fieldBox(item, answers[item.key])));
  if (f.skippable) {  // la casilla va antes que los campos: es lo primero que conviene decidir
    const skip = el("input", { type: "checkbox", checked: SKIP in answers });
    const reason = fieldBox({ key: "_reason", label: "Por qué no hace falta", help: f.skip_help, required: true }, answers[SKIP]);
    reason.classList.add("skip-reason");
    const toggle = () => { itemsBox.hidden = skip.checked; reason.hidden = !skip.checked; };
    skip.onchange = () => { toggle(); preview(); };
    form.append(el("label", { className: "skip" }, skip, el("span", { textContent: "No hace falta" })), reason);
    toggle();
  }
  form.append(itemsBox);
  const error = el("p", { className: "form-error" });
  const saveButton = el("button", { type: "submit", textContent: "Guardar", title: `Escribe la sección «${f.heading}» en ${data.path}` });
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
        const result = await source.preview(f.part, collect(form));
        error.textContent = "";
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
      const saved = await source.save(f.part, collect(form));
      document.dispatchEvent(new Event("workspace-changed"));
      await source.saved();
      if (review) {
        closeForms();
        ask(`He rellenado la parte «${f.heading}». Revísala.`, "tutor");
        return;
      }
      const next = saved.parts.find((p) => p.key === saved.current);
      const all = saved.parts.every((p) => p.done);
      if (next && next.key !== f.part && !next.done) {
        await openForms(source, next.key, `Guardada «${f.heading}». Sigue con «${next.heading}».`);
      } else {
        data = saved;
        showForm(`Guardada «${f.heading}».` + (all && source.allDone ? " " + source.allDone : ""));
      }
    } catch (err) {
      error.textContent = err.message;
    }
  };
  form.addEventListener("submit", (e) => { e.preventDefault(); save(false); });
  reviewButton.onclick = () => save(true);
  undoButton.onclick = async () => {
    try {
      await source.undo();
      document.dispatchEvent(new Event("workspace-changed"));
      await source.saved();
      openForms(source, f.part);
    } catch (err) { error.textContent = err.message; }
  };

  const purpose = el("div", { className: "purpose" });
  purpose.innerHTML = render(f.purpose);
  const current = el("div");
  current.innerHTML = `<h3>Lo que pone ahora ${data.path}</h3>` + render(data.section ? `## ${f.heading}\n\n` + hideAnswers(data.section)
    : "*Aún no está escrita.*");
  $("formBody").replaceChildren(
    note ? el("p", { className: "saved-note", textContent: note }) : "",
    purpose,
    el("div", { className: "design-edit" },
      el("div", {}, el("h3", { textContent: f.heading }), form),
      el("div", { className: "design-preview" }, el("h3", { textContent: "Cómo queda" }), missingList, hintsList, shown)),
    el("hr"), current);
  drawDiagrams(current);
  $("formBody").scrollTop = 0;
  preview();
}

$("formClose").onclick = closeForms;
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("formPanel").hidden) closeForms(); });
