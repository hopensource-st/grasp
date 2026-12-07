// «Ver diseño» y el editor de diseño: un panel con una pestaña por vista (fichas, clases, secuencia...), cada una con
// su «cómo se lee», y formularios para cambiar fichas y relaciones. Mientras se rellena un formulario, el diagrama de
// clases se redibuja al lado sin guardar nada. El servidor dibuja y comprueba (app/design.py); aquí solo se enseña.
import { $ } from "./dom.js";
import { drawDiagrams, render } from "./render.js";

const ROLES = {
  dominio: "Los conceptos del problema y sus reglas. No depende de nada: ni de la pantalla ni del disco.",
  lógica: "Decide: calcula y elige a partir del dominio, sin tocar el disco ni la red.",
  coordinación: "Une las piezas para cumplir un caso de uso: pide a la lógica, guarda con los efectos.",
  frontera: "Habla con la persona o con otros sistemas: pantallas, rutas, mensajes.",
  efectos: "Toca el mundo de fuera: disco, red, base de datos.",
};
const KINDS = {
  usa: "A necesita a B para hacer su trabajo. Si B cambia, A puede romperse.",
  tiene: "B forma parte de A, pero puede existir sin A (una agenda tiene etiquetas que otras también usan).",
  contiene: "B no existe sin A: si se borra A, se borra B (una agenda contiene sus contactos).",
  "hereda de": "A es un tipo de B: lo que vale para B vale para A.",
  implementa: "A cumple el contrato (la interfaz) B: se puede usar A donde se espera B.",
};

let data = null, current = "fichas", editing = false, timer = null;

const plain = (s) => (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
const roleOf = (card) => plain(card?.role).split(/\W+/)[0] || "";
const findCard = (name) => data.cards.find((c) => plain(c.name) === plain(name));

async function call(method, url, body) {
  const resp = await fetch(url, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body) });
  const json = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(json.detail || "No se ha podido hacer.");
  return json;
}

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((c) => c != null));
  return node;
}

// --- las vistas ---

function showView(key) {
  current = key;
  editing = false;
  const view = data.views.find((v) => v.key === key) || data.views[0];
  for (const tab of $("designTabs").children) {
    const on = tab.dataset.key === view.key;
    tab.setAttribute("aria-selected", on);
    tab.classList.toggle("active", on);
  }
  const body = $("designBody");
  body.innerHTML = render(view.body || "*" + view.empty + "*") + '<hr><div class="how"></div>';
  body.querySelector(".how").innerHTML = render(view.how);
  if (view.accepted.length) body.prepend(acceptedList(view.accepted));
  if (view.checks.length) body.prepend(checksList(view.checks));
  body.scrollTop = 0;
  if (view.key === "fichas") {  // un botón «Editar» en cada ficha (salen en el mismo orden que data.cards)
    body.querySelectorAll("h3").forEach((h, i) => {
      const card = data.cards[i];
      if (card) h.append(el("button", { type: "button", className: "ghost edit", textContent: "Editar", onclick: () => cardForm(card) }));
    });
  }
  if (view.key === "escala") scaleCalculator(body, view);
  if (view.key === "decisiones") decisionsView(body, view);
  drawDiagrams(body).then(() => clickableClasses(body));
}

// --- la calculadora de escala: datos a la izquierda, cifras con su cuenta a la derecha ---

const scaleInput = { users: 1000, actions: 20, reads: 80, size: 1, unit: 1000, years: 5, peak: 10 };
const SCALE_FIELDS = [
  ["users", "Usuarios activos al día", "Los que usan la aplicación un día normal, no todos los registrados."],
  ["actions", "Acciones de cada uno al día", "Cada vez que pide o guarda algo: abrir una lista, buscar, añadir."],
  ["reads", "Lecturas (%)", "Qué parte de las acciones solo consultan. En casi todas las aplicaciones, la mayoría."],
  ["size", "Lo que ocupa cada dato guardado", "Una ficha de texto, unos pocos KB; una foto, unos MB."],
  ["years", "Años que se guardan los datos", ""],
  ["peak", "Pico (veces la media)", "El momento de más uso. Si no lo sabes, 10."],
];

function scaleCalculator(body, view) {
  const form = el("form", { className: "design-form" });
  const results = el("div", { className: "scale-results" });
  for (const [key, label, help] of SCALE_FIELDS) {
    const input = el("input", { type: "number", min: 0, step: "any", value: scaleInput[key], name: key });
    if (key === "size") {
      const unit = el("select", { name: "unit" }, ...[["bytes", 1], ["KB", 1000], ["MB", 1e6], ["GB", 1e9]].map(([t, v]) => el("option", { value: v, textContent: t })));
      unit.value = scaleInput.unit;
      form.append(el("label", { className: "field" }, el("span", { textContent: label }), el("div", { className: "size" }, input, unit), el("small", { textContent: help })));
    } else form.append(field(label, input, help));
  }
  form.append(el("p", { className: "form-error" }), el("div", { className: "form-buttons" },
    el("button", { type: "submit", textContent: "Guardar en REQUISITOS.md", title: "Escribe o sustituye la sección «## Escala». Se puede deshacer" })));
  const load = () => {
    for (const input of form.querySelectorAll("input, select")) scaleInput[input.name] = Number(input.value);
    const { users, actions, reads, size, unit, years, peak } = scaleInput;
    return { users, actions, reads, item_bytes: size * unit, years, peak };
  };
  const calculate = async () => {
    try {
      const { estimate } = await call("POST", "/design/scale", load());
      form.querySelector(".form-error").textContent = "";
      results.replaceChildren(
        el("table", {}, ...estimate.figures.map((f) => el("tr", {}, el("th", { textContent: f.label }),
          el("td", {}, el("strong", { textContent: f.value }), el("small", { textContent: f.how }))))),
        el("ul", { className: "meaning" }, ...estimate.meaning.map((m) => el("li", { textContent: m }))));
    } catch (err) {
      form.querySelector(".form-error").textContent = err.message;
    }
  };
  form.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(calculate, 250); });
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      showData(await call("POST", "/design/scale", { ...load(), save: true }));
      showView("escala");
    } catch (err) {
      form.querySelector(".form-error").textContent = err.message;
    }
  });
  const saved = el("div");
  saved.innerHTML = '<h3>Lo que pone ahora REQUISITOS.md</h3>' + render(view.body || "*" + view.empty + "*");
  body.replaceChildren(el("div", { className: "design-edit" },
    el("div", {}, el("h3", { textContent: "Calculadora de escala" }), form), el("div", {}, el("h3", { textContent: "Las cuentas" }), results)),
    el("hr"), saved, el("div", { className: "how" }));
  body.querySelector(".how").innerHTML = render(view.how);
  calculate();
}

// Los avisos del diseño o de los datos (logic/design_checks.py): qué pasa, y al desplegar, por qué y cómo arreglarlo
function checksList(checks, title = "Para revisar") {
  return el("details", { className: "checks-list", open: checks.length <= 3 },
    el("summary", { textContent: `${title} (${checks.length})` }),
    el("ul", {}, ...checks.map((c) => el("li", {}, el("strong", { innerHTML: inlineCode(c.what) }),
      el("span", { innerHTML: " Por qué importa: " + inlineCode(c.why) }),
      el("span", { className: "fix", innerHTML: " Cómo se suele arreglar: " + inlineCode(c.fix) }),
      acceptControl(c)))));
}

// Aceptar un aviso: se escribe como decisión («Aviso aceptado») con su motivo, y deja de salir
function acceptControl(check) {
  const box = el("div", { className: "accept" });
  const open = el("button", { type: "button", className: "ghost", textContent: "Aceptar con un motivo",
    title: "Si en este caso la regla no aplica, di por qué: se guarda en las decisiones y el aviso deja de salir" });
  open.onclick = () => {
    const reason = el("input", { placeholder: "Por qué aquí no aplica (p. ej.: leer y escribir son el mismo trabajo)" });
    const error = el("small", { className: "form-error" });
    const save = el("button", { type: "button", textContent: "Guardar", onclick: async () => {
      if (!reason.value.trim()) { error.textContent = "Escribe el motivo: es lo que convierte la excepción en una decisión."; return; }
      try {
        showData(await call("POST", "/design/elements", { type: "decision", title: "Aviso aceptado", text: check.what, reason: reason.value }));
        showView(current);
      } catch (err) { error.textContent = err.message; }
    } });
    box.replaceChildren(reason, save, error);
    reason.focus();
  };
  box.append(open);
  return box;
}

// Los avisos aceptados: plegados, con su motivo y la opción de volver a avisar
function acceptedList(checks) {
  const reasons = Object.fromEntries(data.decisions.filter((d) => d.accepted).map((d) => [plain(d.text), d.reason]));
  return el("details", { className: "checks-list accepted" },
    el("summary", { textContent: `Aceptados con un motivo (${checks.length})` }),
    el("ul", {}, ...checks.map((c) => el("li", {}, el("strong", { innerHTML: inlineCode(c.what) }),
      el("span", { textContent: " Motivo: " + (reasons[plain(c.what)] || "") }),
      el("div", { className: "accept" }, el("button", { type: "button", className: "ghost", textContent: "Volver a avisar",
        onclick: async () => {
          showData(await call("POST", "/design/elements", { type: "decision", title: "Aviso aceptado", text: c.what, remove: true }));
          showView(current);
        } }))))));
}

// --- las decisiones del proyecto ---

function decisionsView(body, view) {
  const list = el("ul", { className: "decisions" }, ...data.decisions.filter((d) => !d.accepted).map((d) => el("li", {},
    // el título ya puede acabar en «;» o «:» (escrito a mano): entonces no se añaden los dos puntos
    el("strong", { innerHTML: d.title ? inlineCode(d.title) + (/[;:.]$/.test(d.title) ? " " : ": ") : "" }),
    el("span", { innerHTML: inlineCode(d.text) }),
    d.reason ? el("div", { className: "muted", innerHTML: "Motivo: " + inlineCode(d.reason) }) : null,
    d.cost ? el("div", { className: "muted", innerHTML: "Cuesta: " + inlineCode(d.cost) }) : null,
    el("button", { type: "button", className: "ghost edit", textContent: "Editar", onclick: () => decisionForm(d) }))));
  const accepted = data.decisions.filter((d) => d.accepted);
  const how = el("div", { className: "how" });
  how.innerHTML = render(view.how);
  body.replaceChildren(
    el("div", { className: "form-buttons" }, el("button", { type: "button", textContent: "Nueva decisión", onclick: () => decisionForm(null) })),
    list.children.length ? list : el("p", { innerHTML: render("*" + view.empty + "*") }),
    accepted.length ? el("p", { className: "muted", textContent: `Además, ${accepted.length} aviso(s) aceptado(s) con su motivo: salen plegados en su vista.` }) : null,
    el("hr"), how);
}

function decisionForm(decision) {
  const form = el("form", { className: "design-form" });
  const title = el("input", { value: decision?.title || "", required: true, placeholder: "SQLite y no un servidor" });
  const text = el("textarea", { value: decision?.text || "", rows: 2, required: true, placeholder: "una sola persona en su ordenador." });
  const reason = el("textarea", { value: decision?.reason || "", rows: 2, placeholder: "no hay que instalar nada." });
  const cost = el("textarea", { value: decision?.cost || "", rows: 2, placeholder: "si un día la usan varias personas a la vez, habrá que cambiar de base de datos." });
  form.append(
    field("Título", title, "De qué trata, en pocas palabras."),
    field("Qué se decide", text),
    field("Motivo", reason, "Por qué así y no de otra forma."),
    field("Lo que cuesta", cost, "Qué se paga a cambio. Toda decisión tiene un precio: si no se ve ninguno, piénsalo otra vez."),
    el("p", { className: "form-error" }),
    buttons(form, decision && (() => ({ type: "decision", title: decision.title, text: decision.text, remove: true }))));
  form.collect = () => ({ type: "decision", title: title.value, text: text.value, reason: reason.value, cost: cost.value,
    old_title: decision?.title || "", old_text: decision?.text || "" });
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try { showData(await call("POST", "/design/elements", form.collect())); showView("decisiones"); }
    catch (err) { form.querySelector(".form-error").textContent = err.message; }
  });
  editing = true;
  $("designBody").replaceChildren(el("h3", { textContent: decision ? "Decisión" : "Nueva decisión" }), form);
  title.focus();
}

// Texto plano con `código` entre comillas graves: se escapa todo y solo se convierte eso en <code>
function inlineCode(text) {
  const safe = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  return safe.replace(/`([^`]+)`/g, "<code>$1</code>");
}

// Pulsar una clase del diagrama abre su ficha
function clickableClasses(container) {
  for (const node of container.querySelectorAll(".mermaid svg g.node")) {
    const card = data.cards.find((c) => new RegExp("-" + c.name.replace(/[^\p{L}\p{N}_]+/gu, "_") + "-\\d+$", "u").test(node.id));
    if (!card) continue;
    node.style.cursor = "pointer";
    node.addEventListener("click", () => cardForm(card));
  }
}

function showData(result) {
  data = result;
  $("designTabs").replaceChildren(...data.views.map((v) => el("button", {
    type: "button", className: "ghost" + (v.body ? "" : " empty"), textContent: v.title,
    onclick: () => showView(v.key),
  }, )));
  [...$("designTabs").children].forEach((tab, i) => { tab.dataset.key = data.views[i].key; tab.setAttribute("role", "tab"); });
  $("designProblems").hidden = !data.problems.length;
  $("designProblems").replaceChildren(...data.problems.map((p) => el("li", { textContent: p })));
  $("designUndo").disabled = !data.can_undo;
  $("designNewRelation").disabled = data.cards.length < 2;
}

export async function openDesign() {
  try {
    showData(await call("GET", "/design"));
  } catch (err) {
    return;  // sin carpeta abierta el botón no se ve; si falla la red, no se abre
  }
  $("designPanel").hidden = false;
  showView(current);
  document.body.classList.remove("menu");
}

function closeDesign() { $("designPanel").hidden = true; editing = false; }

// --- el editor: un formulario a la izquierda y el diagrama de clases, en directo, a la derecha ---

function editor(title, form, explain) {
  editing = true;
  const preview = el("div", { className: "design-preview" });
  $("designBody").replaceChildren(el("div", { className: "design-edit" },
    el("div", {}, el("h3", { textContent: title }), form), el("div", {}, el("h3", { textContent: "Así quedaría" }), preview)));
  $("designBody").scrollTop = 0;
  const update = () => {
    explain();
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const op = form.collect();
      const result = await call("POST", "/design/preview", op).catch(() => null);
      if (!result || !editing) return;
      form.querySelector(".form-error").textContent = result.error ? "Aún no se puede guardar: " + result.error : "";
      preview.innerHTML = render(result.views.find((v) => v.key === "clases").body || "*Aún no hay fichas.*");
      drawDiagrams(preview);
    }, 300);
  };
  form.addEventListener("input", update);
  form.addEventListener("change", update);
  form.addEventListener("submit", (e) => { e.preventDefault(); save(form, form.collect()); });
  update();
  form.querySelector("input, select")?.focus();
}

async function save(form, op) {
  try {
    showData(await call("POST", "/design/elements", op));
    showView(op.type === "relacion" ? "clases" : current === "clases" ? "clases" : "fichas");
  } catch (err) {
    form.querySelector(".form-error").textContent = err.message;
  }
}

function field(label, input, help) {
  return el("label", { className: "field" }, el("span", { textContent: label }), input,
    help ? el("small", { textContent: help }) : null);
}

// La misma pista que logic/design_checks.py: una «y» seguida de un verbo («... y guarda»), no la que cierra una lista
const NOT_VERBS = new Set(["una", "esta", "ese", "este", "cada", "toda", "otra", "nunca", "siempre", "que", "donde", "mientras"]);
function twoJobs(text) {
  const clean = text.toLowerCase().replace(/\([^)]*\)|`[^`]*`|«[^»]*»/g, "");
  return [...clean.matchAll(/(?:^|[^a-záéíóúñ])y\s+(?:(?:lo|la|los|las|le|les|se)\s+)?([a-záéíóúñ]+[ae])(?![a-záéíóúñ])/g)]
    .some((m) => !NOT_VERBS.has(m[1]));
}

const lines = (text) => text.split("\n").map((s) => s.trim()).filter(Boolean);

function buttons(form, removeOp) {
  return el("div", { className: "form-buttons" },
    el("button", { type: "submit", textContent: "Guardar" }),
    el("button", { type: "button", className: "ghost", textContent: "Cancelar", onclick: () => showView(current) }),
    removeOp ? el("button", { type: "button", className: "ghost danger", textContent: "Quitar", onclick: () => save(form, removeOp()) }) : null);
}

function cardForm(card) {
  const form = el("form", { className: "design-form" });
  const name = el("input", { value: card?.name || "", required: true, placeholder: "Contacto" });
  const role = el("select", {}, el("option", { value: "", textContent: "sin rol" }),
    ...Object.keys(ROLES).map((r) => el("option", { value: r, textContent: r })));
  if (card?.role && ![...role.options].some((o) => plain(o.value) === roleOf(card))) role.append(el("option", { value: card.role, textContent: card.role }));
  role.value = [...role.options].find((o) => plain(o.value) === roleOf(card))?.value || card?.role || "";
  const roleHelp = el("small");
  const responsibility = el("input", { value: card?.responsibility || "", required: true, placeholder: "guarda los datos de una persona y comprueba que son válidos." });
  const attributes = el("textarea", { value: (card?.attributes || []).join("\n"), rows: 3, placeholder: "nombre (texto)\nteléfono (texto)" });
  const methods = el("textarea", { value: (card?.methods || []).join("\n"), rows: 3, placeholder: "validar(): falla si el teléfono no tiene 9 cifras" });
  const others = data.cards.filter((c) => c !== card);
  const extra = (card?.collaborators || []).filter((n) => !others.some((c) => plain(c.name) === plain(n)));
  const collaborators = el("div", { className: "checks" }, ...[...others.map((c) => c.name), ...extra].map((n) =>
    el("label", {}, el("input", { type: "checkbox", value: n, checked: (card?.collaborators || []).some((x) => plain(x) === plain(n)) }), " " + n)));
  if (!others.length && !extra.length) collaborators.append(el("small", { textContent: "Aún no hay otras fichas." }));
  const invariants = el("textarea", { value: card?.invariants || "", rows: 2, placeholder: "el nombre nunca está vacío." });
  const notes = el("textarea", { value: card?.notes || "", rows: 2 });
  const hints = el("ul", { className: "hints" });

  form.append(
    field("Nombre", name, "En singular y con mayúscula: Contacto, VistaAgenda."),
    el("label", { className: "field" }, el("span", { textContent: "Rol" }), role, roleHelp),
    field("Responsabilidad", responsibility, "Su único trabajo, en una frase."),
    field("Atributos", attributes, "Lo que sabe. Uno por línea."),
    field("Métodos", methods, "Lo que sabe hacer. Uno por línea, con paréntesis y, si quieres, qué devuelve o cuándo falla."),
    el("div", { className: "field" }, el("span", { textContent: "Colabora con" }), collaborators, el("small", { textContent: "A quién necesita para hacer su trabajo." })),
    field("Invariantes", invariants, "Lo que siempre tiene que ser verdad. La clase se encarga de que no se rompa."),
    field("Notas", notes),
    hints, el("p", { className: "form-error" }), buttons(form, card && (() => ({ type: "ficha", name: card.name, remove: true }))));

  form.collect = () => ({
    type: "ficha", name: name.value, old_name: card?.name || "", role: role.value, responsibility: responsibility.value,
    attributes: lines(attributes.value), methods: lines(methods.value), invariants: invariants.value, notes: notes.value,
    collaborators: [...collaborators.querySelectorAll("input:checked")].map((c) => c.value),
  });

  // pistas sin IA, mientras se escribe
  const explain = () => {
    roleHelp.textContent = ROLES[role.value] || "Dónde vive la clase. Las flechas entre roles van hacia el dominio.";
    const op = form.collect(), out = [];
    if (/\s/.test(op.name.trim())) out.push("Un nombre de clase va junto: «VistaAgenda», no «Vista agenda».");
    else if (op.name && op.name[0] !== op.name[0].toUpperCase()) out.push("Los nombres de clase empiezan por mayúscula.");
    if (twoJobs(op.responsibility)) out.push("Si para contar su trabajo hace falta una «y», quizá sean dos clases.");
    for (const m of op.methods) if (!m.includes("(")) out.push(`«${m}» no parece un método: los métodos llevan paréntesis, como validar().`);
    if (op.collaborators.length >= 5) out.push("Necesita a muchas clases: puede que tenga demasiado trabajo.");
    if (plain(op.role) === "dominio") {
      for (const n of op.collaborators) {
        const other = findCard(n);
        if (other && ["efectos", "frontera", "coordinacion", "logica"].includes(roleOf(other)))
          out.push(`El dominio no debería necesitar a «${other.name}» (${other.role}): las flechas van hacia el dominio, no al revés.`);
      }
    }
    hints.replaceChildren(...out.map((h) => el("li", { textContent: h })));
  };
  editor(card ? "Ficha " + card.name : "Nueva ficha", form, explain);
  const own = card ? data.views.find((v) => v.key === "fichas").checks.filter((c) => plain(c.subject) === plain(card.name)) : [];
  if (own.length) form.prepend(checksList(own, "Avisos de esta ficha, tal como está guardada"));
}

function relationForm() {
  const form = el("form", { className: "design-form" });
  const names = data.cards.map((c) => c.name);
  const select = (value) => { const s = el("select", {}, ...names.map((n) => el("option", { value: n, textContent: n }))); s.value = value; return s; };
  const origin = select(names[0]), target = select(names[1]);
  const kind = el("select", {}, ...Object.keys(KINDS).map((k) => el("option", { value: k, textContent: k })));
  const kindHelp = el("small");
  const multiplicity = el("input", { placeholder: "1 a *" });
  const existing = el("ul", { className: "relations" }, ...data.relations.map((r) => el("li", {},
    `${r.origin} ${r.kind} ${r.target}${r.multiplicity ? " (" + r.multiplicity + ")" : ""} `,
    el("button", { type: "button", className: "ghost danger", textContent: "Quitar", onclick: () => save(form, { type: "relacion", ...r, remove: true }) }))));

  form.append(
    field("Desde", origin),
    el("label", { className: "field" }, el("span", { textContent: "Relación" }), kind, kindHelp),
    field("Hacia", target),
    field("Multiplicidad", multiplicity, "Opcional. Cuántos hay en cada extremo: «1 a *» es uno a muchos; «0..1 a 1» es ninguno o uno a uno."),
    el("p", { className: "form-error" }), buttons(form, null),
    data.relations.length ? el("div", { className: "field" }, el("span", { textContent: "Relaciones que ya hay" }), existing) : null);

  form.collect = () => ({ type: "relacion", origin: origin.value, kind: kind.value, target: target.value, multiplicity: multiplicity.value });
  const explain = () => { kindHelp.textContent = KINDS[kind.value].replace(/\b[AB]\b/g, (x) => (x === "A" ? origin.value : target.value)); };
  editor("Nueva relación", form, explain);
}

async function undo() {
  try {
    showData(await call("POST", "/design/undo"));
    showView(current);
  } catch (err) {
    $("designProblems").hidden = false;
    $("designProblems").replaceChildren(el("li", { textContent: err.message }));
  }
}

$("viewDesign").onclick = openDesign;
$("designClose").onclick = closeDesign;
$("designNewCard").onclick = () => cardForm(null);
$("designNewRelation").onclick = relationForm;
$("designUndo").onclick = undo;
$("designPanel").addEventListener("click", (e) => { if (e.target === $("designPanel")) closeDesign(); });
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || $("designPanel").hidden) return;
  if (editing) showView(current); else closeDesign();  // Escape cierra primero el formulario, después el panel
});
