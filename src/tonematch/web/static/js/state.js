/* State shared by the comparison views: chosen files, current report and take. */

export const BANDS = [
  { key: "low", name: "Graves", short: "Graves", hint: "80–250 Hz · Bass" },
  { key: "low_mid", name: "Graves-medios", short: "Gr-medios", hint: "250–800 Hz · Bass/Middle" },
  { key: "mid", name: "Medios", short: "Medios", hint: "0,8–2 kHz · Middle" },
  { key: "high_mid", name: "Medios-agudos", short: "Med-agudos", hint: "2–5 kHz · Treble" },
  { key: "presence", name: "Presencia", short: "Presencia", hint: "5–10 kHz · Presence" },
];

export const state = { mine: null, refs: [], report: null, applied: new Set(), takeId: null, song: null };
