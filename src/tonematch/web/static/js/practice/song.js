/* A validated tab as the player and the sheet use it: measures with their notes by guitar,
   where each step leads and how long it lasts. No DOM and no sound. */
import { BEATS, DEFAULT_TIME, SLOTS_PER_BEAT } from "./schema.js";

export const MIN_TEMPO = 40;
export const MAX_TEMPO = 200;
export const LOOPS = ["measure", "section", "song", "none"];

const SYLLABLES = ["", "e", "y", "a"]; // what to count on each sixteenth note; the beat says its number
const STANDARD = ["E", "A", "D", "G", "B", "E"]; // from the 6th to the 1st string
const STANDARD_MIDI = [40, 45, 50, 55, 59, 64];
const SEMITONES = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const MAX_RISE = 3; // semitones
const MAX_RING_SLOTS = 16; // a note does not ring for longer than a 4/4 measure

export const clampTempo = (bpm) => Math.max(MIN_TEMPO, Math.min(MAX_TEMPO, Math.round(bpm)));
export const isStandardTuning = (tuning) => tuning.every((name, i) => name === STANDARD[i]);

/* What to say on a slot: "1", "e", "y", "a", "2"… */
export function syllable(slot) {
  return SYLLABLES[slot % SLOTS_PER_BEAT] || String(slot / SLOTS_PER_BEAT + 1);
}

/* MIDI note of each open string. The tab gives no octave. Strings are tuned down far more
   than up, because they would break: up to MAX_RISE above the standard tuning, else below it. */
export function openStrings(tuning) {
  return tuning.map((name, i) => {
    const pitch = SEMITONES[name[0]] + (name[1] === "#" ? 1 : name[1] === "b" ? -1 : 0);
    const up = (((pitch - STANDARD_MIDI[i]) % 12) + 12) % 12;
    return STANDARD_MIDI[i] + (up > MAX_RISE ? up - 12 : up);
  });
}

/* Slots from a note until the next one that is played, so that ties extend it. */
function ringSlots(measures, track, index, slot) {
  let length = 0;
  let from = slot + 1;
  for (let i = index; i < measures.length && length < MAX_RING_SLOTS; i++, from = 0) {
    const next = measures[i].notes.get(track).find((n) => n.slot >= from && !n.tie);
    if (next) return Math.min(MAX_RING_SLOTS, length + next.slot - from + 1);
    length += measures[i].slots - from;
  }
  return Math.min(MAX_RING_SLOTS, length + 1);
}

/* Turns a tab without errors into a song. Measures and sections use indexes from 0. */
export function buildSong(tab) {
  let bpm = tab.base_bpm;
  const measures = tab.measures.map((m) => {
    bpm = m.bpm ?? bpm; // a tempo change lasts until the next one
    const time = m.time ?? DEFAULT_TIME;
    const notes = new Map(tab.tracks.map((t) => [t.id, []]));
    for (const n of m.notes ?? []) {
      notes.get(n.track).push({
        slot: n.slot,
        frets: n.frets.map(([string, fret]) => ({ string, fret })),
        mute: !!n.mute, tie: !!n.tie, legato: !!n.legato_next, vibrato: !!n.vibrato,
        grace: n.grace ?? null, slide: n.slide ?? null, hint: n.hint ?? null,
      });
    }
    for (const list of notes.values()) list.sort((a, b) => a.slot - b.slot);
    return { number: m.number, time, slots: BEATS[time] * SLOTS_PER_BEAT, bpm, notes };
  });
  measures.forEach((m, i) => {
    for (const [track, list] of m.notes) for (const n of list) n.ring = ringSlots(measures, track, i, n.slot);
  });

  const sections = (tab.sections ?? [{ name: "Toda la tab", from: 1, to: measures.length }]).map((s) => {
    const first = s.from - 1;
    const last = s.to - 1;
    const used = tab.tracks.map((t) => t.id)
      .filter((id) => measures.slice(first, last + 1).some((m) => m.notes.get(id).length));
    return { name: s.name, first, last, tracks: s.tracks ?? (used.length ? used : [tab.tracks[0].id]) };
  });
  return {
    title: tab.title, artist: tab.artist ?? null, tuning: tab.tuning, baseBpm: tab.base_bpm,
    openStrings: openStrings(tab.tuning), tracks: tab.tracks, sections, measures,
  };
}

export const sectionOf = (song, measure) => song.sections.find((s) => measure >= s.first && measure <= s.last);

/* Guitar to show and play in a measure: the preferred one if its section has it, else the first. */
export function trackAt(song, measure, preferred) {
  const { tracks } = sectionOf(song, measure);
  return tracks.includes(preferred) ? preferred : tracks[0];
}

export function notesAt(song, measure, preferred) {
  return song.measures[measure].notes.get(trackAt(song, measure, preferred));
}

/* Tempo that sounds in a measure: the tab's changes apply in proportion to the control. */
export const measureTempo = (song, measure, tempo) => (tempo * song.measures[measure].bpm) / song.baseBpm;

export const slotSeconds = (song, measure, tempo) => 60 / measureTempo(song, measure, tempo) / SLOTS_PER_BEAT;

/* Position after one slot, or null at the end of a song that does not repeat. */
export function nextSlot(song, { measure, slot }, loop) {
  if (slot + 1 < song.measures[measure].slots) return { measure, slot: slot + 1 };
  if (loop === "measure") return { measure, slot: 0 };
  const section = sectionOf(song, measure);
  if (loop === "section" && measure === section.last) return { measure: section.first, slot: 0 };
  if (measure + 1 < song.measures.length) return { measure: measure + 1, slot: 0 };
  return loop === "song" ? { measure: 0, slot: 0 } : null;
}

/* Start of the note that sounds at a position: the last one played, or the position itself. */
export function currentNote(song, position, preferred) {
  const onNote = notesAt(song, position.measure, preferred).some((n) => n.slot === position.slot);
  return onNote ? position : neighborNote(song, position, -1, preferred) ?? position;
}

/* Previous (-1) or next (1) note from a position; null if there is none. */
export function neighborNote(song, { measure, slot }, direction, preferred) {
  for (let m = measure; m >= 0 && m < song.measures.length; m += direction) {
    const slots = notesAt(song, m, preferred).map((n) => n.slot);
    const found = m !== measure ? slots.at(direction > 0 ? 0 : -1)
      : direction > 0 ? slots.find((s) => s > slot) : slots.filter((s) => s < slot).at(-1);
    if (found !== undefined) return { measure: m, slot: found };
  }
  return null;
}
