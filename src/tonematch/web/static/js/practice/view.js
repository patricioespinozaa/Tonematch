/* View "Practicar": opens a tab and connects the controls, the player and the sheet. */
import { $, el, wireDrop } from "../dom.js";
import { openTab, TabFileError } from "./file.js";
import { createInstrument } from "./instrument.js";
import { fretWindow, handAt, highestFret } from "./neck.js";
import { Player } from "./player.js";
import { loadPreferences, NECK_VIEWS, savePreferences } from "./preferences.js";
import { describe, drawSection, stringsAndFrets, techniquesUsed } from "./sheet.js";
import {
  clampTempo, currentNote, isStandardTuning, neighborNote, notesAt, sectionOf, syllable, trackAt,
} from "./song.js";
import { SLOTS_PER_BEAT } from "./schema.js";

const TEMPO_STEP = 5;
const MAX_ERRORS_SHOWN = 5;
const IDLE_MS = 5000; // without touching anything, the player has the hands on the guitar
const EXAMPLE = "riff-de-ejemplo.json";
const LOOP_NAMES = { measure: "Compás", section: "Sección", song: "Canción", none: "No repetir" };
const NECK_VIEW_NAMES = { "2d": "Mástil 2D", neck: "Mástil 3D", guitar: "Guitarra 3D" };

const tall = window.matchMedia("(min-height: 660px)"); // the neck can be sticky: the same limit as in app.css
const preferences = loadPreferences();
let song = null;
let at = { measure: 0, slot: 0 };
let track = null; // guitar that the user picked; null: the first of each section
let sheet = null;
let instrument = null;
let scrolledTo = 0; // where the page was, to know when the user scrolls up
let touchedAt = 0; // last time that the user did something, in ms
let shown = ""; // what the sheet shows now, to redraw it only if it changes
let ended = false;
let openings = 0; // so that a slow file does not replace one opened later

const tabKey = () => `${song.title} · ${song.baseBpm}`;
const tempo = () => (preferences.tempo && preferences.tab === tabKey() ? preferences.tempo : clampTempo(song.baseBpm));

const player = new Player(
  () => ({ ...preferences, song, track, tempo: tempo() }),
  {
    count: (left) => say(`Prepárate: ${left}`),
    slot: (position) => moveTo(position),
    end: () => { ended = true; renderPlay(); say("Fin de la canción"); },
  },
);

/* ---------- open a tab ---------- */

async function open(getFile) {
  const turn = ++openings;
  try {
    const file = await getFile();
    const opened = await openTab(file);
    if (turn !== openings) return;
    stop();
    song = opened;
    track = null;
    ended = false;
    unfollow();
    $("#practice-error").hidden = true;
    if (preferences.neck) instrument.setView(preferences.neckView); // here, so that 3D loads only with a tab
    renderSong(file.name);
    moveTo({ measure: 0, slot: 0 });
    $("#practice-play").focus({ preventScroll: true });
    window.scrollTo(0, 0);
  } catch (error) {
    if (!(error instanceof TabFileError)) throw error;
    if (turn === openings) showError(error);
  }
}

function openFile(file) {
  if (file) open(async () => file);
}

function openExample() {
  open(async () => {
    const response = await fetch(`/examples/${EXAMPLE}`).catch(() => null);
    if (!response?.ok) throw new TabFileError("No hay conexión con tonematch. ¿Sigue abierta la terminal con `tonematch serve`?");
    return new File([await response.blob()], EXAMPLE);
  });
}

function showError({ message, problems }) {
  const rest = problems.length - MAX_ERRORS_SHOWN;
  $("#practice-error-title").textContent = message;
  $("#practice-error-list").replaceChildren(
    ...problems.slice(0, MAX_ERRORS_SHOWN).map((p) => el("li", {}, p)),
    rest > 0 && el("li", {}, rest === 1 ? "y 1 error más" : `y ${rest} errores más`) || "");
  $("#practice-error-help").hidden = !problems.length;
  $("#practice-error").hidden = false;
  $("#practice-error").scrollIntoView({ block: "nearest" });
}

/* ---------- show ---------- */

function renderSong(fileName) {
  $("#practice-empty").hidden = true;
  $("#practice-ready").hidden = false;
  $("#practice-title").textContent = song.title;
  $("#practice-file").textContent = fileName;
  const tuning = isStandardTuning(song.tuning) ? "afinación estándar" : `afinación ${song.tuning.join(" ")}`;
  $("#practice-facts").textContent = [song.artist, tuning, `${song.baseBpm} BPM`].filter(Boolean).join(" · ");
  $("#practice-techniques").replaceChildren(...techniquesUsed(song).map((t) => el("span", {}, t)));
  shown = "";
  renderTempo();
  renderLoop();
}

/* A group of buttons where one is pressed. */
function renderChoice(node, options, current, pick) {
  node.replaceChildren(...options.map(([value, name]) =>
    el("button", { type: "button", "aria-pressed": String(value === current), onclick: () => pick(value) }, name)));
  node.querySelector('[aria-pressed="true"]')?.setAttribute("data-current", "");
}

function renderLoop() {
  renderChoice($("#practice-loop"), Object.entries(LOOP_NAMES), preferences.loop, (loop) => {
    set({ loop });
    renderLoop();
    redraw(); // what comes next depends on what repeats
    focusCurrent("#practice-loop");
  });
}

function renderNeckView() {
  $("#practice-neck-view").hidden = !preferences.neck;
  renderChoice($("#practice-neck-view"), NECK_VIEWS.map((v) => [v, NECK_VIEW_NAMES[v]]), preferences.neckView, (neckView) => {
    set({ neckView });
    renderNeckView();
    instrument.setView(neckView);
    focusCurrent("#practice-neck-view");
  });
}

function renderTempo() {
  $("#practice-tempo").textContent = String(tempo());
}

function renderPlay() {
  for (const button of document.querySelectorAll("[data-practice-play]")) {
    button.setAttribute("aria-label", player.playing ? "Pausar" : "Tocar");
    button.querySelector("[data-icon=play]").toggleAttribute("hidden", player.playing);
    button.querySelector("[data-icon=pause]").toggleAttribute("hidden", !player.playing);
  }
  // Reading every sixteenth note aloud would cover the metronome.
  $("#practice-now").setAttribute("aria-live", player.playing ? "off" : "polite");
}

function renderSection() {
  const section = sectionOf(song, at.measure);
  const shownTrack = trackAt(song, at.measure, track);
  const key = JSON.stringify([section.first, shownTrack, track, tempo(), preferences.loop]);
  if (key === shown) return;
  shown = key;
  renderChoice($("#practice-sections"), song.sections.map((s) => [s, s.name]), section,
    (s) => { pick({ measure: s.first, slot: 0 }); focusCurrent("#practice-sections"); });
  $("#practice-sections").hidden = song.sections.length < 2;
  const names = new Map(song.tracks.map((t) => [t.id, t.name]));
  renderChoice($("#practice-tracks"), section.tracks.map((id) => [id, names.get(id)]), shownTrack,
    (id) => { track = id; renderSection(); showPosition(); focusCurrent("#practice-tracks"); });
  $("#practice-tracks").hidden = section.tracks.length < 2;
  sheet = drawSection($("#practice-sheet"), { song, section, track, tempo: tempo() }, pick);
  instrument.setSection({
    ...fretWindow(song, at.measure, track, preferences.loop),
    highest: highestFret(song, at.measure, track, preferences.loop),
    tuning: song.tuning,
  });
}

/* The buttons of a group are drawn again after a click: keep the focus on the chosen one. */
function focusCurrent(group) {
  $(`${group} [data-current]`)?.focus({ preventScroll: true });
}

function say(text) {
  $("#practice-say").textContent = text;
}

function showNeck() {
  const hand = handAt(song, at, track, preferences.loop);
  instrument.show(hand);
  $("#practice-next").textContent = hand.next ? stringsAndFrets(hand.next) : "nada más";
}

/* After a change of settings. It leaves the text alone: a count-in may be on screen. */
function redraw() {
  renderSection();
  sheet.moveTo(at);
  showNeck();
}

function showPosition() {
  sheet.moveTo(at);
  showNeck();
  const note = notesAt(song, at.measure, track).find((n) => n.slot === at.slot);
  say(`Di «${syllable(at.slot)}»`);
  $("#practice-where").textContent = [
    // The note goes first: with the neck in view this text shows two lines.
    note && `${stringsAndFrets(note)}, ${describe(note)}`,
    note?.hint,
    sectionOf(song, at.measure).name,
  ].filter(Boolean).join(" · ");
  const beat = Math.floor(at.slot / SLOTS_PER_BEAT) + 1;
  $("#practice-place").textContent = `compás ${song.measures[at.measure].number} · tiempo ${beat}`;
}

function moveTo(position) {
  const newMeasure = position.measure !== at.measure;
  at = position;
  renderSection();
  showPosition();
  if (!player.playing) return;
  // With the neck at rest the user is on the controls: scrolling at once would take them away.
  const idle = performance.now() - touchedAt > IDLE_MS;
  if (idle && tall.matches) $("#practice-neck").classList.add("is-following");
  if (newMeasure && (following() || !preferences.neck || !tall.matches)) showMeasure();
}

/* Keeps the neck in view from now on, with the current measure above it. On a low window it cannot
   stay in view, so the page moves only with each new measure. */
function follow() {
  if (!tall.matches) return;
  $("#practice-neck").classList.add("is-following");
  if (preferences.neck) showMeasure();
}

const following = () => preferences.neck && $("#practice-neck").classList.contains("is-following");

/* The controls are above the window. */
const passedControls = () => $("#practice-loop").getBoundingClientRect().bottom < 0;

/* Scrolling up to the controls rests the neck; going back to the tab while it plays brings it. */
function watchScroll() {
  const up = window.scrollY < scrolledTo;
  if (window.scrollY !== scrolledTo) touchedAt = performance.now();
  scrolledTo = window.scrollY;
  // At the end of the page nobody scrolled up: a shorter section made the page end sooner.
  const atEnd = scrolledTo + window.innerHeight >= document.documentElement.scrollHeight - 1;
  if (passedControls()) resume();
  else if (up && !atEnd) unfollow();
}

/* Follows the music again, without scrolling, if the user left the controls behind. */
function resume() {
  if (player.playing && passedControls()) $("#practice-neck").classList.add("is-following");
}

/* Puts the neck back under the tab, where it covers nothing. */
function unfollow() {
  $("#practice-neck").classList.remove("is-following");
}

function showMeasure() {
  sheet.node(at.measure).scrollIntoView({ block: "nearest" });
  scrolledTo = window.scrollY; // this was not the user
}

/* ---------- controls ---------- */

function set(changes) {
  Object.assign(preferences, changes);
  savePreferences(preferences);
}

function toggle() {
  if (player.playing) return stop();
  if (ended) moveTo({ measure: 0, slot: 0 });
  ended = false;
  player.play(at);
  renderPlay();
  follow();
}

function stop() {
  if (!player.playing) return;
  player.pause();
  renderPlay();
  showPosition(); // a count-in may have been on screen
}

function seek(position) {
  ended = false;
  player.seek(position);
  moveTo(position);
}

/* A place chosen on the tab itself. */
function pick(position) {
  seek(position);
  follow();
}

function changeTempo(step) {
  set({ tempo: clampTempo(tempo() + step), tab: tabKey() });
  renderTempo();
  redraw();
}

function previousMeasure() {
  // While it plays, the first beat still counts as the start: otherwise it could never go back.
  const inside = at.slot >= (player.playing ? SLOTS_PER_BEAT : 1);
  seek({ measure: inside ? at.measure : Math.max(0, at.measure - 1), slot: 0 });
}

function nextMeasure() {
  if (at.measure + 1 < song.measures.length) seek({ measure: at.measure + 1, slot: 0 });
}

function stepNote(direction) {
  // While it plays the cursor leaves the note at once: going back from it would only repeat it.
  const from = direction < 0 && player.playing ? currentNote(song, at, track) : at;
  const position = neighborNote(song, from, direction, track);
  if (position) seek(position);
}

function onKey(event) {
  if (!song || $("#view-practicar").hidden || event.ctrlKey || event.altKey || event.metaKey) return;
  if (event.target.closest("select, textarea, input:not([type=checkbox])")) return;
  const isSpace = event.key === " ";
  if (isSpace && event.target.closest("input, a")) return;
  const actions = {
    " ": () => { if (!event.repeat) toggle(); },
    ArrowLeft: () => (event.shiftKey ? previousMeasure() : stepNote(-1)),
    ArrowRight: () => (event.shiftKey ? nextMeasure() : stepNote(1)),
  };
  if (!Object.hasOwn(actions, event.key)) return;
  event.preventDefault(); // space would also scroll, or press the focused button
  if (event.type !== "keydown") return;
  actions[event.key]();
  if (!isSpace) follow();
}

export function initPractice() {
  for (const input of document.querySelectorAll("[data-practice-file]")) {
    input.addEventListener("change", () => { openFile(input.files[0]); input.value = ""; });
  }
  // The whole view takes a dropped tab, also when there is one open.
  wireDrop($("#view-practicar"), (files) => openFile(files[0]));
  $("#practice-example").addEventListener("click", openExample);
  document.querySelectorAll("[data-practice-play]").forEach((b) => b.addEventListener("click", toggle));
  $("#practice-slower").addEventListener("click", () => changeTempo(-TEMPO_STEP));
  $("#practice-faster").addEventListener("click", () => changeTempo(TEMPO_STEP));
  const steps = {
    "prev-measure": previousMeasure, "next-measure": nextMeasure,
    "prev-note": () => stepNote(-1), "next-note": () => stepNote(1),
  };
  for (const [name, step] of Object.entries(steps)) {
    $(`#practice-${name}`).addEventListener("click", () => {
      step();
      if (following()) showMeasure();
    });
  }
  for (const name of ["click", "notes"]) {
    const box = $(`#practice-${name}`);
    box.checked = preferences[name];
    box.addEventListener("change", () => set({ [name]: box.checked }));
  }
  const neck = $("#practice-show-neck");
  neck.checked = preferences.neck;
  $("#practice-neck").hidden = !preferences.neck;
  neck.addEventListener("change", () => {
    set({ neck: neck.checked });
    $("#practice-neck").hidden = !neck.checked;
    renderNeckView();
    if (neck.checked) instrument.setView(preferences.neckView);
    resume();
  });
  instrument = createInstrument({ board: $("#practice-fretboard"), canvas: $("#practice-guitar"), message: $("#practice-neck-message") });
  renderNeckView();
  window.addEventListener("scroll", watchScroll, { passive: true });
  // Scrolling to the tab would move a control away from the pointer. Before it acts, rest the neck,
  // unless it was pressed with the keyboard and is out of view.
  $("#practice-controls").addEventListener("click", (event) => {
    if (!passedControls() && !event.target.closest("[data-practice-play]")) unfollow();
  }, { capture: true });
  for (const type of ["pointermove", "pointerdown", "keydown"]) {
    window.addEventListener(type, () => { touchedAt = performance.now(); }, { passive: true });
  }
  document.addEventListener("keydown", onKey);
  document.addEventListener("keyup", (e) => { if (e.key === " ") onKey(e); });
}

export function leavePractice() {
  unfollow(); // the view is hidden: there is nothing to scroll to
  stop();
}
