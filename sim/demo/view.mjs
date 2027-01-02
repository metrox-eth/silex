// SPDX-License-Identifier: Apache-2.0
import * as T from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import model from '../silex.glb';
import { bindSilex } from './rig.mjs';
import { fitToGround } from './motion.mjs';
import { landscape } from './land.mjs';

const vec = (...p) => new T.Vector3(...p);
const clamp = T.MathUtils.clamp;
const vertical = vec(0, 1, 0);
const tau = Math.PI * 2;

function sunlight(scene, renderer) {
  const environment = new RoomEnvironment(),
    pmrem = new T.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(environment, 0.04, 0.1, 100).texture;
  scene.environmentIntensity = 0.31;
  environment.dispose();
  pmrem.dispose();
  scene.add(new T.HemisphereLight(0xfff8ed, 0xbdc9a9, 1.06));
  const key = new T.DirectionalLight(0xffefd0, 1.91);
  key.castShadow = true;
  Object.assign(key.shadow.camera, {
    left: -1.35,
    right: 1.35,
    top: 1.35,
    bottom: -1.35,
    near: 2,
    far: 13,
  });
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.normalBias = 0.002;
  key.shadow.bias = -0.00019;
  key.shadow.camera.updateProjectionMatrix();
  const rim = new T.DirectionalLight(0xe3f3ff, 0.81);
  rim.position.set(1.3, 1.2, -1.6);
  const offset = vec(-4.2, 5.2, 3);
  scene.add(key, key.target, rim);
  return (origin) => {
    key.target.position.copy(origin);
    key.position.copy(origin).add(offset);
  };
}

// Soft contact shadows stay beneath the individual feet, even through a turn.
function softSpot() {
  const w = 64,
    pixels = new Uint8Array(4 * w * w);
  for (let i = 0; i < w * w; i++) {
    const xx = (((i % w) + 0.5) / w) * 2 - 1,
      yy = ((Math.floor(i / w) + 0.5) / w) * 2 - 1;
    pixels[4 * i] = pixels[4 * i + 1] = pixels[4 * i + 2] = 255;
    pixels[4 * i + 3] = Math.round(255 * Math.max(0, 1 - xx * xx - yy * yy) ** 2);
  }
  const map = new T.DataTexture(pixels, w, w);
  map.magFilter = map.minFilter = T.LinearFilter;
  map.needsUpdate = true;
  return map;
}
function groundShadows(scene, map) {
  const plane = new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
  const shade = (width, depth) => {
    const mesh = new T.Mesh(
      plane,
      new T.MeshBasicMaterial({
        map,
        color: 0x1b2517,
        transparent: true,
        depthWrite: false,
        polygonOffset: true,
        polygonOffsetFactor: -1,
        polygonOffsetUnits: -1,
      }),
    );
    mesh.scale.set(width, 1, depth);
    scene.add(mesh);
    return mesh;
  };
  const shadows = Array.from({ length: 4 }, () => shade(0.134, 0.105));
  const body = shade(0.88, 0.48);
  const p = vec(),
    n = vec();
  return (play, f, legs) => {
    body.position.copy(f.origin);
    body.position.y += 0.006;
    body.quaternion.copy(f.rotation);
    body.material.opacity = 0.27;
    legs.forEach((leg, i) => {
      leg.foot.getWorldPosition(p);
      const { y, dx, dz } = play.farm.sample(p.x, p.z);
      const s = shadows[i];
      s.position.set(p.x, y + 0.004, p.z);
      s.quaternion.setFromUnitVectors(vertical, n.set(-dx, 1, -dz).normalize());
      s.material.opacity = clamp(0.88 - 10 * (p.y - y), 0.05, 0.65);
    });
  };
}

function atomiser(scene, rig, sprite) {
  const { nozzle } = rig;
  const points = new T.BufferGeometry();
  const pos = new T.BufferAttribute(new Float32Array(3 * 1750), 3);
  points.setAttribute('position', pos);
  const mist = new T.Points(
    points,
    new T.PointsMaterial({
      map: sprite,
      color: 0xe3faff,
      size: 0.021,
      opacity: 0.28,
      transparent: true,
      depthWrite: false,
    }),
  );
  mist.frustumCulled = false;
  scene.add(mist);
  const origin = vec(),
    direction = vec(),
    rotation = new T.Quaternion();
  const axis = vec(...nozzle.userData.direction).normalize();
  const side = vec(),
    other = vec(),
    p = vec();
  let seed = 32458;
  const random = () => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const pattern = Array.from({ length: pos.count }, () => {
    const radius = Math.sqrt(random()),
      angle = random() * tau;
    return {
      phase: random(),
      hz: 3.7 + random() * 1.98,
      u: radius * Math.cos(angle),
      v: radius * Math.sin(angle),
    };
  });
  return (play, f) => {
    mist.visible = f.mist;
    if (!mist.visible) return;
    nozzle.getWorldPosition(origin);
    nozzle.getWorldQuaternion(rotation);
    direction.copy(axis).applyQuaternion(rotation).normalize();
    side.set(0, 0, 1).applyQuaternion(rotation).cross(direction).normalize();
    other.crossVectors(direction, side);
    const floor = play.height(origin.x, origin.z);
    const run = (origin.y - floor) / Math.max(0.36, -direction.y);
    let count = 0;
    for (const drop of pattern) {
      const t = (drop.phase + f.seconds * drop.hz) % 1;
      const r = (0.002 + 0.37 * t ** 1.14) * run;
      p.copy(origin)
        .addScaledVector(direction, t * run)
        .addScaledVector(side, drop.u * r)
        .addScaledVector(other, drop.v * r);
      p.y -= 0.035 * t * t;
      p.addScaledVector(f.forward, -0.022 * t * t);
      if (p.y < floor + 0.002) continue;
      pos.setXYZ(count++, p.x, p.y, p.z);
    }
    points.setDrawRange(0, count);
    pos.needsUpdate = true;
  };
}

// The overhead shot uses the evaluated trace, including partial stops.
function routeView(scene) {
  const line = new T.Line(
    new T.BufferGeometry(),
    new T.LineBasicMaterial({ color: 0xd6ff59, transparent: true, opacity: 0.88 }),
  );
  const marker = new T.Mesh(
    new T.RingGeometry(0.83, 0.891, 64).rotateX(-Math.PI / 2),
    new T.MeshBasicMaterial({ color: 0xe6ff76, side: T.DoubleSide }),
  );
  scene.add(line, marker);
  let route;
  return (play, f, visible) => {
    line.visible = marker.visible = visible;
    if (!visible) return;
    if (route !== play) {
      route = play;
      const pts = play.trip.trace.map(({ segment }) => {
        const { x, z } = segment.from;
        return vec(x, play.height(x, z) + 0.035, z);
      });
      pts.push(play.bodyFrame(play.trip.distanceM).origin.addScaledVector(vertical, 0.035));
      line.geometry.dispose();
      line.geometry = new T.BufferGeometry().setFromPoints(pts);
    }
    marker.position.copy(f.origin).addScaledVector(vertical, 0.038);
    marker.quaternion.copy(f.rotation);
  };
}

export async function cameraView(canvas, initialFarm, { pixelRatio } = {}) {
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.toneMapping = T.NeutralToneMapping;
  renderer.toneMappingExposure = 0.95;
  renderer.setPixelRatio(pixelRatio ?? Math.min(1.5, window.devicePixelRatio || 1));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const scene = new T.Scene();
  scene.background = new T.Color(0xb7c9c4);
  scene.fog = new T.FogExp2(0xe5e5ce, 0.0104);
  const camera = new T.PerspectiveCamera(31, 1, 0.028, 400);
  const light = sunlight(scene, renderer);
  const land = landscape(scene, initialFarm);
  const gltf = await new GLTFLoader().parseAsync(model.buffer, '');
  scene.add(gltf.scene);
  const rig = bindSilex(gltf);
  rig.root.traverse((n) => {
    if (!n.isMesh) return;
    n.castShadow = n.receiveShadow = !n.material.transparent;
    if (n.material.transparent) {
      n.material.depthWrite = false;
      n.renderOrder = n.name === 'Water' ? 1 : 2;
    }
  });
  const place = fitToGround(rig);
  const sprite = softSpot(),
    shade = groundShadows(scene, sprite);
  const spray = atomiser(scene, rig, sprite),
    projection = routeView(scene);
  const focus = vec();
  let orbit = 0,
    elevation = 0,
    zoom = 1,
    drag,
    last;
  const frame = () => {
    if (!last) return;
    const { play, f, mode } = last;
    const legs = place(play, f);
    const aerial = mode === 'aerial';
    const follow = mode === 'follow';
    const direction = follow ? Math.atan2(-f.forward.x, -f.forward.z) - 0.38 : 0.37;
    const angle = (aerial ? 0 : direction) + orbit;
    const distance = zoom * (aerial ? 7.5 : follow ? 2.63 : Math.max(2.15, 2.31 / camera.aspect));
    focus
      .set(follow ? 0.158 : 0.057, aerial ? 0 : 0.263, 0)
      .applyQuaternion(f.rotation)
      .add(f.origin);
    camera.position.set(Math.sin(angle) * distance, 0, Math.cos(angle) * distance).add(focus);
    const ground = play.farm.sample(camera.position.x, camera.position.z)?.y ?? f.origin.y;
    const rise = aerial ? 1.63 : follow ? 0.27 : 0.109;
    camera.position.y = Math.max(
      ground + 0.14,
      focus.y + distance * (rise + elevation) + (ground - f.origin.y) * (aerial ? 0 : 0.7),
    );
    camera.lookAt(focus);
    light(f.origin);
    land(play.farm, f.origin, camera.position, !aerial);
    shade(play, f, legs);
    spray(play, f);
    projection(play, f, aerial);
    renderer.render(scene, camera);
  };
  const resize = () => {
    const w = canvas.clientWidth,
      h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    frame();
  };
  const reset = () => {
    orbit = elevation = 0;
    zoom = 1;
  };
  canvas.onpointerdown = (e) => {
    drag = { x: e.clientX, y: e.clientY, orbit, elevation };
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove = (e) => {
    if (!drag) return;
    orbit = drag.orbit - (e.clientX - drag.x) * 0.009;
    elevation = clamp(drag.elevation + (e.clientY - drag.y) * 0.004, -0.11, 1.3);
    frame();
  };
  canvas.onlostpointercapture = () => {
    drag = null;
  };
  canvas.ondblclick = () => {
    reset();
    frame();
  };
  canvas.addEventListener(
    'wheel',
    (e) => {
      if (e.ctrlKey || e.metaKey) return;
      e.preventDefault();
      zoom = clamp(zoom * Math.exp(e.deltaY * 0.0015), 0.68, 2.9);
      frame();
    },
    { passive: false },
  );
  new ResizeObserver(resize).observe(canvas);
  resize();
  return {
    reset,
    render(play, f, mode = 'side') {
      if (last && last.mode !== mode) reset();
      last = { play, f, mode };
      frame();
    },
  };
}
