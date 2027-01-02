// SPDX-License-Identifier: Apache-2.0
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { Vector3 } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { bindSilex } from './rig.mjs';
import { createSilex } from '../silex.mjs';
import { paddock, routes } from '../paddock.mjs';
import { fitToGround, playback } from './motion.mjs';

const bytes = await readFile(new URL('../silex.glb', import.meta.url));
const load = () =>
  new GLTFLoader().parseAsync(
    bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
    '',
  );
for (const duplicate of [false, true]) {
  test(
    'rendered feet step and the water level changes' + (duplicate ? ' with a same-name scene' : ''),
    async () => {
      const gltf = await load();
      if (duplicate) {
        gltf.scene.name = 'SILEX';
        gltf.scene.children[0].name = 'SILEX_1';
      }
      const rig = bindSilex(gltf);
      assert.notEqual(rig.root, gltf.scene);
      const frames = [];
      for (let i = 0; i <= 48; i++) {
        rig.pose((i * 0.36) / 48, 2 - i / 48);
        gltf.scene.updateMatrixWorld(true);
        const feet = ['FL', 'FR', 'RL', 'RR'].map((key) =>
          rig.root.getObjectByName(key + '_calf_foot').getWorldPosition(new Vector3()),
        );
        frames.push(feet);
        assert.ok(Math.abs(rig.water.scale.y - (1 - i / 96)) < 1e-7);
      }
      for (let j = 0; j < 4; j++) {
        const axis = (k) => frames.map((feet) => feet[j][k]);
        const range = (k) => Math.max(...axis(k)) - Math.min(...axis(k));
        assert.ok(range('x') > 0.17);
        assert.ok(range('y') > 0.035);
        assert.ok(frames[0][j].distanceTo(frames.at(-1)[j]) < 1e-5);
        assert.ok(Math.abs(frames[12][j].y - frames[36][j].y) > 0.035);
      }
      for (const feet of frames) {
        assert.ok(Math.abs(feet[0].y - feet[3].y) < 1e-5);
        assert.ok(Math.abs(feet[1].y - feet[2].y) < 1e-5);
      }
      rig.pose(0.1, 0, true);
      assert.equal(rig.water.visible, false);
      rig.pose(0.3, 2);
      assert.equal(rig.water.scale.y, 1);
    },
  );
}

const profile = JSON.parse(await readFile(new URL('../silex.json', import.meta.url)));
const robot = createSilex(profile);
function scenario({ path = 'ridge', wet = false, waterL = 2, go2Wh = profile.go2Wh } = {}) {
  const farm = paddock(wet);
  const waypoints = routes[path].map((p) => (waterL ? p : { ...p, spray: false }));
  return playback(farm, robot.run(farm.route(waypoints), { waterL, go2Wh }), waterL);
}
function soleClearance(foot, play) {
  const position = foot.geometry.attributes.position,
    point = new Vector3();
  let clearance = Infinity;
  for (let i = 0; i < position.count; i++) {
    point.fromBufferAttribute(position, i).applyMatrix4(foot.matrixWorld);
    clearance = Math.min(clearance, point.y - play.height(point.x, point.z));
  }
  return clearance;
}

test('the loaded leg meshes plant on the slope, step diagonally and turn without skating', async () => {
  const gltf = await load(),
    rig = bindSilex(gltf);
  const place = fitToGround(rig);
  for (const path of ['ridge', 'contour']) {
    const play = scenario({ path });
    const { hill, turn, home } = play.stages;
    assert.ok(play.sample(turn - 0.5).forward.x > 0.99);
    assert.ok(play.sample((turn + home) / 2).forward.z > 0.99);
    assert.ok(play.sample(home + 0.5).forward.x < -0.99);
    assert.ok(play.sample(home + 0.5).returning);
    assert.ok(play.sample(turn + 0.5).turning);
    for (const [start, duration] of [
      [hill, 4],
      [turn - 1, home - turn + 2],
    ]) {
      const previous = new Map(),
        rises = new Set(),
        contacts = new Set();
      for (let i = 0; i < duration * 30; i++) {
        const f = play.sample(start + i / 30);
        const legs = place(play, f);
        gltf.scene.updateMatrixWorld(true);
        const stance = legs
          .filter((l) => l.stance)
          .map((l) => l.name)
          .join(' ');
        assert.ok(['FL RR', 'FR RL', 'FL FR RL RR'].includes(stance), stance);
        for (const { foot, name, hip, thigh, calf, stance, target } of legs) {
          const p = foot.getWorldPosition(new Vector3());
          assert.ok(p.distanceTo(target) < 1e-6);
          // Joint axes are rotated from the Go2 XML into the GLB frame.
          assert.ok(Math.abs(hip.rotation.x) < 1.0472);
          assert.ok(-thigh.rotation.z > -0.5236 && -thigh.rotation.z < 3.4907);
          assert.ok(-calf.rotation.z > -2.7227 && -calf.rotation.z < -0.83776);
          if (stance) {
            if (previous.has(name)) assert.ok(p.distanceTo(previous.get(name)) < 1e-6);
            if (i % 4 === 0) assert.ok(Math.abs(soleClearance(foot, play)) < 0.003);
            previous.set(name, p);
            contacts.add(name);
          } else {
            previous.delete(name);
            if (p.y - play.height(p.x, p.z) > 0.063) rises.add(name);
          }
        }
      }
      assert.equal(contacts.size, 4);
      assert.equal(rises.size, 4);
    }
  }
});

test('the last frame puts all four feet down at the gate or an early stop', async () => {
  const gltf = await load(),
    place = fitToGround(bindSilex(gltf));
  for (const [config, reason] of [
    [{}, null],
    [{ wet: true }, 'slope'],
    [{ go2Wh: 14 }, 'go2'],
    [{ waterL: 0.1 }, 'water'],
  ]) {
    const play = scenario(config);
    assert.equal(play.trip.reason, reason);
    const end = play.sample(play.trip.seconds);
    assert.ok(end.ended && !end.mist);
    assert.ok(Math.abs(end.go2Wh - play.trip.remaining.go2Wh) < 1e-7);
    assert.ok(Math.abs(play.sample(0).go2Wh - (config.go2Wh ?? profile.go2Wh)) < 1e-7);
    assert.ok(Math.abs(end.water - play.trip.remaining.waterL) < 1e-7);
    const legs = place(play, end);
    gltf.scene.updateMatrixWorld(true);
    for (const l of legs) {
      assert.ok(l.stance);
      assert.ok(Math.abs(soleClearance(l.foot, play)) < 0.003);
    }
    if (reason === null) assert.ok(Math.hypot(end.origin.x - 8, end.origin.z - 40) < 1e-7);
    if (reason === 'slope')
      assert.deepEqual([play.stages.water, play.stages.turn, play.stages.home], [null, null, null]);
  }
});

test('the wand sweeps both sides, tracks consumption and resets on seek or dry run', async () => {
  const gltf = await load(),
    rig = bindSilex(gltf),
    place = fitToGround(rig);
  const play = scenario(),
    sweep = [];
  const hose = rig.root.getObjectByName('Hose').geometry.attributes.position;
  const rest = hose.array.slice();
  for (let i = 0; i < 60; i++) {
    const t = play.stages.water + i / 20;
    const f = play.sample(t);
    place(play, f);
    assert.ok(f.mist);
    assert.ok(Math.abs(f.water - 2 + ((i / 20) * 0.3) / 60) < 1e-7);
    assert.ok(Math.abs(rig.water.scale.y * 2 - f.water) < 1e-7);
    const tip = rig.nozzle.getWorldPosition(new Vector3());
    const height = tip.y - play.height(tip.x, tip.z);
    assert.ok(height > 0.22 && height < 0.48);
    sweep.push(tip.z - f.origin.z);
  }
  assert.ok(Math.min(...sweep) < -0.11 && Math.max(...sweep) > 0.11);
  assert.notDeepEqual(hose.array, rest);
  place(play, play.sample(0));
  assert.deepEqual(hose.array, rest);
  const dry = scenario({ waterL: 0 });
  assert.equal(dry.stages.water, null);
  const f = dry.sample(dry.stages.turn - 4);
  place(dry, f);
  assert.ok(!f.mist && !rig.water.visible);
});
