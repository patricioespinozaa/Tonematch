/* Arithmetic of the ranges that are heard and compared. No DOM and no audio (F0008).
   A range is { start, end } in seconds; null means the start or the end of the file. */

export const WHOLE = Object.freeze({ start: null, end: null });
export const MIN_RANGE_S = 1; // the shortest range the waveform creates; the server needs 0.5 s
const STEP_S = 0.1; // the fields show one decimal

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const round = (v) => Math.round(v * 10) / 10;

/** Real limits of a range in a file, or null if nothing of the file is inside it. */
export function resolve({ start, end }, duration) {
  const from = Math.max(0, start ?? 0);
  const to = Math.min(duration, end ?? duration);
  return to > from ? { start: from, end: to, length: to - from } : null;
}

function tidy(start, end, duration) {
  return {
    start: start < STEP_S / 2 ? null : round(start),
    end: end > duration - STEP_S / 2 ? null : round(end),
  };
}

/** Range between two points in any order, widened to MIN_RANGE_S inside the file. */
export function between(a, b, duration) {
  let start = clamp(Math.min(a, b), 0, duration);
  let end = clamp(Math.max(a, b), 0, duration);
  if (end - start < MIN_RANGE_S) {
    if (b < a) start = Math.max(0, end - MIN_RANGE_S);
    end = Math.min(duration, start + MIN_RANGE_S);
    start = Math.max(0, end - MIN_RANGE_S);
  }
  return tidy(start, end, duration);
}

/** Move one edge ("start" or "end") to `seconds` without crossing the other one.
    A range that was typed shorter than MIN_RANGE_S can grow, but does not jump to it. */
export function moveEdge(range, edge, seconds, duration) {
  const now = resolve(range, duration) ?? { start: 0, end: duration, length: duration };
  const least = Math.max(STEP_S, Math.min(MIN_RANGE_S, now.length)); // one step survives rounding
  if (edge === "start") {
    return tidy(clamp(seconds, 0, Math.max(0, now.end - least)), now.end, duration);
  }
  return tidy(now.start, clamp(seconds, Math.min(duration, now.start + least), duration), duration);
}

/** Edge within `reach` of `x` (same unit for all), or null. The nearest one wins. */
export function edgeAt(x, startX, endX, reach) {
  const toStart = Math.abs(x - startX);
  const toEnd = Math.abs(x - endX);
  if (Math.min(toStart, toEnd) > reach) return null;
  if (toStart === toEnd) return x < startX ? "start" : "end";
  return toStart < toEnd ? "start" : "end";
}

/** Where the other side continues: the same distance from its start, or 0 if it is shorter. */
export const carryOver = (offset, length) => (offset < length ? offset : 0);

/** Offset that keeps the same second of the file when its range changes, or 0 if it was left out. */
export function keepPlace(offset, before, after) {
  const second = before.start + offset;
  return second >= after.start && second < after.end ? second - after.start : 0;
}

/** Highest absolute sample of each of `buckets` equal parts, over all the channels. */
export function peaks(channels, buckets) {
  const n = channels[0].length;
  const out = new Array(buckets).fill(0);
  for (const samples of channels) {
    for (let b = 0; b < buckets; b++) {
      const to = Math.floor(((b + 1) * n) / buckets);
      let top = out[b];
      for (let i = Math.floor((b * n) / buckets); i < to; i++) {
        const v = Math.abs(samples[i]);
        if (v > top) top = v;
      }
      out[b] = top;
    }
  }
  return out;
}

/** Average level (RMS) of a stretch of the file. Only sets the playback volume. */
export function level(channels, sampleRate, { start, end }) {
  const from = Math.floor(start * sampleRate);
  let sum = 0;
  let count = 0;
  for (const samples of channels) {
    const to = Math.min(samples.length, Math.ceil(end * sampleRate));
    for (let i = from; i < to; i++) sum += samples[i] * samples[i];
    count += Math.max(0, to - from);
  }
  return count ? Math.sqrt(sum / count) : 0;
}

/** Playback gain of a side: lowers the louder one to the level of the other, never raises. */
export function matchGain(own, other) {
  return own > 0 && other > 0 ? Math.min(1, other / own) : 1;
}
