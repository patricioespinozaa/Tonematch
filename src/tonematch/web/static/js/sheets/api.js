/* Requests about the song sheets (F0015). Errors come back with a message for the user. */

const LOST = "No hay conexión con tonematch. ¿Sigue abierta la terminal con `tonematch serve`?";

/* GET, or POST if there is a `body`. */
export async function ask(path, body) {
  let res;
  try {
    res = await fetch(path, body && {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch { throw new Error(LOST); }
  const data = await res.json().catch(() => ({ detail: "Respuesta inválida del servidor." }));
  if (!res.ok || data.detail) throw new Error(data.detail || `Error ${res.status}`);
  return data;
}

export const sheetHash = (name, edit = false) => `#ficha/${encodeURIComponent(name)}${edit ? "/editar" : ""}`;
