/* Practice settings that this browser remembers. Of a tab it stores only the title. */
import { clampTempo, LOOPS } from "./song.js";

export const NECK_VIEWS = ["2d", "neck", "guitar"]; // 2D fretboard, 3D neck, whole 3D guitar

const KEY = "tonematch.practice.v1";

/* Returns {tempo, tab, click, notes, neck, neckView, loop}. `tempo` is the last one that the user
   picked, and `tab` the tab where they did: another tab starts at its own tempo. */
export function loadPreferences() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(KEY)); } catch { /* no storage or unreadable: defaults */ }
  return {
    tempo: Number.isFinite(saved?.tempo) ? clampTempo(saved.tempo) : null,
    tab: typeof saved?.tab === "string" ? saved.tab : null,
    click: saved?.click !== false,
    notes: saved?.notes !== false,
    neck: saved?.neck !== false,
    neckView: NECK_VIEWS.includes(saved?.neckView) ? saved.neckView : "2d",
    loop: LOOPS.includes(saved?.loop) ? saved.loop : "section",
  };
}

export function savePreferences({ tempo, tab, click, notes, neck, neckView, loop }) {
  try { localStorage.setItem(KEY, JSON.stringify({ tempo, tab, click, notes, neck, neckView, loop })); } catch { /* not remembered */ }
}
