/* View 3, "Iteraciones": how the takes with the same references evolve. */
import { $, el } from "./dom.js";
import { nf1, pct, signed } from "./format.js";
import { currentTakes, loadHistory, storeHistory } from "./history.js";
import { BANDS } from "./state.js";
import { direction, distanceOf, goalOf, progress, takeStory } from "./wording.js";

const MAX_TAKES_SHOWN = 6;
const HEADROOM = 1.08; // space over the tallest bar
const SHORT_BAR = 0.2; // of the height: its value does not fit inside

export function renderIterations() {
  const takes = currentTakes();
  $("#iter-empty").hidden = takes.length > 0;
  $("#iter-content").hidden = !takes.length;
  $("#btn-clear-history").hidden = loadHistory().length === 0;
  const { title, detail } = takes.length ? progress(takes)
    : { title: "Mira si te acercas, toma por toma", detail: "" };
  $("#h-iter").textContent = title;
  $("#iter-sub").replaceChildren(detail, ...(takes.length
    ? [" Referencia: ", el("span", { class: "mono" }, takes[0].references.join(", "))] : []));
  $("#btn-next-take").textContent = takes.length ? "Subir otra toma" : "Subir una toma";
  if (!takes.length) return;

  // The takes are numbered from the first one, even if the oldest are not shown.
  const shown = takes.map((take, i) => ({ take, next: takes[i + 1], label: `Toma ${i + 1}` })).slice(-MAX_TAKES_SHOWN);
  renderEvolution(shown, goalOf(takes));
  renderTakes(shown);
  renderMatrix(shown);
}

function renderEvolution(shown, goal) {
  const distances = shown.map(({ take }) => distanceOf(take));
  const top = Math.max(...distances, goal) * HEADROOM || 1;
  const node = $("#evolution");
  node.setAttribute("aria-label", "Distancia de tono: "
    + shown.map(({ label }, i) => `${label} ${nf1.format(distances[i])} dB`).join(", ") + `; objetivo ${nf1.format(goal)} dB`);
  node.replaceChildren(
    el("div", { class: "evo2__plot" },
      el("div", { class: "evo2__goal", style: `bottom:${pct(goal / top)}` }),
      ...distances.map((d) => el("div", {
        class: `evo2__bar${d <= goal ? " is-hit" : ""}${d / top < SHORT_BAR ? " is-short" : ""}`,
        style: `height:${pct(d / top)}`,
      }, el("span", {}, nf1.format(d)))),
      el("div", { class: "evo2__goal-label", style: `bottom:${pct(goal / top)}` }, "objetivo", el("b", {}, `${nf1.format(goal)} dB`))),
    el("div", { class: "evo2__labels" }, ...shown.map(({ label }) => el("span", {}, label))));
}

/* The last take first: it is the one with something left to try. */
function renderTakes(shown) {
  $("#takes").replaceChildren(...[...shown].reverse().map(({ take, next, label }) => {
    const { changes, effect } = takeStory(take, next);
    return el("li", {},
      el("span", { class: "mono" }, label),
      el("div", { class: "stack-xs" },
        el("span", { class: "mono takes__file" }, take.mine),
        el("span", {}, changes),
        el("span", { class: "muted small" }, [effect, new Date(take.at).toLocaleString("es", { dateStyle: "short", timeStyle: "short" })].filter(Boolean).join(" · "))));
  }));
}

function renderMatrix(shown) {
  $("#matrix").replaceChildren(
    el("thead", {}, el("tr", {},
      el("th", { scope: "col" }, "Banda · perilla"),
      ...shown.map(({ label }) => el("th", { scope: "col" }, label)))),
    el("tbody", {}, ...BANDS.map((b) => el("tr", {},
      el("th", { scope: "row" }, b.name, el("span", { class: "matrix__sub" }, b.hint.split(" · ")[1])),
      ...shown.map(({ take }) => {
        const v = take.band_db[b.key];
        const way = direction(v, take.thresholds?.[b.key] ?? take.threshold);
        return el("td", { class: way === "up" ? "is-out" : way === "down" ? "is-over" : null }, signed(v));
      })))));
  const scroll = $("#matrix").parentElement;
  scroll.scrollLeft = scroll.scrollWidth; // the last takes, if not all of them fit
}

export function initIterations() {
  $("#btn-clear-history").addEventListener("click", () => {
    if (confirm("¿Borrar todas las tomas guardadas en este navegador?")) { storeHistory([]); renderIterations(); }
  });
}
