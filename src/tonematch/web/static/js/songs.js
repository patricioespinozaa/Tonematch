/* Song sheets (F0013): choose one as the starting point and save to it what was applied. */
import { $, el } from "./dom.js";
import { state } from "./state.js";

const SONG_KEY = "tonematch.song.v1";
const LOST = "No hay conexión con tonematch. ¿Sigue abierta la terminal con `tonematch serve`?";

let options = []; // one per patch of each sheet
let last = ""; // the choice to keep, as text: the list is read again every time
let request = 0;
let saved = new Set(); // suggestions of this report already sent to the sheet
let saving = false;

/* ---------- Subir: starting point ---------- */

/* Sheet and patch chosen in the form, or null if the patch is written by hand. */
export function chosenSong() {
  const { value } = $("#in-song");
  return value === "" ? null : options[Number(value)] || null; // Number("") is 0, a real option
}

function label({ title, artist, slot, patchName, many }) {
  const patch = many ? ` · ${patchName}` : "";
  return `${title} · ${artist}${patch}${slot == null ? "" : ` (memoria ${slot})`}`;
}

function renderPicker() {
  const song = chosenSong();
  $("#patch-field").hidden = !!song;
  $("#patch-help").textContent = song
    ? "Cada cambio indicará el valor nuevo a partir de la ficha. Después podrás guardar en ella lo que apliques."
    : "Con tu patch, cada cambio indica el bloque, el parámetro y el valor nuevo. Usa los nombres del pedal o de ToneLib.";
  $("#song-summary").hidden = !song;
  if (!song) return;
  $("#song-summary").replaceChildren(
    el("p", {}, song.chain.length ? song.chain.join(" → ") : "Sin efectos en el pedal"),
    el("p", { class: "muted small" }, `Ampli: ${song.amp}`));
}

const keyOf = (name, patch) => JSON.stringify([name, patch]);

function remember(key) {
  last = key;
  try { localStorage.setItem(SONG_KEY, key); } catch { /* no storage: it is just not remembered */ }
}

export function initSongPicker() {
  try { last = localStorage.getItem(SONG_KEY) || ""; } catch { /* no storage */ }
  $("#in-song").addEventListener("change", () => {
    const song = chosenSong();
    remember(song ? keyOf(song.name, song.patch) : "");
    renderPicker();
  });
}

/* Choose a patch of a sheet, with its current values, as the starting point. Returns whether it
   could; if not, the previous choice stays. */
export async function chooseSong(name, patch) {
  const before = last;
  const key = keyOf(name, patch);
  remember(key);
  const read = await refreshSongs();
  if (read === null || (read && $("#in-song").value !== "")) return true; // a newer request will select it
  if (last === key) {
    remember(before);
    select();
  }
  return false;
}

function select() {
  const index = options.findIndex((o) => keyOf(o.name, o.patch) === last);
  $("#in-song").value = index < 0 ? "" : String(index);
  renderPicker();
}

/* Read the sheets again, because they can change in "Ficha" or in another program.
   Returns whether it could, or null if a newer request replaced this one. */
export async function refreshSongs() {
  const turn = ++request;
  let data;
  try {
    const res = await fetch("/api/songs");
    if (!res.ok) return turn === request ? false : null;
    data = await res.json();
  } catch { return turn === request ? false : null; /* without sheets the patch is still written by hand */ }
  if (turn !== request) return null;
  options = data.songs.flatMap((s) => s.patches.map((p) => ({
    name: s.name, version: s.version, title: s.title, artist: s.artist, many: s.patches.length > 1,
    patch: p.id, patchName: p.name, slot: p.slot, amp: p.amp, chain: p.chain,
  })));
  $("#song-invalid").hidden = !data.invalid.length;
  $("#song-invalid").textContent = `Estas fichas tienen errores y no se pueden usar: ${data.invalid.join(", ")}. Corrígelas en Canciones.`;
  $("#in-song").replaceChildren(
    el("option", { value: "" }, "Escribir mi patch"),
    ...options.map((o, i) => el("option", { value: String(i) }, label(o))));
  $("#song-field").hidden = !options.length;
  select();
  return true;
}

/* ---------- Informe: save ---------- */

const pending = () => [...state.applied].filter((i) => !saved.has(i)).sort((a, b) => a - b);

export function resetSongSave() {
  saved = new Set();
  $("#song-save-result").replaceChildren();
  renderSongSave();
}

export function renderSongSave() {
  const song = state.report?.song;
  $("#song-save").hidden = !song || !state.song || !state.report.suggestions.length;
  if (!song) return;
  $("#song-save-text").textContent = `Ficha: ${song.title} · ${song.patch}`;
  const count = pending().length;
  $("#btn-song-save").disabled = saving || count === 0;
  $("#song-save-hint").textContent = count
    ? `Se ${count === 1 ? "guardará 1 cambio" : `guardarán ${count} cambios`} en la ficha. La versión anterior queda en un archivo .bak.`
    : saved.size
      ? "Los cambios que marcaste ya se revisaron. Marca otro para guardarlo también."
      : "Marca \"Aplicado\" en los cambios que hiciste en el pedal para guardarlos en la ficha.";
}

function list(title, items) {
  return items.length ? [el("p", { class: "small" }, title), el("ul", { class: "song-save__list" }, ...items.map((t) => el("li", {}, t)))] : [];
}

async function save() {
  const { report, song } = state;
  const chosen = pending();
  saving = true;
  renderSongSave();
  try {
    const res = await fetch("/api/songs/apply", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ song, report, changes: chosen.map((i) => i + 1) }),
    });
    const data = await res.json().catch(() => ({ detail: "Respuesta inválida del servidor." }));
    if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
    if (report !== state.report) return; // another take was compared meanwhile
    chosen.forEach((i) => saved.add(i));
    $("#song-save-result").replaceChildren(
      ...list("Guardado en la ficha:", data.saved),
      ...list("Sin guardar:", data.skipped));
  } catch (err) {
    $("#song-save-result").replaceChildren(
      el("p", { class: "error-text" }, err instanceof TypeError ? LOST : err.message));
  } finally {
    saving = false;
    renderSongSave();
  }
}

export function initSongSave() {
  $("#btn-song-save").addEventListener("click", save);
}
