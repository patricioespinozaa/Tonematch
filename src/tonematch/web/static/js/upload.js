/* View 1, "Subir": choose the files and ask the server for the comparison. */
import { $, el, svg, wireDrop, ICON_FILE, ICON_X } from "./dom.js";
import { fileSize } from "./format.js";
import { learnPayload } from "./history.js";
import { initListen, rangeOf, renderListen } from "./listen.js";
import { openReport } from "./report.js";
import { initSongPicker } from "./songs.js";
import { state } from "./state.js";
import { appendTarget, restorePatch } from "./target.js";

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
    $("#mine-size").textContent = `${fileSize(state.mine.size)} · lista para analizar`;
  }

  const list = $("#ref-list");
  list.replaceChildren(...state.refs.map((f, i) =>
    el("li", { class: "file" },
      el("span", { class: "file__icon" }, svg(ICON_FILE, 20)),
      el("span", { class: "file__name" }, f.name),
      el("button", {
        type: "button", class: "btn btn--icon", "aria-label": `Quitar ${f.name}`,
        onclick: () => { state.refs.splice(i, 1); renderUpload(); },
      }, svg(ICON_X, 18)))));
  list.hidden = state.refs.length === 0;
  const count = state.refs.length;
  $("#ref-count").textContent = count > 1 ? `${count} archivos, se promedian` : count ? "1 archivo" : "";
  $("#drop-ref").classList.toggle("drop--compact", count > 0);
  $("#drop-ref-title").textContent = count ? "Agregar otra referencia" : "Agregar uno o más archivos";
  $("#drop-ref-help").hidden = count > 0;

  $("#btn-compare").disabled = !hasMine || !count;
  $("#selection").textContent =
    !hasMine && !count ? "Falta elegir tu grabación y una referencia" :
    !hasMine ? "Falta elegir tu grabación" :
    !count ? "Falta al menos una referencia" :
    `1 toma contra ${count === 1 ? "1 referencia" : `${count} referencias`}`;
  renderListen();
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
  // The analysis is a single request: the steps advance only as a guide.
  progressTimer = setInterval(() => { if (i < steps.length - 1) { i++; paint(); } }, 700);
}

async function onSubmit(e) {
  e.preventDefault();
  if (!state.mine || !state.refs.length) return;
  hideError();
  const form = new FormData();
  form.append("mine", state.mine, state.mine.name);
  const { start, end } = rangeOf(state.mine);
  if (start !== null) form.append("start", start);
  if (end !== null) form.append("end", end);
  const song = appendTarget(form);
  const learn = learnPayload(state.refs.map((f) => f.name));
  if (learn) form.append("learn", learn);
  setProgress(true);
  try {
    const res = await fetch("/api/compare", { method: "POST", body: form });
    const data = await res.json().catch(() => ({ detail: "Respuesta inválida del servidor." }));
    if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
    openReport(data, song);
  } catch (err) {
    showError(err.message === "Failed to fetch"
      ? "No hay conexión con tonematch. ¿Sigue abierta la terminal con `tonematch serve`?"
      : err.message);
  } finally {
    setProgress(false);
  }
}

export function initUpload() {
  $("#in-mine").addEventListener("change", (e) => { setMine(e.target.files[0]); e.target.value = ""; });
  $("#in-ref").addEventListener("change", (e) => { addRefs(Array.from(e.target.files)); e.target.value = ""; });
  $("#mine-clear").addEventListener("click", () => { state.mine = null; renderUpload(); });
  wireDrop($("#drop-mine"), (files) => setMine(files[0]));
  wireDrop($("#drop-ref"), addRefs);
  $("#form").addEventListener("submit", onSubmit);
  initListen();
  restorePatch();
  initSongPicker();
  renderUpload();
}
