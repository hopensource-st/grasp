// La ventana: «Siempre visible» (solo en la app de escritorio) y la barra lateral.
import { $ } from "./dom.js";

// «Siempre visible»: solo en la ventana de escritorio (en el navegador lo decide el sistema)
async function setupOnTop() {
  if (!window.pywebview?.api?.get_on_top) return;
  $("onTop").checked = await window.pywebview.api.get_on_top();
  $("onTop").onchange = () => window.pywebview.api.set_on_top($("onTop").checked);
  $("onTopRow").hidden = false;
}
if (window.pywebview?.api) setupOnTop(); else window.addEventListener("pywebviewready", setupOnTop);
// ☰: en ventana estrecha abre la barra por encima; en ancha la pliega (y se recuerda)
const narrow = matchMedia("(max-width: 1000px)");
try { document.body.classList.toggle("collapsed", localStorage.getItem("grasp.collapsed") === "1"); } catch {}
$("menu").onclick = () => {
  if (narrow.matches) { document.body.classList.toggle("menu"); return; }
  const collapsed = document.body.classList.toggle("collapsed");
  try { localStorage.setItem("grasp.collapsed", collapsed ? "1" : "0"); } catch {}
};
// con la barra lateral abierta por encima, pulsar en el chat o Escape la cierra
document.querySelector("main").addEventListener("click", e => {
  if (!e.target.closest("#menu")) document.body.classList.remove("menu");
});
document.addEventListener("keydown", e => { if (e.key === "Escape") document.body.classList.remove("menu"); });
