// Estado compartido entre módulos (un objeto: así todos ven el mismo valor al cambiarlo).

export const state = {
  currentId: null,      // null = conversación nueva que aún no existe en el servidor
  selected: new Set(),  // archivos marcados: se envían con cada pregunta
  debugStep: null,      // depuración en seis pasos: en cuál está (1 a 6), o null si no se está depurando
  debugSteps: [],       // los seis pasos (título, objetivo, cuándo está hecho), tal como los manda el servidor
};
