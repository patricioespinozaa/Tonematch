/* Where each string and fret is on the guitar. Only numbers: no 3D library and no DOM. */
import {
  ACTION, BOARD_RADIUS, BOARD_TOP, BRIDGE_SPACING, FRET_HEIGHT, FRETS, LAST_FRET_WIDTH,
  NUT_MARGIN, NUT_WIDTH, SCALE, STRINGS,
} from "./spec.js";

const DEAD_X = -11; // on the headstock side of the nut, so that it does not cover an open string
const PRESS_BEHIND = 0.35; // share of the space between frets, measured from the fret pressed

/* Distance from the nut to a fret; 0 is the nut itself. */
export const fretX = (fret) => SCALE * (1 - 2 ** (-fret / 12));

export const boardHalfWidth = (x) => (NUT_WIDTH + (LAST_FRET_WIDTH - NUT_WIDTH) * (x / fretX(FRETS))) / 2;

/* Height of the fingerboard, which is curved from side to side. */
export const boardZ = (y) => BOARD_TOP - BOARD_RADIUS + Math.sqrt(BOARD_RADIUS ** 2 - y ** 2);

/* Side position of a string (1 to 6) at a distance from the nut. */
export function stringY(string, x) {
  const place = (STRINGS + 1) / 2 - string; // 2.5 for the 1st string, -2.5 for the 6th
  const nutSpacing = (NUT_WIDTH - 2 * NUT_MARGIN) / (STRINGS - 1);
  return place * (nutSpacing + (BRIDGE_SPACING - nutSpacing) * (x / SCALE));
}

export function stringZ(string, x) {
  return boardZ(stringY(string, x)) + ACTION.nut + (ACTION.bridge - ACTION.nut) * (x / SCALE);
}

/* What a note of the tab asks for on this neck: "open", "dead", "fret", or "beyond" when the
   guitar has no such fret. */
export function kindOf(fret) {
  if (fret === "x") return "dead";
  const number = Number(fret);
  return number === 0 ? "open" : number <= FRETS ? "fret" : "beyond";
}

/* Point where the finger goes, as [x, y, z], just behind the fret. Open strings are
   marked at the nut and dead ones behind it. Returns null for a fret that the guitar does not
   have: showing it anywhere else would teach a wrong position. */
export function pressPoint(string, fret) {
  const kind = kindOf(fret);
  if (kind === "beyond") return null;
  let x = kind === "dead" ? DEAD_X : 0;
  if (kind === "fret") {
    const wire = fretX(Number(fret));
    x = wire - PRESS_BEHIND * (wire - fretX(Number(fret) - 1));
  }
  const y = stringY(string, x);
  return [x, y, boardZ(y) + FRET_HEIGHT];
}
