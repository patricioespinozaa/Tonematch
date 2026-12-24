/* Charts of a report (F0016). They draw what the report says and measure nothing.
   Amber means that something is missing from the user's tone; blue, that it is in excess. */
import { el } from "./dom.js";
import { clamp01, nf0, nf1, nf2, pct, signed } from "./format.js";
import { BANDS } from "./state.js";
import { direction, thresholdOf } from "./wording.js";

const NS = "http://www.w3.org/2000/svg";
const PLOT_W = 1000, PLOT_H = 240; // units of the drawing, which stretches to the width of the card
const LOW_HZ = 90, HIGH_HZ = 9000;
const HZ_LABELS = [[100, "100"], [250, "250"], [500, "500"], [1000, "1k"], [2000, "2k"], [4000, "4k"], [8000, "8k"]];

const scaleLabel = (v) => (v === 0 ? "0" : signed(v).replace(",0", ""));

/* Third-octave curve: difference ± uncertainty and what the knobs explain.
   The labels are HTML so that they keep their size when the drawing shrinks. */
export function renderCurve(node, c) {
  const x = (f) => Math.log(f / LOW_HZ) / Math.log(HIGH_HZ / LOW_HZ);
  const top = Math.max(6, Math.ceil(Math.max(...c.diff_db.map((v, i) => Math.abs(v) + c.sigma_db[i] * 0.5)) / 3) * 3);
  const y = (v) => (top - Math.max(-top, Math.min(top, v))) / (2 * top);
  const points = (values) => c.centers_hz.map((f, i) => `${(x(f) * PLOT_W).toFixed(1)},${(y(values[i]) * PLOT_H).toFixed(1)}`);
  const shape = (tag, attrs) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    return n;
  };

  const levels = [top, top / 2, 0, -top / 2, -top];
  const drawing = shape("svg", { viewBox: `0 0 ${PLOT_W} ${PLOT_H}`, preserveAspectRatio: "none", class: "plot__svg", role: "img" });
  drawing.setAttribute("aria-label", "Diferencia por tercio de octava: "
    + c.centers_hz.map((f, i) => `${f} Hz ${signed(c.diff_db[i])} dB`).join(", "));
  drawing.append(
    ...levels.map((v) => shape("line", { x1: 0, x2: PLOT_W, y1: y(v) * PLOT_H, y2: y(v) * PLOT_H, class: v === 0 ? "curve__zero" : "curve__grid" })),
    shape("polygon", {
      points: [...points(c.diff_db.map((v, i) => v + c.sigma_db[i])), ...points(c.diff_db.map((v, i) => v - c.sigma_db[i])).reverse()].join(" "),
      class: "curve__band",
    }),
    shape("polyline", { points: points(c.fit_db).join(" "), class: "curve__fit" }),
    shape("polyline", { points: points(c.diff_db).join(" "), class: "curve__diff" }));

  node.replaceChildren(
    el("div", { class: "plot__y", "aria-hidden": "true" }, ...levels.map((v) => el("span", { style: `top:${pct(y(v))}` }, scaleLabel(v)))),
    drawing,
    el("div", { class: "plot__x", "aria-hidden": "true" }, ...HZ_LABELS.map(([f, label]) => el("span", { style: `left:${pct(x(f))}` }, label))));
}

/* Difference per band, with its uncertainty shaded. */
export function renderDiverging(node, r) {
  const values = BANDS.map((b) => r.diff.band_db[b.key]);
  const maxAbs = Math.max(8, Math.ceil(Math.max(...values.map(Math.abs)) / 4) * 4);
  const rows = BANDS.map((b, i) => {
    const v = values[i];
    const threshold = thresholdOf(r.summary, b.key);
    const zone = Math.min(threshold / maxAbs, 1) / 2;
    const width = Math.abs(v) / maxAbs / 2;
    const way = direction(v, threshold);
    return el("div", { class: "dv-row" },
      el("div", {}, el("div", { class: "dv-label__name" }, b.name), el("div", { class: "dv-label__hint" }, b.hint)),
      el("div", { class: "dv-track" },
        el("div", { class: "dv-zone", style: `left:${pct(0.5 - zone)};width:${pct(zone * 2)}` }),
        el("div", { class: "dv-axis" }),
        el("div", { class: `dv-bar dv-bar--${v >= 0 ? "pos" : "neg"}${way ? " is-out" : ""}`, style: `left:${pct(v >= 0 ? 0.5 : 0.5 - width)};width:${pct(width)}` })),
      el("span", { class: `dv-value${way ? "" : " is-in"}` }, signed(v)));
  });
  node.setAttribute("aria-label", "Diferencia por banda: " + BANDS.map((b, i) => `${b.name} ${signed(values[i])} dB`).join(", "));
  node.replaceChildren(
    el("div", { class: "dv-row" }, el("span", { class: "dv-spacer" }),
      el("div", { class: "dv-dir" }, el("span", {}, "← te sobra"), el("span", {}, "te falta →")),
      el("span", { class: "dv-spacer" })),
    ...rows);
}

export function renderProfile(node, mine, ref) {
  const FLOOR = -30; // dB: anything lower is drawn as the minimum
  const height = (v) => pct((v - FLOOR) / -FLOOR);
  const bar = (who, name, v) => el("div", { class: `col-pair__${who}`, style: `height:${height(v)}`, title: `${name}: ${nf1.format(v)} dB` });
  node.setAttribute("aria-label", "Energía por banda, tú frente a la referencia: "
    + BANDS.map((b) => `${b.name} ${nf1.format(mine[b.key])} y ${nf1.format(ref[b.key])} dB`).join(", "));
  node.replaceChildren(
    el("div", { class: "cols cols--plot" }, ...BANDS.map((b) =>
      el("div", { class: "col-pair" }, bar("mine", "Tú", mine[b.key]), bar("ref", "Referencia", ref[b.key])))),
    el("div", { class: "cols cols--labels" }, ...BANDS.map((b) => el("span", {}, b.short))));
}

function meter({ name, mine, ref, text, tone, ends }) {
  const known = mine != null && ref != null;
  return el("div", { class: "meter" },
    el("div", { class: "meter__head" },
      el("span", { class: "meter__name" }, name),
      el("span", { class: `meter__value${tone ? ` is-${tone}` : ""}` }, !known && text === "similar" ? "sin medir" : text)),
    el("div", { class: "meter__track" },
      known && el("div", { class: "meter__mark meter__mark--mine", style: `left:${pct(mine)}`, title: "Tú" }),
      known && el("div", { class: "meter__mark meter__mark--ref", style: `left:${pct(ref)}`, title: "Referencia" })),
    el("div", { class: "meter__ends" }, ...ends.map((e) => el("span", {}, e))));
}

/* Saturation, brightness and sustain, on indicative scales (F0009 §9). */
export function renderMeters(node, r) {
  const clip = (crest) => crest == null ? null : clamp01(1 - (crest - 3) / 17); // crest 20 → 3 dB
  const bright = (c) => clamp01(Math.log10(c / 200) / Math.log10(4000 / 200)); // 200 Hz … 4 kHz
  const sustain = (d) => d == null ? null : clamp01(1 - Math.log10(Math.max(d, 1)) / Math.log10(80)); // 80 → 1 dB/s
  const drive = r.character?.drive?.verdict || "similar";
  const dynamics = r.character?.dynamics?.verdict || "similar";

  node.replaceChildren(
    meter({
      name: "Saturación", mine: clip(r.mine.crest_factor_db), ref: clip(r.reference.crest_factor_db),
      text: `${drive === "similar" ? "similar" : `referencia ${drive}`} · cresta ${signed(r.diff.crest_db)} dB`,
      tone: drive === "más saturada" ? "up" : drive === "más limpia" ? "down" : null,
      ends: ["Limpio", "Crunch", "Muy saturado"],
    }),
    meter({
      name: "Brillo", mine: bright(r.mine.spectral_centroid_hz), ref: bright(r.reference.spectral_centroid_hz),
      text: `${nf0.format(r.mine.spectral_centroid_hz)} Hz → ${nf0.format(r.reference.spectral_centroid_hz)} Hz · ×${nf2.format(r.diff.centroid_ratio)}`,
      ends: ["Oscuro", "Brillante"],
    }),
    meter({
      name: "Sustain", mine: sustain(r.mine.dynamics?.sustain_decay_db_s), ref: sustain(r.reference.dynamics?.sustain_decay_db_s),
      text: dynamics === "similar" ? "similar" : `referencia con ${dynamics}`,
      tone: dynamics.startsWith("más") ? "up" : dynamics.startsWith("menos") ? "down" : null,
      ends: ["Notas cortas", "Notas largas"],
    }));
}
