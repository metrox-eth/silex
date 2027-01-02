// SPDX-License-Identifier: Apache-2.0
// Synthetic hill, not surveyed land. The same round trips run in both weathers.
import { field } from './terrain.mjs';

// Round the corners of the example polyline before evaluating its cost.
// Both the top-down trace and the 3D replay use these exact same points.
function roundCorners(points) {
  const out = [points[0]];
  for (let i = 1; i < points.length - 1; i++) {
    const p = points[i];
    const trim = (q) => {
      const f = Math.min(0.37, 2.4 / Math.hypot(q.x - p.x, q.z - p.z));
      return { x: p.x + (q.x - p.x) * f, z: p.z + (q.z - p.z) * f };
    };
    const a = trim(points[i - 1]),
      b = trim(points[i + 1]);
    for (let j = 0; j <= 12; j++) {
      const t = j / 12,
        u = 1 - t;
      const blend = (k) => a[k] * u * u + 2 * p[k] * t * u + b[k] * t * t;
      out.push({ x: blend('x'), z: blend('z') });
    }
  }
  return [...out, points.at(-1)];
}

function tripToTrough(via) {
  const gate = { x: 8, z: 40 };
  const approach = roundCorners([gate, ...via, { x: 120, z: 40 }]);
  const turn = Array.from({ length: 25 }, (_, i) => {
    const theta = (i * Math.PI) / 24;
    return { x: 136 + 0.8 * Math.sin(theta), z: 40 + 0.8 * (1 - Math.cos(theta)), speedMps: 0.55 };
  });
  const back = roundCorners([{ x: 120, z: 41.6 }, ...via.slice().reverse(), gate]);
  return [
    ...approach.slice(0, -1),
    { x: 120, z: 40, spray: true, speedMps: 0.5 },
    ...turn.slice(0, -1),
    { x: 136, z: 41.6 },
    ...back,
  ];
}

export const routes = {
  ridge: tripToTrough([{ x: 72, z: 40 }]),
  contour: tripToTrough([
    { x: 32, z: 20 },
    { x: 56, z: 12 },
    { x: 88, z: 12 },
    { x: 104, z: 20 },
    { x: 117, z: 40 },
  ]),
};

export function paddock(wet = false) {
  const cols = 145,
    rows = 81;
  const heights = Float64Array.from({ length: cols * rows }, (_, i) => {
    const x = i % cols,
      z = Math.floor(i / cols);
    const hill = 10 * Math.exp(-(((x - 72) / 23) ** 2 + ((z - 40) / 23) ** 2));
    return hill + 0.026 * x + 0.007 * z + 0.15 * Math.sin(x / 7) * Math.cos(z / 13);
  });
  const surfaces = Array.from({ length: 18 * 10 }, (_, i) => {
    const x = i % 18,
      z = Math.floor(i / 18);
    if (z === 1 && x >= 5 && x <= 12) return 'track';
    if (z >= 8 && x >= 10 && x <= 13) return 'blocked';
    if (wet && (z === 4 || z === 5) && x >= 5 && x < 12) return 'wet';
    return 'pasture';
  });
  return field({ cols, rows, heights, surfaces });
}
