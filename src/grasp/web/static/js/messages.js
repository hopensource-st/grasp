// Las burbujas del chat: la respuesta del modelo se dibuja (Markdown); lo demás, como texto.
import { log } from "./dom.js";
import { drawDiagrams, render } from "./render.js";

export const WELCOME = "Hola, soy Grasp. Te ayudo con tus proyectos de programación y a entender tu código. " +
  "Abre la carpeta de tu proyecto o pregúntame lo que quieras.";

// Respuesta del modo Editar: la explicación se lee; el código se revisa en la tarjeta de cambios
const isEditReply = (md) => /^\s*(?:archivo:|[-*#\d.\s]*\**Qu[ée]\**:)/im.test(md);

// Pliega los bloques de código en "Ver código propuesto (N líneas)": queda a mano si hace falta, sin ocupar la pantalla
export function foldCode(container) {
  for (const pre of container.querySelectorAll("pre")) {
    // los diagramas no se pliegan: no son código propuesto (y drawDiagrams los busca fuera de <details>)
    if (pre.closest("details") || !pre.querySelector("code") || pre.querySelector("code.language-mermaid")) continue;
    const details = document.createElement("details"), summary = document.createElement("summary");
    const lines = pre.textContent.trimEnd().split("\n").length;
    summary.textContent = "Ver código propuesto (" + lines + (lines === 1 ? " línea)" : " líneas)");
    pre.replaceWith(details);
    details.append(summary, pre);
  }
}

export function bubble(role, content) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  if (role === "assistant") { div.innerHTML = render(content); drawDiagrams(div); if (isEditReply(content)) foldCode(div); }
  else div.textContent = content;  // textContent, nunca innerHTML: evita inyectar HTML
  log.append(div);
  log.scrollTop = log.scrollHeight;
  return div;
}
