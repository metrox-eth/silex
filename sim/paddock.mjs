// SPDX-License-Identifier: Apache-2.0
// Synthetic hill, not surveyed land. The same round trips run in both weathers.
import { field } from './terrain.mjs';

export const routes = {
  ridge: [
    { x: 8, z: 40 },
    { x: 72, z: 40 },
    { x: 120, z: 40, spray: true, speedMps: 0.5 },
    { x: 136, z: 40 },
    { x: 120, z: 40 },
    { x: 72, z: 40 },
    { x: 8, z: 40 },
  ],
  contour: [
    { x: 8, z: 40 },
    { x: 32, z: 20 },
    { x: 56, z: 12 },
    { x: 88, z: 12 },
    { x: 104, z: 20 },
    { x: 120, z: 40, spray: true, speedMps: 0.5 },
    { x: 136, z: 40 },
    { x: 120, z: 40 },
    { x: 104, z: 20 },
    { x: 88, z: 12 },
    { x: 56, z: 12 },
    { x: 32, z: 20 },
    { x: 8, z: 40 },
  ],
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
