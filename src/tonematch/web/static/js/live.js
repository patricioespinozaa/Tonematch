/* View "En vivo" (F0006): listen to the audio input and compare it while the user plays.
   The browser only keeps the last seconds and sends them; the server measures them. */
import { $, el } from "./dom.js";
import { nf0, nf1 } from "./format.js";
import { changeTitle, kpi, openReport, renderDiverging, renderWarnings } from "./report.js";
import { state } from "./state.js";
import { appendTarget, targetKey } from "./target.js";

const UPDATE_MS = 2000;
const MAX_CHANGES = 2; // the report asks to apply one or two at a time
const LOW_PEAK_DB = -30;
const UNPLUGGED = "Se desconectó la entrada de audio. Conéctala y vuelve a empezar.";
const LOST = "No hay conexión con tonematch. ¿Sigue abierta la terminal con `tonematch serve`?";

let live = null; // open session: { id, window_s, needed_s, song, stream, context, chunks, round }
let starting = false;
let last = null; // last update that had a report: { report, song }
let lastKey = ""; // target of `last` and `before`
let before = null; // distance before the last change on the pedal

/* ---------- Capture ---------- */

function askInput(deviceId) {
  return navigator.mediaDevices.getUserMedia({
    // What browsers do to clean up a voice changes the sound of a guitar.
    audio: { deviceId: deviceId ? { exact: deviceId } : undefined, echoCancellation: false, noiseSuppression: false, autoGainControl: false },
  });
}

async function openInput(session) {
  const deviceId = $("#live-input").value;
  try {
    session.stream = await askInput(deviceId);
  } catch (err) {
    if (!deviceId || !["OverconstrainedError", "NotFoundError"].includes(err.name)) throw err;
    session.stream = await askInput(""); // the chosen one was unplugged: use the default
  }
  session.context = new AudioContext();
  await session.context.audioWorklet.addModule("/js/live-worklet.js");
  const capture = new AudioWorkletNode(session.context, "capture", { numberOfOutputs: 0 });
  capture.port.onmessage = ({ data }) => {
    session.chunks.push(data);
    const max = Math.ceil((session.window_s * session.context.sampleRate) / data.length);
    if (session.chunks.length > max) session.chunks.shift();
  };
  session.context.createMediaStreamSource(session.stream).connect(capture);
  await session.context.resume();
  session.stream.getAudioTracks()[0].addEventListener("ended", () => {
    if (live === session) stop(UNPLUGGED);
  });
}

function closeInput(session) {
  session.stream?.getTracks().forEach((t) => t.stop());
  session.context?.close();
}

async function listInputs(session) {
  const inputs = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "audioinput");
  const used = session.stream.getAudioTracks()[0].getSettings().deviceId;
  $("#live-input").replaceChildren(...inputs.map((d, i) =>
    el("option", { value: d.deviceId }, d.label || `Entrada ${i + 1}`)));
  if (inputs.some((d) => d.deviceId === used)) $("#live-input").value = used;
  $("#live-input-field").hidden = inputs.length < 2;
}

function samples16(chunks) {
  const out = new Int16Array(chunks.reduce((n, c) => n + c.length, 0));
  let i = 0;
  for (const c of chunks) for (const v of c) out[i++] = Math.max(-32768, Math.min(32767, Math.round(v * 32768)));
  return out;
}

/* ---------- Session ---------- */

async function answer(res) {
  const data = await res.json().catch(() => ({ detail: "Respuesta inválida del servidor." }));
  if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
  return data;
}

function explain(err) {
  if (err instanceof TypeError) return LOST;
  if (err.name === "NotAllowedError") return "El navegador no tiene permiso para usar la entrada de audio. Actívalo en el ícono junto a la dirección y vuelve a empezar.";
  if (err.name === "NotFoundError" || err.name === "OverconstrainedError") return "No encuentro la entrada de audio. Conéctala y vuelve a empezar.";
  if (err.name === "NotReadableError") return "Otro programa está usando la entrada de audio. Ciérralo y vuelve a empezar.";
  if (err instanceof DOMException) return `El navegador no pudo abrir la entrada de audio (${err.name}). Revisa la conexión y vuelve a empezar.`;
  return err.message;
}

async function start() {
  if (starting || live) return;
  starting = true;
  last = before = null;
  lastKey = targetKey();
  showError("");
  renderLive();
  const session = { chunks: [], round: 0 };
  try {
    if (!navigator.mediaDevices || !window.AudioWorkletNode) throw new Error("Este navegador no permite escuchar la entrada de audio. Prueba con una versión reciente de Chrome, Edge o Firefox.");
    await openInput(session); // first: the browser asks for permission right after the click
    const form = new FormData();
    session.song = appendTarget(form);
    Object.assign(session, await answer(await fetch("/api/live/start", { method: "POST", body: form })));
    session.chunks = [];
    await listInputs(session);
    if (location.hash !== "#vivo") return closeInput(session); // the user left meanwhile
    if (session.stream.getAudioTracks()[0].readyState === "ended") throw new Error(UNPLUGGED);
    live = session;
    loop(session);
  } catch (err) {
    closeInput(session);
    showError(explain(err));
  } finally {
    starting = false;
    renderLive();
  }
}

function stop(message = "") {
  if (!live) return;
  closeInput(live);
  live = null;
  showError(message);
  renderLive();
}

async function loop(session) {
  setStatus("Toca el mismo pasaje que la referencia.");
  while (live === session) {
    await new Promise((done) => setTimeout(done, UPDATE_MS));
    if (live !== session) return;
    if (!session.chunks.length) continue;
    const { round } = session;
    try {
      const query = new URLSearchParams({ session: session.session, rate: session.context.sampleRate, moved: Number(round > 0) });
      const update = await answer(await fetch(`/api/live/update?${query}`, { method: "POST", body: samples16(session.chunks) }));
      // What arrives after a change on the pedal still describes the previous sound.
      if (live === session && round === session.round) show(update, session, round);
    } catch (err) {
      if (live === session) stop(explain(err));
    }
  }
}

/* Forget what was played before moving a knob: it no longer describes the sound. */
function restart() {
  before = last ? last.report.summary.distance_db : before;
  last = null;
  live.chunks = [];
  live.round++;
  setStatus("Toca otra vez el mismo pasaje.");
  setProgress(0);
  renderLive();
}

/* ---------- Drawing ---------- */

function setStatus(text) {
  if ($("#live-status").textContent !== text) $("#live-status").textContent = text;
}
function setProgress(ratio) { $("#live-progress").style.width = `${Math.min(100, ratio * 100)}%`; }

function showError(text) {
  $("#live-error").hidden = !text;
  $("#live-error-text").textContent = text;
}

function show(update, session, round) {
  setProgress(update.signal_s / session.needed_s);
  if (update.clipped) setStatus("La entrada se satura. Baja la ganancia de la interfaz de audio.");
  else if (update.signal_s === 0) setStatus("No oigo la guitarra. Revisa el cable y la entrada elegida.");
  else if (!update.report) setStatus(`Sigue tocando: llevas ${nf0.format(update.signal_s)} de ${nf0.format(session.needed_s)} segundos.`);
  else if (update.peak_db < LOW_PEAK_DB) setStatus("La señal llega muy baja. Sube la ganancia de la interfaz de audio.");
  else setStatus("Comparando lo último que tocaste.");
  if (!update.report) return;
  // After moving a knob the sheet no longer says what the pedal has.
  last = { report: update.report, song: round ? null : session.song };
  renderLive();
}

export function renderLive() {
  if (!live && lastKey !== targetKey()) last = before = null; // it was compared with something else
  const hasRefs = state.refs.length > 0;
  $("#live-empty").hidden = hasRefs;
  $("#live-panel").hidden = !hasRefs;
  $("#live-refs").textContent = state.refs.map((f) => f.name).join(", ");
  $("#btn-live-start").hidden = !!live;
  $("#btn-live-start").disabled = starting;
  $("#btn-live-start").textContent = starting ? "Preparando…" : "Empezar a escuchar";
  $("#btn-live-stop").hidden = !live;
  $("#btn-live-restart").hidden = !live;
  $("#live-help").hidden = !!live;
  $("#live-listening").hidden = !live;
  $("#live-result").hidden = !last;
  if (!last) return;

  const { summary, suggestions } = last.report;
  $("#live-kpis").replaceChildren(...[
    kpi("Distancia de tono", el("span", {}, nf1.format(summary.distance_db), " ", el("small", {}, "dB"))),
    before == null ? null : kpi("Antes del último cambio", el("span", {}, nf1.format(before), " ", el("small", {}, "dB"))),
  ].filter(Boolean));
  $("#live-moved").hidden = before == null;
  renderWarnings($("#live-warnings"), last.report);
  $("#live-changes").replaceChildren(...suggestions.slice(0, MAX_CHANGES).map((s) =>
    el("li", { class: "stack-xs" }, changeTitle(s), s.device ? el("p", { class: "sugg__device" }, s.device.text) : null)));
  $("#live-none").hidden = suggestions.length > 0;
  renderDiverging($("#live-bands"), last.report);
}

function openLast() {
  if (state.report === last.report) location.hash = "#informe"; // already open, with its marks
  else openReport(last.report, last.song, true);
}

export function initLive() {
  $("#btn-live-start").addEventListener("click", start);
  $("#btn-live-stop").addEventListener("click", () => stop());
  $("#btn-live-restart").addEventListener("click", restart);
  $("#btn-live-report").addEventListener("click", openLast);
  $("#live-input").addEventListener("change", () => { if (live) { stop(); start(); } });
  // Never keep listening from a view that does not show it.
  window.addEventListener("hashchange", () => { if (location.hash !== "#vivo") stop(); });
}
