/* Draws a section of the tab: one block per measure with its notes, count and palm mute.
   The notes are buttons, not an SVG drawing, so the keyboard and screen readers reach them. */
import { el } from "../dom.js";
import { pct } from "../format.js";
import { measureTempo, notesAt, syllable } from "./song.js";

const SLIDE_MARKS = { in: "/", out_down: "↘", out_up: "↗" };
const SLIDE_NAMES = { in: "entra con slide", out_down: "sale con slide hacia abajo", out_up: "sale con slide hacia arriba" };

const kind = (note) => (note.tie ? "tie" : note.mute ? "mute" : "open");

/* Techniques of a note in words: "con palm mute, entra con slide". */
export function describe(note) {
  if (note.tie) return "ligada, no la toques";
  return [
    note.mute ? "con palm mute" : "abierta",
    note.grace && `con adorno desde el traste ${note.grace}`,
    note.slide && SLIDE_NAMES[note.slide],
    note.vibrato && "con vibrato",
    note.legato && "ligada a la siguiente",
  ].filter(Boolean).join(", ");
}

/* Strings and frets of a note: "6ª cuerda, traste 3", or "cuerdas 6-5, trastes 3-5" in a chord. */
export function stringsAndFrets({ frets }) {
  if (frets.length === 1) return `${frets[0].string}ª cuerda, traste ${frets[0].fret}`;
  return `cuerdas ${frets.map((f) => f.string).join("-")}, trastes ${frets.map((f) => f.fret).join("-")}`;
}

/* Marks that this song uses and that need an explanation besides the three basic ones. */
export function techniquesUsed(song) {
  const notes = song.measures.flatMap((m) => [...m.notes.values()].flat());
  return [
    notes.some((n) => n.legato) && "⌒ Ligado: solo suena con la mano del mástil",
    notes.some((n) => n.slide) && "/ ↘ ↗ Slide",
    notes.some((n) => n.vibrato) && "~ Vibrato",
    notes.some((n) => n.grace) && "Número pequeño: adorno antes de la nota",
    notes.some((n) => n.frets.some((f) => f.fret === "x")) && "x Cuerda apagada",
  ].filter(Boolean);
}

/* Runs of palm muted notes, as [first slot, last slot]. */
function muteRuns(notes) {
  const runs = [];
  let open = false;
  for (const n of notes) {
    if (n.mute && open) runs.at(-1)[1] = n.slot;
    else if (n.mute) runs.push([n.slot, n.slot]);
    open = n.mute;
  }
  return runs;
}

/* Small signs above a note. They stay out of its box, which has to fit in one sixteenth. */
const signs = (note) => [note.grace, SLIDE_MARKS[note.slide], note.vibrato && "~"].filter(Boolean).join("");

function noteButtons(note, center, onPick) {
  return note.frets.map(({ string, fret }) => {
    const fretName = fret === "x" ? "Cuerda apagada" : `Traste ${fret}`;
    return el("button", {
      type: "button", class: `note note--${kind(note)}`,
      style: `left:${center};top:${pct((string - 1) / 5)}`,
      "aria-label": `${fretName}, cuerda ${string}, ${describe(note)}`, onclick: onPick,
    }, fret, signs(note) && el("small", {}, signs(note)));
  });
}

function drawMeasure(measure, notes, tempoText, seek) {
  const at = (slot) => pct(slot / measure.slots);
  const center = (slot) => pct((slot + 0.5) / measure.slots);
  const cursor = el("div", { class: "staff__cursor", hidden: true });
  const marks = new Map(); // slot → elements that light up with it
  const buttons = [];
  const counts = [];
  for (const note of notes) {
    const drawn = noteButtons(note, center(note.slot), () => seek(note.slot));
    const count = el("span", { style: `left:${center(note.slot)}` }, syllable(note.slot));
    buttons.push(...drawn);
    counts.push(count);
    marks.set(note.slot, [...drawn, count]);
  }
  const slurs = notes.filter((n) => n.legato).map((n) => {
    const next = notes.find((m) => m.slot > n.slot);
    const end = next?.slot ?? measure.slots - 0.5;
    const high = signs(n) || (next && signs(next)) ? " slur--high" : "";
    const top = (Math.min(...n.frets.map((f) => f.string)) - 1) / 5;
    return el("div", { class: `slur${high}`, style: `left:${center(n.slot)};width:${at(end - n.slot)};top:${pct(top)}` });
  });
  const name = `Compás ${measure.number}`;
  const node = el("section", { class: "measure", "aria-label": name },
    el("div", { class: "measure__head" },
      el("button", { type: "button", class: "measure__btn", onclick: () => seek(0) }, name),
      el("span", { class: "muted small" }, `${measure.time}${tempoText}`)),
    el("div", { class: "staff" },
      el("div", { class: "staff__lines" }, ...Array.from({ length: 6 }, () => el("i"))),
      cursor, ...slurs, ...buttons),
    el("div", { class: "count", "aria-hidden": "true" }, ...counts),
    el("div", { class: "pm", "aria-hidden": "true" }, ...muteRuns(notes).map(([first, last]) =>
      el("span", { style: `left:${at(first)};width:${at(last - first + 1)}` }, "P.M."))));
  return {
    node,
    light(slot, on) {
      cursor.hidden = !on;
      if (on) cursor.setAttribute("style", `left:${at(slot)};width:${at(1)}`);
      marks.get(slot)?.forEach((m) => m.classList.toggle("is-on", on));
    },
  };
}

/* Draws a section in `container` and returns {moveTo(position), node(measure)}.
   `onSeek` receives the position of the note or measure that was clicked. */
export function drawSection(container, { song, section, track, tempo }, onSeek) {
  const drawn = new Map();
  for (let i = section.first; i <= section.last; i++) {
    const measure = song.measures[i];
    const bpm = Math.round(measureTempo(song, i, tempo));
    const change = measure.bpm === song.baseBpm ? ""
      : ` · ${measure.bpm < song.baseBpm ? "baja" : "sube"} a ${bpm} BPM`;
    drawn.set(i, drawMeasure(measure, notesAt(song, i, track), change, (slot) => onSeek({ measure: i, slot })));
  }
  container.replaceChildren(...[...drawn.values()].map((d) => d.node));
  let current = null;
  return {
    moveTo(next) {
      if (current) drawn.get(current.measure).light(current.slot, false);
      drawn.get(next.measure).light(next.slot, true);
      current = next;
    },
    node: (measure) => drawn.get(measure).node,
  };
}
