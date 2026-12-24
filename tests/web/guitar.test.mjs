/* Positions on the neck of the 3D guitar (F0014). Run with: node --test tests/web/guitar.test.mjs */
import assert from "node:assert/strict";
import { test } from "node:test";

const base = "../../src/tonematch/web/static/js/practice/guitar/";
const { boardHalfWidth, fretX, kindOf, pressPoint, stringY } = await import(`${base}geometry.js`);
const { BRIDGE_SPACING, FRETS, LAST_FRET_WIDTH, NUT_WIDTH, SCALE } = await import(`${base}spec.js`);

const near = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-6, `${actual} != ${expected}`);

test("the 12th fret halves the string and the 0 is the nut", () => {
  near(fretX(0), 0);
  near(fretX(12), SCALE / 2);
});

test("the neck has its published widths", () => {
  near(boardHalfWidth(0) * 2, NUT_WIDTH);
  near(boardHalfWidth(fretX(FRETS)) * 2, LAST_FRET_WIDTH);
});

test("the 1st string is on top and the 6th below, as in the tab", () => {
  assert.ok(stringY(1, 0) > stringY(6, 0));
  near(stringY(1, SCALE) - stringY(2, SCALE), BRIDGE_SPACING);
});

test("every fret is pressed between its two wires and on its string", () => {
  for (let string = 1; string <= 6; string++) {
    for (let fret = 1; fret <= FRETS; fret++) {
      const [x, y] = pressPoint(string, String(fret));
      assert.ok(x > fretX(fret - 1) && x < fretX(fret));
      near(y, stringY(string, x));
      assert.ok(Math.abs(y) < boardHalfWidth(x));
    }
  }
});

test("open strings are marked at the nut and dead ones behind it", () => {
  assert.deepEqual([kindOf("0"), kindOf("x")], ["open", "dead"]);
  assert.equal(pressPoint(3, "0")[0], 0);
  assert.ok(pressPoint(3, "x")[0] < 0);
});

test("a fret that the guitar does not have is not placed anywhere", () => {
  assert.equal(kindOf(String(FRETS)), "fret");
  assert.equal(kindOf(String(FRETS + 1)), "beyond");
  assert.equal(pressPoint(1, String(FRETS + 1)), null);
});
