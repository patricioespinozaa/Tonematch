/* Editor of the text of a sheet (F0015). It keeps what was not saved, one draft per sheet, until
   it is saved, discarded or the page is closed. The server validates the text. */
import { $, el } from "../dom.js";
import { ask } from "./api.js";

// Sheet name -> { name, text, original, version, issues, usable, problem, unread, saving }
const drafts = new Map();
let current = null;
let saved = () => {};
let discarded = () => {};

const isDirty = (draft) => draft.text !== draft.original;

/* Whether there is text of this sheet that was not saved. */
export function hasDraft(name) {
  const draft = drafts.get(name);
  return !!draft && isDirty(draft);
}

/* Open the text of a sheet, or go on with its draft. `unread` says why the sheet could not be
   read; then only the name is known. */
export function openEditor({ name, text, version, issues, song }, unread = "") {
  if (!hasDraft(name)) {
    // The text area only has \n: comparing with another line break would look like an edit.
    const original = text.replace(/\r\n?/g, "\n");
    const errors = issues.filter((i) => i.level === "error");
    drafts.set(name, { name, text: original, original, version, issues: errors, usable: !!song, problem: "", unread: "", saving: false });
  }
  current = drafts.get(name);
  current.unread = unread;
  $("#sheet-text").value = current.text;
  $("#sheet-text").setSelectionRange(0, 0); // otherwise the focus scrolls to the end
  draw();
}

export function closeEditor() {
  if (current && !isDirty(current) && !current.saving) drafts.delete(current.name);
  current = null;
  draw();
}

function draw() {
  $("#sheet-editor").hidden = !current;
  if (!current) return;
  const { issues, unread, saving } = current;
  const problem = current.problem || unread;
  $("#sheet-text").readOnly = saving;
  $("#btn-sheet-save").disabled = saving || !isDirty(current);
  $("#btn-sheet-discard").disabled = saving;
  $("#btn-sheet-discard").textContent = isDirty(current) ? "Descartar cambios" : "Cancelar";
  $("#btn-sheet-discard").hidden = !isDirty(current) && !current.usable; // there is nothing to go back to
  $("#sheet-problems").hidden = !problem && !issues.length;
  $("#sheet-problems-title").textContent = current.problem ? "No se guardó"
    : unread ? "No se pudo leer la ficha"
    : issues.length === 1 ? "Corrige este error" : `Corrige estos ${issues.length} errores`;
  $("#sheet-problems-list").replaceChildren(...(problem
    ? [el("li", {}, problem)]
    : issues.map((i) => el("li", {}, i.path === "(archivo)" ? i.message : `${i.path}: ${i.message}`))));
}

async function save() {
  const draft = current;
  Object.assign(draft, { saving: true, problem: "", unread: "", issues: [] });
  draw();
  let sheet = null;
  try {
    const { name, version, text } = draft;
    const answer = await ask("/api/songs/save", { name, version, text });
    if (answer.saved) sheet = answer;
    else draft.issues = answer.issues;
  } catch (err) {
    draft.problem = err.message;
  }
  draft.saving = false;
  if (sheet) drafts.delete(draft.name);
  const visible = current === draft; // the user may be looking at another sheet by now
  if (sheet) {
    if (visible) current = null;
    saved(sheet, visible);
  }
  draw();
  if (visible && !sheet) $("#sheet-problems").scrollIntoView({ block: "nearest" });
}

function discard() {
  const { name } = current;
  drafts.delete(name);
  current = null;
  draw();
  discarded(name);
}

/* `onSaved(sheet, visible)` gets the sheet as it was saved; `onDiscarded(name)`, its name. */
export function initEditor(onSaved, onDiscarded) {
  saved = onSaved;
  discarded = onDiscarded;
  $("#sheet-text").addEventListener("input", () => { current.text = $("#sheet-text").value; draw(); });
  $("#btn-sheet-save").addEventListener("click", save);
  $("#btn-sheet-discard").addEventListener("click", discard);
  window.addEventListener("beforeunload", (e) => { if ([...drafts.values()].some(isDirty)) e.preventDefault(); });
}
