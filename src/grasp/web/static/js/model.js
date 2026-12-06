// Elegir el modelo de IA: la primera vez, y cuando se pulsa «Cambiar».
import { $, api } from "./dom.js";

// --- modelo de IA: se elige la primera vez y se puede cambiar ---
let modelState = null;

export async function loadModel() {
  modelState = await (await api("GET", "/model")).json();
  const current = modelState.options.find((o) => o.id === modelState.model);
  $("modelName").textContent = modelState.usar_api ? modelState.api.model + " (internet)"
    : current ? current.name : (modelState.model || "sin elegir");
  $("changeModel").hidden = modelState.fixed;
  if (!modelState.ready && !modelState.fixed) openSetup(false);  // primera vez (o modelo borrado): hay que elegir
}

export function openSetup(cancellable) {
  const s = modelState;
  $("setupHint").textContent = !s.ollama ? "Ollama no responde. Ábrelo y vuelve a intentarlo."
    : "Se descarga una sola vez y después funciona sin internet." +
      (s.gpu_memory_gb ? " Tu tarjeta gráfica tiene " + s.gpu_memory_gb + " GB." : "");
  const chosen = s.model && s.options.some((o) => o.id === s.model) ? s.model : s.recommended;
  $("options").replaceChildren(...s.options.map((o) => {
    const label = document.createElement("label"), radio = document.createElement("input");
    const title = document.createElement("strong"), info = document.createElement("small");
    label.className = "option";
    radio.type = "radio"; radio.name = "model"; radio.value = o.id; radio.checked = o.id === chosen;
    radio.onchange = () => {
      $("setupGo").textContent = o.installed ? "Usar este modelo" : "Descargar y usar";
      // al cambiar de modelo, ofrecer borrar el anterior (se borra después de que el nuevo esté listo)
      const old = s.ready && s.model !== o.id && s.options.find((p) => p.id === s.model);
      $("removeOld").hidden = !old;
      if (old) $("removeOldText").textContent = "Borrar «" + old.name + "» al terminar" + (old.size_gb ? " (libera " + old.size_gb + " GB)" : "");
    };
    if (radio.checked) radio.onchange();
    title.textContent = o.name + " ";
    for (const [show, text] of [[o.id === s.recommended, "Recomendado para tu ordenador"], [o.installed, "Ya descargado"]]) {
      if (show) { const b = document.createElement("span"); b.className = "badge"; b.textContent = text; title.append(b); }
    }
    info.textContent = [o.description, o.size_gb && o.size_gb + " GB", o.id].filter(Boolean).join(" · ");
    label.append(radio, title, info);
    return label;
  }));
  // IA en internet: lo guardado (la clave no vuelve: se deja vacía y el servidor usa la guardada)
  $("apiProvider").replaceChildren(...s.providers.map((p) => new Option(p.name, p.id)));
  $("apiProvider").value = s.api?.provider || "infomaniak";
  $("apiUrl").value = s.api?.provider === "otro" ? s.api.url : "";
  $("apiKey").value = "";
  $("apiKey").placeholder = s.api?.key_hint ? "Guardada (" + s.api.key_hint + "); escribe otra para cambiarla" : "";
  $("apiModel").value = s.api?.model || "";
  $("apiModels").replaceChildren();
  showProvider();
  setMode(s.usar_api || !s.ollama ? "api" : "local");
  $("pullStatus").hidden = true;
  $("setupCancel").hidden = !cancellable;
  $("setup").hidden = false;
}

function aiMode() { return document.querySelector('input[name="aiMode"]:checked').value; }

function setMode(mode) {
  document.querySelector('input[name="aiMode"][value="' + mode + '"]').checked = true;
  $("localBox").hidden = mode !== "local";
  $("apiBox").hidden = mode !== "api";
  $("pullStatus").hidden = true;
  $("setupGo").disabled = mode === "local" && !modelState.ollama;
  if (mode === "api") $("setupGo").textContent = "Probar y usar";
  else document.querySelector('input[name="model"]:checked')?.onchange();  // pone su texto al botón
}
document.querySelectorAll('input[name="aiMode"]').forEach((r) => { r.onchange = () => setMode(r.value); });

function showProvider() {
  const p = modelState.providers.find((x) => x.id === $("apiProvider").value);
  $("apiUrlRow").hidden = p.id !== "otro";
  $("apiKeysLink").hidden = !p.keys;
  if (p.keys) $("apiKeysLink").href = p.keys;
  $("apiModels").replaceChildren();
}
$("apiProvider").onchange = () => {
  showProvider();
  const same = $("apiProvider").value === modelState.api?.provider;
  $("apiModel").value = same ? modelState.api.model : "";
  $("apiKey").placeholder = same && modelState.api?.key_hint ? "Guardada (" + modelState.api.key_hint + ")" : "";
};

function apiChoice() {
  return { provider: $("apiProvider").value, url: $("apiUrl").value, key: $("apiKey").value, model: $("apiModel").value };
}

function setupMessage(text) {
  $("pullStatus").hidden = false;
  $("pullBar").hidden = true;
  $("pullText").textContent = text;
}

$("apiList").onclick = async () => {
  $("apiList").disabled = true;
  setupMessage("Consultando los modelos…");
  try {
    const result = await (await api("POST", "/model/api/models", apiChoice())).json();
    if (result.error) return setupMessage(result.error);
    $("apiModels").replaceChildren(...result.models.map((m) => new Option(m, m)));
    setupMessage(result.models.length + " modelos disponibles: despliega la casilla «Modelo» para elegir uno.");
    $("apiModel").focus();
  } catch (err) {
    setupMessage(err.message);
  } finally {
    $("apiList").disabled = false;
  }
};

async function useApi() {
  $("setupGo").disabled = $("setupCancel").disabled = true;
  setupMessage("Probando la conexión…");
  try {
    const result = await (await api("POST", "/model/api", apiChoice())).json();
    if (result.error) return setupMessage(result.error);
    $("setup").hidden = true;
    await loadModel();
  } catch (err) {
    setupMessage(err.message);
  } finally {
    $("setupGo").disabled = $("setupCancel").disabled = false;
  }
}

async function chooseModel() {
  if (aiMode() === "api") return useApi();
  $("pullBar").hidden = false;
  const id = document.querySelector('input[name="model"]:checked')?.value;
  if (!id) return;
  $("setupGo").disabled = $("setupCancel").disabled = true;
  $("pullStatus").hidden = false;
  $("pullBar").removeAttribute("value");  // barra "en espera" hasta que haya porcentaje
  $("pullText").textContent = "Preparando…";
  try {
    const removePrevious = !$("removeOld").hidden && $("removeOldBox").checked;
    const resp = await api("POST", "/model", { id, remove_previous: removePrevious });
    const reader = resp.body.getReader(), decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop();  // la última puede estar a medias
      for (const line of lines.filter(Boolean)) {
        const event = JSON.parse(line);
        if (event.error) throw new Error(event.error);
        if (event.percent != null) { $("pullBar").value = event.percent; $("pullText").textContent = "Descargando… " + event.percent + " %"; }
        else if (event.status) $("pullText").textContent = event.status;
        if (event.done) { $("setup").hidden = true; await loadModel(); }
      }
    }
  } catch (err) {
    $("pullText").textContent = err.message;
  } finally {
    $("setupGo").disabled = $("setupCancel").disabled = false;
  }
}

$("changeModel").onclick = () => openSetup(true);
$("setupCancel").onclick = () => { $("setup").hidden = true; };
$("setupGo").onclick = chooseModel;
