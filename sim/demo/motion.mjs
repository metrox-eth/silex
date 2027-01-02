// SPDX-License-Identifier: Apache-2.0
// World-space replay. Distances, water use and times come from the same trace as the map.
import { Vector3, Matrix4, Quaternion, MathUtils } from 'three';

const mix = MathUtils.lerp;
const clamp = MathUtils.clamp;
const smooth = MathUtils.smoothstep;
const v = (...x) => new Vector3(...x);
const TAU = 2 * Math.PI;
function locate(trace, key, value) {
  let a = 0,
    b = trace.length;
  while (a + 1 < b) {
    const mid = (a + b) >> 1;
    if (trace[mid][key] <= value) a = mid;
    else b = mid;
  }
  return a;
}

export function playback(farm, trip, startL) {
  const { trace, distanceM, seconds } = trip;
  const height = (x, z) => farm.sample(x, z).y;
  const startWh = trip.remaining.go2Wh + trip.used.go2Wh;
  const stages = { hill: 0, water: null, turn: null, home: null };
  for (const r of trace) {
    if (r.segment.spray && stages.water === null) stages.water = r.startS;
    if (r.segment.from.x >= 136 && stages.turn === null) stages.turn = r.startS;
    if (stages.turn !== null && r.segment.to.x < 136 && stages.home === null)
      stages.home = r.startS;
    if (stages.turn === null && r.segment.from.x < 42) stages.hill = r.startS;
  }
  const waterEnd = stages.water === null ? null : trace.filter((t) => t.segment.spray).at(-1);
  const stopSpray = waterEnd ? waterEnd.startS + waterEnd.seconds : 0;

  function atM(requested) {
    const m = clamp(requested, 0, distanceM);
    const r = trace[locate(trace, 'startM', m)];
    const { from, to } = r.segment;
    const f = r.distanceM ? clamp((m - r.startM) / r.distanceM, 0, 1) * r.fraction : 0;
    const x = mix(from.x, to.x, f),
      z = mix(from.z, to.z, f);
    return v(x, height(x, z), z);
  }
  // Use a short baseline on either side of each waypoint, including during the turn.
  function bodyFrame(m) {
    const origin = atM(m),
      { x, z } = origin;
    const radius = 0.29;
    const up = v(
      height(x - radius, z) - height(x + radius, z),
      2 * radius,
      height(x, z - radius) - height(x, z + radius),
    ).normalize();
    const forward = atM(m + 0.115).sub(atM(m - 0.115));
    if (forward.lengthSq() < 1e-12) forward.set(1, 0, 0);
    forward.addScaledVector(up, -forward.dot(up)).normalize();
    const right = v().crossVectors(forward, up).normalize();
    const rotation = new Quaternion().setFromRotationMatrix(
      new Matrix4().makeBasis(forward, up, right),
    );
    return { origin, rotation, forward, up, right };
  }
  function sample(time) {
    const t = clamp(time, 0, seconds),
      idx = locate(trace, 'startS', t);
    const step = trace[idx];
    const f = step.seconds ? clamp((t - step.startS) / step.seconds, 0, 1) : 0;
    const metres = step.startM + f * step.distanceM;
    const ended = t >= seconds - 1e-8;
    const turning =
      stages.turn !== null && t >= stages.turn && (stages.home === null || t < stages.home);
    const returning = stages.home !== null && t >= stages.home;
    const open = Boolean(step.segment.spray && !ended);
    const prev = trace[idx - 1]?.remaining;
    const before = prev?.waterL ?? startL;
    // The display interpolates between route ledger entries.
    const go2Wh = mix(prev?.go2Wh ?? startWh, step.remaining.go2Wh, f);
    const sweep =
      stages.water === null
        ? 0
        : smooth(t, stages.water - 1, stages.water) * (1 - smooth(t, stopSpray, stopSpray + 1));
    return {
      step,
      metres,
      seconds: t,
      go2Wh,
      water: mix(before, step.remaining.waterL, f),
      mist: open,
      sweep,
      ended,
      turning,
      returning,
      ...bodyFrame(metres),
    };
  }
  return { sample, bodyFrame, stages, trip, farm, height };
}

// Read the rest pose and leg offsets from the model. The feet move only
// during swing, including on curves. Each length is in metres.
export function fitToGround(rig) {
  const { root } = rig;
  const body = root.getObjectByName('Body');
  const nominalStride = root.userData.strideM;
  let stride = nominalStride;
  const legs = ['FL', 'FR', 'RL', 'RR'].map((name, i) => {
    const get = (s) => root.getObjectByName(name + '_' + s);
    const hip = get('hip'),
      thigh = get('thigh'),
      calf = get('calf');
    const foot = get('calf_foot');
    const side = hip.position.z + thigh.position.z;
    const length = -calf.position.y;
    if (Math.abs(length + foot.position.y) > 1e-5) throw new Error('Expected equal Go2 links');
    return {
      name,
      offset: [0, 0.5, 0.5, 0][i],
      hip,
      thigh,
      calf,
      foot,
      length,
      rest: v(hip.position.x, 0, side),
      target: v(),
      stance: false,
    };
  });
  const bodyHeight = body.position.y;
  const { thigh: upper, calf: lower, foot: toe } = legs[0];
  const soleHeight =
    bodyHeight +
    toe.position
      .clone()
      .applyQuaternion(lower.quaternion)
      .add(lower.position)
      .applyQuaternion(upper.quaternion).y;
  const local = v(),
    a = v(),
    b = v();
  const inv = new Quaternion();
  const stored = new Map();
  let route;
  function anchor(m, leg, output) {
    const index = Math.round((m / stride) * 4);
    if (!stored.has(index)) {
      if (stored.size > 36) stored.clear();
      stored.set(index, route.bodyFrame(m));
    }
    const { origin, rotation } = stored.get(index);
    output.copy(leg.rest).applyQuaternion(rotation).add(origin);
    output.y = route.height(output.x, output.z);
    return output;
  }

  function place(play, f) {
    if (route !== play) {
      stored.clear();
      route = play;
      // Fit an integral number of diagonal steps so a partial route ends on
      // four planted feet rather than freezing in the middle of a swing.
      const length = play.trip.distanceM;
      const steps = Math.max(1, Math.round((2 * length) / nominalStride));
      stride = length > 0 ? (2 * length) / steps : nominalStride;
    }
    rig.setWater(f.water);
    root.position.copy(f.origin);
    root.quaternion.copy(f.rotation);
    const cycles = f.metres / stride;
    const settle =
      smooth(play.trip.distanceM - f.metres, 0, 0.75 * stride) * smooth(f.metres, 0, 0.75 * stride);
    const stepPhase = cycles * TAU;
    // Subtle load transfer. Keep the toe contact fixed as the body rocks.
    body.position.y = bodyHeight + settle * (0.006 * Math.sin(stepPhase) ** 2);
    body.rotation.set(
      0.012 * settle * Math.sin(stepPhase),
      0,
      0.008 * settle * Math.cos(2 * stepPhase),
    );
    inv.copy(root.quaternion).multiply(body.quaternion).invert();
    const jointOrigin = body.position.clone().applyQuaternion(root.quaternion).add(root.position);
    for (const leg of legs) {
      const { offset, hip, thigh, calf, length, target } = leg;
      const first = Math.floor(cycles + offset) - offset;
      const phase = cycles - first;
      const swing = clamp(phase * 2 - 1, 0, 1);
      leg.stance = f.ended || phase <= 0.5;
      anchor(stride * (first + 0.25), leg, a);
      anchor(stride * (first + 1.25), leg, b);
      if (phase <= 0.5) target.copy(a);
      else target.lerpVectors(a, b, smooth(swing, 0, 1));
      const lift = 0.046 * Math.sin(Math.PI * swing) ** 2;
      const surface = play.farm.sample(target.x, target.z);
      target.y = surface.y + soleHeight * Math.hypot(1, surface.dx, surface.dz) + lift;
      local.copy(target).sub(jointOrigin).applyQuaternion(inv).sub(hip.position);
      const off = thigh.position.z;
      const down = Math.sqrt(Math.max(0, local.y ** 2 + local.z ** 2 - off ** 2));
      const knee = 2 * Math.acos(clamp(Math.hypot(local.x, down) / (2 * length), 0, 1));
      hip.rotation.x = Math.atan2(off, down) - Math.atan2(local.z, -local.y);
      thigh.rotation.z = Math.atan2(local.x, down) - 0.5 * knee;
      calf.rotation.z = knee;
    }
    aim(rig, f);
    return legs;
  }
  return place;
}

// Visual sweep about the arm's two measured axes. Only the coiled end of the
// service hose follows the handle. The other end stays on the tank.
const arms = new WeakMap();
function aim(rig, f) {
  if (!arms.has(rig)) {
    const yaw = rig.root.getObjectByName('ShoulderYaw'),
      wrist = rig.root.getObjectByName('WristPitch');
    const hose = rig.root.getObjectByName('Hose');
    const pos = hose.geometry.attributes.position;
    arms.set(rig, {
      yaw,
      wrist,
      axis1: v(...yaw.userData.axis).normalize(),
      axis4: v(...wrist.userData.axis).normalize(),
      pos,
      original: pos.clone(),
      tip: wrist.position.clone().add(yaw.position),
      moved: false,
    });
  }
  const a = arms.get(rig);
  if (!a.moved && !f.sweep) return;
  const { yaw, wrist, axis1, axis4, pos, original, tip } = a;
  yaw.quaternion.setFromAxisAngle(axis1, f.sweep * 0.65 * Math.sin((f.seconds * TAU) / 2.6));
  wrist.quaternion.setFromAxisAngle(axis4, -0.23 * f.sweep);
  const u = v(),
    q = v();
  for (let j = 0; j < pos.count; j++) {
    u.fromBufferAttribute(original, j);
    const w = smooth(u.y, 0.175, 0.345) * smooth(u.x, 0.1, 0.3);
    if (w === 0) continue;
    q.copy(u).sub(tip).applyQuaternion(wrist.quaternion).add(tip);
    q.sub(yaw.position).applyQuaternion(yaw.quaternion).add(yaw.position);
    u.lerp(q, w);
    pos.setXYZ(j, u.x, u.y, u.z);
  }
  pos.needsUpdate = true;
  a.moved = f.sweep > 0;
}
