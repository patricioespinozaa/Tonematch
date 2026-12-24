/* Shows the guitar in a canvas and lights up the notes. It draws only when something changes,
   so that it does not drain a battery while the tab is paused. */
import * as THREE from "../../../vendor/three/three.module.js";
import { fretX, kindOf, pressPoint } from "./geometry.js";
import { buildGuitar } from "./model.js";
import { BODY_DEPTH, BOARD_TOP, FRETS, STRINGS } from "./spec.js";

const FIELD_OF_VIEW = 28;
const MAX_PIXEL_RATIO = 2;
const MARKER_RADIUS = 5;
const MARGIN = 1.03;
const DRAG_SPEED = 0.006;
const DARK = new THREE.Color(0);
const VIEWS = {
  neck: { min: [-26, -32, BOARD_TOP], max: [fretX(FRETS) + 10, 32, BOARD_TOP], turn: 0, lean: -0.42 },
  guitar: { min: [-215, -138, -BODY_DEPTH], max: [792, 157, 20], turn: 0.2, lean: -0.38 },
};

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

/* Places the camera so that the box of a view just fits, whatever the shape of the canvas. */
function frame(camera, { min, max }, { turn, lean }) {
  const center = min.map((v, i) => (v + max[i]) / 2);
  const target = new THREE.Vector3(...center);
  const back = new THREE.Vector3(Math.sin(turn) * Math.cos(lean), Math.sin(lean), Math.cos(turn) * Math.cos(lean));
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
}

/* Starts the view in `canvas`. `colors` has {now, next, dead} as CSS colors.
   Throws if the browser has no WebGL. */
export function createGuitarScene(canvas, colors) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.78;
  const scene = new THREE.Scene();
  scene.environment = studio(renderer);
  const key = new THREE.DirectionalLight(0xffffff, 1.1);
  key.position.set(-200, 500, 700);
  scene.add(key);
  const camera = new THREE.PerspectiveCamera(FIELD_OF_VIEW, 1, 10, 8000);
  const { group, strings } = buildGuitar();
  scene.add(group);

  const palette = Object.fromEntries(Object.entries(colors).map(([k, v]) => [k, new THREE.Color(v)]));
  const markers = { now: createMarkers("now"), next: createMarkers("next") };
  let view = VIEWS.neck;
  let angles = { turn: view.turn, lean: view.lean };
  let pending = null;

  function createMarkers(name) {
    const shape = name === "now"
      ? new THREE.SphereGeometry(MARKER_RADIUS, 24, 16).scale(1, 1, 0.55)
      : new THREE.TorusGeometry(MARKER_RADIUS - 0.4, 0.9, 10, 32);
    return Array.from({ length: STRINGS }, () => {
      const mesh = new THREE.Mesh(shape, new THREE.MeshBasicMaterial({ color: palette[name], toneMapped: false }));
      mesh.visible = false;
      scene.add(mesh);
      return mesh;
    });
  }

  function place(name, frets) {
    markers[name].forEach((marker, i) => {
      const note = frets[i];
      const point = note && pressPoint(note.string, note.fret);
      marker.visible = !!point;
      if (!point) return;
      const [x, y, z] = point;
      marker.position.set(x, y, z + 1.5);
      marker.material.color = kindOf(note.fret) === "dead" ? palette.dead : palette[name];
    });
  }

  function draw() {
    pending = null;
    const { clientWidth: width, clientHeight: height } = canvas;
    if (!width || !height) return; // hidden
    renderer.setPixelRatio(Math.min(devicePixelRatio, MAX_PIXEL_RATIO));
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    frame(camera, view, angles);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  }

  const redraw = () => { pending ??= requestAnimationFrame(draw); };

  const resize = new ResizeObserver(redraw);
  resize.observe(canvas);
  canvas.addEventListener("pointerdown", (e) => canvas.setPointerCapture(e.pointerId));
  canvas.addEventListener("pointermove", (e) => {
    if (!canvas.hasPointerCapture(e.pointerId)) return;
    angles.turn -= e.movementX * DRAG_SPEED;
    angles.lean = Math.max(-1.4, Math.min(1.4, angles.lean + e.movementY * DRAG_SPEED));
    redraw();
  });

  return {
    /* Lights up the note that sounds and rings the one that comes next: {held, next}, each a note
       of song.js or null. */
    show({ held, next }) {
      place("now", held?.frets ?? []);
      place("next", next?.frets ?? []);
      strings.forEach((mesh, i) => {
        const sounds = held?.frets.some((n) => n.string === i + 1 && !["dead", "beyond"].includes(kindOf(n.fret)));
        mesh.material.emissive = sounds ? palette.now : DARK;
      });
      redraw();
    },
    /* "neck" or "guitar"; undoes any turn made by hand. */
    look(name) {
      view = VIEWS[name];
      angles = { turn: view.turn, lean: view.lean };
      redraw();
    },
    draw,
  };
}
