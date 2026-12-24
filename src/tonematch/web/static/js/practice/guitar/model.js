/* Builds the guitar as a group of meshes from the measurements in spec.js. No photo, texture or
   brand mark is used. */
import * as THREE from "../../../vendor/three/three.module.js";
import { boardHalfWidth, boardZ, fretX, stringY, stringZ } from "./geometry.js";
import { clip, face, loft, plate, smoothOutline } from "./mesh.js";
import {
  ARM, BACK_PLATE, BOARD_DEPTH, BOARD_END, BOARD_PAST_NUT, BOARD_TOP, BODY_DEPTH, BODY_OUTLINE,
  BRIDGE, CAVITY_COVER, COLORS, DOUBLE_DOTS, FOREARM, FRET_HEIGHT, FRETS, GAUGES, HEAD, JACK, KNOBS,
  NECK_DEPTH, NECK_SCREWS, PICKUP_HALF_WIDTH, PICKUPS, SCALE, SELECTOR, SINGLE_DOTS, STRAP_BUTTONS,
  STRINGS,
} from "./spec.js";

const MM_PER_INCH = 25.4;
const MIN_STRING_RADIUS = 0.35; // a real 1st string (0.11 mm) would not be seen on a screen
const BOARD_STEPS = 12;

const material = (color, metalness, roughness) =>
  new THREE.MeshStandardMaterial({ color, metalness, roughness, side: THREE.DoubleSide });

function createMaterials() {
  return {
    body: material(COLORS.body, 0.55, 0.42),
    board: material(COLORS.board, 0, 0.7),
    dots: material(COLORS.dots, 0, 0.5),
    chrome: material(COLORS.chrome, 1, 0.16),
    satin: material(COLORS.chrome, 0.9, 0.32),
    steel: material(COLORS.steel, 0.9, 0.35),
    black: material(COLORS.black, 0.1, 0.5),
    nut: material(COLORS.nut, 0, 0.5),
  };
}

const range = (from, to) => Array.from({ length: to - from + 1 }, (_, i) => from + i);

function cylinder(radius, height, [x, y, z], topRadius = radius) {
  return new THREE.CylinderGeometry(topRadius, radius, height, 28).rotateX(Math.PI / 2).translate(x, y, z + height / 2);
}

function box(from, to) {
  const size = to.map((v, i) => v - from[i]);
  return new THREE.BoxGeometry(...size).translate(...from.map((v, i) => v + size[i] / 2));
}

const roundedBox = ([x0, y0], [x1, y1], corner) => {
  const shape = new THREE.Shape();
  shape.moveTo(x0 + corner, y0);
  for (const [cx, cy, start] of [
    [x1 - corner, y0 + corner, -Math.PI / 2], [x1 - corner, y1 - corner, 0],
    [x0 + corner, y1 - corner, Math.PI / 2], [x0 + corner, y0 + corner, Math.PI],
  ]) shape.absarc(cx, cy, corner, start, start + Math.PI / 2);
  return shape.getPoints(5).slice(0, -1).map((p) => [p.x, p.y]);
};

function addPlate(add, name, outline, options) {
  const { edge, front, back } = plate(outline, options);
  [edge, front, back].forEach((part) => add(part, name));
}

const tube = (points, radius) => new THREE.TubeGeometry(
  new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p))), 40, radius, 10);

/* Millimetres past the line where the forearm cut starts; negative on the flat part. */
function pastForearmLine([x, y]) {
  const [[x0, y0], [x1, y1]] = [FOREARM.from, FOREARM.to];
  return ((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) / Math.hypot(x1 - x0, y1 - y0);
}

/* Lowers what is past the forearm line; the lower half of the body stays as it was. */
function cutForearm(geometry) {
  const position = geometry.getAttribute("position");
  for (let i = 0; i < position.count; i++) {
    const [x, y, z] = [position.getX(i), position.getY(i), position.getZ(i)];
    if (z > -BODY_DEPTH / 2) position.setZ(i, z - FOREARM.slope * Math.max(0, pastForearmLine([x, y])));
  }
  geometry.computeVertexNormals();
  return geometry;
}

function addBody(add) {
  const { edge, back, flat } = plate(smoothOutline(BODY_OUTLINE, 420), { top: 0, depth: BODY_DEPTH, round: 5 });
  add(cutForearm(edge), "body");
  add(face(clip(flat, (p) => -pastForearmLine(p)), 0), "body");
  add(cutForearm(face(clip(flat, pastForearmLine), 0)), "body");
  add(back, "body");
  const under = -BODY_DEPTH - 0.4;
  add(face(roundedBox(BACK_PLATE.from, BACK_PLATE.to, 5), under), "black");
  add(face(smoothOutline(CAVITY_COVER, 80), under), "black");
  for (const [x, y] of NECK_SCREWS) add(cylinder(5, 1.5, [x, y, -BODY_DEPTH - 1.5]), "chrome");
  for (const { at: [x, y], out: [dx, dy] } of STRAP_BUTTONS) {
    const middle = -BODY_DEPTH / 2;
    add(tube([[x - dx * 2, y - dy * 2, middle], [x + dx * 10, y + dy * 10, middle]], 3), "chrome");
    add(tube([[x + dx * 9, y + dy * 9, middle], [x + dx * 12, y + dy * 12, middle]], 6), "chrome");
  }
  const jack = new THREE.BoxGeometry(2, 34, 24);
  jack.rotateZ(Math.atan2(JACK.out[1], JACK.out[0])).translate(...JACK.at, -BODY_DEPTH / 2);
  add(jack, "black");
}

/* Cross section of the fingerboard and of the neck behind it. */
function addNeck(add) {
  const surface = [-BOARD_PAST_NUT, BOARD_END].map((x) => range(0, BOARD_STEPS).map((i) => {
    const y = boardHalfWidth(x) * (1 - (2 * i) / BOARD_STEPS);
    return [x, y, boardZ(y)];
  }));
  add(loft(surface, { closed: false }), "board");
  for (const side of [-1, 1]) {
    const edge = [-BOARD_PAST_NUT, BOARD_END].map((x) => {
      const y = side * boardHalfWidth(x);
      return [[x, y, boardZ(y)], [x, y, BOARD_TOP - BOARD_DEPTH]];
    });
    add(loft(edge, { closed: false }), "board");
  }
  add(loft([surface[1], surface[1].map(([x, y]) => [x, y, BOARD_TOP - BOARD_DEPTH])], { closed: false }), "board");

  const back = [-BOARD_PAST_NUT, 60, 200, 330, 400, BOARD_END].map((x) => {
    const depth = NECK_DEPTH.first + (NECK_DEPTH.twelfth - NECK_DEPTH.first) * Math.min(1, x / fretX(12)) - BOARD_DEPTH;
    return range(0, 20).map((i) => {
      const angle = (i / 20) * Math.PI;
      return [x, boardHalfWidth(x) * Math.cos(angle), BOARD_TOP - BOARD_DEPTH - depth * Math.sin(angle) ** 0.8];
    });
  });
  add(loft(back, { closed: false }), "body");

  add(box([-3.5, -boardHalfWidth(0), BOARD_TOP - BOARD_DEPTH], [0, boardHalfWidth(0), BOARD_TOP + 1.3]), "nut");
  for (const fret of range(1, FRETS)) {
    const x = fretX(fret);
    const half = boardHalfWidth(x) - 0.4;
    add(tube([-1, -0.5, 0, 0.5, 1].map((s) => [x, s * half, boardZ(s * half) + 0.1]), FRET_HEIGHT), "steel");
  }
  const dot = (fret, y) => add(cylinder(3, 0.3, [(fretX(fret) + fretX(fret - 1)) / 2, y, boardZ(y) - 0.1]), "dots");
  SINGLE_DOTS.forEach((fret) => dot(fret, 0));
  DOUBLE_DOTS.forEach((fret) => [-13, 13].forEach((y) => dot(fret, y)));
}

/* Positions of the string posts on the headstock, from the 6th string to the 1st. */
function posts() {
  const { first, last } = HEAD.posts;
  return range(0, STRINGS - 1).map((i) => first.map((v, axis) => v + ((last[axis] - v) * i) / (STRINGS - 1)));
}

function buildHead(add) {
  addPlate(add, "body", smoothOutline(HEAD.outline, 320), { top: 0, depth: HEAD.depth, round: 1.5, steps: 3 });
  const [dx, dy] = HEAD.button;
  const along = Math.atan2(dy, dx) + Math.PI / 2;
  const axle = -HEAD.depth - 5;
  for (const [x, y] of posts()) {
    add(cylinder(6.5, 1, [x, y, 0]), "chrome");
    add(cylinder(5, 2.5, [x, y, 0]), "chrome");
    add(cylinder(3, 9, [x, y, 1]), "chrome");
    add(new THREE.BoxGeometry(15, 17, 9).rotateZ(along).translate(x, y, -HEAD.depth - 4.5), "satin");
    add(tube([[x + dx * 0.3, y + dy * 0.3, axle], [x + dx, y + dy, axle]], 2.2), "chrome");
    const button = new THREE.CylinderGeometry(9, 9, 5, 6).rotateX(Math.PI / 2).scale(1, 0.8, 1);
    add(button.rotateZ(along).translate(x + dx, y + dy, axle), "chrome");
  }
  for (const [x, y] of HEAD.retainers) add(box([x - 3, y - 6, 0], [x + 3, y + 6, 5]), "satin");
}

function addHardware(add) {
  for (const { from, to, poles } of PICKUPS) {
    const half = PICKUP_HALF_WIDTH;
    add(face(roundedBox([from - 2, -half - 2], [to + 2, half + 2], 3), 0.4), "black");
    add(box([(from + to) / 2 - 5, -half - 8, 0], [(from + to) / 2 + 5, half + 8, 2]), "black");
    addPlate(add, "satin", roundedBox([from, -half], [to, half], 3), { top: 11, depth: 11, round: 1.5, steps: 4 });
    for (const string of range(1, STRINGS)) add(cylinder(2.3, 0.6, [poles, stringY(string, poles), 11]), "chrome");
  }

  const { from, to, halfWidth } = BRIDGE;
  addPlate(add, "satin", roundedBox([from, -halfWidth], [to, halfWidth], 2), { top: 5, depth: 4, round: 1, steps: 3 });
  addPlate(add, "satin", roundedBox([653, halfWidth - 2], [675, halfWidth + 9], 3), { top: 5, depth: 4, round: 1, steps: 3 });
  add(box([to - 3, -halfWidth, 4], [to, halfWidth, 12]), "satin");
  for (const string of range(1, STRINGS)) {
    const y = stringY(string, SCALE);
    const top = stringZ(string, SCALE) - 0.6;
    add(box([SCALE - 3, y - 4.6, 5], [SCALE + 14, y + 4.6, top - 2]), "satin");
    add(tube([[SCALE, y - 4.4, top - 1.6], [SCALE, y + 4.4, top - 1.6]], 1.6), "satin");
    add(tube([[SCALE + 12, y, 9], [to + 1, y, 9]], 1.2), "steel");
    add(cylinder(1.6, 2, [from + 4, y, 4]), "steel");
  }
  add(tube(ARM, 2.4), "chrome");
  add(new THREE.SphereGeometry(3, 16, 12).translate(...ARM.at(-1)), "chrome");
  add(cylinder(5, 5, [ARM[0][0], ARM[0][1], 5]), "chrome");

  for (const [x, y] of KNOBS) {
    add(cylinder(9, 13, [x, y, 1], 8.6), "chrome");
    add(new THREE.SphereGeometry(8.6, 28, 10, 0, Math.PI * 2, 0, Math.PI / 2).rotateX(Math.PI / 2).scale(1, 1, 0.35).translate(x, y, 14), "chrome");
  }
  const [[x0, y0], [x1, y1]] = [SELECTOR.from, SELECTOR.to];
  add(tube([[x0 + 7, y0 + 7, -0.6], [x1 - 7, y1 - 7, -0.6]], 1.4), "black");
  for (const [x, y] of [SELECTOR.from, SELECTOR.to]) add(cylinder(3, 1.2, [x, y, 0]), "black");
  const [mx, my] = [(x0 + x1) / 2 - 4, (y0 + y1) / 2 - 4];
  add(tube([[mx, my, 0], [mx, my, 14]], 2.4), "black");
}

/* The six strings, each with a material of its own so that it can light up. */
function buildStrings(headPoint) {
  const post = posts();
  return range(1, STRINGS).map((string) => {
    const radius = Math.max(MIN_STRING_RADIUS, (GAUGES[string - 1] * MM_PER_INCH) / 2);
    const at = (x) => new THREE.Vector3(x, stringY(string, x), stringZ(string, x));
    const path = new THREE.CurvePath();
    const [px, py] = post[STRINGS - string];
    const corners = [headPoint(px, py + 3, 6), at(-2), at(SCALE), new THREE.Vector3(SCALE + 10, stringY(string, SCALE), 8)];
    corners.slice(1).forEach((to, i) => path.add(new THREE.LineCurve3(corners[i], to)));
    const mesh = new THREE.Mesh(new THREE.TubeGeometry(path, 120, radius, 8), material(COLORS.steel, 0.9, 0.35));
    mesh.name = `string-${string}`;
    return mesh;
  });
}

/* Returns {group, strings}: the guitar, and its strings from the 1st to the 6th. */
export function buildGuitar() {
  const materials = createMaterials();
  const group = new THREE.Group();
  const adder = (parent) => (geometry, name) => parent.add(new THREE.Mesh(geometry, materials[name]));
  addBody(adder(group));
  addNeck(adder(group));
  addHardware(adder(group));

  const head = new THREE.Group();
  buildHead(adder(head));
  head.position.set(-BOARD_PAST_NUT, 0, BOARD_TOP - HEAD.drop);
  head.rotation.y = -HEAD.tilt;
  head.updateMatrix();
  group.add(head);

  const strings = buildStrings((x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(head.matrix));
  group.add(...strings);
  return { group, strings };
}
