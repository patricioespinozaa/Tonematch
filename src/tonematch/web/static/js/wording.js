/* Sentences that sum up a report or a set of takes (F0016). Pure: they need no page. */
import { nf0, nf1, signed } from "./format.js";
import { BANDS } from "./state.js";

const NOTHING_TO_ADD = new Set(["similar", "sin medir"]);

/* How each control reads in a sentence. The knobs of the amp keep their name. */
const NAMES = {
  compressor: "el compresor",
  graphic_eq: "el EQ gráfico",
  reverb: "la reverb",
};
/* Effects that the reference has and the user does not: they are added, not raised. */
const ADDED = { Delay: "un delay", "Trémolo": "un trémolo", Chorus: "un chorus" };

function order(s) {
  const up = s.action === "subir";
  if (up && ADDED[s.control]) return { verb: "agrega", what: ADDED[s.control] };
  if (s.control_id === "modulation") return { verb: "baja", what: "la modulación" };
  const name = NAMES[s.control_id] ?? s.control;
  const where = s.control_id === "graphic_eq" && s.value_num ? ` en ${hertz(s.value_num)}` : "";
  return { verb: up ? "sube" : "baja", what: name + where };
}

function hertz(f) {
  if (f < 1000) return `${nf0.format(f)} Hz`;
  return `${f % 1000 ? nf1.format(f / 1000) : nf0.format(f / 1000)} kHz`;
}

const capital = (text) => text[0].toUpperCase() + text.slice(1);

/** Threshold of a band in dB; inside it there is nothing to change. */
export function thresholdOf(summary, band) {
  return summary.band_thresholds_db?.[band] ?? summary.band_threshold_db ?? 2;
}

/** "up" if the band is missing from the user's tone, "down" if it is in excess, null if it is fine. */
export function direction(value, threshold) {
  if (Math.abs(value) < threshold) return null;
  return value > 0 ? "up" : "down";
}

/** Title of the report: what to move first and next. */
export function reportTitle(report) {
  const [first, second] = report.suggestions.map(order);
  if (!first) {
    return bandsOut(report).length
      ? "Lo que queda no se arregla con las perillas"
      : "Tu tono ya se parece a la referencia";
  }
  if (!second) return `${capital(first.verb)} ${first.what}`;
  const next = second.verb === first.verb ? second.what : `${second.verb} ${second.what}`;
  return `${capital(first.verb)} ${first.what} y después ${next}`;
}

/** Explanation of a report without suggestions. */
export function nothingToMove(report) {
  const out = bandsOut(report);
  if (!out.length) {
    return "Todas las bandas están dentro del umbral y la saturación y la dinámica coinciden. Lo que queda depende más de la guitarra y la mezcla que del patch.";
  }
  const list = out.map((b) => `${b.name} (${signed(b.value)} dB)`).join(", ");
  return `Quedan fuera del umbral: ${list}. No hay un cambio claro que lo corrija: depende más de la guitarra, la mezcla o el pasaje que tocaste.`;
}

function bandsOut(report) {
  return BANDS
    .map((b) => ({ ...b, value: report.diff.band_db[b.key] }))
    .filter((b) => direction(b.value, thresholdOf(report.summary, b.key)));
}

/** The band that is missing the most and the one in excess the most. */
export function bandsTitle(report) {
  const out = bandsOut(report);
  const missing = out.filter((b) => b.value > 0).sort((a, b) => b.value - a.value)[0];
  const excess = out.filter((b) => b.value < 0).sort((a, b) => a.value - b.value)[0];
  const say = (verb, b) => `${b.key === "presence" ? `le ${verb}` : `le ${verb}n`} ${b.name.toLowerCase()}`;
  const parts = [missing && say("falta", missing), excess && say("sobra", excess)].filter(Boolean);
  return parts.length ? `A tu tono ${parts.join(" y ")}` : "Tus bandas están dentro del umbral";
}

/** Heading of the folded effects: what is different, or that nothing is. */
export function effectsTitle(fx) {
  const found = [fx.reverb.verdict, fx.delay.verdict, fx.modulation.verdict].filter((v) => !NOTHING_TO_ADD.has(v));
  if (found.length) return `Efectos: referencia con ${found.join(" y ")}`;
  const missing = [["reverb", fx.reverb.verdict], ["modulación", fx.modulation.verdict]]
    .filter(([, verdict]) => verdict === "sin medir").map(([name]) => name);
  return missing.length ? `Efectos: sin diferencias claras; falta medir ${missing.join(" y ")}` : "Efectos: sin diferencias claras";
}

export const distanceOf = (take) => take.distance_db ?? take.mean_abs_db;
export const goalOf = (takes) => distanceOf(takes[0]) / 2;

/** Title and explanation of Iteraciones, from the oldest take to the last one. */
export function progress(takes) {
  const all = takes.map(distanceOf);
  const first = all[0], last = all[all.length - 1], goal = goalOf(takes);
  if (all.length === 1) {
    return {
      title: `Empiezas a ${nf1.format(first)} dB de la referencia`,
      detail: "Sube otra toma con las mismas referencias para ver si te acercas.",
    };
  }
  const change = first > 0 ? Math.round(Math.abs(last - first) / first * 100) : 100;
  const same = last === first || !change;
  const detail = same ? "La última toma está a la misma distancia que la primera."
    : first > 0 ? `Estás un ${change} % más ${last < first ? "cerca" : "lejos"} que en la primera.`
      : "Estás más lejos que en la primera.";
  if (last <= goal) return { title: `Llegaste al objetivo en la toma ${all.findIndex((d) => d <= goal) + 1}`, detail };
  if (same) return { title: "Sigues a la misma distancia", detail };
  return { title: last < first ? "Te estás acercando" : "Te alejaste de la referencia", detail };
}

/** What was done after a take and what it changed. `next` is the following take, if any. */
export function takeStory(take, next) {
  const applied = new Set(take.applied || []);
  const names = (keep) => take.suggestions.filter((_, i) => keep(i)).join(", ");
  const done = names((i) => applied.has(i));
  const left = names((i) => !applied.has(i));
  const changes = done ? `Aplicaste: ${done}`
    : !left ? "Sin cambios sugeridos"
      : next ? `Sugerido: ${left}` : `Queda por probar: ${left}`;
  if (next) return { changes, effect: `De ${nf1.format(distanceOf(take))} a ${nf1.format(distanceOf(next))} dB en la toma siguiente` };
  return { changes, effect: done || !left ? "" : "Todavía no marcas nada como aplicado" };
}
