/* Card "Escucha y elige el tramo" of the Subir view (F0008): draws the waveform of each side,
   keeps the range of each file and drives the player. The files come from `state`. */
import { $, el, svg } from "./dom.js";
import { nf1, pct } from "./format.js";
import { RangePlayer } from "./player.js";
import { WHOLE, between, edgeAt, level, matchGain, moveEdge, peaks, resolve } from "./range.js";
import { state } from "./state.js";

const BUCKETS = 600;
const EDGE_REACH_PX = 22;
const TYPING_MS = 400; // pause after which the typed seconds are heard
const CLICK_PX = 4; // less movement than this is a click, not a drag
const ICON_PLAY = '<path d="M8 5v14l11-7z" fill="currentColor"/>';
const ICON_PAUSE = '<path d="M8 5v14M16 5v14"/>';
const SIDES = { mine: "Tu grabación", ref: "Referencia" };

const ranges = new WeakMap(); // File → { start, end }
const decoded = new WeakMap(); // File → { status: "loading" | "ready" | "failed", buffer, path }
const lanes = {};
let shownRef = null; // the reference that is drawn and heard
let player = null;
let typing = 0; // timer of the seconds fields

/** Range chosen for a file; both limits are null for the whole file. */
export const rangeOf = (file) => ranges.get(file) ?? WHOLE;

const fileOf = (side) => (side === "mine" ? state.mine : shownRef);
const canHear = (side) => !!fileOf(side) && decoded.get(fileOf(side))?.status !== "failed";
const isLoading = (side) => decoded.get(fileOf(side))?.status === "loading";

function clock(seconds) {
  const tenths = Math.round(seconds * 10);
  const rest = nf1.format((tenths % 600) / 10);
  return `${Math.floor(tenths / 600)}:${rest.padStart(4, "0")}`;
}

function rangeText(file) {
  const { start, end } = rangeOf(file);
  if (start === null && end === null) return "toda la toma";
  return `${clock(start ?? 0)} – ${end === null ? "final" : clock(end)}`;
}

/* ---------- audio of each file ---------- */

async function decode(file) {
  const entry = { status: "loading" };
  decoded.set(file, entry);
  try {
    // An offline context decodes without the user gesture that playback needs.
    const context = new OfflineAudioContext(1, 1, 44100);
    entry.buffer = await context.decodeAudioData(await file.arrayBuffer());
    entry.path = wavePath(peaks(channelsOf(entry.buffer), BUCKETS));
    entry.status = "ready";
  } catch {
    entry.status = "failed";
  }
  renderListen();
}

function channelsOf(buffer) {
  return Array.from({ length: buffer.numberOfChannels }, (_, i) => buffer.getChannelData(i));
}

/* Each file fills the height: the drawing helps to find the passage, not to compare volumes. */
function wavePath(values) {
  const top = Math.max(...values) || 1;
  return values.map((v, i) => {
    const h = Math.max(0.6, (v / top) * 46);
    return `M${i} ${(50 - h).toFixed(1)}h.7v${(2 * h).toFixed(1)}h-.7z`;
  }).join("");
}

/** What the player needs from a side, or null if there is nothing to hear. */
function trackOf(side) {
  const file = fileOf(side);
  const entry = file && decoded.get(file);
  if (entry?.status !== "ready") return null;
  const range = resolve(rangeOf(file), entry.buffer.duration);
  return range && { buffer: entry.buffer, range, gain: 1 };
}

function updateTracks() {
  const next = {};
  for (const side of Object.keys(SIDES)) {
    const now = player.tracks[side];
    const track = trackOf(side);
    const same = now && track && now.buffer === track.buffer
      && now.range.start === track.range.start && now.range.end === track.range.end;
    if (track && !same) track.level = level(channelsOf(track.buffer), track.buffer.sampleRate, track.range);
    next[side] = same ? now : track;
  }
  const gains = gainsOf(next);
  for (const [side, track] of Object.entries(next)) {
    if (track === player.tracks[side]) {
      player.setGain(side, gains[side]);
    } else {
      if (track) track.gain = gains[side]; // it may start sounding right away
      // Without a track, only audio that is still being read is worth waiting for.
      if (!track && side === player.side && !isLoading(side)) player.pause();
      player.setTrack(side, track);
    }
  }
}

function gainsOf({ mine, ref }) {
  if (!$("#listen-match").checked || !mine || !ref) return { mine: 1, ref: 1 };
  return { mine: matchGain(mine.level, ref.level), ref: matchGain(ref.level, mine.level) };
}

/* ---------- one side: waveform, edges and fields ---------- */

function setRange(side, range) {
  ranges.set(fileOf(side), range);
  paintLane(side);
}

const typed = (input) => (input.value === "" ? null : Number(input.value));

function buildLane(side) {
  const edge = (name, label) => el("div", {
    class: "wave__edge", role: "slider", tabindex: "0", "aria-valuemin": "0",
    "aria-label": `${label} del tramo · ${SIDES[side]}`,
    onkeydown: (e) => onEdgeKey(e, side, name),
  });
  const field = (name, label, placeholder) => {
    const input = el("input", {
      type: "number", min: "0", step: "0.1", placeholder, inputmode: "decimal",
      oninput: () => {
        setRange(side, { ...rangeOf(fileOf(side)), [name]: typed(input) });
        clearTimeout(typing);
        // Half-typed seconds, such as the 3 of 35, can leave no audio: do not cut the sound for them.
        typing = setTimeout(() => { if (trackOf(side)) commit(); }, TYPING_MS);
      },
      onchange: () => commit(),
    });
    return { input, label: el("label", { class: "field" }, label, input) };
  };
  const lane = {
    name: el("span", { class: "mono ellipsis" }),
    text: el("span", { class: "muted small mono" }),
    path: null,
    shades: [el("div", { class: "wave__shade" }), el("div", { class: "wave__shade" })],
    edges: { start: edge("start", "Inicio"), end: edge("end", "Fin") },
    line: el("div", { class: "wave__line", hidden: true }),
    fields: { start: field("start", "Inicio (s)", "0"), end: field("end", "Fin (s)", "hasta el final") },
    note: el("p", { class: "wave-note muted small", role: "status" }),
    all: el("button", {
      type: "button", class: "btn btn--ghost",
      onclick: () => { setRange(side, WHOLE); commit(); },
    }, "Usar todo"),
  };
  const drawing = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  lane.path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  drawing.setAttribute("viewBox", `0 0 ${BUCKETS} 100`);
  drawing.setAttribute("preserveAspectRatio", "none");
  drawing.setAttribute("aria-hidden", "true");
  drawing.append(lane.path);
  lane.wave = el("div", { class: `wave wave--${side}`, role: "group", "aria-label": `Onda · ${SIDES[side]}` },
    drawing, ...lane.shades, lane.edges.start, lane.edges.end, lane.line);
  wirePointer(lane.wave, side);
  if (side === "ref") {
    lane.pick = el("select", {
      class: "lane__pick", "aria-label": "Referencia que se muestra",
      onchange: () => { shownRef = state.refs[lane.pick.selectedIndex]; renderListen(); },
    });
  }
  lane.root = el("section", { class: "lane", "aria-label": SIDES[side] },
    el("div", { class: "lane__head" },
      el("div", { class: "lane__name" }, el("span", { class: `swatch swatch--${side}` }), SIDES[side], lane.name),
      lane.text),
    lane.pick,
    lane.wave, lane.note,
    el("div", { class: "lane__foot" }, lane.fields.start.label, lane.fields.end.label, lane.all));
  return lane;
}

function paintLane(side) {
  const lane = lanes[side];
  const file = fileOf(side);
  lane.root.hidden = !file;
  if (!file) return;
  const entry = decoded.get(file);
  const chosen = rangeOf(file);
  const ready = entry?.status === "ready";
  const range = ready ? resolve(chosen, entry.buffer.duration) : null;

  lane.name.textContent = file.name;
  lane.name.title = file.name;
  lane.wave.hidden = !ready;
  lane.note.hidden = ready && !!range;
  lane.note.textContent = entry?.status === "failed"
    ? "Tu navegador no puede leer este archivo. Puedes escribir los segundos y comparar igual."
    : ready ? "Ese tramo no contiene audio: el fin debe ser mayor que el inicio y estar dentro del archivo."
      : "Leyendo el audio…";
  lane.all.disabled = chosen.start === null && chosen.end === null;
  for (const [name, { input }] of Object.entries(lane.fields)) {
    if (typed(input) !== chosen[name]) input.value = chosen[name] ?? ""; // leaves what is being typed
  }
  if (lane.pick) {
    const several = state.refs.length > 1;
    lane.pick.hidden = !several;
    lane.name.hidden = several;
    lane.pick.replaceChildren(...state.refs.map((f) => el("option", {}, `${f.name} · ${rangeText(f)}`)));
    lane.pick.selectedIndex = state.refs.indexOf(file);
  }
  if (!ready) {
    lane.text.textContent = rangeText(file);
    return;
  }

  const { duration } = entry.buffer;
  if (lane.drawn !== file) {
    lane.path.setAttribute("d", entry.path);
    lane.drawn = file;
  }
  const from = range ? range.start : 0;
  const to = range ? range.end : 0;
  lane.text.textContent = `${rangeText(file)} · ${nf1.format(to - from)} s`;
  lane.shades[0].setAttribute("style", `left:0;width:${pct(from / duration)}`);
  lane.shades[1].setAttribute("style", `left:${pct(to / duration)};right:0`);
  for (const [name, at] of [["start", from], ["end", to]]) {
    const node = lane.edges[name];
    node.style.left = pct(at / duration);
    node.setAttribute("aria-valuemax", duration.toFixed(1));
    node.setAttribute("aria-valuenow", at.toFixed(1));
    node.setAttribute("aria-valuetext", `${nf1.format(at)} segundos`);
  }
}

function onEdgeKey(e, side, edge) {
  const { duration } = decoded.get(fileOf(side)).buffer;
  const now = resolve(rangeOf(fileOf(side)), duration) ?? { start: 0, end: duration };
  const step = e.shiftKey ? 1 : 0.1;
  const target = {
    ArrowLeft: now[edge] - step, ArrowDown: now[edge] - step,
    ArrowRight: now[edge] + step, ArrowUp: now[edge] + step,
    Home: 0, End: duration,
  }[e.key];
  if (target === undefined) return;
  e.preventDefault();
  setRange(side, moveEdge(rangeOf(fileOf(side)), edge, target, duration));
  commit();
}

/* Near an edge the drag moves it; elsewhere it creates a range; a click moves the playback line. */
function wirePointer(wave, side) {
  let drag = null;
  const secondsAt = (e) => {
    const box = wave.getBoundingClientRect();
    return Math.max(0, Math.min(1, (e.clientX - box.left) / box.width)) * drag.duration;
  };
  wave.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || drag) return;
    const file = fileOf(side);
    const { duration } = decoded.get(file).buffer;
    const box = wave.getBoundingClientRect();
    const range = resolve(rangeOf(file), duration);
    const px = (s) => (s / duration) * box.width;
    drag = {
      id: e.pointerId, file, duration, x: e.clientX, before: rangeOf(file), moved: false,
      edge: range && edgeAt(e.clientX - box.left, px(range.start), px(range.end), EDGE_REACH_PX),
    };
    drag.from = secondsAt(e);
    wave.setPointerCapture(e.pointerId);
  });
  wave.addEventListener("pointermove", (e) => {
    if (e.pointerId !== drag?.id || drag.file !== fileOf(side)) return;
    if (!drag.moved && Math.abs(e.clientX - drag.x) < CLICK_PX) return;
    drag.moved = true;
    setRange(side, drag.edge
      ? moveEdge(drag.before, drag.edge, secondsAt(e), drag.duration)
      : between(drag.from, secondsAt(e), drag.duration));
  });
  wave.addEventListener("pointerup", (e) => {
    if (e.pointerId !== drag?.id) return;
    const { moved, from, file } = drag;
    drag = null;
    if (file !== fileOf(side)) return;
    if (moved) commit();
    else goTo(side, from);
  });
  wave.addEventListener("pointercancel", (e) => { // the browser took the gesture to scroll
    if (e.pointerId !== drag?.id) return;
    const { before, file } = drag;
    drag = null;
    if (file === fileOf(side)) setRange(side, before);
  });
}

/** Listen to `side` from a second of its file, if it is inside the range. */
function goTo(side, seconds) {
  const track = player.tracks[side];
  if (!track || seconds < track.range.start || seconds >= track.range.end) return;
  player.switchTo(side);
  player.seek(seconds - track.range.start);
  paintTransport();
}

/* ---------- playback controls ---------- */

/** Apply the ranges to what is heard. Called when a change ends, not while dragging. */
function commit() {
  clearTimeout(typing);
  updateTracks();
  paintTransport();
}

function paintTransport() {
  const { playing, track, side } = player;
  const button = $("#listen-play");
  if (button.dataset.playing !== String(playing)) {
    button.dataset.playing = String(playing);
    button.replaceChildren(svg(playing ? ICON_PAUSE : ICON_PLAY, 24));
    button.setAttribute("aria-label", playing ? "Pausar" : "Escuchar");
  }
  button.disabled = !track && !playing;
  for (const b of document.querySelectorAll("#listen .segmented button")) {
    b.setAttribute("aria-pressed", String(b.dataset.side === side));
    b.disabled = !canHear(b.dataset.side);
  }
  paintPosition();
}

function paintPosition() {
  const { track, side, position } = player;
  $("#listen-time").textContent = track ? `${clock(position)} / ${clock(track.range.length)}` : "";
  for (const [name, lane] of Object.entries(lanes)) {
    lane.line.hidden = name !== side || !track;
    if (!lane.line.hidden) lane.line.style.left = pct((track.range.start + position) / track.buffer.duration);
  }
}

/** Update the card after the chosen files change. */
export function renderListen() {
  if (!state.refs.includes(shownRef)) {
    shownRef = state.refs[0] ?? null;
    if (player.side === "ref") player.stop();
  }
  if (!canHear(player.side)) player.stop();
  $("#listen").hidden = !state.mine && !shownRef;
  for (const side of Object.keys(SIDES)) {
    const file = fileOf(side);
    if (file && !decoded.has(file)) decode(file);
    paintLane(side);
  }
  updateTracks();
  const other = player.side === "mine" ? "ref" : "mine";
  if (!canHear(player.side) && canHear(other)) player.switchTo(other);
  paintTransport();
}

export function initListen() {
  let following = false;
  player = new RangePlayer(() => {
    paintTransport();
    if (player.playing && !following) {
      following = true;
      requestAnimationFrame(function step() {
        paintPosition();
        following = player.playing;
        if (following) requestAnimationFrame(step);
      });
    }
  });
  for (const side of Object.keys(SIDES)) lanes[side] = buildLane(side);
  $("#lanes").append(lanes.mine.root, lanes.ref.root);
  $("#listen-play").addEventListener("click", () => (player.playing ? player.pause() : player.play()));
  $("#listen-loop").addEventListener("change", (e) => player.setLoop(e.target.checked));
  $("#listen-match").addEventListener("change", updateTracks);
  for (const b of document.querySelectorAll("#listen .segmented button")) {
    b.addEventListener("click", () => player.switchTo(b.dataset.side));
  }
  window.addEventListener("hashchange", () => player.pause()); // another view opens
}
