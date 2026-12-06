// Atajos para la página: buscar elementos, llamar al servidor y los elementos fijos del chat.

export const $ = (id) => document.getElementById(id);
export const log = $("log"), list = $("list"), form = $("form"), text = $("text"), send = $("send");

export async function api(method, url, body) {
  const resp = await fetch(url, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body) });
  if (!resp.ok) throw new Error("HTTP " + resp.status);
  return resp;
}
