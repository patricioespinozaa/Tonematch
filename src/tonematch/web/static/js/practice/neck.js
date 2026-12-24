/* What the fretboard shows at each position: the frets that the hand holds, the ones that come
   next and the part of the neck that a section needs (F0014). No DOM and no sound. */
import { nextSlot, notesAt, sectionOf, trackAt } from "./song.js";

const MIN_FRETS = 12; // a shorter neck would be hard to recognize

/* Frets that the section of a measure uses, without open strings, nor "x", which gives no fret. */
function usedFrets(song, measure, preferred) {
  const { first, last } = sectionOf(song, measure);
  const track = trackAt(song, measure, preferred);
  return song.measures.slice(first, last + 1)
    .flatMap((m) => m.notes.get(track))
    .flatMap((n) => n.frets.map((f) => Number(f.fret)))
    .filter((fret) => fret > 0);
}

/* Highest fret of the section, 0 if it only has open strings. */
export const highestFret = (song, measure, preferred) => Math.max(0, ...usedFrets(song, measure, preferred));

/* First and last fret to draw for the section of a measure, so that the neck stays still while
   the section plays. It starts at the nut unless the section is played further up. */
export function fretWindow(song, measure, preferred) {
  const used = usedFrets(song, measure, preferred);
  const top = Math.max(MIN_FRETS, ...used);
  if (top === MIN_FRETS) return { first: 1, last: MIN_FRETS };
  return { first: Math.max(1, Math.min(Math.min(...used) - 1, top - MIN_FRETS + 1)), last: top };
}

/* Last note that started, while it still rings. It does not look before the start of what
   repeats: what is written there is not what was just played. */
function heldNote(song, { measure, slot }, preferred, loop) {
  const track = trackAt(song, measure, preferred);
  const start = loop === "measure" ? measure : loop === "section" ? sectionOf(song, measure).first : 0;
  let age = slot; // from the start of measure `m` to the position
  for (let m = measure; m >= start && trackAt(song, m, preferred) === track; m--) {
    if (m !== measure) age += song.measures[m].slots;
    const note = song.measures[m].notes.get(track).filter((n) => n.slot <= age).at(-1);
    if (note) return age - note.slot < note.ring ? { note, struck: age === note.slot && !note.tie } : null;
  }
  return null;
}

/* Next note to play, in the order that the repetition gives. A tie is not played again. */
function nextNote(song, position, preferred, loop) {
  let left = song.measures.reduce((sum, m) => sum + m.slots, 0); // a silent loop has no next note
  for (let p = nextSlot(song, position, loop); p && left > 0; p = nextSlot(song, p, loop), left--) {
    const note = notesAt(song, p.measure, preferred).find((n) => n.slot === p.slot && !n.tie);
    if (note) return note;
  }
  return null;
}

/* Returns {held, struck, next}: the note that rings, or null; whether it starts right here; and
   the next one to play, or null at the end. */
export function handAt(song, position, preferred, loop) {
  const held = heldNote(song, position, preferred, loop);
  return { held: held?.note ?? null, struck: !!held?.struck, next: nextNote(song, position, preferred, loop) };
}
