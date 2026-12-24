/* What to compare with, as chosen in "Subir": the references, their fragment and the patch. */
import { $ } from "./dom.js";
import { rangeOf } from "./listen.js";
import { chosenSong } from "./songs.js";
import { state } from "./state.js";

const PATCH_KEY = "tonematch.patch.v1";

export function restorePatch() {
  try { $("#in-patch").value = localStorage.getItem(PATCH_KEY) || ""; } catch { /* no storage */ }
}

/* They change when the references or their fragments, and the patch, are other ones. */
export function refsKey() {
  return JSON.stringify(state.refs.map((f) => [f.name, f.size, f.lastModified, rangeOf(f)]));
}
export function patchKey() {
  const song = chosenSong();
  return JSON.stringify(song ? [song.name, song.patch] : $("#in-patch").value.trim());
}

/* Changes when the sheet is edited, even if the patch chosen is the same. */
export const sheetVersion = () => chosenSong()?.version;

/* Add the target to the form. Returns the name of the sheet it starts from, or null. */
export function appendTarget(form) {
  for (const f of state.refs) form.append("reference", f, f.name);
  form.append("ref_segments", JSON.stringify(state.refs.map((f) => [rangeOf(f).start, rangeOf(f).end])));
  const patch = $("#in-patch").value.trim();
  try { localStorage.setItem(PATCH_KEY, patch); } catch { /* no storage: it is just not remembered */ }
  const song = chosenSong();
  if (song) {
    form.append("song", song.name);
    form.append("song_patch", song.patch);
  } else if (patch) form.append("patch", patch);
  return song && song.name;
}
