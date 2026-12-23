/* View 2, "Informe": show the JSON report. It does not compute measurements. */
import { $, el, svg, ICON_DOWN, ICON_UP } from "./dom.js";
import { clamp01, nf0, nf1, nf2, pct, signed, stem } from "./format.js";
import { persistApplied, saveTake } from "./history.js";
import { initSongSave, renderSongSave, resetSongSave } from "./songs.js";
import { BANDS, state } from "./state.js";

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

  const refs = r.sources.reference;
  $("#sources").replaceChildren(
    el("span", {}, el("span", { class: "swatch swatch--mine" }), "Tú: ", el("span", { class: "mono" }, r.sources.mine)),
    el("span", {}, el("span", { class: "swatch swatch--ref" }),
      refs.length > 1 ? `Referencia (mediana de ${refs.length}): ` : "Referencia: ",
      el("span", { class: "mono" }, refs.join(", "))));

  renderWarnings($("#warnings"), r);

  const s = r.summary;
  const distance = s.distance_db ?? s.mean_abs_db;
  $("#kpis").replaceChildren(
    kpi("Cambios sugeridos", el("span", {}, String(s.suggestion_count))),
    kpi("Distancia de tono", el("span", {}, nf1.format(distance), " ", el("small", {}, "dB"))),
    kpi("Corregible con perillas", el("span", {}, s.explained_pct != null ? nf0.format(s.explained_pct) : "—", " ", el("small", {}, "%"))),
    kpi("Empieza por", el("span", {}, s.first_control ? s.first_control.split(" (")[0] : "Nada que cambiar"), true));

  renderSuggestions(r.suggestions);
  resetSongSave();
  if (r.curve) renderCurve(r.curve);
  $("#curve-section").hidden = !r.curve;
  $("#bands-caption").textContent = "referencia − tú, en dB · la zona sombreada es la incertidumbre de cada banda: dentro de ella no hace falta cambiar nada";
  renderDiverging($("#diverging"), r);
  renderProfile(r.mine.band_levels_db, r.reference.band_levels_db);
  renderMeters(r);
  renderEffects(r.effects);
  $("#notes").replaceChildren(...(r.notes || []).map((n) => el("li", {}, n)));
  $("#notes").hidden = !(r.notes || []).length;
  const cal = r.calibration;
  $("#calibration-line").textContent = !cal ? "" : cal.calibrated
    ? `Escalas calibradas para tu equipo (perfil "${cal.profile}"): `
      + Object.entries(cal.scales_db_per_10).map(([k, v]) => `${k} ${nf1.format(v)} dB/10 pts`).join(" · ")
      + (Object.keys(cal.learned_now || {}).length ? " · actualizado con esta toma" : "")
    : "Escalas por defecto (1,5 dB cada 10 puntos). Marca \"Aplicado\" en las perillas que muevas: la próxima toma ajusta la calibración a tu equipo.";
}

export function renderWarnings(node, r) {
  node.replaceChildren(...(r.warnings || []).map((w) =>
    el("div", { class: "card card--warn", role: "status" },
      el("span", { class: "warn__icon" }, svg('<path d="M12 3 2 21h20L12 3z"/><path d="M12 10v5M12 18h.01"/>', 20)),
      el("p", {}, w))));
}

export function kpi(label, value, text = false) {
  return el("div", { class: "kpi" },
    el("div", { class: "kpi__label" }, label),
    el("div", { class: text ? "kpi__value kpi__value--text" : "kpi__value" }, value));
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

function renderSuggestions(list) {
  $("#suggestions-section").hidden = list.length === 0;
  $("#no-changes").hidden = list.length > 0;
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

/* Third-octave curve: difference ± uncertainty and what the knobs explain. */
function renderCurve(c) {
  const NS = "http://www.w3.org/2000/svg";
  const W = 800, H = 280, L = 44, R = 12, T = 14, B = 34;
  const node = (tag, attrs = {}) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    return n;
  };
  const xs = (f) => L + (Math.log2(f / 90) / Math.log2(9000 / 90)) * (W - L - R);
  const top = Math.max(6, Math.ceil(Math.max(...c.diff_db.map((v, i) => Math.abs(v) + c.sigma_db[i] * 0.5)) / 3) * 3);
  const ys = (v) => T + ((top - Math.max(-top, Math.min(top, v))) / (2 * top)) * (H - T - B);
  const svgEl = node("svg", { viewBox: `0 0 ${W} ${H}`, class: "curve", role: "img" });
  svgEl.setAttribute("aria-label", "Diferencia por tercio de octava: " + c.centers_hz.map((f, i) => `${f} Hz ${signed(c.diff_db[i])} dB`).join(", "));

  for (let v = -top; v <= top; v += top / 2) {
    svgEl.append(node("line", { x1: L, x2: W - R, y1: ys(v), y2: ys(v), class: v === 0 ? "curve__zero" : "curve__grid" }));
    const t = node("text", { x: L - 8, y: ys(v) + 4, class: "curve__label", "text-anchor": "end" });
    t.textContent = v === 0 ? "0" : signed(v).replace(",0", "");
    svgEl.append(t);
  }
  for (const [f, label] of [[100, "100"], [250, "250"], [500, "500"], [1000, "1k"], [2000, "2k"], [4000, "4k"], [8000, "8k"]]) {
    const t = node("text", { x: xs(f), y: H - 10, class: "curve__label", "text-anchor": "middle" });
    t.textContent = label;
    svgEl.append(t);
  }
  const up = c.centers_hz.map((f, i) => `${xs(f)},${ys(c.diff_db[i] + c.sigma_db[i])}`);
  const down = c.centers_hz.map((f, i) => `${xs(f)},${ys(c.diff_db[i] - c.sigma_db[i])}`).reverse();
  svgEl.append(node("polygon", { points: [...up, ...down].join(" "), class: "curve__band" }));
  svgEl.append(node("polyline", { points: c.centers_hz.map((f, i) => `${xs(f)},${ys(c.fit_db[i])}`).join(" "), class: "curve__fit" }));
  svgEl.append(node("polyline", { points: c.centers_hz.map((f, i) => `${xs(f)},${ys(c.diff_db[i])}`).join(" "), class: "curve__diff" }));
  c.centers_hz.forEach((f, i) => {
    const dot = node("circle", { cx: xs(f), cy: ys(c.diff_db[i]), r: 4, class: c.weight[i] < 0.3 ? "curve__dot curve__dot--weak" : "curve__dot" });
    const title = node("title");
    title.textContent = `${f} Hz: ${signed(c.diff_db[i])} dB ± ${nf1.format(c.sigma_db[i])}`;
    dot.append(title);
    svgEl.append(dot);
  });
  $("#curve").replaceChildren(svgEl);
}

/* Difference per band, drawn in `node`. */
export function renderDiverging(node, r) {
  const bandDb = r.diff.band_db;
  const thresholds = r.summary.band_thresholds_db || {}, fallback = r.summary.band_threshold_db;
  const values = BANDS.map((b) => bandDb[b.key]);
  const maxAbs = Math.max(8, Math.ceil(Math.max(...values.map(Math.abs)) / 4) * 4);
  const half = maxAbs / 2;
  const th = (k) => thresholds[k] ?? fallback ?? 2;

  const rows = BANDS.map((b) => {
    const v = bandDb[b.key];
    const t = th(b.key);
    const zone = (t / maxAbs) * 0.5;
    const out = Math.abs(v) >= t;
    const w = (Math.abs(v) / maxAbs) * 0.5;
    const left = v >= 0 ? 0.5 : 0.5 - w;
    return el("div", { class: "dv-row" },
      el("div", {}, el("div", { class: "dv-label__name" }, b.name), el("div", { class: "dv-label__hint" }, `${b.hint} · ±${nf1.format(t)}`)),
      el("div", { class: "dv-track" },
        el("div", { class: "dv-zone", style: `left:${pct(0.5 - zone)};width:${pct(zone * 2)}` }),
        el("div", { class: "dv-axis" }),
        el("div", { class: `dv-bar ${v >= 0 ? "dv-bar--pos" : "dv-bar--neg"}${out ? " is-out" : ""}`, style: `left:${pct(left)};width:${pct(w)}` })),
      el("span", { class: `dv-value${out ? "" : " is-in"}` }, signed(v)));
  });

  node.setAttribute("aria-label", "Diferencia por banda: " + BANDS.map((b) => `${b.name} ${signed(bandDb[b.key])} dB`).join(", "));
  node.replaceChildren(
    el("div", { class: "dv-row" }, el("span", { class: "dv-spacer" }),
      el("div", { class: "dv-dir" }, el("span", {}, "← tienes de más · bajar"), el("span", {}, "te falta · subir →")),
      el("span", { class: "dv-spacer" })),
    ...rows,
    el("div", { class: "dv-row" }, el("span", { class: "dv-spacer" }),
      el("div", { class: "dv-scale" }, ...[-maxAbs, -half, 0, half, maxAbs].map((t) => el("span", {}, t === 0 ? "0" : signed(t).replace(",0", "")))),
      el("span", { class: "dv-spacer" })));
}

function renderProfile(mine, ref) {
  const FLOOR = -30; // dB: anything lower is drawn as the minimum
  const h = (v) => `${(clamp01((v - FLOOR) / -FLOOR) * 100).toFixed(1)}%`;
  $("#profile").replaceChildren(
    el("div", { class: "cols cols--plot" }, ...BANDS.map((b) =>
      el("div", { class: "col-pair" },
        el("div", { style: `height:${h(mine[b.key])};background:var(--mine)`, title: `Tú: ${nf1.format(mine[b.key])} dB` }),
        el("div", { style: `height:${h(ref[b.key])};background:var(--ref)`, title: `Referencia: ${nf1.format(ref[b.key])} dB` })))),
    el("div", { class: "cols cols--labels" }, ...BANDS.map((b) => el("span", {}, b.short))));
}

function meter({ name, mine, ref, text, tone, ends }) {
  const missing = mine == null || ref == null;
  return el("div", { class: "meter" },
    el("div", { class: "meter__head" },
      el("span", { class: "meter__name" }, name),
      el("span", { class: `meter__value${tone ? ` is-${tone}` : ""}` }, text)),
    el("div", { class: "meter__track" },
      missing ? null : el("div", { class: "meter__mark meter__mark--mine", style: `left:${pct(mine)}`, title: "Tú" }),
      missing ? null : el("div", { class: "meter__mark meter__mark--ref", style: `left:${pct(ref)}`, title: "Referencia" })),
    el("div", { class: "meter__ends" }, ...ends.map((e) => el("span", {}, e))));
}

function renderMeters(r) {
  // Indicative scales (F0009 §9).
  const clip = (crest) => crest == null ? null : 1 - (crest - 3) / 17;           // crest 20 → 3 dB
  const bright = (c) => Math.log10(c / 200) / Math.log10(4000 / 200);            // 200 Hz … 4 kHz
  const sustain = (d) => d == null ? null : 1 - Math.log10(Math.max(d, 1)) / Math.log10(80); // 80 → 1 dB/s
  const drive = r.character?.drive?.verdict || "similar";
  const dynVerdict = r.character?.dynamics?.verdict || "similar";
  const tone = (v) => v.startsWith("más") ? "up" : v.startsWith("menos") ? "down" : null;
  const crest = r.diff.crest_db;

  $("#meters").replaceChildren(
    meter({
      name: "Saturación", mine: clip(r.mine.crest_factor_db), ref: clip(r.reference.crest_factor_db),
      text: `${drive} · cresta ${signed(crest)} dB`, tone: drive === "más saturada" ? "up" : drive === "más limpia" ? "down" : null,
      ends: ["Limpio", "Crunch", "Muy saturado"],
    }),
    meter({
      name: "Brillo", mine: bright(r.mine.spectral_centroid_hz), ref: bright(r.reference.spectral_centroid_hz),
      text: `${nf0.format(r.mine.spectral_centroid_hz)} Hz → ${nf0.format(r.reference.spectral_centroid_hz)} Hz · ×${nf2.format(r.diff.centroid_ratio)}`,
      ends: ["Oscuro", "Brillante"],
    }),
    meter({
      name: "Sustain", mine: sustain(r.mine.dynamics?.sustain_decay_db_s), ref: sustain(r.reference.dynamics?.sustain_decay_db_s),
      text: dynVerdict === "similar" ? "similar" : `referencia con ${dynVerdict}`, tone: tone(dynVerdict),
      ends: ["Notas cortas", "Notas largas"],
    }));
}

function renderEffects(fx) {
  $("#effects-section").hidden = !fx;
  if (!fx) return;
  const secs = (v) => v == null ? "sin medir" : v === 0 ? "seca" : `${nf1.format(v)} s`;
  const rows = [
    ["Reverb", `${secs(fx.reverb.mine_s)} → ${secs(fx.reverb.reference_s)}`, fx.reverb.verdict],
    ["Delay", fx.delay.verdict === "más delay" ? `repeticiones a ${nf0.format(fx.delay.ms)} ms` : "sin repeticiones claras", fx.delay.verdict],
    ["Modulación", !fx.modulation.measured ? "sin notas largas para medir"
      : fx.modulation.verdict === "trémolo" ? `volumen ±${nf1.format(fx.modulation.tremolo_db)} dB a ${nf2.format(fx.modulation.tremolo_hz)} Hz`
      : fx.modulation.verdict.startsWith("chorus") ? `afinación ±${nf0.format(fx.modulation.pitch_cents)} cents a ${nf2.format(fx.modulation.pitch_hz)} Hz`
      : "sin oscilación clara", fx.modulation.verdict],
  ];
  $("#effects").replaceChildren(...rows.map(([name, detail, verdict]) => {
    const active = !["similar", "sin medir"].includes(verdict);
    return el("li", { class: "fx-row" },
      el("span", { class: "fx-row__name" }, name),
      el("span", { class: "fx-row__detail" }, detail),
      el("span", { class: `fx-row__verdict${active ? " is-active" : ""}` }, verdict));
  }));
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
