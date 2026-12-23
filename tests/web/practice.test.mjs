// Logic of the practice view that needs no browser (F0012). Run by test_practice.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { validateTab } from "../../src/tonematch/web/static/js/practice/schema.js";
import {
  buildSong, clampTempo, measureTempo, neighborNote, nextSlot, notesAt, openStrings, slotSeconds, syllable, trackAt,
} from "../../src/tonematch/web/static/js/practice/song.js";

const read = (path) => JSON.parse(readFileSync(new URL(`../../examples/tabs/${path}`, import.meta.url), "utf8"));
const song = buildSong(read("riff-de-ejemplo.json"));

test("R-02: the browser reports the same errors as Python", () => {
  for (const [name, expected] of Object.entries(read("invalid/expected.json"))) {
    const found = validateTab(read(`invalid/${name}`)).map((e) => (e.path ? `${e.path}: ${e.message}` : e.message));
    assert.deepEqual(found, expected, name);
  }
});

test("the examples are valid in the browser too", () => {
  for (const name of ["riff-de-ejemplo.json", "tecnicas.json"]) assert.deepEqual(validateTab(read(name)), []);
});

test("a tab cannot use names of Object.prototype as fields or tracks", () => {
  const tab = read("tecnicas.json");
  tab.measures[0].time = "toString";
  tab.measures[0].notes[0].track = "__proto__";
  assert.deepEqual(validateTab(tab).map((e) => e.path), ["measures[0].time", "measures[0].notes[0].track"]);
});

test("R-05: a 2/4 measure at 68 with base 85 and the control at 60 lasts 2 beats at 48 BPM", () => {
  assert.equal(song.measures[4].slots, 8);
  assert.equal(measureTempo(song, 4, 60), 48);
  assert.ok(Math.abs(8 * slotSeconds(song, 4, 60) - (2 * 60) / 48) < 1e-12);
});

test("a tempo change lasts until the next one", () => {
  const tab = read("tecnicas.json");
  tab.measures[1].bpm = 35;
  assert.deepEqual(buildSong(tab).measures.map((m) => m.bpm), [70, 35, 35, 35]);
});

test("R-06: the gallop is counted 1, y, a", () => {
  assert.deepEqual([0, 2, 3, 4, 13].map(syllable), ["1", "y", "a", "2", "e"]);
});

test("R-07: where each kind of repetition leads", () => {
  const end = (measure) => ({ measure, slot: song.measures[measure].slots - 1 });
  assert.deepEqual(nextSlot(song, end(0), "measure"), { measure: 0, slot: 0 });
  assert.deepEqual(nextSlot(song, end(0), "section"), { measure: 1, slot: 0 });
  assert.deepEqual(nextSlot(song, end(1), "section"), { measure: 0, slot: 0 });
  assert.deepEqual(nextSlot(song, end(1), "song"), { measure: 2, slot: 0 });
  assert.deepEqual(nextSlot(song, end(4), "song"), { measure: 0, slot: 0 });
  assert.equal(nextSlot(song, end(4), "none"), null);
});

test("R-08: notes before and after, across measures", () => {
  assert.deepEqual(neighborNote(song, { measure: 0, slot: 14 }, 1), { measure: 1, slot: 0 });
  assert.deepEqual(neighborNote(song, { measure: 1, slot: 0 }, -1), { measure: 0, slot: 14 });
  assert.deepEqual(neighborNote(song, { measure: 0, slot: 5 }, -1), { measure: 0, slot: 4 });
  assert.equal(neighborNote(song, { measure: 0, slot: 0 }, -1), null);
  assert.equal(neighborNote(song, { measure: 4, slot: 4 }, 1), null);
});

test("R-09: the tempo stays between 40 and 200", () => {
  assert.deepEqual([35, 40, 205].map(clampTempo), [40, 40, 200]);
});

test("R-11: the preferred guitar plays where the section has it", () => {
  assert.equal(trackAt(song, 0, null), "g1");
  assert.equal(trackAt(song, 0, "g2"), "g2");
  assert.equal(trackAt(song, 2, "g2"), "g1");
  assert.equal(notesAt(song, 0, "g2")[1].frets[0].string, 4);
});

test("without sections, the whole tab is one, with the guitars that play", () => {
  const { sections } = buildSong(read("tecnicas.json"));
  assert.deepEqual(sections, [{ name: "Toda la tab", first: 0, last: 3, tracks: ["g"] }]);
});

test("open strings take the pitch nearest to the standard tuning", () => {
  assert.deepEqual(openStrings(["E", "A", "D", "G", "B", "E"]), [40, 45, 50, 55, 59, 64]);
  assert.deepEqual(openStrings(["D", "A", "D", "F#", "A", "D"]), [38, 45, 50, 54, 57, 62]);
  assert.deepEqual(openStrings(["Eb", "Ab", "Db", "Gb", "Bb", "Eb"]), [39, 44, 49, 54, 58, 63]);
  assert.deepEqual(openStrings(["B", "E", "A", "D", "F#", "B"]), [35, 40, 45, 50, 54, 59]);
  assert.equal(openStrings(["Cb", "A", "D", "G", "B", "E"])[0], 35);
});

test("a note rings until the next one, and a tie extends it", () => {
  const riff = notesAt(song, 1);
  assert.equal(riff.find((n) => n.slot === 4).ring, 2);
  assert.equal(riff.find((n) => n.slot === 8).ring, 8); // the tie on slot 12 does not cut it
  assert.equal(notesAt(song, 4)[0].ring, 8);
});
