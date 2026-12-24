/* Drawing of the setup of a song (F0015): amp, pedal chain, fine adjustments and warnings.
   It receives the JSON of a sheet and returns nodes. It does not decide what is a mistake. */
import { el } from "../dom.js";

const nf = new Intl.NumberFormat("es", { maximumFractionDigits: 3, useGrouping: false });
const KNOB_MAX = 10;
const KNOB_TURN = 270; // degrees between 0 and 10, from bottom left to bottom right

export const upperFirst = (text) => text.charAt(0).toUpperCase() + text.slice(1);
export const shown = (value) => (typeof value === "number" ? nf.format(value) : value);

export function tempoText(tempo) {
  return tempo.map(({ from_measure: from, bpm }, i) =>
    `${shown(bpm)} BPM${i || from > 1 ? ` desde el compás ${from}` : ""}`).join(" · ");
}

function onDial(value, radius) {
  const angle = ((value / KNOB_MAX) * KNOB_TURN - KNOB_TURN / 2) * (Math.PI / 180);
  return [32 + radius * Math.sin(angle), 32 - radius * Math.cos(angle)].map((n) => n.toFixed(1)).join(" ");
}

/* Paths of a knob in a 64 px square. Without `mark` if the value is not on a 0 to 10 scale. */
export function knobPaths(value) {
  const arc = (to) => `M${onDial(0, 24)}A24 24 0 ${(to / KNOB_MAX) * KNOB_TURN > 180 ? 1 : 0} 1 ${onDial(to, 24)}`;
  const track = arc(KNOB_MAX);
  if (!(value >= 0 && value <= KNOB_MAX)) return { track };
  return { track, value: value > 0 ? arc(value) : null, mark: `M${onDial(value, 5)}L${onDial(value, 14)}` };
}

function knob({ name, value }) {
  const paths = knobPaths(value);
  const dial = document.createElement("template");
  dial.innerHTML = '<svg width="64" height="64" viewBox="0 0 64 64" aria-hidden="true">'
    + `<path class="knob__track" d="${paths.track}"/>`
    + (paths.value ? `<path class="knob__val" d="${paths.value}"/>` : "")
    + '<circle class="knob__cap" cx="32" cy="32" r="16"/>'
    + (paths.mark ? `<path class="knob__mark" d="${paths.mark}"/>` : "")
    + "</svg>";
  return el("li", { class: "knob" }, dial.content.firstChild,
    el("span", { class: "knob__value" }, shown(value)), el("span", { class: "knob__name" }, name));
}

export function drawAmp({ channel, controls }) {
  return [
    el("div", { class: "amp__channel" }, el("span", { class: "muted small" }, "Canal"), el("strong", {}, channel)),
    controls.length ? el("ul", { class: "knobs" }, ...controls.map(knob)) : null,
  ].filter(Boolean);
}

function param({ name, value, percent }) {
  return el("div", {}, el("dt", {}, name), el("dd", {}, shown(value)),
    percent == null ? null : el("span", { class: "params__bar" }, el("span", { style: `width: ${percent}%` })));
}

export function drawChain(chain) {
  return chain.map(({ block, role, params }, i) =>
    el("li", { class: "block" },
      el("div", { class: "block__head" },
        el("span", { class: "block__n" }, String(i + 1)),
        el("span", { class: "block__name" }, block),
        el("span", { class: "block__role" }, role || "no está en el catálogo")),
      params.length ? el("dl", { class: "params" }, ...params.map(param)) : null));
}

export function drawTweaks(tweaks) {
  return tweaks.map((t) => el("li", {},
    el("span", { class: "tweaks__if" }, upperFirst(t.if)),
    el("span", { class: "tweaks__then" }, upperFirst(t.then))));
}

/* Warnings first, then the notes, such as the delay times. */
export function drawIssues(issues) {
  const warnings = issues.filter((i) => i.level === "warning");
  return [
    ...(warnings.length
      ? warnings.map((i) => el("div", { class: "lint" }, el("span", { class: "lint__rule" }, i.rule), el("p", {}, i.message)))
      : [el("p", {}, "Sin avisos.")]),
    ...issues.filter((i) => i.level === "info").map((i) => el("p", { class: "muted small" }, i.message)),
  ];
}
