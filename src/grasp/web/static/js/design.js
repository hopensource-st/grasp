// «Ver diseño»: un panel con una pestaña por vista (fichas, clases, secuencia...), cada una con su «cómo se lee».
// Lo dibuja el servidor sin IA (logic/diagrams.py); aquí solo se enseña. El editor de diseño crecerá sobre este panel.
import { $, api } from "./dom.js";
import { drawDiagrams, render } from "./render.js";

let views = [], current = "fichas";

function showView(key) {
  current = key;
  const view = views.find((v) => v.key === key) || views[0];
  for (const tab of $("designTabs").children) {
    const on = tab.dataset.key === view.key;
    tab.setAttribute("aria-selected", on);
    tab.classList.toggle("active", on);
  }
  const body = $("designBody");
  body.innerHTML = render(view.body || "*" + view.empty + "*") + '<hr><div class="how"></div>';
  body.querySelector(".how").innerHTML = render(view.how);
  body.scrollTop = 0;
  drawDiagrams(body);
}

export async function openDesign() {
  let data;
  try {
    data = await (await api("GET", "/design")).json();
  } catch (err) {
    return;  // sin carpeta abierta el botón no se ve; si falla la red, no se abre
  }
  views = data.views;
  $("designTabs").replaceChildren(...views.map((v) => {
    const tab = document.createElement("button");
    tab.type = "button"; tab.className = "ghost"; tab.textContent = v.title; tab.dataset.key = v.key;
    tab.setAttribute("role", "tab");
    if (!v.body) tab.classList.add("empty");  // vacía: se ve, pero más apagada
    tab.onclick = () => showView(v.key);
    return tab;
  }));
  const problems = $("designProblems");
  problems.hidden = !data.problems.length;
  problems.replaceChildren(...data.problems.map((p) => { const li = document.createElement("li"); li.textContent = p; return li; }));
  $("designPanel").hidden = false;
  showView(current);
  document.body.classList.remove("menu");
}

function closeDesign() { $("designPanel").hidden = true; }

$("viewDesign").onclick = openDesign;
$("designClose").onclick = closeDesign;
$("designPanel").addEventListener("click", (e) => { if (e.target === $("designPanel")) closeDesign(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("designPanel").hidden) closeDesign(); });
