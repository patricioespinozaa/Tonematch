/* Draws the neck in SVG, with the strings in the same order as the tab: the 1st on top (F0014).
   Positions across are percentages, so that it fits any width without shrinking the text. */

const STRINGS = 6;
const TOP = 16; // px, center of the 1st string
const GAP = 25; // px between strings: a mark with its ring fits
const BOTTOM = TOP + GAP * (STRINGS - 1);
const HEIGHT = BOTTOM + 32;
const INLAYS = [3, 5, 7, 9, 12, 15, 17, 19, 21, 24];
const MARK_R = 10;
const RING_R = 12; // the next note stays visible around the one that sounds
const BESIDE = 2; // spaces before the first fret: names and muted strings, then open strings

const stringY = (string) => TOP + GAP * (string - 1);

function shape(tag, attrs = {}, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

function label(x, y, name, text) {
  return shape("text", { x, y, class: name, "text-anchor": "middle", "dominant-baseline": "central" }, text);
}

/* Draws the frets `first` to `last` in `container` and returns {show(hand)}. Before the first
   one go the muted strings, over their names in `tuning` (from 6th to 1st), and the open ones. */
export function drawFretboard(container, { first, last, tuning }) {
  const cells = last - first + 1 + BESIDE;
  const at = (cell) => `${((cell / cells) * 100).toFixed(3)}%`;
  const center = (fret) => at(fret === "x" ? 0.5 : Number(fret) === 0 ? 1.5 : Number(fret) - first + BESIDE + 0.5);
  const line = (name, x1, y1, x2, y2) => shape("line", { class: name, x1, y1, x2, y2 });

  const root = shape("svg", { class: "neck__board", width: "100%", height: HEIGHT, "aria-hidden": "true" });
  root.append(shape("rect", { class: "neck__wood", x: at(BESIDE), y: TOP - 8, width: at(cells - BESIDE), height: BOTTOM - TOP + 16 }));
  for (let fret = first; fret <= last; fret++) {
    const inlay = INLAYS.includes(fret);
    const dots = !inlay ? [] : fret % 12 === 0 ? [1.5, 3.5] : [2.5];
    root.append(...dots.map((row) => shape("circle", { class: "neck__inlay", cx: center(fret), cy: TOP + GAP * row, r: 4 })));
    const wire = at(fret - first + BESIDE + 1);
    root.append(line("neck__fret", wire, TOP - 8, wire, BOTTOM + 8));
    if (inlay || (fret === first && first > 1)) root.append(label(center(fret), BOTTOM + 22, "neck__number", fret));
  }
  root.append(line(first === 1 ? "neck__nut" : "neck__fret", at(BESIDE), TOP - 8, at(BESIDE), BOTTOM + 8));

  const strings = Array.from({ length: STRINGS }, (_, i) => {
    const y = stringY(i + 1);
    root.append(label(at(0.5), y, "neck__name", tuning[STRINGS - 1 - i]));
    return root.appendChild(line("neck__string", at(BESIDE), y, "100%", y));
  });
  const marks = root.appendChild(shape("g"));
  container.replaceChildren(root);

  const mark = (name, r) => ({ string, fret }) => {
    const group = shape("g", { class: `neck__mark neck__mark--${name}` });
    group.append(
      shape("circle", { cx: center(fret), cy: stringY(string), r }),
      label(center(fret), stringY(string), "", fret));
    return group;
  };
  return {
    /* `hand` is what handAt() returns. */
    show({ held, struck, next }) {
      const sounding = new Set(held?.frets.map((f) => f.string));
      strings.forEach((node, i) => node.classList.toggle("is-on", sounding.has(i + 1)));
      marks.replaceChildren(
        ...(next?.frets ?? []).map(mark("next", RING_R)),
        ...(held?.frets ?? []).map(mark(struck ? "now" : "held", MARK_R)));
    },
  };
}
