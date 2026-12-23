/* View 3, "Iteraciones": how the takes with the same references evolve. */
import { $, el } from "./dom.js";
import { nf1, signed } from "./format.js";
import { currentTakes, loadHistory, storeHistory } from "./history.js";
import { BANDS } from "./state.js";

const MAX_TAKES_SHOWN = 6;

export function renderIterations() {
  const takes = currentTakes();
  const hasAny = takes.length > 0;
  $("#iter-empty").hidden = takes.length >= 1;
  $("#iter-content").hidden = !hasAny;
  $("#btn-clear-history").hidden = loadHistory().length === 0;
  if (!hasAny) return;

  $("#iter-sub").textContent = `Referencia: ${takes[0].references.join(", ")} · ${takes.length} ${takes.length === 1 ? "toma" : "tomas"}. Cuanto más baja la barra, más parecido el tono.`;
  const offset = Math.max(0, takes.length - MAX_TAKES_SHOWN);
  const shown = takes.slice(offset);
  const labels = shown.map((_, i) => `Toma ${offset + i + 1}`);

  // Bar chart with a target line (half of the first take).
  const dist = (t) => t.distance_db ?? t.mean_abs_db;
  const first = dist(takes[0]);
  const target = first / 2;
  const top = Math.max(...shown.map(dist), target) * 1.15 || 1;
  const PLOT = 176;
  const cols = `repeat(${shown.length}, minmax(0, 1fr))`;
  const evo = $("#evolution");
  evo.setAttribute("aria-label", "Distancia de tono: " + shown.map((t, i) => `${labels[i]} ${nf1.format(dist(t))} dB`).join(", ") + `; objetivo ${nf1.format(target)} dB`);
  evo.replaceChildren(
    el("div", { class: "evo", style: `grid-template-columns:${cols}` },
      el("div", { class: "evo__target", style: `bottom:${(target / top) * PLOT}px` },
        el("span", { class: "evo__target-label" }, `objetivo ${nf1.format(target)}`)),
      ...shown.map((t, i) => el("div", { class: "evo__col" },
        el("span", {}, nf1.format(dist(t))),
        el("div", { style: `height:${Math.max(2, (dist(t) / top) * PLOT)}px;opacity:${0.55 + 0.45 * ((i + 1) / shown.length)}` })))),
    el("div", { class: "evo__labels", style: `grid-template-columns:${cols}` }, ...labels.map((l) => el("span", {}, l))));

  const last = dist(takes[takes.length - 1]);
  const change = first > 0 ? Math.round(((last - first) / first) * 100) : 0;
  const pctChange = `${change > 0 ? "+" : change < 0 ? "−" : ""}${Math.abs(change)} %`;
  $("#evolution-note").textContent = takes.length < 2
    ? "Sube otra toma con las mismas referencias para ver la evolución."
    : last <= target
      ? `Objetivo alcanzado: ${pctChange} respecto a la primera toma.`
      : `${pctChange} respecto a la primera toma. Objetivo: ${nf1.format(target)} dB.`;

  $("#takes").replaceChildren(...shown.map((t, i) => el("li", {},
    el("span", { class: "mono" }, labels[i]),
    el("span", {},
      el("span", { class: "mono", style: "color: var(--text)" }, t.mine), " · ",
      t.suggestions.length ? `Sugerido: ${t.suggestions.join(", ")}.` : "Sin cambios sugeridos.",
      el("br"), el("span", { class: "muted small" }, new Date(t.at).toLocaleString("es")
        + (t.applied && t.applied.length ? ` · aplicaste ${t.applied.map((i) => t.moves?.[i] ? `${t.moves[i].action} ${t.moves[i].control_id}` : "").filter(Boolean).join(", ")}` : ""))))));

  $("#matrix").replaceChildren(
    el("thead", {}, el("tr", {},
      el("th", { scope: "col" }, "Banda (referencia − tú, dB)"),
      ...labels.map((l) => el("th", { scope: "col" }, l)))),
    el("tbody", {}, ...BANDS.map((b) => el("tr", {},
      el("th", { scope: "row" }, `${b.name} · ${b.hint.split(" · ")[1]}`),
      ...shown.map((t) => {
        const v = t.band_db[b.key];
        const th = (t.thresholds && t.thresholds[b.key]) ?? t.threshold;
        return el("td", { class: Math.abs(v) >= th ? "is-out" : null }, signed(v));
      })))));
}

export function initIterations() {
  $("#btn-clear-history").addEventListener("click", () => {
    if (confirm("¿Borrar todas las tomas guardadas en este navegador?")) { storeHistory([]); renderIterations(); }
  });
}
