/* View "En vivo" (F0006): listen to the audio input and compare it while the user plays.
   The browser only keeps the last seconds and sends them; the server measures them. */
import { renderDiverging } from "./charts.js";
import { $, el } from "./dom.js";
import { nf0, nf1 } from "./format.js";
import { forgetLearning } from "./history.js";
import { changeTitle, openReport, renderWarnings } from "./report.js";
import { state } from "./state.js";
import { appendTarget, patchKey, refsKey, sheetVersion } from "./target.js";

const UPDATE_MS = 1500;
const MAX_CHANNELS = 8; // the limit of web/live.py
const MAX_TRIES = 3; // to measure the noise; then it is taken as it is
const MAX_CHANGES = 2; // the report asks to apply one or two at a time
const HEARD = { // what to do when it is not just guitar
  nothing: "No oigo la guitarra. Revisa el cable y la entrada elegida. Si sonaba algo mientras medía el ruido, mídelo otra vez.",
  low: "La señal llega muy baja. Sube la ganancia de la interfaz de audio y mide el ruido otra vez.",
  clipped: "La entrada se satura. Baja la ganancia de la interfaz de audio y mide el ruido otra vez.",
};
const UNPLUGGED = "Se desconectó la entrada de audio. Conéctala y vuelve a empezar.";
const LOST = "No hay conexión con tonematch. ¿Sigue abierta la terminal con `tonematch serve`?";

let live = null; // open session: { id, window_s, needed_s, song, stream, context, chunks, round }
let starting = false;
let last = null; // last update that had a report: { report, song }
let moved = false; // a knob moved: the patch no longer says where they are
let seen = { refs: "", patch: "" }; // what `last`, `before` and `moved` are about
let before = null; // distance before the last change on the pedal

/* ---------- Capture ---------- */

function askInput(deviceId) {
  return navigator.mediaDevices.getUserMedia({
    // What browsers do to clean up a voice changes the sound of a guitar.
    audio: { deviceId: deviceId ? { exact: deviceId } : undefined, channelCount: { ideal: MAX_CHANNELS }, echoCancellation: false, noiseSuppression: false, autoGainControl: false },
  });
}

async function openInput(session) {
  const deviceId = $("#live-input").value;
  try {
    session.stream = await askInput(deviceId);
  } catch (err) {
    if (!deviceId || !["OverconstrainedError", "NotFoundError"].includes(err.name)) throw err;
    // Never use another one without saying so: it could be a microphone.
    if (!await listInputs("")) throw err;
    throw new Error("La entrada elegida ya no está conectada. Elige otra y vuelve a empezar.");
  }
  session.context = new AudioContext();
  await session.context.audioWorklet.addModule("/js/live-worklet.js");
  const capture = new AudioWorkletNode(session.context, "capture", { numberOfOutputs: 0 });
  capture.port.onmessage = ({ data }) => receive(session, data);
  session.context.createMediaStreamSource(session.stream).connect(capture);
  await session.context.resume();
  session.stream.getAudioTracks()[0].addEventListener("ended", () => {
    if (live === session) stop(UNPLUGGED);
  });
}

/* First the noise of the pedal, without playing, and then the last seconds played. */
function receive(session, { samples, channels }) {
  if (!session.session) return; // still starting
  if (channels !== session.channels) { // rare: the browser changes it when the input changes
    session.channels = channels;
    listenAgain(session);
  }
  const blocks = (seconds) => Math.ceil((seconds * session.context.sampleRate * channels) / samples.length);
  if (!session.measured) {
    session.quiet.push(samples);
    session.measured = session.quiet.length >= blocks(session.quiet_s);
    return;
  }
  session.chunks.push(samples);
  if (session.chunks.length > blocks(session.window_s)) session.chunks.shift();
}

function listenAgain(session) {
  session.measured = false;
  session.tries = 0;
  session.ready = false; // the server has not accepted the noise yet
  session.quiet = [];
  session.chunks = [];
  session.round++;
  setStatus("No toques todavía: estoy midiendo el ruido de tu equipo.");
  setProgress(0);
}

function closeInput(session) {
  session.stream?.getTracks().forEach((t) => t.stop());
  session.context?.close();
}

async function listInputs(used) {
  const inputs = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "audioinput");
  $("#live-input").replaceChildren(...inputs.map((d, i) =>
    el("option", { value: d.deviceId }, d.label || `Entrada ${i + 1}`)));
  if (inputs.some((d) => d.deviceId === used)) $("#live-input").value = used;
  $("#live-input-field").hidden = !inputs.length;
  return inputs.length;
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
  forgetOldTarget();
  last = before = null;
  showError("");
  renderLive();
  const session = { quiet: [], chunks: [], channels: 0, round: 0 };
  const targetKey = () => refsKey() + patchKey() + sheetVersion();
  const target = targetKey();
  try {
    if (!navigator.mediaDevices || !window.AudioWorkletNode) throw new Error("Este navegador no permite escuchar la entrada de audio. Prueba con una versión reciente de Chrome, Edge o Firefox.");
    await openInput(session); // first: the browser asks for permission right after the click
    const form = new FormData();
    session.song = appendTarget(form);
    Object.assign(session, await answer(await fetch("/api/live/start", { method: "POST", body: form })));
    await listInputs(session.stream.getAudioTracks()[0].getSettings().deviceId);
    // The user left meanwhile, and maybe came back with another reference.
    if (location.hash !== "#vivo" || target !== targetKey()) return closeInput(session);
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

export function stop(message = "") {
  if (!live) return;
  closeInput(live);
  live = null;
  showError(message);
  renderLive();
}

async function loop(session) {
  listenAgain(session);
  while (live === session) {
    await new Promise((done) => setTimeout(done, UPDATE_MS));
    if (live !== session) return;
    if (!session.measured) continue;
    const { round } = session;
    try {
      const query = new URLSearchParams({
        session: session.session, channels: session.channels,
        quiet: session.quiet.reduce((n, c) => n + c.length, 0) / session.channels,
        rate: session.context.sampleRate, moved: Number(moved),
        any_noise: Number(session.tries >= MAX_TRIES) });
      const update = await answer(await fetch(`/api/live/update?${query}`, { method: "POST", body: samples16([...session.quiet, ...session.chunks]) }));
      // What arrives after a change on the pedal still describes the previous sound.
      if (live === session && round === session.round) show(update, session);
    } catch (err) {
      if (live === session) stop(explain(err));
    }
  }
}

/* What is known only holds for the references and the patch it was compared with. */
function forgetOldTarget() {
  const now = { refs: refsKey(), patch: patchKey(), version: sheetVersion() };
  if (Object.keys(now).some((key) => now[key] !== seen[key])) last = before = null;
  if (now.patch !== seen.patch) moved = false;
  seen = now;
}

function trustPatch() {
  moved = false;
  renderLive();
}

/* Forget what was played before moving a knob, and its noise: they no longer describe the sound. */
function restart() {
  before = last ? last.report.summary.distance_db : before;
  last = null;
  moved = true;
  forgetLearning(state.refs.map((f) => f.name));
  listenAgain(live);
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

function kpi(label, value) {
  return el("div", { class: "kpi" },
    el("div", { class: "kpi__label" }, label),
    el("div", { class: "kpi__value" }, `${nf1.format(value)} `, el("small", {}, "dB")));
}

function show(update, session) {
  if (update.heard === "noisy") {
    const tries = session.tries + 1;
    listenAgain(session);
    session.tries = tries;
    return setStatus("Sonaba algo mientras medía el ruido. Deja las cuerdas quietas dos segundos.");
  }
  setProgress(update.signal_s / session.needed_s);
  if (!session.ready) {
    session.ready = true;
    if (update.heard === "nothing") return setStatus("Toca el mismo pasaje que la referencia.");
  }
  if (HEARD[update.heard]) setStatus(HEARD[update.heard]);
  else if (!update.report) setStatus(`Sigue tocando: llevas ${nf0.format(Math.floor(update.signal_s))} de ${nf0.format(session.needed_s)} segundos.`);
  else setStatus("Comparando lo último que tocaste.");
  if (!update.report) return;
  // After moving a knob the sheet no longer says what the pedal has.
  last = { report: update.report, song: moved ? null : session.song };
  renderLive();
}

export function renderLive() {
  if (!live) forgetOldTarget();
  const hasRefs = state.refs.length > 0;
  $("#live-empty").hidden = hasRefs;
  $("#live-panel").hidden = !hasRefs;
  $("#live-refs").textContent = state.refs.map((f) => f.name).join(", ");
  $("#btn-live-start").hidden = !!live;
  $("#btn-live-start").disabled = starting;
  $("#btn-live-start").textContent = starting ? "Preparando…" : "Empezar a escuchar";
  $("#btn-live-stop").hidden = !live;
  $("#btn-live-restart").hidden = !live;
  $("#btn-live-noise").hidden = !live;
  $("#live-patch").hidden = !!live || !moved;
  $("#live-help").hidden = !!live;
  $("#live-listening").hidden = !live;
  $("#live-result").hidden = !last;
  if (!last) return;

  const { summary, suggestions } = last.report;
  $("#live-kpis").replaceChildren(...[
    kpi("Distancia de tono", summary.distance_db),
    before == null ? null : kpi("Antes del último cambio", before),
  ].filter(Boolean));
  $("#live-moved").hidden = !moved;
  renderWarnings($("#live-warnings"), last.report);
  $("#live-changes").replaceChildren(...suggestions.slice(0, MAX_CHANGES).map((s) =>
    el("li", { class: "stack-xs" }, changeTitle(s), s.device ? el("p", { class: "sugg__device" }, s.device.text) : null)));
  $("#live-none").hidden = suggestions.length > 0;
  renderDiverging($("#live-bands"), last.report);
}

function openLast() {
  if (state.report === last.report) location.hash = "#informe"; // already open, with its marks
  else openReport(last.report, last.song, false);
}

export function initLive() {
  $("#btn-live-start").addEventListener("click", start);
  $("#btn-live-stop").addEventListener("click", () => stop());
  $("#btn-live-restart").addEventListener("click", restart);
  $("#btn-live-noise").addEventListener("click", () => listenAgain(live));
  $("#btn-live-patch").addEventListener("click", trustPatch);
  $("#btn-live-report").addEventListener("click", openLast);
  $("#live-input").addEventListener("change", () => { if (live) { stop(); start(); } });
  // Never keep listening from a view that does not show it.
}
