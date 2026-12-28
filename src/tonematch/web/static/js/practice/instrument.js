/* Shows what the hand does on the drawing that the player chose: the 2D fretboard or the 3D guitar
   (F0014). The 3D code and its library load the first time that it is chosen (ADR-0007). */
import { drawFretboard } from "./fretboard.js";
import { FRETS } from "./guitar/spec.js";

const NO_3D = "No se pudo mostrar la guitarra en 3D. Se muestra el mástil 2D.";

const color = (token) => getComputedStyle(document.documentElement).getPropertyValue(token).trim();

/* Frets of a note that the 3D guitar does not have. */
const beyond = (note) => (note?.frets ?? []).map((f) => Number(f.fret)).filter((fret) => fret > FRETS);

/* `board` holds the 2D drawing, `canvas` the 3D one and `message` what could not be shown. */
export function createInstrument({ board, canvas, message }) {
  let view = "2d";
  let guitar = null; // promise of the 3D scene
  let scene = null;
  let fretboard = null;
  let section = null;
  let hand = null;

  function update() {
    const in3d = view !== "2d" && !!scene;
    board.hidden = in3d;
    canvas.hidden = !in3d;
    if (!section) return;
    if (in3d) scene.frame(view === "neck" ? section : null);
    show();
  }

  function show() {
    if (!hand) return;
    const in3d = view !== "2d" && !!scene;
    (in3d ? scene : fretboard).show(hand);
    const missing = in3d ? [...new Set([...beyond(hand.held), ...beyond(hand.next)])] : [];
    if (in3d || view === "2d") {
      message.textContent = missing.length
        ? `La guitarra llega al traste ${FRETS}: el ${missing.join(" y el ")} solo sale en la tablatura.` : "";
    }
    message.hidden = !message.textContent;
  }

  return {
    /* "2d", "neck" (3D neck) or "guitar" (the whole 3D guitar). */
    async setView(name) {
      view = name;
      message.textContent = "";
      update(); // the previous drawing stays until the 3D one is ready
      scene?.resetTurn();
      if (name === "2d" || scene) return;
      try {
        guitar ??= import("./guitar/scene.js").then((module) =>
          module.createGuitarScene(canvas, { now: color("--mine"), next: color("--text") }));
        scene = await guitar;
      } catch (error) {
        console.error(error);
        guitar = null; // so that choosing it again tries again
        if (view !== "2d") message.textContent = NO_3D;
      }
      update();
      scene?.resetTurn();
    },
    /* `range` is what drawFretboard() takes, plus `highest`, the highest fret of the section. */
    setSection(range) {
      section = range;
      fretboard = drawFretboard(board, range);
      update();
    },
    /* `next` is what handAt() returns. */
    show(next) {
      hand = next;
      show();
    },
  };
}
