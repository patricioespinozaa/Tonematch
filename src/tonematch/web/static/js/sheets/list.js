/* View "Canciones" (F0015): find a song by its pedal memory and add another one. */
import { $, el, svg } from "../dom.js";
import { ask, sheetHash } from "./api.js";
import { upperFirst } from "./draw.js";

const ICON_OPEN = '<path d="M5 12h14M13 6l6 6-6 6"/>';
let request = 0;
let creating = false;

export const slotsOf = (song) => song.patches.map((p) => p.slot).filter((s) => s != null).sort((a, b) => a - b);

/* By their first memory. The ones without a memory go last, by title. */
export function bySlot(songs) {
  const first = (song) => slotsOf(song)[0] ?? Infinity;
  return [...songs].sort((a, b) => (first(a) === first(b) ? a.title.localeCompare(b.title, "es") : first(a) - first(b)));
}

function row(name, slots, title, detail, last) {
  return el("li", {}, el("a", { class: "song", href: sheetHash(name) },
    el("span", { class: "song__slot" }, slots),
    el("span", { class: "song__main" },
      el("span", { class: "song__title" }, title), el("span", { class: "small" }, detail)),
    last, svg(ICON_OPEN, 18)));
}

function draw({ songs, invalid, folder }) {
  const total = songs.length + invalid.length;
  $("#songs-empty").hidden = total > 0;
  $("#songs-list").hidden = total === 0;
  $("#songs-sub").replaceChildren(
    total === 1 ? "1 ficha en " : `${total} fichas en `, el("span", { class: "mono" }, folder),
    total > 1 ? ", ordenadas por memoria del pedal." : ".");
  $("#songs-list").replaceChildren(
    ...bySlot(songs).map((s) => row(s.name, slotsOf(s).join(", ") || "—", s.title, s.artist,
      el("span", { class: "song__tuning" }, upperFirst(s.tuning)))),
    ...invalid.map((name) => row(name, "—", name, "No se puede usar todavía",
      el("span", { class: "song__tuning song__tuning--error" }, "Tiene errores"))));
}

export async function renderList() {
  const turn = ++request;
  $("#songs-error").hidden = true;
  let data = null;
  let problem = "";
  try { data = await ask("/api/songs"); } catch (err) { problem = err.message; }
  if (turn !== request) return;
  $("#songs-loading").hidden = true;
  $("#songs-ready").hidden = !data;
  $("#songs-error").hidden = !problem;
  $("#songs-error-text").textContent = problem;
  if (data) draw(data);
}

async function create(e) {
  e.preventDefault();
  if (creating) return;
  creating = true;
  $("#btn-song-new").disabled = true;
  $("#song-new-error").textContent = "";
  try {
    const { name } = await ask("/api/songs/new", { title: $("#in-song-title").value, artist: $("#in-song-artist").value });
    $("#song-new").reset();
    if (location.hash === "#canciones") location.hash = sheetHash(name, true);
    else renderList();
  } catch (err) {
    $("#song-new-error").textContent = err.message;
  } finally {
    creating = false;
    $("#btn-song-new").disabled = false;
  }
}

export function initList() {
  $("#song-new").addEventListener("submit", create);
  $("#btn-songs-retry").addEventListener("click", renderList);
}
