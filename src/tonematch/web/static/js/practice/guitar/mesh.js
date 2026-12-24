/* Shapes that the 3D library does not bring: smooth surfaces through a series of rings. */
import * as THREE from "../../../vendor/three/three.module.js";

/* Closed smooth curve through [x, y] points, as `count` evenly spaced points. */
export function smoothOutline(points, count) {
  const curve = new THREE.CatmullRomCurve3(points.map(([x, y]) => new THREE.Vector3(x, y, 0)), true, "centripetal");
  return curve.getSpacedPoints(count).slice(0, count).map((p) => [p.x, p.y]);
}

/* Surface that joins rings with the same number of [x, y, z] points. */
export function loft(rings, { closed = true } = {}) {
  const size = rings[0].length;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(rings.flat(2), 3));
  const index = [];
  for (let r = 0; r + 1 < rings.length; r++) {
    for (let i = 0; i < (closed ? size : size - 1); i++) {
      const a = r * size + i;
      const b = r * size + ((i + 1) % size);
      index.push(a, a + size, b, b, a + size, b + size);
    }
  }
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return geometry;
}

/* Flat face that fills an outline at height z. */
export function face(outline, z) {
  const geometry = new THREE.ShapeGeometry(new THREE.Shape(outline.map(([x, y]) => new THREE.Vector2(x, y))));
  return geometry.translate(0, 0, z);
}

/* Moves each point of an outline inwards. */
function inset(outline, distance) {
  const area = outline.reduce((sum, [x, y], i) => {
    const [nx, ny] = outline[(i + 1) % outline.length];
    return sum + x * ny - nx * y;
  }, 0);
  const side = area > 0 ? 1 : -1;
  return outline.map(([x, y], i) => {
    const [ax, ay] = outline.at(i - 1);
    const [bx, by] = outline[(i + 1) % outline.length];
    const length = Math.hypot(bx - ax, by - ay) || 1;
    return [x - (side * distance * (by - ay)) / length, y + (side * distance * (bx - ax)) / length];
  });
}

/* Part of an outline on one side of a line: where side([x, y]) is positive. */
export function clip(outline, side) {
  return outline.flatMap((point, i) => {
    const next = outline[(i + 1) % outline.length];
    const [a, b] = [side(point), side(next)];
    const kept = a >= 0 ? [point] : [];
    if (a * b < 0) kept.push(point.map((v, axis) => v + ((next[axis] - v) * a) / (a - b)));
    return kept;
  });
}

/* Plate with rounded edges between z = top - depth and z = top. Returns its three surfaces and `flat`, the
   outline of the flat front. */
export function plate(outline, { top, depth, round, steps = 6 }) {
  const quarter = Array.from({ length: steps + 1 }, (_, i) => (i / steps) * (Math.PI / 2));
  const profile = [
    ...quarter.map((a) => [round * (1 - Math.sin(a)), top - round * (1 - Math.cos(a))]),
    ...quarter.map((a) => [round * (1 - Math.cos(a)), top - depth + round * (1 - Math.sin(a))]),
  ];
  const rings = profile.map(([distance, z]) => inset(outline, distance).map(([x, y]) => [x, y, z]));
  const flat = inset(outline, round);
  return { edge: loft(rings), front: face(flat, top), back: face(flat, top - depth), flat };
}
