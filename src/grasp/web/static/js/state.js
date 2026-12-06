// Estado compartido entre módulos (un objeto: así todos ven el mismo valor al cambiarlo).

export const state = {
  currentId: null,      // null = conversación nueva que aún no existe en el servidor
  selected: new Set(),  // archivos marcados: se envían con cada pregunta
};
