// Conversaciones (lista, abrir, borrar), enviar una pregunta y «Explícame esto».
import { refreshDevelopment } from "./development.js";
import { $, api, form, list, log, send, text } from "./dom.js";
import { WELCOME, bubble, foldCode } from "./messages.js";
import { showProposal } from "./proposals.js";
import { drawDiagrams, render } from "./render.js";
import { state } from "./state.js";

export async function refreshList() {
  const items = await (await api("GET", "/conversations")).json();
  list.replaceChildren(...items.map((c) => {
    const li = document.createElement("li");
    li.classList.toggle("active", c.id === state.currentId);
    const open = document.createElement("button");
    open.className = "open"; open.textContent = c.title; open.title = c.title;
    open.onclick = () => openConversation(c.id);
    const del = document.createElement("button");
    del.className = "del"; del.textContent = "×"; del.setAttribute("aria-label", "Borrar «" + c.title + "»");
    del.onclick = () => removeConversation(c.id, c.title);
    li.append(open, del);
    return li;
  }));
  if (!items.length) list.innerHTML = '<li class="empty">Aún no hay conversaciones guardadas.</li>';
  $("deleteAll").hidden = !items.length;
  $("clear").hidden = !items.some((c) => c.id === state.currentId);
}

export function newConversation() {
  state.currentId = null;
  log.replaceChildren();
  bubble("assistant", WELCOME);
  refreshList();
  refreshDevelopment();
  document.body.classList.remove("menu");
  text.focus();
}

export async function openConversation(id) {
  const conv = await (await api("GET", "/conversations/" + id)).json();
  state.currentId = id;
  log.replaceChildren();
  if (!conv.messages.length) bubble("assistant", WELCOME);
  conv.messages.forEach((m) => bubble(m.role, m.content));
  refreshList();
  refreshDevelopment();  // si la conversación tiene borrador, sigue en su parte
  document.body.classList.remove("menu");
}

async function removeConversation(id, title) {
  if (!confirm("¿Borrar la conversación «" + title + "»? No se puede deshacer.")) return;
  await api("DELETE", "/conversations/" + id);
  if (id === state.currentId) newConversation(); else refreshList();
}

async function clearConversation() {
  if (!confirm("¿Vaciar esta conversación? El tutor olvidará todo lo hablado en ella.")) return;
  await api("DELETE", "/conversations/" + state.currentId + "/messages");
  openConversation(state.currentId);
}

async function deleteAll() {
  if (!confirm("¿Borrar TODAS las conversaciones? No se puede deshacer.")) return;
  await api("DELETE", "/conversations");
  newConversation();
}

// Envía una pregunta y muestra la respuesta según llega. mode: tutor | review | edit.
// También la usan «Explícame esto» y la pregunta antes de aplicar (siempre en modo Tutor).
// lo que ha gastado la respuesta, debajo (no se guarda ni se le manda al modelo); con Ollama, también los tiempos
async function showUsage(out, id) {
  try {
    const u = await (await api("GET", "/conversations/" + id + "/usage")).json();
    if (!u || u.entrada == null) return;
    const note = document.createElement("div");
    note.className = "usage";
    const secs = (s) => s.toLocaleString("es-ES", { maximumFractionDigits: 1 }) + " s";
    note.textContent = u.entrada.toLocaleString("es-ES") + " tokens de entrada"
      + (u.leer_s != null ? " (leídos en " + secs(u.leer_s) + ")" : "") + " · "
      + (u.salida ?? 0).toLocaleString("es-ES") + " de salida"
      + (u.escribir_s != null ? " (escritos en " + secs(u.escribir_s) + ")" : "")
      + (u.carga_s >= 1 ? " · modelo cargado en " + secs(u.carga_s) : "");
    out.after(note);
  } catch { /* sin la cifra se sigue igual */ }
}

export async function ask(question, mode) {
  send.disabled = true;
  bubble("user", question);
  const out = bubble("assistant", "…");
  try {
    if (state.currentId === null) {  // la conversación se crea al enviar la primera pregunta: así no quedan conversaciones vacías
      state.currentId = (await (await api("POST", "/conversations")).json()).id;
    }
    const resp = await api("POST", "/conversations/" + state.currentId + "/chat", { text: question, files: [...state.selected], mode, auto_files: $("autoFiles").checked,
      write_myself: mode === "edit" && $("writeMyself").checked,  // «Lo escribo yo»: Grasp no toca el código
      cycle: $("cycle").value,
      work: $("workBar").hidden ? null : $("work").value || null,  // funcionalidad o reestructuración: su archivo
      debug_step: mode === "tutor" ? state.debugStep : null });  // depurando: el tutor ayuda solo en ese paso  // con plan: el paso, algo nuevo o un cambio pequeño
    const reader = resp.body.getReader(), decoder = new TextDecoder();
    let md = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      md += decoder.decode(value, { stream: true });
      // solo se sigue el texto si estabas abajo del todo: si subes a leer, no te vuelve a bajar en cada trozo
      const following = log.scrollHeight - log.scrollTop - log.clientHeight < 60;
      out.innerHTML = render(md);  // se vuelve a convertir entero en cada trozo: simple y suficiente para un chat
      if (mode === "edit") foldCode(out);  // también mientras llega, para que el código no ocupe la pantalla
      if (following) log.scrollTop = log.scrollHeight;
    }
    drawDiagrams(out);
    if (mode === "edit") foldCode(out);
    showUsage(out, state.currentId);
    refreshDevelopment();  // «Parte hecha» ya tiene una respuesta que guardar
    if (mode === "edit") await showProposal(state.currentId, ask);
    refreshList();  // el título sale de la primera pregunta y la conversación sube arriba
  } catch (err) {
    out.textContent = "No se pudo contactar con el servidor (" + err.message + ").";
  } finally {
    send.disabled = false;
    text.focus();
  }
}

// --- «Explícame esto»: seleccionas texto del chat (una respuesta o un cambio) y el tutor lo explica ---
const explain = document.createElement("button");
explain.id = "explain"; explain.textContent = "Explícame esto"; explain.hidden = true;
document.body.append(explain);
document.addEventListener("selectionchange", () => {
  const sel = document.getSelection(), picked = sel.toString().trim();
  if (!picked || sel.rangeCount === 0 || !log.contains(sel.anchorNode)) { explain.hidden = true; return; }
  const box = sel.getRangeAt(0).getBoundingClientRect();
  explain.style.top = Math.max(8, box.top - 40) + "px";
  explain.style.left = Math.min(window.innerWidth - 150, Math.max(8, box.left)) + "px";
  explain.hidden = false;
});
explain.onmousedown = (e) => e.preventDefault();  // que el clic no borre la selección antes de leerla
explain.onclick = () => {
  const picked = document.getSelection().toString().trim();
  explain.hidden = true;
  document.getSelection().removeAllRanges();
  if (picked && !send.disabled) {
    ask("Explícame esto paso a paso, como a alguien que empieza: qué hace cada parte y qué concepto aplica.\n\n```\n"
        + picked.slice(0, 4000) + "\n```", "tutor");
  }
};

// «Lo escribo yo»: solo cuenta en Editar; la preferencia se recuerda en este navegador
try { $("writeMyself").checked = localStorage.getItem("grasp.writeMyself") === "1"; } catch {}
$("writeMyself").onchange = () => { try { localStorage.setItem("grasp.writeMyself", $("writeMyself").checked ? "1" : "0"); } catch {} };
$("mode").addEventListener("change", () => { $("writeMyselfRow").hidden = $("mode").value !== "edit"; });

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const question = text.value.trim();
  if (!question || send.disabled) return;
  text.value = "";
  ask(question, $("mode").value);
});

text.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); }
});
$("new").onclick = newConversation;
$("clear").onclick = clearConversation;
$("deleteAll").onclick = deleteAll;
