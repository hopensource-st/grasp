// Arranque: carga cada parte de la página y empieza.
import { newConversation } from "./chat.js";
import "./design.js";
import "./desktop.js";
import { loadModel } from "./model.js";
import { refreshWorkspace } from "./project.js";
import "./work.js";

newConversation();
loadModel().catch(() => {});
refreshWorkspace();
setInterval(refreshWorkspace, 10000);  // archivos nuevos o borrados, y el mapa recién creado, aparecen solos
