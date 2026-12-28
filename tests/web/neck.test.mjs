// What the fretboard shows, without a browser (F0014). Run by test_practice.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { fretWindow, handAt, highestFret } from "../../src/tonematch/web/static/js/practice/neck.js";
import { buildSong } from "../../src/tonematch/web/static/js/practice/song.js";

const read = (name) => buildSong(JSON.parse(readFileSync(new URL(`../../examples/tabs/${name}`, import.meta.url), "utf8")));
const riff = read("riff-de-ejemplo.json");
const techniques = read("tecnicas.json");

/* A song of 2/4 measures: each one lists its notes as [slot, string, fret, more fields]. */
const make = (measures, sections) => buildSong({
  title: "t", tuning: ["E", "A", "D", "G", "B", "E"], base_bpm: 80, tracks: [{ id: "g", name: "G" }], sections,
  measures: measures.map((notes, i) => ({
    number: i + 1, time: "2/4",
    notes: notes.map(([slot, string, fret, more]) => ({ track: "g", slot, frets: [[string, fret]], ...more })),
  })),
});
const pairs = (note) => note && note.frets.map((f) => [f.string, f.fret]);
const look = (song, measure, slot, loop = "none", track = null) => {
  const { held, struck, next } = handAt(song, { measure, slot }, track, loop);
  return [pairs(held), struck, pairs(next)];
};

test("R-01: a note is struck on its slot and held until the next one", () => {
  assert.deepEqual(look(riff, 0, 4), [[[5, "2"]], true, [[6, "0"]]]);
  assert.deepEqual(look(riff, 0, 5), [[[5, "2"]], false, [[6, "0"]]]);
  assert.deepEqual(look(riff, 0, 6), [[[6, "0"]], true, [[6, "0"]]]);
});

test("R-01: a chord shows all its strings, muted ones too", () => {
  assert.deepEqual(look(techniques, 0, 0)[0], [[6, "0"], [5, "0"], [4, "0"]]);
  assert.deepEqual(look(techniques, 0, 0)[2], [[6, "x"], [5, "x"]]);
});

test("R-01: a tie is held, not struck, and is never the next note", () => {
  assert.deepEqual(look(techniques, 2, 0)[2], [[3, "11"]]);
  assert.deepEqual(look(techniques, 2, 4), [[[3, "12"]], false, [[3, "11"]]]);
});

test("R-01: a note rings into the next measure, and stops after 16 slots", () => {
  const song = make([[[4, 5, "3"]], [], [], []]);
  assert.deepEqual(look(song, 1, 3)[0], [[5, "3"]]);
  assert.deepEqual(look(song, 2, 3)[0], [[5, "3"]]);
  assert.equal(look(song, 2, 4)[0], null);
  assert.equal(look(song, 0, 3)[0], null);
});

test("R-01: what is written before a loop is not held inside it", () => {
  const song = make([[[4, 5, "3"]], [[4, 4, "2"]]], [{ name: "A", from: 1, to: 1 }, { name: "B", from: 2, to: 2 }]);
  assert.deepEqual(look(song, 1, 0, "song")[0], [[5, "3"]]);
  assert.equal(look(song, 1, 0, "section")[0], null);
  assert.equal(look(song, 1, 0, "measure")[0], null);
});

test("R-01: it follows the chosen guitar", () => {
  assert.deepEqual(look(riff, 0, 4, "none", "g2"), [[[4, "5"]], true, [[4, "7"]]]);
});

test("R-02: the next note follows the repetition", () => {
  const song = make([[[0, 6, "1"]], [[0, 6, "2"]], [[0, 6, "3"]]], [{ name: "A", from: 1, to: 2 }, { name: "B", from: 3, to: 3 }]);
  const next = (loop) => look(song, 1, 4, loop)[2];
  assert.deepEqual(next("measure"), [[6, "2"]]);
  assert.deepEqual(next("section"), [[6, "1"]]);
  assert.deepEqual(next("song"), [[6, "3"]]);
  assert.deepEqual(look(song, 2, 4, "song")[2], [[6, "1"]]);
  assert.equal(look(song, 2, 4, "none")[2], null);
});

test("R-02: a loop without notes has no next one", () => {
  assert.deepEqual(look(make([[], [[0, 6, "1"]]]), 0, 0, "measure"), [null, false, null]);
});

test("R-03: the neck covers the section, with at least 12 frets", () => {
  assert.deepEqual(fretWindow(riff, 0, null, "section"), { first: 1, last: 12 });
  assert.deepEqual(fretWindow(make([[[0, 6, "0"], [2, 6, "x"]]]), 0, null, "section"), { first: 1, last: 12 });
  assert.deepEqual(fretWindow(make([[[0, 1, "14"], [2, 1, "17"], [4, 6, "0"]]]), 0, null, "section"), { first: 6, last: 17 });
  assert.deepEqual(fretWindow(make([[[0, 1, "3"], [2, 1, "17"]]]), 0, null, "section"), { first: 2, last: 17 });
});

test("R-03: the neck includes what is seen of the sections beside it", () => {
  const song = make([[[0, 6, "3"]], [[2, 1, "15"]], [[0, 6, "1"]]],
    [{ name: "A", from: 1, to: 1 }, { name: "B", from: 2, to: 2 }, { name: "C", from: 3, to: 3 }]);
  assert.deepEqual(fretWindow(song, 0, null, "section"), { first: 1, last: 12 });
  assert.deepEqual(fretWindow(song, 0, null, "song"), { first: 2, last: 15 }); // B comes next
  assert.deepEqual(fretWindow(song, 1, null, "section"), { first: 4, last: 15 });
  assert.deepEqual(fretWindow(song, 1, null, "none"), { first: 1, last: 15 }); // A rings, C comes next
});

test("R-11: the highest fret of the section, without open and dead strings", () => {
  assert.equal(highestFret(make([[[0, 1, "14"], [2, 6, "0"], [4, 6, "x"]]]), 0, null), 14);
  assert.equal(highestFret(make([[[0, 6, "0"], [2, 6, "x"]]]), 0, null), 0);
});
