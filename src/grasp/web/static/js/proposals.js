// Tarjeta de cambios propuestos (modo Editar): nada se escribe hasta pulsar Aplicar.
import { api, log, send } from "./dom.js";
import { render } from "./render.js";

// --- propuestas de cambios (modo Editar): nada se escribe hasta pulsar Aplicar ---

function diffView(diff) {
  const pre = document.createElement("pre");
  pre.className = "diff";
  for (const line of diff.split("\n").slice(2)) {  // las 2 primeras líneas (--- +++) solo repiten la ruta
    const span = document.createElement("span");
    span.textContent = line;
    span.className = line.startsWith("+") ? "add" : line.startsWith("-") ? "del" : line.startsWith("@@") ? "hunk" : "";
    pre.append(span);
  }
  return pre;
}

// Preferencia de este navegador: preguntar antes de aplicar (activado salvo que se quite)
function quizPreference() {
  try { return localStorage.getItem("grasp.quiz") !== "0"; } catch { return true; }
}

// ask: la función que envía una pregunta al tutor (chat.js); se recibe para no depender de ese módulo
export async function showProposal(conversationId, ask) {
  const { proposal } = await (await api("GET", "/conversations/" + conversationId + "/proposal")).json();
  if (!proposal) return;
  const card = document.createElement("div");
  card.className = "proposal";
  const title = document.createElement("h3");
  const n = proposal.changes.length;
  title.textContent = n ? "Cambios propuestos: " + n + (n === 1 ? " archivo" : " archivos") : "No se pudo preparar ningún cambio";
  card.append(title);
  for (const change of proposal.changes) {
    const file = document.createElement("div"), counts = document.createElement("span");
    file.className = "file";
    file.textContent = change.path + (change.new_file ? "  (archivo nuevo)" : change.deleted ? "  (se borra)" : "") + "  ";
    counts.className = "counts";
    counts.innerHTML = '<span class="plus"></span> <span class="minus"></span>';
    counts.querySelector(".plus").textContent = "+" + change.added;
    counts.querySelector(".minus").textContent = "−" + change.removed;
    file.append(counts);
    card.append(file);
    if (change.summary && change.summary.length) {  // resumen calculado por Grasp, no por el modelo
      const summary = document.createElement("div");
      summary.className = "summary";
      summary.innerHTML = render(change.summary.join(" · "));
      card.append(summary);
    }
    card.append(diffView(change.diff));
  }
  for (const [items, cls] of [[proposal.errors, "errors"], [proposal.warnings || [], "warnings"]]) {
    if (!items.length) continue;
    const ul = document.createElement("ul");
    ul.className = cls;  // errors: no se pudo preparar · warnings: se puede aplicar, pero revisa
    for (const e of items) { const li = document.createElement("li"); li.textContent = e; ul.append(li); }
    card.append(ul);
  }
  const actions = document.createElement("div"), result = document.createElement("span");
  actions.className = "actions"; result.className = "result";
  const apply = document.createElement("button"), reject = document.createElement("button");
  apply.textContent = "Aplicar"; apply.disabled = !n;
  reject.textContent = "Rechazar"; reject.className = "ghost";
  const quizRow = document.createElement("label"), quizOn = document.createElement("input");
  quizOn.type = "checkbox"; quizOn.checked = quizPreference();
  quizOn.onchange = () => { try { localStorage.setItem("grasp.quiz", quizOn.checked ? "1" : "0"); } catch {} };
  quizRow.append(quizOn, " Preguntarme antes de aplicar");
  quizRow.title = "Antes de escribir nada, el tutor te hace una pregunta sobre el cambio para comprobar que lo entiendes";
  quizRow.style.cssText = "font-size:13px; display:flex; gap:4px; align-items:center";
  let answered = false;
  // Pregunta de comprensión: se responde en la tarjeta y el tutor corrige en el chat. Después se aplica.
  async function quiz() {
    apply.disabled = true;
    result.textContent = "Preparando una pregunta…";
    const resp = await fetch("/conversations/" + conversationId + "/proposal/quiz", { method: "POST" });
    const data = await resp.json();
    apply.disabled = false;
    if (!resp.ok) { result.textContent = data.detail + " Puedes aplicar sin pregunta."; answered = true; return; }
    result.textContent = "";
    const box = document.createElement("div"), q = document.createElement("p"), answer = document.createElement("textarea");
    const reply = document.createElement("button"), skip = document.createElement("button");
    box.className = "quiz"; q.style.margin = "0";
    q.innerHTML = render("**Antes de aplicar:** " + data.question);
    answer.placeholder = "Tu respuesta, con tus palabras";
    reply.textContent = "Responder"; skip.textContent = "Saltar"; skip.className = "ghost";
    const done = (msg) => { box.remove(); answered = true; result.textContent = msg; };
    reply.onclick = () => {
      if (!answer.value.trim() || send.disabled) return;
      ask("Antes de aplicar el cambio me has preguntado: «" + data.question + "»\n\nMi respuesta: " + answer.value.trim() +
          "\n\n¿Es correcta? Corrígeme en 60 palabras como mucho, sin código ni tablas, y dime lo que me falte.", "tutor");
      done("Lee la corrección del tutor y pulsa Aplicar cuando lo tengas claro.");
    };
    skip.onclick = () => done("");
    const buttons = document.createElement("div");
    buttons.className = "actions"; buttons.append(reply, skip);
    box.append(q, answer, buttons);
    actions.before(box);
    answer.focus();
  }
  apply.onclick = async () => {
    if (quizOn.checked && !answered) return quiz();
    const resp = await fetch("/conversations/" + conversationId + "/proposal/apply", { method: "POST" });
    const data = await resp.json();
    if (!resp.ok) { result.textContent = data.detail; return; }
    const undo = document.createElement("button");
    undo.textContent = "Deshacer"; undo.className = "ghost";
    undo.onclick = async () => {
      const r = await fetch("/changes/undo", { method: "POST" });
      const d = await r.json();
      result.textContent = r.ok ? "Deshecho: los archivos vuelven a estar como antes." : d.detail;
      if (r.ok) undo.remove();
    };
    actions.replaceChildren(undo, result);
    result.textContent = "Aplicado en " + data.applied.join(", ") + ".";
  };
  reject.onclick = async () => {
    await api("DELETE", "/conversations/" + conversationId + "/proposal");
    actions.replaceChildren(result);
    result.textContent = "Rechazado: no se ha tocado ningún archivo.";
  };
  actions.append(apply, reject, quizRow, result);
  card.append(actions);
  log.append(card);
  log.scrollTop = log.scrollHeight;
}
