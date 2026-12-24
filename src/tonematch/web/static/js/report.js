/* View 2, "Informe": show the JSON report. It does not compute measurements. */
import { renderCurve, renderDiverging, renderMeters, renderProfile } from "./charts.js";
import { $, el, svg, ICON_DOWN, ICON_UP } from "./dom.js";
import { nf0, nf1, nf2, pct, stem } from "./format.js";
import { persistApplied, saveTake } from "./history.js";
import { initSongSave, renderSongSave, resetSongSave } from "./songs.js";
import { state } from "./state.js";
import { bandsTitle, effectsTitle, nothingToMove, reportTitle } from "./wording.js";

/* Show a comparison just made and keep it as a take. `song` is the sheet it started from. */
export function openReport(report, song, learnable = true) {
  state.report = report;
  state.applied = new Set();
  state.song = song;
  state.takeId = saveTake(report, learnable);
  renderReport();
  location.hash = "#informe";
}

export function renderReport() {
  const r = state.report;
  $("#report-empty").hidden = !!r;
  $("#report").hidden = !r;
  if (!r) return;

  $("#report-title").textContent = reportTitle(r);
  const refs = r.sources.reference;
  $("#sources").replaceChildren(
    el("span", {}, el("span", { class: "swatch swatch--mine" }), "Tú: ", el("span", { class: "mono" }, r.sources.mine)),
    el("span", {}, el("span", { class: "swatch swatch--ref" }),
      refs.length > 1 ? `Referencia (mediana de ${refs.length}): ` : "Referencia: ",
      el("span", { class: "mono" }, refs.join(", "))));

  renderWarnings($("#warnings"), r);
  renderSuggestions(r);
  resetSongSave();
  renderScore(r.summary, r.suggestions.length > 0);

  $("#curve-section").hidden = !r.curve;
  if (r.curve) {
    $("#curve-title").textContent = bandsTitle(r);
    renderCurve($("#curve"), r.curve);
  }
  renderDiverging($("#diverging"), r);
  renderMeters($("#meters"), r);
  renderProfile($("#profile"), r.mine.band_levels_db, r.reference.band_levels_db);
  renderEffects(r.effects, r.notes || []);
  for (const fold of document.querySelectorAll("#report .more")) fold.open = false;

  const cal = r.calibration;
  $("#calibration-line").textContent = !cal ? "" : cal.calibrated
    ? `Escalas calibradas para tu equipo (perfil "${cal.profile}"): `
      + Object.entries(cal.scales_db_per_10).map(([k, v]) => `${k} ${nf1.format(v)} dB/10 pts`).join(" · ")
      + (Object.keys(cal.learned_now || {}).length ? " · actualizado con esta toma" : "")
    : "Escalas por defecto: 1,5 dB cada 10 puntos. Se ajustan a tu equipo cuando marcas Aplicado en las perillas que mueves y subes otra toma.";
}

/* How far the tone is and how much of it the knobs can fix. */
function renderScore(summary, hasChanges) {
  const explained = hasChanges ? summary.explained_pct : null;
  $("#score").replaceChildren(
    el("div", {},
      el("p", { class: "muted small" }, "Distancia de tono"),
      el("p", { class: "score__big" }, nf1.format(summary.distance_db ?? summary.mean_abs_db), el("small", {}, "dB"))),
    el("div", { class: "stack-sm" },
      explained == null ? null : el("p", {}, "El ", el("strong", {}, `${nf0.format(explained)} %`), " se corrige con perillas"),
      explained == null ? null : el("div", { class: "score__bar" }, el("span", { style: `width:${pct(explained / 100)}` })),
      el("p", { class: "muted small" }, hasChanges
        ? "Aplica uno o dos cambios, marca Aplicado y vuelve a grabar."
        : "Graba otro pasaje si quieres comprobarlo.")));
}

export function renderWarnings(node, r) {
  node.replaceChildren(...(r.warnings || []).map((w) =>
    el("div", { class: "card card--warn", role: "status" },
      el("span", { class: "warn__icon" }, svg('<path d="M12 3 2 21h20L12 3z"/><path d="M12 10v5M12 18h.01"/>', 20)),
      el("p", {}, w))));
}

/* What to move, how much and how sure it is. */
export function changeTitle(sg) {
  const up = sg.action === "subir";
  const amount = sg.knob_delta ? `${sg.action} ~${sg.knob_delta} puntos` : (sg.value ? `${sg.action} · ${sg.value}` : sg.action);
  return el("div", { class: "sugg__title" },
    el("span", { class: "sugg__control" }, sg.control),
    el("span", { class: `chip ${up ? "chip--up" : "chip--down"}` }, svg(up ? ICON_UP : ICON_DOWN, 14), amount),
    sg.confidence ? el("span", { class: `conf conf--${sg.confidence}` }, `confianza ${sg.confidence}`) : null);
}

function renderSuggestions(report) {
  const list = report.suggestions;
  $("#suggestions").hidden = list.length === 0;
  $("#no-changes").hidden = list.length > 0;
  $("#no-changes-text").textContent = list.length ? "" : nothingToMove(report);
  $("#suggestions").replaceChildren(...list.map((sg, i) => {
    const li = el("li", { class: `sugg${i === 0 ? " sugg--first" : ""}${state.applied.has(i) ? " is-applied" : ""}` },
      el("span", { class: "sugg__num" }, String(sg.priority)),
      el("div", { class: "sugg__body" },
        el("div", { class: "sugg__main" },
          changeTitle(sg),
          sg.device ? el("p", { class: "sugg__device" }, el("span", { class: "muted" }, "En el pedal: "), sg.device.text) : null,
          el("p", { class: "sugg__reason" }, sg.reason)),
        el("label", { class: "check" },
          el("input", {
            type: "checkbox", checked: state.applied.has(i),
            onchange: (e) => {
              e.target.checked ? state.applied.add(i) : state.applied.delete(i);
              li.classList.toggle("is-applied", e.target.checked);
              persistApplied();
              renderSongSave();
            },
          }),
          "Aplicado")));
    return li;
  }));
}

/* Only what was measured has a row; the notes say what to record to measure the rest. */
function renderEffects(fx, notes) {
  $("#effects-section").hidden = !fx;
  if (!fx) return;
  const secs = (v) => v === 0 ? "seca" : `${nf1.format(v)} s`;
  const rows = [
    ["Reverb", fx.reverb.verdict, () => `${secs(fx.reverb.mine_s)} → ${secs(fx.reverb.reference_s)}`],
    ["Delay", fx.delay.verdict, () => fx.delay.verdict === "más delay" ? `repeticiones a ${nf0.format(fx.delay.ms)} ms` : "sin repeticiones claras"],
    ["Modulación", fx.modulation.verdict, () => fx.modulation.verdict === "trémolo" ? `volumen ±${nf1.format(fx.modulation.tremolo_db)} dB a ${nf2.format(fx.modulation.tremolo_hz)} Hz`
      : fx.modulation.verdict.startsWith("chorus") ? `afinación ±${nf0.format(fx.modulation.pitch_cents)} cents a ${nf2.format(fx.modulation.pitch_hz)} Hz`
      : fx.modulation.verdict === "similar" ? "sin oscilación clara" : "tus notas largas oscilan"],
  ].filter(([, verdict]) => verdict !== "sin medir");
  $("#effects-title").textContent = effectsTitle(fx);
  $("#effects").replaceChildren(...rows.map(([name, verdict, detail]) => {
    const way = verdict === "similar" ? "" : verdict.startsWith("menos") ? " is-over" : " is-out";
    return el("li", { class: "fx-row" },
      el("span", { class: "fx-row__name" }, name),
      el("span", { class: "fx-row__detail" }, detail()),
      el("span", { class: `fx-row__verdict${way}` }, verdict));
  }));
  $("#notes").replaceChildren(...notes.map((n) => el("li", {}, n)));
  $("#notes").hidden = !notes.length;
}

function downloadReport() {
  if (!state.report) return;
  const blob = new Blob([JSON.stringify(state.report, null, 2)], { type: "application/json" });
  const a = el("a", { href: URL.createObjectURL(blob), download: `tonematch_${stem(state.report.sources.mine)}.json` });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

export function initReport() {
  $("#btn-download").addEventListener("click", downloadReport);
  initSongSave();
  renderReport();
}
