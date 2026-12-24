/* View "Ficha" (F0015): the setup of one song, ready to copy to the amp and the pedal. */
import { $, el } from "../dom.js";
import { chooseSong, refreshSongs } from "../songs.js";
import { ask, sheetHash } from "./api.js";
import { drawAmp, drawChain, drawIssues, drawTweaks, shown, tempoText, upperFirst } from "./draw.js";
import { closeEditor, hasDraft, initEditor, openEditor } from "./editor.js";

const PARTS = ["#sheet-loading", "#sheet-error", "#sheet-head", "#sheet-setup"];
let sheet = null;
let patchId = null; // the one on screen
let request = 0;

function showOnly(...parts) {
  for (const part of PARTS) $(part).hidden = !parts.includes(part);
}

/* `edit` is "editar" to open the text right away, as after adding a song. */
export async function showSheet(name, edit) {
  if (!name) return location.replace("#canciones");
  const turn = ++request;
  $("#sheet-saved").textContent = "";
  if (sheet?.name !== name) {
    closeEditor();
    sheet = patchId = null;
    showOnly("#sheet-loading");
  }
  try {
    const data = await ask(`/api/songs/sheet?name=${encodeURIComponent(name)}`);
    if (turn !== request) return;
    render(data, edit === "editar");
  } catch (err) {
    if (turn !== request) return;
    closeEditor();
    sheet = null;
    $("#sheet-error-text").textContent = err.message;
    showOnly("#sheet-error");
  }
}

function render(data, edit = false) {
  sheet = data;
  const { name, song } = sheet;
  const editing = edit || !song || hasDraft(name);
  $("#sheet-title").textContent = song ? song.title : name;
  $("#sheet-artist").textContent = song ? song.artist : "Esta ficha tiene errores y no se puede usar todavía.";
  $("#sheet-facts").hidden = !song;
  $("#sheet-actions").hidden = editing;
  if (song) renderFacts(song);
  if (song) renderPatch();
  showOnly("#sheet-head", ...(editing ? [] : ["#sheet-setup"]));
  if (editing) openEditor(sheet);
  else closeEditor();
}

function renderFacts({ tuning, tempo }) {
  const fact = (label, ...value) => el("div", {}, el("dt", {}, label), el("dd", {}, ...value));
  const name = tuning.name === tuning.notes ? "" : `${upperFirst(tuning.name)}, `;
  $("#sheet-facts").replaceChildren(
    fact("Afinación", name, el("span", { class: "mono" }, tuning.notes)),
    ...(tempo.length ? [fact("Tempo", el("span", { class: "mono" }, tempoText(tempo)))] : []));
}

const patchLabel = ({ slot, name }) => (slot == null ? name : `${slot} · ${name}`);

function renderPatch() {
  const { song, issues } = sheet;
  const index = Math.max(0, song.patches.findIndex((p) => p.id === patchId));
  const patch = song.patches[index];
  patchId = patch.id;

  $("#sheet-patches").hidden = song.patches.length < 2;
  $("#sheet-patches").replaceChildren(...song.patches.map((p) =>
    el("button", { type: "button", "aria-pressed": String(p === patch), "data-patch": p.id, onclick: () => choosePatch(p.id) }, patchLabel(p))));
  $("#sheet-where").textContent = [patch.role && upperFirst(patch.role), patch.pickup && `Pastilla: ${patch.pickup}`].filter(Boolean).join(" · ");

  $("#sheet-amp-name").textContent = `Ampli ${patch.amp.model}`;
  $("#sheet-amp").replaceChildren(...drawAmp(patch.amp));
  $("#sheet-chain-sub").textContent = `${patchLabel(patch)} · ${shown(patch.chain.length)} de ${song.max_blocks} bloques`;
  $("#sheet-chain").hidden = !patch.chain.length;
  $("#sheet-no-chain").hidden = patch.chain.length > 0;
  $("#sheet-chain").replaceChildren(...drawChain(patch.chain));
  $("#sheet-tweaks-card").hidden = !patch.tweaks.length;
  $("#sheet-tweaks").replaceChildren(...drawTweaks(patch.tweaks));
  $("#sheet-issues").replaceChildren(...drawIssues(issues.filter((i) => i.patch === index)));

  $("#sheet-technique-card").hidden = !song.technique.length;
  $("#sheet-technique").replaceChildren(...song.technique.map((t) => el("li", {}, t)));
  $("#sheet-sources-card").hidden = !song.sources.length;
  $("#sheet-sources").replaceChildren(...song.sources.map(({ url, note }) =>
    el("li", {}, el("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, note || url))));
}

function choosePatch(id) {
  patchId = id;
  renderPatch();
  // The buttons are new: without this the keyboard would start again from the top.
  [...$("#sheet-patches").children].find((b) => b.dataset.patch === id)?.focus();
}

/* The text is no longer open: a reload must not open it again. */
function forgetEdit(name) { history.replaceState(null, "", sheetHash(name)); }

function onSaved(data, visible) {
  refreshSongs(); // the comparison starts from the new values
  if (!visible) return;
  request += 1; // an older answer must not replace this one
  forgetEdit(data.name);
  render(data);
  $("#sheet-saved").textContent = "Ficha guardada. La versión anterior quedó en un archivo .bak.";
}

async function compare() {
  $("#btn-sheet-compare").disabled = true;
  await chooseSong(sheet.name, patchId);
  $("#btn-sheet-compare").disabled = false;
  if (location.hash.startsWith("#ficha/")) location.hash = "#subir"; // unless the user left meanwhile
}

export function initSheet() {
  $("#btn-sheet-compare").addEventListener("click", compare);
  $("#btn-sheet-edit").addEventListener("click", () => { render(sheet, true); $("#sheet-text").focus(); });
  initEditor(onSaved, (name) => { forgetEdit(name); showSheet(name); });
}
