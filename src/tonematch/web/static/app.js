/* tonematch — interfaz web local (F0007). Sin dependencias ni build. */
"use strict";

const BANDS = [
  { key: "low", name: "Graves", short: "Graves", hint: "80–250 Hz · Bass" },
  { key: "low_mid", name: "Graves-medios", short: "Gr-medios", hint: "250–800 Hz · Bass/Middle" },
  { key: "mid", name: "Medios", short: "Medios", hint: "0,8–2 kHz · Middle" },
  { key: "high_mid", name: "Medios-agudos", short: "Med-agudos", hint: "2–5 kHz · Treble" },
  { key: "presence", name: "Presencia", short: "Presencia", hint: "5–10 kHz · Presence" },
];
const PATCH_KEY = "tonematch.patch.v1";
const HISTORY_KEY = "tonematch.history.v1";
const MAX_TAKES_SHOWN = 6;

const state = { mine: null, refs: [], report: null, applied: new Set(), takeId: null };
const $ = (sel) => document.querySelector(sel);

/* ---------- utilidades ---------- */

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "style") node.setAttribute("style", v);
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    node.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return node;
}

function svg(markup, size = 16) {
  const t = document.createElement("template");
  t.innerHTML = `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${markup}</svg>`;
  return t.content.firstChild;
}
const ICON_UP = '<path d="M12 19V5M6 11l6-6 6 6"/>';
const ICON_DOWN = '<path d="M12 5v14M6 13l6 6 6-6"/>';
const ICON_X = '<path d="M18 6 6 18M6 6l12 12"/>';
const ICON_FILE = '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>';

const nf1 = new Intl.NumberFormat("es", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const nf2 = new Intl.NumberFormat("es", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const nf0 = new Intl.NumberFormat("es", { maximumFractionDigits: 0 });
const signed = (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + nf1.format(Math.abs(v));
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const pct = (x) => `${(clamp01(x) * 100).toFixed(2)}%`;

function fileSize(bytes) {
  if (bytes < 1024 * 1024) return `${nf0.format(bytes / 1024)} KB`;
  return `${nf1.format(bytes / 1024 / 1024)} MB`;
}

function stem(name) { return name.replace(/\.[^.]+$/, ""); }

/* ---------- navegación ---------- */

function route() {
  const tab = (location.hash || "#subir").slice(1);
  const view = ["subir", "informe", "iteraciones"].includes(tab) ? tab : "subir";
  for (const v of ["subir", "informe", "iteraciones"]) $(`#view-${v}`).hidden = v !== view;
  document.querySelectorAll(".tabs a").forEach((a) => {
    if (a.dataset.tab === view) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  if (view === "iteraciones") renderIterations();
  window.scrollTo(0, 0);
}

/* ---------- 1 · subir ---------- */

const AUDIO_RE = /\.(wav|flac|ogg|mp3)$/i;

function setMine(file) {
  if (!file) return;
  if (!AUDIO_RE.test(file.name)) return showError(`${file.name}: formato no admitido. Usa WAV, FLAC, OGG o MP3.`);
  state.mine = file;
  hideError();
  renderUpload();
}

function addRefs(files) {
  const bad = files.filter((f) => !AUDIO_RE.test(f.name));
  if (bad.length) showError(`${bad.map((f) => f.name).join(", ")}: formato no admitido.`);
  else hideError();
  for (const f of files.filter((f) => AUDIO_RE.test(f.name))) {
    if (!state.refs.some((r) => r.name === f.name && r.size === f.size)) state.refs.push(f);
  }
  renderUpload();
}

function renderUpload() {
  const hasMine = !!state.mine;
  $("#drop-mine").hidden = hasMine;
  $("#mine-chosen").hidden = !hasMine;
  if (hasMine) {
    $("#mine-name").textContent = state.mine.name;
    $("#mine-size").textContent = `${fileSize(state.mine.size)} · listo para analizar`;
  }

  const list = $("#ref-list");
  list.replaceChildren(...state.refs.map((f, i) =>
    el("li", { class: "file" },
      el("span", { style: "color: var(--ref); display: flex" }, svg(ICON_FILE, 20)),
      el("span", { class: "ellipsis", title: f.name }, f.name),
      el("button", {
        type: "button", class: "btn btn--icon", "aria-label": `Quitar ${f.name}`,
        onclick: () => { state.refs.splice(i, 1); renderUpload(); },
      }, svg(ICON_X, 18)))));
  list.hidden = state.refs.length === 0;
  $("#ref-count").textContent = state.refs.length === 1 ? "1 archivo" : `${state.refs.length} archivos`;

  const ready = hasMine && state.refs.length > 0;
  $("#btn-compare").disabled = !ready;
  $("#missing").textContent = ready ? "" :
    !hasMine && !state.refs.length ? "Falta elegir tu grabación y una referencia" :
    !hasMine ? "Falta elegir tu grabación" : "Falta al menos una referencia";
}

function wireDrop(zone, onFiles) {
  ["dragenter", "dragover"].forEach((t) => zone.addEventListener(t, (e) => {
    e.preventDefault(); zone.classList.add("is-over");
  }));
  ["dragleave", "drop"].forEach((t) => zone.addEventListener(t, () => zone.classList.remove("is-over")));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    onFiles(Array.from(e.dataTransfer.files || []));
  });
}

function showError(msg) {
  $("#error-text").textContent = msg;
  $("#error").hidden = false;
}
function hideError() { $("#error").hidden = true; }

let progressTimer = null;
function setProgress(on) {
  $("#progress").hidden = !on;
  $("#btn-compare").disabled = on || !(state.mine && state.refs.length);
  const steps = [...document.querySelectorAll("#progress .steps li")];
  clearInterval(progressTimer);
  if (!on) return;
  let i = 0;
  const paint = () => {
    steps.forEach((li, j) => {
      li.classList.toggle("is-done", j < i);
      li.classList.toggle("is-active", j === i);
    });
    $("#progress-fill").style.width = `${Math.min(15 + i * 25, 90)}%`;
  };
  paint();
  // El análisis es una sola petición: avanzamos los pasos de forma orientativa.
  progressTimer = setInterval(() => { if (i < steps.length - 1) { i++; paint(); } }, 700);
}

async function onSubmit(e) {
  e.preventDefault();
  if (!state.mine || !state.refs.length) return;
  hideError();
  const form = new FormData();
  form.append("mine", state.mine, state.mine.name);
  for (const f of state.refs) form.append("reference", f, f.name);
  for (const key of ["start", "end", "ref_start", "ref_end"]) {
    const v = e.target.elements[key].value.trim();
    if (v) form.append(key, v);
  }
  const patch = $("#in-patch").value.trim();
  try { localStorage.setItem(PATCH_KEY, patch); } catch { /* sin almacenamiento: solo no se recuerda */ }
  if (patch) form.append("patch", patch);
  const learn = learnPayload(state.refs.map((f) => f.name));
  if (learn) form.append("learn", learn);
  setProgress(true);
  try {
    const res = await fetch("/api/compare", { method: "POST", body: form });
    const data = await res.json().catch(() => ({ detail: "Respuesta inválida del servidor." }));
    if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
    state.report = data;
    state.applied = new Set();
    state.takeId = saveTake(data);
    renderReport();
    location.hash = "#informe";
  } catch (err) {
    showError(err.message === "Failed to fetch"
      ? "No hay conexión con tonematch. ¿Sigue abierta la terminal con `tonematch serve`?"
      : err.message);
  } finally {
    setProgress(false);
  }
}

/* ---------- 2 · informe ---------- */

const CONTROL_ORDER = { gain: 0, compressor: 1, bass: 2, middle: 3, treble: 4, presence: 5 };
const EQ_IDS = new Set(["bass", "middle", "treble", "presence"]);

function renderReport() {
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

  $("#warnings").replaceChildren(...(r.warnings || []).map((w) =>
    el("div", { class: "card card--warn", role: "status" },
      el("span", { class: "warn__icon" }, svg('<path d="M12 3 2 21h20L12 3z"/><path d="M12 10v5M12 18h.01"/>', 20)),
      el("p", {}, w))));

  const s = r.summary;
  const distance = s.distance_db ?? s.mean_abs_db;
  $("#kpis").replaceChildren(
    kpi("Cambios sugeridos", el("span", {}, String(s.suggestion_count))),
    kpi("Distancia de tono", el("span", {}, nf1.format(distance), " ", el("small", {}, "dB"))),
    kpi("Corregible con perillas", el("span", {}, s.explained_pct != null ? nf0.format(s.explained_pct) : "—", " ", el("small", {}, "%"))),
    kpi("Empieza por", el("span", {}, s.first_control ? s.first_control.split(" (")[0] : "Nada que cambiar"), true));

  renderSuggestions(r.suggestions);
  if (r.curve) renderCurve(r.curve);
  $("#curve-section").hidden = !r.curve;
  renderDiverging(r.diff.band_db, s.band_thresholds_db || {}, s.band_threshold_db);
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

function kpi(label, value, text = false) {
  return el("div", { class: "kpi" },
    el("div", { class: "kpi__label" }, label),
    el("div", { class: text ? "kpi__value kpi__value--text" : "kpi__value" }, value));
}

function renderSuggestions(list) {
  $("#suggestions-section").hidden = list.length === 0;
  $("#no-changes").hidden = list.length > 0;
  $("#suggestions").replaceChildren(...list.map((sg, i) => {
    const up = sg.action === "subir";
    const amount = sg.knob_delta ? `${sg.action} ~${sg.knob_delta} puntos` : (sg.value ? `${sg.action} · ${sg.value}` : sg.action);
    const li = el("li", { class: `sugg${i === 0 ? " sugg--first" : ""}${state.applied.has(i) ? " is-applied" : ""}` },
      el("span", { class: "sugg__num" }, String(sg.priority)),
      el("div", { class: "sugg__body" },
        el("div", { class: "sugg__main" },
          el("div", { class: "sugg__title" },
            el("span", { class: "sugg__control" }, sg.control),
            el("span", { class: `chip ${up ? "chip--up" : "chip--down"}` }, svg(up ? ICON_UP : ICON_DOWN, 14), amount),
            sg.confidence ? el("span", { class: `conf conf--${sg.confidence}` }, `confianza ${sg.confidence}`) : null),
          sg.device ? el("p", { class: "sugg__device" }, el("span", { class: "muted" }, "En el pedal: "), sg.device.text) : null,
          el("p", { class: "sugg__reason" }, sg.reason)),
        el("label", { class: "check" },
          el("input", {
            type: "checkbox", checked: state.applied.has(i),
            onchange: (e) => {
              e.target.checked ? state.applied.add(i) : state.applied.delete(i);
              li.classList.toggle("is-applied", e.target.checked);
              persistApplied();
            },
          }),
          "Aplicado")));
    return li;
  }));
}

/* Curva en tercios de octava: diferencia ± incertidumbre y lo que explican las perillas. */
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

function renderDiverging(bandDb, thresholds, fallback) {
  const values = BANDS.map((b) => bandDb[b.key]);
  const maxAbs = Math.max(8, Math.ceil(Math.max(...values.map(Math.abs)) / 4) * 4);
  const half = maxAbs / 2;
  const th = (k) => thresholds[k] ?? fallback ?? 2;
  $("#bands-caption").textContent = "referencia − tú, en dB · la zona sombreada es la incertidumbre de cada banda: dentro de ella no hace falta cambiar nada";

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

  const node = $("#diverging");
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
  const FLOOR = -30; // dB: lo que esté más abajo se dibuja como mínimo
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
  // Escalas orientativas (F0009 §9).
  const clip = (crest) => crest == null ? null : 1 - (crest - 3) / 17;           // cresta 20 → 3 dB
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

/* ---------- 3 · iteraciones (historial en este navegador) ---------- */

function refKeyFromNames(names) { return [...names].sort().join("|"); }
function refKey(report) { return refKeyFromNames(report.sources.reference); }

function loadHistory() {
  try { return JSON.parse(localStorage.getItem(HISTORY_KEY)) || []; } catch { return []; }
}
function storeHistory(h) {
  try { localStorage.setItem(HISTORY_KEY, JSON.stringify(h.slice(-200))); } catch { /* sin almacenamiento: solo memoria */ }
}

function saveTake(report) {
  const h = loadHistory();
  const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  h.push({
    id,
    refKey: refKey(report),
    references: report.sources.reference,
    mine: report.sources.mine,
    at: new Date().toISOString(),
    mean_abs_db: report.summary.mean_abs_db,
    distance_db: report.summary.distance_db,
    band_db: report.diff.band_db,
    threshold: report.summary.band_threshold_db,
    thresholds: report.summary.band_thresholds_db,
    mine_curve: report.curve ? report.curve.mine_db : null,
    suggestions: report.suggestions.map((s) => `${s.action} ${s.control.split(" (")[0]}`),
    moves: report.suggestions.map((s) => ({ control_id: s.control_id, action: s.action, knob_delta: s.knob_delta, learn_points: learnPoints(s) })),
    applied: [],
  });
  storeHistory(h);
  return id;
}

/* Puntos genéricos que equivalen al cambio hecho en el pedal; null si no sirven para calibrar. */
function learnPoints(s) {
  if (s.device) return s.device.learn_points;
  return s.knob_delta ? (s.action === "subir" ? 1 : -1) * s.knob_delta : null;
}

function persistApplied() {
  if (!state.takeId) return;
  const h = loadHistory();
  const take = h.find((t) => t.id === state.takeId);
  if (!take) return;
  take.applied = [...state.applied];
  storeHistory(h);
}

/* Datos para aprender la calibración: la última toma con estas referencias y lo que marcaste como aplicado. */
function learnPayload(refNames) {
  const key = refKeyFromNames(refNames);
  const takes = loadHistory().filter((t) => t.refKey === key && t.mine_curve);
  const last = takes[takes.length - 1];
  if (!last || !last.applied || !last.applied.length) return null;
  const moves = last.applied.map((i) => last.moves[i]).filter(Boolean);
  const points = (m) => m.learn_points !== undefined ? m.learn_points : learnPoints(m); // tomas anteriores a la 0.4
  const eq = moves.filter((m) => EQ_IDS.has(m.control_id) && points(m));
  if (!eq.length) return null;
  return JSON.stringify({
    previous_mine_curve: last.mine_curve,
    applied: eq.map((m) => ({ control_id: m.control_id, points: points(m) })),
    other_changes: moves.some((m) => !EQ_IDS.has(m.control_id) || points(m) === null),
  });
}

function currentTakes() {
  const h = loadHistory();
  if (!h.length) return [];
  const key = state.report ? refKey(state.report) : h[h.length - 1].refKey;
  return h.filter((t) => t.refKey === key);
}

function renderIterations() {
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

  // Gráfico de barras con línea objetivo (mitad de la primera toma).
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

/* ---------- arranque ---------- */

function init() {
  $("#in-mine").addEventListener("change", (e) => { setMine(e.target.files[0]); e.target.value = ""; });
  $("#in-ref").addEventListener("change", (e) => { addRefs(Array.from(e.target.files)); e.target.value = ""; });
  $("#mine-clear").addEventListener("click", () => { state.mine = null; renderUpload(); });
  wireDrop($("#drop-mine"), (files) => setMine(files[0]));
  wireDrop($("#drop-ref"), addRefs);
  $("#form").addEventListener("submit", onSubmit);
  try { $("#in-patch").value = localStorage.getItem(PATCH_KEY) || ""; } catch { /* sin almacenamiento */ }
  $("#btn-download").addEventListener("click", downloadReport);
  $("#btn-clear-history").addEventListener("click", () => {
    if (confirm("¿Borrar todas las tomas guardadas en este navegador?")) { storeHistory([]); renderIterations(); }
  });
  window.addEventListener("hashchange", route);
  renderUpload();
  renderReport();
  route();
}

init();
