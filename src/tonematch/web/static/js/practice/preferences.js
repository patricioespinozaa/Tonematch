/* Practice settings that this browser remembers. The tab itself is never stored. */
import { clampTempo, LOOPS } from "./song.js";

const KEY = "tonematch.practice.v1";

/* Returns {tempo, click, notes, loop}. `tempo` is null until the user picks one. */
export function loadPreferences() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(KEY)); } catch { /* no storage or unreadable: defaults */ }
  return {
    tempo: Number.isFinite(saved?.tempo) ? clampTempo(saved.tempo) : null,
    click: saved?.click !== false,
    notes: saved?.notes !== false,
    loop: LOOPS.includes(saved?.loop) ? saved.loop : "section",
  };
}

export function savePreferences({ tempo, click, notes, loop }) {
  try { localStorage.setItem(KEY, JSON.stringify({ tempo, click, notes, loop })); } catch { /* not remembered */ }
}
