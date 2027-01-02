// SPDX-License-Identifier: Apache-2.0
// One local, level X/Z plane, metres. +Y is elevation. No map, clock or I/O here.
const G = 9.80665;
const deg = (x) => (Math.atan(x) * 180) / Math.PI;
const grade = (x) => Math.tan((x * Math.PI) / 180);

function check(n, name, min = 0, max = Infinity) {
  if (!Number.isFinite(n) || n < min || n > max) throw new RangeError(name);
  return n;
}
function positive(n, name, max = Infinity) {
  return check(n, name, Number.MIN_VALUE, max);
}

// Bind a profile once. begin() and advance() also work in an existing engine tick.
export function createSilex(profile) {
  const p = structuredClone(profile);
  for (const k of ['go2Kg', 'go2Wh', 'auxWh', 'standingW', 'flowLMin', 'tankL']) positive(p[k], k);
  for (const k of ['dryBackpackKg', 'accessoriesW', 'walkingCost', 'descentCost', 'crossCost'])
    check(p[k], k);
  positive(p.climbEfficiency, 'climbEfficiency', 1);
  for (const [name, t] of Object.entries(p.surfaces)) {
    positive(t.speedMps, name + '.speedMps');
    positive(t.cost, name + '.cost');
    positive(t.maxSlopeDeg, name + '.maxSlopeDeg', 89.9);
    positive(t.maxCrossDeg, name + '.maxCrossDeg', 89.9);
  }
  function begin({ go2Wh = p.go2Wh, auxWh = p.auxWh, waterL = p.tankL } = {}) {
    return {
      go2Wh: check(go2Wh, 'go2Wh', 0, p.go2Wh),
      auxWh: check(auxWh, 'auxWh', 0, p.auxWh),
      waterL: check(waterL, 'waterL', 0, p.tankL),
    };
  }

  // Move over one locally planar patch, or wait with the robot standing.
  // Distances are on the ground except runM, which is the horizontal projection.
  function advance(input, segment) {
    const from = begin(input);
    const {
      runM = 0,
      riseM = 0,
      crossDeg = 0,
      waitS = 0,
      surface,
      spray = false,
      speedMps,
    } = segment;
    check(runM, 'runM');
    check(waitS, 'waitS');
    check(riseM, 'riseM', -Infinity);
    check(crossDeg, 'crossDeg', -89.9, 89.9);
    if (typeof spray !== 'boolean') throw new TypeError('spray');
    const moving = runM > 0;
    const waiting = waitS > 0;
    if (moving === waiting || (waiting && (riseM || crossDeg || speedMps !== undefined)))
      throw new RangeError('Specify a positive runM or a stationary waitS');
    if (speedMps !== undefined) positive(speedMps, 'speedMps');
    const along = runM ? riseM / runM : 0;
    const across = grade(crossDeg);
    const pitchDeg = deg(along);
    const slopeDeg = deg(Math.hypot(along, across));
    const patch = { surface: surface ?? 'standing', pitchDeg, crossDeg, slopeDeg };
    const stopped = (reason) => ({
      ...patch,
      reason,
      fraction: 0,
      seconds: 0,
      speedMps: 0,
      distanceM: 0,
      go2W: 0,
      auxW: 0,
      remaining: from,
    });

    let speed = 0;
    let workJPerKg = 0;
    const distance = Math.hypot(runM, riseM);
    if (runM) {
      if (surface === 'blocked') return stopped('blocked');
      if (!Object.hasOwn(p.surfaces, surface)) throw new RangeError('Unknown surface: ' + surface);
      const t = p.surfaces[surface];
      if (slopeDeg > t.maxSlopeDeg + 1e-9) return stopped('slope');
      if (Math.abs(crossDeg) > t.maxCrossDeg + 1e-9) return stopped('cross-slope');

      const load = Math.max(slopeDeg / t.maxSlopeDeg, Math.abs(crossDeg) / t.maxCrossDeg);
      const terrainSpeed = t.speedMps * (1 - 0.6 * load ** 2);
      speed = Math.min(speedMps ?? terrainSpeed, terrainSpeed);
      const walk = distance * p.walkingCost * t.cost * (1 + p.crossCost * across ** 2);
      const climb = Math.max(0, riseM) / p.climbEfficiency;
      const braking = Math.max(0, -riseM) * p.descentCost;
      workJPerKg = G * (walk + climb + braking);
    }
    const duration = waitS || distance / speed;
    positive(duration, 'duration');
    const usedL = spray ? (duration * p.flowLMin) / 60 : 0;
    const kg = p.go2Kg + p.dryBackpackKg + from.waterL;
    // Integrated energy to fraction f. Mass declines linearly during a water pass.
    const driveWh = (f) =>
      ((p.standingW * duration + workJPerKg * (kg - (usedL * f) / 2)) * f) / 3600;
    const auxWh = (duration * p.accessoriesW) / 3600;
    let f = 1,
      reason = null;
    if (usedL > from.waterL) {
      f = from.waterL / usedL;
      reason = 'water';
    }
    if (auxWh * f > from.auxWh) {
      f = from.auxWh / auxWh;
      reason = 'aux';
    }
    if (driveWh(f) > from.go2Wh) {
      let lo = 0,
        hi = f;
      for (let j = 0; j < 52; j++) {
        const mid = (lo + hi) / 2;
        if (driveWh(mid) > from.go2Wh) hi = mid;
        else lo = mid;
      }
      f = lo;
      reason = 'go2';
    }
    if (!f) return stopped(reason);
    const seconds = duration * f;
    const remaining = {
      go2Wh: reason === 'go2' ? 0 : Math.max(0, from.go2Wh - driveWh(f)),
      auxWh: reason === 'aux' ? 0 : Math.max(0, from.auxWh - auxWh * f),
      waterL: reason === 'water' ? 0 : Math.max(0, from.waterL - usedL * f),
    };
    return {
      ...patch,
      reason,
      fraction: f,
      seconds,
      speedMps: speed,
      distanceM: distance * f,
      go2W: (driveWh(f) * 3600) / seconds,
      auxW: p.accessoriesW,
      remaining,
    };
  }

  function run(segments, initial) {
    const start = begin(initial);
    let remaining = start;
    let seconds = 0,
      distanceM = 0,
      ascentM = 0,
      descentM = 0;
    const trace = [];
    for (const segment of segments) {
      const step = advance(remaining, segment);
      const rise = (segment.riseM ?? 0) * step.fraction;
      trace.push({ segment, startS: seconds, startM: distanceM, ...step });
      seconds += step.seconds;
      distanceM += step.distanceM;
      ascentM += Math.max(0, rise);
      descentM += Math.max(0, -rise);
      remaining = step.remaining;
      if (step.reason) break;
    }
    const reason = trace.at(-1)?.reason ?? null;
    const used = {
      go2Wh: start.go2Wh - remaining.go2Wh,
      auxWh: start.auxWh - remaining.auxWh,
      waterL: start.waterL - remaining.waterL,
    };
    // Only extrapolate from a complete job. This is time from the start
    // at the average loads, with water replenished between passes.
    const driveS = used.go2Wh ? (seconds * start.go2Wh) / used.go2Wh : Infinity;
    const auxS = used.auxWh ? (seconds * start.auxWh) / used.auxWh : Infinity;
    const endurance =
      reason || seconds === 0
        ? null
        : {
            seconds: Math.min(driveS, auxS),
            limiting: driveS <= auxS ? 'go2' : 'aux',
          };
    return {
      complete: !reason,
      reason,
      seconds,
      distanceM,
      ascentM,
      descentM,
      used,
      remaining,
      endurance,
      trace,
    };
  }
  return { begin, advance, run };
}
