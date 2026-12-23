/* Opens a tab in the browser. The file is never sent to the server (F0012, R-03). */
import { validateTab } from "./schema.js";
import { buildSong } from "./song.js";

const MAX_BYTES = 1024 * 1024;

/* The tab cannot be used: `message` is the headline and `problems` the errors by field. */
export class TabFileError extends Error {
  constructor(message, problems = []) {
    super(message);
    this.problems = problems;
  }
}

/* Reads a File, or a Blob with a name, and returns the song. Throws TabFileError. */
export async function openTab(file) {
  if (file.size > MAX_BYTES) throw new TabFileError(`No se pudo abrir ${file.name}: pesa más de 1 MB.`);
  let text;
  try {
    text = await file.text();
  } catch {
    throw new TabFileError(`No se pudo abrir ${file.name}.`);
  }
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    throw new TabFileError(`No se pudo leer ${file.name}: no es un JSON válido.`);
  }
  const errors = validateTab(data);
  if (errors.length) {
    throw new TabFileError(`No se pudo abrir ${file.name}`, errors.map((e) => (e.path ? `${e.path}: ${e.message}` : e.message)));
  }
  return buildSong(data);
}
