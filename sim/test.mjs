// SPDX-License-Identifier: Apache-2.0
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createSilex } from './silex.mjs';
import { field } from './terrain.mjs';
import { paddock, routes } from './paddock.mjs';

const file = (name) => readFileSync(new URL(name, import.meta.url));
const p = JSON.parse(file('./silex.json'));
const s = createSilex(p);
const near = (a, b, e = 1e-8) => assert.ok(Math.abs(a - b) <= e, a + ' != ' + b);
const straight = { runM: 100, surface: 'track' };
const run = (opts) => s.run([{ ...straight, ...opts }]);
const plane = (dx, dz) =>
  field({
    cols: 4,
    rows: 3,
    heights: Array.from({ length: 12 }, (_, i) => dx * (i % 4) + dz * Math.floor(i / 4)),
    surfaces: ['track'],
  });

test('the 15 Ah Go2 battery is the default and the 8 Ah pack remains selectable', () => {
  const standard = createSilex({ ...p, ...p.standardGo2 });
  assert.equal(p.go2Battery, 'BT2-06');
  assert.equal(p.go2Ah, 15);
  near(s.begin().go2Wh, 15 * 28.8);
  assert.equal(p.standardGo2.go2Battery, 'BT2-05');
  assert.equal(p.standardGo2.go2Ah, 8);
  near(standard.begin().go2Wh, 8 * 29.6);
  assert.equal(s.begin().auxWh, 108);
  assert.equal(s.begin().auxWh, standard.begin().auxWh);
  assert.throws(() => standard.begin({ go2Wh: 432 }), RangeError);
  const farm = paddock();
  for (const [route, longMin, standardMin] of [
    [routes.ridge, 135, 74],
    [routes.contour, 140, 77],
  ]) {
    const a = s.run(farm.route(route)),
      b = standard.run(farm.route(route));
    near(a.used.go2Wh, b.used.go2Wh);
    near(a.used.auxWh, b.used.auxWh);
    assert.equal(Math.round(a.endurance.seconds / 60), longMin);
    assert.equal(Math.round(b.endurance.seconds / 60), standardMin);
  }
});

test('6% charge covers the dry ridge round trip only on the long-endurance pack', () => {
  const standard = createSilex({ ...p, ...p.standardGo2 });
  const farm = paddock();
  const atSixPercent = (robot) =>
    robot.run(farm.route(routes.ridge), { go2Wh: robot.begin().go2Wh * 0.06 });
  const longRun = atSixPercent(s);
  const shortRun = atSixPercent(standard);
  assert.ok(longRun.complete);
  near(longRun.remaining.go2Wh, 4.84, 0.01);
  assert.equal(shortRun.reason, 'go2');
  assert.ok(shortRun.trace.at(-1).segment.leg >= (routes.ridge.length - 1) / 2);
});

test('one hour standing draws both packs independently, no water', () => {
  const r = s.run([{ waitS: 3600 }]);
  near(r.used.go2Wh, p.standingW);
  near(r.used.auxWh, p.accessoriesW);
  assert.equal(r.used.waterL, 0);
  assert.ok(r.complete);
});
test('reference flat cost, one metre per second', () => {
  const r = run({});
  near(r.distanceM, 100);
  near(r.seconds, 100);
  const mass = p.go2Kg + p.dryBackpackKg + p.tankL;
  near(r.used.go2Wh, ((p.standingW + 9.80665 * mass * p.walkingCost) * 100) / 3600);
  near(r.used.auxWh, (p.accessoriesW * 100) / 3600);
  assert.ok(s.run([straight], { waterL: 0 }).used.go2Wh < r.used.go2Wh);
});
test('ascending, descending, traversing and mud cost different amounts', () => {
  const flat = run({}),
    up = run({ riseM: 10 }),
    down = run({ riseM: -10 });
  assert.ok(up.used.go2Wh > down.used.go2Wh && down.used.go2Wh > flat.used.go2Wh);
  near(up.ascentM, 10);
  near(down.descentM, 10);
  assert.ok(run({ crossDeg: -9 }).seconds > flat.seconds);
  assert.ok(run({ surface: 'mud' }).seconds > run({ surface: 'wet' }).seconds);
  assert.equal(run({ surface: 'wet', crossDeg: 11 }).reason, 'cross-slope');
  assert.equal(run({ surface: 'pasture', riseM: 46 }).reason, 'slope');
  assert.equal(run({ surface: 'track', riseM: 46 }).reason, null);
  assert.equal(run({ surface: 'blocked' }).distanceM, 0);
});
test('fixed flow, lower speed increases dose per metre, stopped pump draws no liquid', () => {
  const slow = run({ spray: true, speedMps: 0.2 }),
    fast = run({ spray: true });
  assert.equal(slow.reason, 'water');
  near(slow.distanceM, 80);
  near(slow.remaining.waterL, 0);
  near(fast.used.waterL, 0.5);
  near(run({ speedMps: 0.2 }).used.waterL, 0);
  const dose = s.run([{ runM: 10, surface: 'track', spray: true, speedMps: 0.2 }]);
  near(dose.used.waterL / 10, (5 * fast.used.waterL) / 100);
  assert.ok(s.run([straight], { waterL: 0 }).complete);
});
test('first exhausted pack gives the exact partial distance even while tank drains', () => {
  const leg = { ...straight, spray: true },
    first = s.run([{ ...leg, runM: 28 }]);
  for (const key of ['go2', 'aux']) {
    const r = s.run([leg, straight], { [key + 'Wh']: first.used[key + 'Wh'] });
    assert.equal(r.reason, key);
    near(r.distanceM, 28);
    near(r.remaining[key + 'Wh'], 0);
    near(r.used.waterL, first.used.waterL);
    assert.equal(r.trace.length, 1);
  }
  assert.equal(s.run([straight], { go2Wh: 0 }).seconds, 0);
  assert.equal(s.run([straight], { auxWh: 0 }).seconds, 0);
});
test('endurance uses the limiting pack and only complete trips', () => {
  const leg = run({});
  near(leg.endurance.seconds, (leg.seconds * p.go2Wh) / leg.used.go2Wh);
  assert.equal(leg.endurance.limiting, 'go2');
  const low = s.run([straight], { auxWh: 1 });
  near(low.endurance.seconds, 3600 / p.accessoriesW);
  assert.equal(low.endurance.limiting, 'aux');
  assert.equal(run({ surface: 'blocked' }).endurance, null);
  assert.equal(s.run([]).endurance, null);
});
test('same job integrated at two tick rates', () => {
  const walk = { ...straight, riseM: 8, spray: true, surface: 'pasture' };
  const one = s.run([walk]),
    many = s.run(Array(100).fill({ ...walk, runM: 1, riseM: 0.08 }));
  for (const key in one.used) near(one.used[key], many.used[key]);
  near(one.seconds, many.seconds);
});
test('gradient projects into travel and cross directions, with signs on reverse', () => {
  const f = plane(0.1, 0.05),
    path = [
      { x: 0, z: 0.5 },
      { x: 3, z: 0.5 },
    ];
  near(f.sample(3, 2).y, 0.4);
  const a = s.run(f.route(path)),
    b = s.run(f.route([...path].reverse()));
  near(a.ascentM, 0.3);
  near(b.descentM, 0.3);
  near(a.trace[0].crossDeg, (Math.atan(0.05) * 180) / Math.PI);
  near(b.trace[0].crossDeg, -a.trace[0].crossDeg);
  near(a.trace[0].slopeDeg, (Math.atan(Math.hypot(0.1, 0.05)) * 180) / Math.PI);
  const diagonal = s.run(
    f.route([
      { x: 0, z: 0 },
      { x: 2, z: 2 },
    ]),
  );
  assert.equal(diagonal.trace.length, 2);
  near(diagonal.ascentM, 0.3);
});
test('a short hill is visible even when endpoints are level', () => {
  const f = field({ cols: 3, rows: 2, heights: [0, 0.4, 0, 0, 0.4, 0], surfaces: ['track'] });
  const r = s.run(
    f.route([
      { x: 0, z: 0.4 },
      { x: 2, z: 0.4 },
    ]),
  );
  near(r.ascentM, 0.4);
  near(r.descentM, 0.4);
});
test('8 m paddock boundary, no-data and off-map cells block without charging phantom distance', () => {
  const f = field({
    cols: 17,
    rows: 2,
    x0: -8,
    heights: new Float32Array(34),
    surfaces: ['track', 'blocked'],
  });
  const r = s.run(
    f.route([
      { x: -7.5, z: 0.5 },
      { x: 4, z: 0.5 },
    ]),
  );
  assert.equal(r.reason, 'blocked');
  near(r.distanceM, 7.5);
  const a = plane(0, 0);
  near(
    s.run(
      a.route([
        { x: 2, z: 1 },
        { x: 4, z: 1 },
      ]),
    ).distanceM,
    1,
  );
  const b = field({ cols: 2, rows: 2, heights: [0, 1, NaN, 1], surfaces: ['track'] });
  assert.equal(
    s.run(
      b.route([
        { x: 0, z: 0 },
        { x: 1, z: 1 },
      ]),
    ).reason,
    'blocked',
  );
});
test('a route can reach the target and still run out of charge on the way back', () => {
  const f = paddock(),
    r = s.run(f.route(routes.ridge), { go2Wh: 15 });
  assert.equal(r.reason, 'go2');
  assert.ok(r.trace.at(-1).segment.leg >= (routes.ridge.length - 1) / 2);
  assert.equal(s.run(f.route(routes.ridge)).complete, true);
  assert.equal(s.run(paddock(true).route(routes.ridge)).reason, 'slope');
  assert.equal(s.run(paddock(true).route(routes.contour)).complete, true);
});
test('invalid inputs are visible to the caller', () => {
  for (const seg of [
    { runM: 0 },
    { runM: -1 },
    { riseM: NaN },
    { surface: 'bog' },
    { speedMps: 0 },
    { waitS: 1 },
  ])
    assert.throws(() => run(seg), RangeError);
  assert.throws(() => s.begin({ waterL: 3 }), RangeError);
  assert.throws(() => createSilex({ ...p, climbEfficiency: 0 }), RangeError);
  assert.throws(
    () =>
      s.run(
        plane(0, 0).route([
          { x: 0, z: 0 },
          { x: 0, z: 0 },
        ]),
      ),
    RangeError,
  );
});
test('GLB has no external references and a seamless in-place walk', () => {
  const g = file(p.model);
  assert.equal(g.toString('utf8', 0, 4), 'glTF');
  assert.equal(g.readUInt32LE(4), 2);
  assert.equal(g.readUInt32LE(8), g.length);
  const end = 20 + g.readUInt32LE(12);
  const d = JSON.parse(g.toString('utf8', 20, end));
  assert.ok([...d.buffers, ...(d.images ?? [])].every((x) => !x.uri));
  const names = new Set(d.nodes.map((n) => n.name));
  for (const part of ['SILEX', 'Body', 'Tank', 'Water', 'Nozzle', 'ElRobot_J4', 'Wand'])
    assert.ok(names.has(part));
  const walk = d.animations.find((a) => a.name === 'Walk');
  const tracks = walk.channels.map((c) => d.nodes[c.target.node].name);
  for (const foot of ['FL', 'FR', 'RL', 'RR'])
    for (const part of ['thigh', 'calf']) assert.ok(tracks.includes(foot + '_' + part));
  for (const sam of walk.samplers) {
    const ac = d.accessors[sam.output],
      view = d.bufferViews[ac.bufferView];
    const off = end + 8 + (view.byteOffset ?? 0) + (ac.byteOffset ?? 0);
    const stride = ac.type === 'VEC3' ? 12 : 16;
    for (let i = 0; i < stride; i += 4)
      near(g.readFloatLE(off + i), g.readFloatLE(off + i + (ac.count - 1) * stride), 1e-6);
    near(d.accessors[sam.input].max[0], d.nodes[0].extras.cycleS);
  }
});

test('50 ha raster with partial 8 m cells handles a rotated route from an offset origin', () => {
  const cols = 1001,
    rows = 501;
  const surfaces = Array(125 * 63).fill('pasture');
  const map = field({
    cols,
    rows,
    x0: -500,
    z0: -250,
    heights: new Float32Array(cols * rows),
    surfaces,
  });
  const last = map.sample(500, 250);
  assert.equal(last.tile, surfaces.length - 1);
  const points = [
    { x: -500, z: -250 },
    { x: 500, z: 250 },
    { x: -500, z: -250 },
  ];
  const trip = s.run(map.route(points));
  assert.ok(trip.complete);
  near(trip.distanceM, 2 * Math.hypot(1000, 500));
  assert.equal(trip.trace.length, 2000);
  surfaces[0] = 'blocked';
  assert.equal(s.run(map.route(points)).distanceM, 0);
});

test('fixed-power accessory pack remains independent during a water stop', () => {
  const trip = s.run([{ waitS: 60, spray: true }], { waterL: 0.1 });
  assert.equal(trip.reason, 'water');
  near(trip.seconds, 20);
  near(trip.used.auxWh, (p.accessoriesW * 20) / 3600);
  near(trip.used.go2Wh, (p.standingW * 20) / 3600);
  near(trip.distanceM, 0);
});

test('leg animation puts diagonal feet in stance and maintains the advertised stride', () => {
  const g = file(p.model),
    end = 20 + g.readUInt32LE(12);
  const d = JSON.parse(g.toString('utf8', 20, end));
  const walk = d.animations.find((a) => a.name === 'Walk');
  const values = (key) => {
    const ac = d.accessors[key],
      view = d.bufferViews[ac.bufferView];
    const offset = end + 8 + (view.byteOffset ?? 0) + (ac.byteOffset ?? 0);
    return new Float32Array(g.buffer, g.byteOffset + offset, view.byteLength / 4);
  };
  const curves = Object.fromEntries(
    walk.channels.map((c) => [
      d.nodes[c.target.node].name,
      values(walk.samplers[c.sampler].output),
    ]),
  );
  const n = curves.Body.length / 3 - 1;
  for (const leg of ['FL', 'FR', 'RL', 'RR']) {
    const angle = (link, i) =>
      -2 * Math.atan2(curves[leg + '_' + link][4 * i + 2], curves[leg + '_' + link][4 * i + 3]);
    let start;
    for (let j = 0; j <= n / 2; j++) {
      const frame = j + (['FL', 'RR'].includes(leg) ? 0 : n / 2);
      const a = angle('thigh', frame),
        b = a + angle('calf', frame);
      const ankleY = curves.Body[frame * 3 + 1] - 0.213 * (Math.cos(a) + Math.cos(b));
      const ankleX = -0.213 * (Math.sin(a) + Math.sin(b));
      if (!j) start = ankleX;
      near(ankleY, 0.30465 - 0.426 * Math.cos(0.85), 0.00001);
      near(ankleX + (d.nodes[0].extras.strideM * j) / n, start, 0.00001);
    }
  }
});
