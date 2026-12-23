/* Rules of the practice tab format (F0012, R-01 and R-02), to report errors without a server.
   Mirrors src/tonematch/tabs/schema.py. The files in examples/tabs/invalid/ keep both versions
   in step: a change here goes there too. */

export const SLOTS_PER_BEAT = 4; // the grid is in sixteenth notes
export const BEATS = { "4/4": 4, "3/4": 3, "2/4": 2 };
export const DEFAULT_TIME = "4/4";

const TAB_VERSION = "1.0";
const STRINGS = 6;
const MIN_BPM = 20; // tempos written in the tab, not the range of the control
const MAX_BPM = 400;
const SLIDES = ["in", "out_down", "out_up"];
const FLAGS = ["mute", "tie", "legato_next", "vibrato"];

const TAB_FIELDS = ["tab_version", "title", "artist", "tuning", "base_bpm", "tracks", "sections", "measures"];
const TRACK_FIELDS = ["id", "name"];
const SECTION_FIELDS = ["name", "from", "to", "tracks"];
const MEASURE_FIELDS = ["number", "time", "bpm", "notes"];
const NOTE_FIELDS = ["track", "slot", "frets", ...FLAGS, "grace", "slide", "hint"];

const isObject = (v) => typeof v === "object" && v !== null && !Array.isArray(v);
const isText = (v) => typeof v === "string" && v.trim() !== "";
const isBpm = (v) => typeof v === "number" && v >= MIN_BPM && v <= MAX_BPM;
const isFilledList = (v) => Array.isArray(v) && v.length > 0;
const isFlag = (v) => typeof v === "boolean";
const isTime = (v) => typeof v === "string" && Object.hasOwn(BEATS, v);
const matches = (re) => (v) => typeof v === "string" && re.test(v);
const isNoteName = matches(/^[A-G][#b]?$/);
const isFret = matches(/^([0-9]{1,2}|x)$/);
const isGrace = matches(/^[0-9]{1,2}$/);

const BPM_MESSAGE = `debe ser un número entre ${MIN_BPM} y ${MAX_BPM}`;
const TEXT_MESSAGE = "debe ser un texto";
const OBJECT_MESSAGE = "debe ser un objeto";

/* Returns the problems of a tab already read from JSON as {path, message}; empty if valid. */
export function validateTab(data) {
  const errors = [];
  const add = (path, message) => { errors.push({ path, message }); };

  // Reports the fields that the format does not have: a typo would lose its effect.
  function known(object, fields, prefix = "") {
    for (const key of Object.keys(object)) if (!fields.includes(key)) add(prefix + key, "campo no admitido");
  }

  // Checks one field and tells whether it is there and valid.
  function field(object, key, valid, message, { prefix = "", required = false } = {}) {
    if (!Object.hasOwn(object, key)) {
      if (required) add(prefix + key, "falta este campo");
      return false;
    }
    if (valid(object[key])) return true;
    add(prefix + key, message);
    return false;
  }

  function checkTuning() {
    const message = "debe tener 6 notas, de la 6ª a la 1ª cuerda";
    if (!field(data, "tuning", (v) => Array.isArray(v) && v.length === STRINGS, message, { required: true })) return;
    data.tuning.forEach((name, i) => {
      if (!isNoteName(name)) add(`tuning[${i}]`, "debe ser una nota de A a G, con # o b si hace falta");
    });
  }

  function checkTracks() {
    const ids = new Set();
    if (!field(data, "tracks", isFilledList, "debe tener al menos una guitarra", { required: true })) return ids;
    data.tracks.forEach((track, i) => {
      if (!isObject(track)) return add(`tracks[${i}]`, OBJECT_MESSAGE);
      const opts = { prefix: `tracks[${i}].`, required: true };
      known(track, TRACK_FIELDS, opts.prefix);
      field(track, "name", isText, TEXT_MESSAGE, opts);
      if (!field(track, "id", isText, TEXT_MESSAGE, opts)) return;
      if (ids.has(track.id)) add(`${opts.prefix}id`, "está repetido");
      ids.add(track.id);
    });
    return ids;
  }

  function checkFrets(note, prefix) {
    const message = "debe tener al menos un par [cuerda, traste]";
    if (!field(note, "frets", isFilledList, message, { prefix, required: true })) return;
    const used = new Set();
    note.frets.forEach((pair, i) => {
      const path = `${prefix}frets[${i}]`;
      if (!(Array.isArray(pair) && pair.length === 2)) return add(path, "debe ser un par [cuerda, traste]");
      const [string, fret] = pair;
      if (!(Number.isInteger(string) && string >= 1 && string <= STRINGS)) add(path, `la cuerda debe estar entre 1 y ${STRINGS}`);
      else if (used.has(string)) add(path, `la cuerda ${string} está repetida`);
      else used.add(string);
      if (!isFret(fret)) add(path, 'el traste debe ser un texto, como "3" o "x"');
    });
  }

  function checkNotes(measure, measurePrefix, tracks) {
    const last = BEATS[isTime(measure.time) ? measure.time : DEFAULT_TIME] * SLOTS_PER_BEAT - 1;
    const used = new Set();
    measure.notes.forEach((note, i) => {
      if (!isObject(note)) return add(`${measurePrefix}notes[${i}]`, OBJECT_MESSAGE);
      const prefix = `${measurePrefix}notes[${i}].`;
      const required = { prefix, required: true };
      known(note, NOTE_FIELDS, prefix);
      const hasTrack = field(note, "track", (v) => tracks.has(v), "no está en tracks", required);
      const hasSlot = field(note, "slot", Number.isInteger, "debe ser un número entero", required);
      if (hasSlot && !(note.slot >= 0 && note.slot <= last)) add(`${prefix}slot`, `fuera del compás (0-${last})`);
      else if (hasSlot && hasTrack) {
        const key = `${note.slot} ${note.track}`;
        if (used.has(key)) add(`${prefix}slot`, "ya hay una nota ahí; junta los trastes en frets");
        used.add(key);
      }
      checkFrets(note, prefix);
      for (const flag of FLAGS) field(note, flag, isFlag, "debe ser true o false", { prefix });
      field(note, "grace", isGrace, 'debe ser un traste, como "5"', { prefix });
      field(note, "slide", (v) => SLIDES.includes(v), "debe ser in, out_down o out_up", { prefix });
      field(note, "hint", isText, TEXT_MESSAGE, { prefix });
    });
  }

  function checkMeasures(tracks) {
    if (!field(data, "measures", isFilledList, "debe tener al menos un compás", { required: true })) return 0;
    data.measures.forEach((measure, i) => {
      if (!isObject(measure)) return add(`measures[${i}]`, OBJECT_MESSAGE);
      const prefix = `measures[${i}].`;
      known(measure, MEASURE_FIELDS, prefix);
      field(measure, "number", (v) => v === i + 1, `debe ser ${i + 1}: los compases van seguidos desde 1`, { prefix, required: true });
      field(measure, "time", isTime, "debe ser 4/4, 3/4 o 2/4", { prefix });
      field(measure, "bpm", isBpm, BPM_MESSAGE, { prefix });
      if (field(measure, "notes", Array.isArray, "debe ser una lista", { prefix })) checkNotes(measure, prefix, tracks);
    });
    return data.measures.length;
  }

  function checkSectionTracks(section, prefix, tracks) {
    if (!field(section, "tracks", isFilledList, "debe tener al menos una guitarra", { prefix })) return;
    section.tracks.forEach((track, i) => {
      if (!tracks.has(track)) add(`${prefix}tracks[${i}]`, "no está en tracks");
      else if (section.tracks.indexOf(track) < i) add(`${prefix}tracks[${i}]`, "está repetido");
    });
  }

  // The sections split the song: a measure outside all of them could not be reached.
  function checkSections(tracks, count) {
    if (!field(data, "sections", isFilledList, "debe tener al menos una sección")) return;
    let start = 1;
    for (const [i, section] of data.sections.entries()) {
      if (!isObject(section)) {
        add(`sections[${i}]`, OBJECT_MESSAGE);
        continue;
      }
      if (start > count) return add(`sections[${i}]`, `sobra: la tab termina en el compás ${count}`);
      const prefix = `sections[${i}].`;
      const required = { prefix, required: true };
      const first = start;
      known(section, SECTION_FIELDS, prefix);
      field(section, "name", isText, TEXT_MESSAGE, required);
      field(section, "from", (v) => v === first, `debe ser ${first}: las secciones van seguidas desde el compás 1`, required);
      const validEnd = field(section, "to", (v) => Number.isInteger(v) && v >= first && v <= count, `debe ser un compás entre ${first} y ${count}`, required);
      checkSectionTracks(section, prefix, tracks);
      if (!validEnd) return; // what follows depends on where this one ends
      start = section.to + 1;
    }
    if (start <= count) add("sections", `faltan compases: del ${start} al ${count}`);
  }

  if (!isObject(data)) {
    add("", "la tab debe ser un objeto JSON");
    return errors;
  }
  known(data, TAB_FIELDS);
  field(data, "tab_version", (v) => v === TAB_VERSION, `versión no admitida; usa "${TAB_VERSION}"`, { required: true });
  field(data, "title", isText, TEXT_MESSAGE, { required: true });
  field(data, "artist", isText, TEXT_MESSAGE);
  checkTuning();
  field(data, "base_bpm", isBpm, BPM_MESSAGE, { required: true });
  const tracks = checkTracks();
  const count = checkMeasures(tracks);
  if (count) checkSections(tracks, count);
  return errors;
}
