/* Take history, kept only in this browser, and what it teaches the calibration. */
import { state } from "./state.js";

const HISTORY_KEY = "tonematch.history.v1";
const EQ_IDS = new Set(["bass", "middle", "treble", "presence"]);

function refKeyFromNames(names) { return [...names].sort().join("|"); }
function refKey(report) { return refKeyFromNames(report.sources.reference); }

export function loadHistory() {
  try { return JSON.parse(localStorage.getItem(HISTORY_KEY)) || []; } catch { return []; }
}
export function storeHistory(h) {
  try { localStorage.setItem(HISTORY_KEY, JSON.stringify(h.slice(-200))); } catch { /* no storage: memory only */ }
}

/* `learnable` is false if knobs can move after it without a mark, as in the live mode (F0006). */
export function saveTake(report, learnable = true) {
  const h = loadHistory();
  const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  h.push({
    id,
    learnable,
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

/* Generic points that equal the change made on the pedal; null if they cannot be used to calibrate. */
function learnPoints(s) {
  if (s.device) return s.device.learn_points;
  return s.knob_delta ? (s.action === "subir" ? 1 : -1) * s.knob_delta : null;
}

export function persistApplied() {
  if (!state.takeId) return;
  const h = loadHistory();
  const take = h.find((t) => t.id === state.takeId);
  if (!take) return;
  take.applied = [...state.applied];
  storeHistory(h);
}

/* A knob moved without a mark: the last take with these references no longer explains the next. */
export function forgetLearning(refNames) {
  const key = refKeyFromNames(refNames);
  const h = loadHistory();
  const last = h.filter((t) => t.refKey === key).pop();
  if (!last) return;
  last.learnable = false;
  storeHistory(h);
}

/* Data to learn the calibration: the last take with these references and what was marked as applied. */
export function learnPayload(refNames) {
  const key = refKeyFromNames(refNames);
  const takes = loadHistory().filter((t) => t.refKey === key && t.mine_curve);
  const last = takes[takes.length - 1];
  if (last?.learnable === false) return null;
  if (!last || !last.applied || !last.applied.length) return null;
  const moves = last.applied.map((i) => last.moves[i]).filter(Boolean);
  const points = (m) => m.learn_points !== undefined ? m.learn_points : learnPoints(m); // takes from before 0.4
  const eq = moves.filter((m) => EQ_IDS.has(m.control_id) && points(m));
  if (!eq.length) return null;
  return JSON.stringify({
    previous_mine_curve: last.mine_curve,
    applied: eq.map((m) => ({ control_id: m.control_id, points: points(m) })),
    other_changes: moves.some((m) => !EQ_IDS.has(m.control_id) || points(m) === null),
  });
}

export function currentTakes() {
  const h = loadHistory();
  if (!h.length) return [];
  const key = state.report ? refKey(state.report) : h[h.length - 1].refKey;
  return h.filter((t) => t.refKey === key);
}
