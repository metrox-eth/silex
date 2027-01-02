// SPDX-License-Identifier: Apache-2.0
// Optional bridge from a farm's elevation vertices and pasture cells.
// Y is up, rows run along +Z. Use a local metric frame, never lat/lon.
export function field({ cols, rows, heights, surfaces, cellM = 1, tileM = 8, x0 = 0, z0 = 0 }) {
  const each = tileM / cellM;
  const nx = Math.ceil((cols - 1) / each);
  const nz = Math.ceil((rows - 1) / each);
  if (
    ![cols, rows].every((n) => Number.isSafeInteger(n) && n >= 2) ||
    !Number.isFinite(cellM) ||
    cellM <= 0 ||
    !Number.isSafeInteger(each) ||
    each < 1 ||
    !Number.isFinite(x0) ||
    !Number.isFinite(z0) ||
    heights.length !== cols * rows ||
    surfaces.length !== nx * nz
  )
    throw new RangeError('Invalid grid or array size');

  function sample(x, z) {
    const u = (x - x0) / cellM,
      v = (z - z0) / cellM;
    if (!(u >= 0 && u <= cols - 1 && v >= 0 && v <= rows - 1)) return null;
    const i = Math.min(cols - 2, Math.floor(u)),
      j = Math.min(rows - 2, Math.floor(v));
    const k = j * cols + i,
      a = heights[k],
      b = heights[k + 1];
    const c = heights[k + cols],
      d = heights[k + cols + 1];
    if (![a, b, c, d].every(Number.isFinite)) return null;
    const fx = u - i,
      fz = v - j;
    const dx = ((b - a) * (1 - fz) + (d - c) * fz) / cellM;
    const dz = ((c - a) * (1 - fx) + (d - b) * fx) / cellM;
    const tile = Math.floor(j / each) * nx + Math.floor(i / each);
    const y = (a + (b - a) * fx) * (1 - fz) + (c + (d - c) * fx) * fz;
    return { y, dx, dz, tile, surface: surfaces[tile] ?? 'blocked' };
  }

  function* route(points) {
    if (
      !Array.isArray(points) ||
      points.length < 2 ||
      points.some((pt) => !pt || !Number.isFinite(pt.x) || !Number.isFinite(pt.z))
    )
      throw new RangeError('Route requires two or more finite {x,z} positions');
    for (let i = 1; i < points.length; i++) {
      const { x, z, speedMps, spray } = points[i - 1];
      const vx = points[i].x - x,
        vz = points[i].z - z;
      const len = Math.hypot(vx, vz);
      if (!(len > 0) || !Number.isFinite(len)) throw new RangeError('Invalid leg ' + i);
      const at = (t) => ({ x: x + t * vx, z: z + t * vz });
      // Split at every grid edge. Midpoint-only sampling of a long leg misses
      // short crossings at field corners, and can cancel a whole hill.
      const cuts = [0, 1];
      for (const [start, delta, origin, size] of [
        [x, vx, x0, cols],
        [z, vz, z0, rows],
      ]) {
        if (!delta) continue;
        const a = (start - origin) / cellM,
          b = a + delta / cellM;
        const first = Math.max(0, Math.floor(Math.min(a, b)) + 1);
        const last = Math.min(size - 1, Math.ceil(Math.max(a, b)) - 1);
        for (let j = first; j <= last; j++) cuts.push(((j - a) * cellM) / delta);
      }
      cuts.sort((a, b) => a - b);
      for (let j = 1; j < cuts.length; j++) {
        const lo = cuts[j - 1],
          hi = cuts[j];
        if (hi - lo < 1e-12) continue;
        const mid = at((lo + hi) / 2);
        const p = sample(mid.x, mid.z);
        const runM = len * (hi - lo);
        const segment = { leg: i - 1, from: at(lo), to: at(hi), runM, speedMps, spray };
        if (!p) {
          yield { ...segment, surface: 'blocked', tile: null };
          continue;
        }
        // Midpoint gradient integrates the exact rise of a bilinear patch.
        const riseM = (p.dx * vx + p.dz * vz) * (hi - lo);
        const crossDeg = (Math.atan((p.dz * vx - p.dx * vz) / len) * 180) / Math.PI;
        yield { ...segment, surface: p.surface, tile: p.tile, riseM, crossDeg };
      }
    }
  }
  return { sample, route };
}
