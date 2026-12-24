/* Shows the guitar in a canvas and lights up the notes. It draws only when something changes,
   so that it does not drain a battery while the tab is paused. */
import * as THREE from "../../../vendor/three/three.module.js";
import { fretX, kindOf, pressPoint } from "./geometry.js";
import { buildGuitar } from "./model.js";
import { BODY_DEPTH, BOARD_TOP, FRETS, STRINGS } from "./spec.js";

const FIELD_OF_VIEW = 28;
const MAX_PIXEL_RATIO = 2;
const MARKER_RADIUS = 4.2; // mm; the strings are at least 7 mm apart
const MIN_MARK_PX = 3; // radius on screen, when the whole guitar is shown
const HELD_SCALE = 0.6; // a note that keeps ringing is smaller than one to play
const MARGIN = 1.03;
const DRAG_SPEED = 0.006;
const DARK = new THREE.Color(0);
const NARROW = 3; // width / height; below it, the neck shows only the frets that are used
const MIN_FRETS = 5;
/* Rolled half a turn, as guitars are usually shown: head to the right and tuners up. The neck view
   is not, so that its strings follow the order of the tab. */
const GUITAR = { min: [-185, -138, -BODY_DEPTH], max: [792, 157, 20], turn: -0.2, lean: 0.38, up: -1 };

/* The neck from the nut, where open strings are marked, to a fret. */
const neckTo = (fret) => ({
  min: [-26, -32, BOARD_TOP], max: [fretX(Math.min(fret, FRETS)) + 10, 32, BOARD_TOP], turn: 0, lean: -0.42, up: 1,
});

/* A dim studio with bright panels: without it, chrome would have nothing to reflect. */
function studio(renderer) {
  const room = new THREE.Scene();
  const panel = (color, strength, size, position) => {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(strength) }));
    mesh.position.set(...position);
    room.add(mesh);
  };
  room.add(new THREE.Mesh(new THREE.SphereGeometry(50, 24, 16),
    new THREE.MeshBasicMaterial({ color: 0x565d66, side: THREE.BackSide })));
  panel(0xffffff, 9, [30, 1, 12], [0, 22, 14]);
  panel(0xdfeaff, 5, [1, 24, 16], [-28, 4, 12]);
  panel(0xfff0dd, 3, [1, 18, 16], [28, -4, 14]);
  panel(0xffffff, 3, [34, 6, 1], [0, 10, 38]);
  panel(0xffffff, 4, [30, 12, 1], [0, 14, -34]); // for the back of the guitar
  const generator = new THREE.PMREMGenerator(renderer);
  const texture = generator.fromScene(room, 0.03).texture;
  generator.dispose();
  return texture;
}

const crossPoints = (radius, thin) => [
  [thin, radius], [thin, thin], [radius, thin], [radius, -thin], [thin, -thin], [thin, -radius],
  [-thin, -radius], [-thin, -thin], [-radius, -thin], [-radius, thin], [-thin, thin], [-thin, radius],
].map(([x, y]) => new THREE.Vector2(x, y));

/* Solid cross, or only its outline, which leaves room for the solid one inside. */
function crossGeometry(outlined) {
  const shape = new THREE.Shape(outlined ? crossPoints(6.2, 2.4) : crossPoints(4.8, 1.2));
  if (outlined) shape.holes.push(new THREE.Path(crossPoints(5.2, 1.4)));
  return new THREE.ShapeGeometry(shape).rotateZ(Math.PI / 4);
}

/* Places the camera so that the box of a view just fits, whatever the shape of the canvas.
   Returns the height that it covers, in mm. */
function frame(camera, { min, max, up: upwards }, { turn, lean }) {
  const center = min.map((v, i) => (v + max[i]) / 2);
  const target = new THREE.Vector3(...center);
  const back = new THREE.Vector3(Math.sin(turn) * Math.cos(lean), Math.sin(lean), Math.cos(turn) * Math.cos(lean));
  camera.up.set(0, upwards, 0);
  camera.position.copy(back).add(target);
  camera.lookAt(target);
  camera.updateMatrix();
  const [right, up] = [0, 1].map((column) => new THREE.Vector3().setFromMatrixColumn(camera.matrix, column));
  const slope = Math.tan((camera.fov * Math.PI) / 360);
  let distance = 0;
  for (let corner = 0; corner < 8; corner++) {
    const point = new THREE.Vector3(...center.map((v, i) => ((corner >> i) & 1 ? max[i] : min[i]) - v));
    const across = Math.abs(point.dot(right)) / camera.aspect;
    distance = Math.max(distance, point.dot(back) + Math.max(across, Math.abs(point.dot(up))) / slope);
  }
  camera.position.copy(back).multiplyScalar(distance * MARGIN).add(target);
  return 2 * slope * distance * MARGIN;
}

/* Starts the view in `canvas`. `colors` has {now, next} as CSS colors.
   Throws if the browser has no WebGL. */
export function createGuitarScene(canvas, colors) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.78;
  const scene = new THREE.Scene();
  scene.environment = studio(renderer);
  const key = new THREE.DirectionalLight(0xffffff, 1.1);
  scene.add(key);
  const camera = new THREE.PerspectiveCamera(FIELD_OF_VIEW, 1, 10, 8000);
  const { group, strings } = buildGuitar();
  scene.add(group);

  const palette = Object.fromEntries(Object.entries(colors).map(([k, v]) => [k, new THREE.Color(v)]));
  const markers = { now: createMarkers("now"), next: createMarkers("next") };
  let frets = null; // {last, highest} to show the neck, null for the whole guitar
  let angles = { turn: GUITAR.turn, lean: GUITAR.lean };
  let struck = false; // the note starts now, instead of ringing
  let drag = null; // last point of the pointer; movementX is not reliable on every phone
  let pending = null;

  /* One mark per string: a dot or a ring, and for a dead string a cross or its outline. */
  function createMarkers(name) {
    const mark = name === "now"
      ? new THREE.SphereGeometry(MARKER_RADIUS, 24, 16).scale(1, 1, 0.55)
      : new THREE.TorusGeometry(MARKER_RADIUS + 0.8, 0.9, 10, 32);
    const cross = crossGeometry(name === "next");
    return Array.from({ length: STRINGS }, () => {
      const mesh = new THREE.Mesh(mark, new THREE.MeshBasicMaterial({ color: palette[name], toneMapped: false }));
      mesh.visible = false;
      scene.add(mesh);
      return { mesh, mark, cross };
    });
  }

  function place(name, frets) {
    markers[name].forEach(({ mesh, mark, cross }, i) => {
      const note = frets[i];
      const point = note && pressPoint(note.string, note.fret);
      mesh.visible = !!point;
      if (!point) return;
      const [x, y, z] = point;
      mesh.position.set(x, y, z + 1.5);
      mesh.geometry = kindOf(note.fret) === "dead" ? cross : mark;
    });
  }

  function draw() {
    pending = null;
    const { clientWidth: width, clientHeight: height } = canvas;
    if (!width || !height) return; // hidden
    renderer.setPixelRatio(Math.min(devicePixelRatio, MAX_PIXEL_RATIO));
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    const to = frets && (camera.aspect < NARROW ? Math.max(MIN_FRETS, frets.highest) : frets.last);
    const view = frets ? neckTo(to) : GUITAR;
    scene.environmentRotation.z = view.up > 0 ? 0 : Math.PI; // the light always comes from above
    key.position.set(-200 * view.up, 500 * view.up, 700);
    const mm = frame(camera, view, angles);
    const enlarge = Math.max(1, (MIN_MARK_PX * mm) / (height * MARKER_RADIUS));
    for (const { mesh } of [...markers.now, ...markers.next]) mesh.scale.setScalar(enlarge);
    if (!struck) for (const { mesh } of markers.now) mesh.scale.multiplyScalar(HELD_SCALE);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  }

  const redraw = () => { pending ??= requestAnimationFrame(draw); };

  const resize = new ResizeObserver(redraw);
  resize.observe(canvas);
  canvas.addEventListener("webglcontextrestored", () => {
    scene.environment = studio(renderer);
    redraw();
  });
  canvas.addEventListener("pointerdown", (e) => {
    canvas.setPointerCapture(e.pointerId);
    drag = [e.clientX, e.clientY];
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!canvas.hasPointerCapture(e.pointerId)) return;
    const { up } = frets ? neckTo(frets.last) : GUITAR;
    angles.turn -= up * (e.clientX - drag[0]) * DRAG_SPEED;
    angles.lean = Math.max(-1.4, Math.min(1.4, angles.lean + up * (e.clientY - drag[1]) * DRAG_SPEED));
    drag = [e.clientX, e.clientY];
    redraw();
  });

  return {
    /* `hand` is what handAt() of neck.js returns. */
    show(hand) {
      const { held, next } = hand;
      struck = hand.struck;
      place("now", held?.frets ?? []);
      place("next", next?.frets ?? []);
      strings.forEach((mesh, i) => {
        const sounds = held?.frets.some((n) => n.string === i + 1 && ["open", "fret"].includes(kindOf(n.fret)));
        mesh.material.emissive = sounds ? palette.now : DARK;
      });
      redraw();
    },
    /* Frames the neck of a section, given as {last, highest}, or the whole guitar without one. */
    frame(section) {
      frets = section;
      redraw();
    },
    /* Undoes any turn by hand. */
    resetTurn() {
      const { turn, lean } = frets ? neckTo(frets.last) : GUITAR;
      angles = { turn, lean };
      redraw();
    },
  };
}
