// SPDX-License-Identifier: Apache-2.0
import * as T from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import model from '../silex.glb';

const vec = (...p) => new T.Vector3(...p);
const lamp = (c, n) => new T.DirectionalLight(c, n);
const material = (color, opts = {}) => new T.MeshStandardMaterial({ color, ...opts });
const mesh = (geometry, mat, parent) => {
  const object = new T.Mesh(geometry, mat);
  parent.add(object);
  return object;
};
function randomSequence() {
  let n = 52;
  return () => {
    n = (Math.imul(1664525, n) + 1013904223) >>> 0;
    return n / 4294967296;
  };
}
function cover() {
  const random = randomSequence();
  const tile = new T.Group();
  const base = new T.PlaneGeometry(6, 16, 74, 102).rotateX(-Math.PI / 2);
  const colors = [];
  const pos = base.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i),
      z = pos.getZ(i);
    const shade = 0.76 + 0.12 * Math.cos(x * 3.14 + Math.sin(z * 1.3)) + 0.14 * random();
    const v = new T.Color(0x84954c).multiplyScalar(shade);
    colors.push(v.r, v.g, v.b);
  }
  base.setAttribute('color', new T.Float32BufferAttribute(colors, 3));
  const sod = material(0xffffff, { vertexColors: true });
  const floor = mesh(base, sod, tile);
  floor.receiveShadow = true;
  const stems = [],
    palette = [];
  const grass = material(0xffffff, { vertexColors: true, side: T.DoubleSide });
  for (let j = 0; j < 14500; j++) {
    const x = (random() - 0.5) * 6,
      z = (random() - 0.5) * 5.5;
    const h = (0.016 + random() ** 2 * 0.062) * (Math.abs(z) < 0.27 ? 0.52 : 1);
    const green = new T.Color().setHSL(
      0.16 + random() * 0.07,
      0.32 + random() * 0.27,
      0.36 + random() * 0.21,
    );
    for (let n = 0; n < 2; n++) {
      const t = random() * Math.PI * 2;
      const dx = 0.004 * Math.sin(t),
        dz = 0.004 * Math.cos(t);
      stems.push(x - dx, 0, z - dz, x + dx, 0, z + dz, x + dx * 2 + 0.008, h, z + dz * 2);
      for (const v of [0.53, 0.63, 1.25]) palette.push(green.r * v, green.g * v, green.b * v);
    }
  }
  const blades = new T.BufferGeometry();
  blades.setAttribute('position', new T.Float32BufferAttribute(stems, 3));
  blades.setAttribute('color', new T.Float32BufferAttribute(palette, 3));
  blades.computeVertexNormals();
  const leaves = mesh(blades, grass, tile);
  leaves.receiveShadow = true;
  const post = material(0x766450),
    wire = material(0x625849);
  for (const x of [-2.25, -0.25, 1.75]) {
    const p = mesh(new T.BoxGeometry(0.064, 0.86, 0.064), post, tile);
    p.position.set(x, 0.43, -2.15);
  }
  for (const y of [0.25, 0.53, 0.79]) {
    const c = mesh(new T.BoxGeometry(6, 0.005, 0.005), wire, tile);
    c.position.set(0, y, -2.15);
  }
  return { tile, sod, grass };
}

function landscape(scene) {
  const sky = new T.ShaderMaterial({
    side: T.BackSide,
    depthWrite: false,
    vertexShader:
      'varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 v;void main(){
      float h=smoothstep(-.09,.28,normalize(v).y);
      gl_FragColor=vec4(mix(vec3(.94,.86,.66),vec3(.16,.46,.72),h),1.);
      #include <colorspace_fragment>
    }`,
  });
  mesh(new T.SphereGeometry(72, 48, 24), sky, scene);
  for (let k = 0; k < 3; k++) {
    const pts = [],
      indices = [],
      r = 8 + k * 5.5;
    for (let i = 0; i <= 180; i++) {
      const a = (Math.PI * i) / 90;
      const y =
        0.35 +
        k * 0.65 +
        Math.sin(4 * a + 2 * k) * 0.57 +
        0.28 * Math.cos(9 * a + 8 * k) +
        Math.sin(20 * a) * 0.07;
      const x = r * Math.cos(a),
        z = r * Math.sin(a);
      pts.push(x, y, z, x, -9, z);
      const j = i * 2;
      if (i) indices.push(j - 2, j - 1, j, j, j - 1, j + 1);
    }
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(pts, 3));
    g.setIndex(indices);
    mesh(
      g,
      new T.MeshBasicMaterial({ side: T.DoubleSide, color: [0x657d53, 0x516952, 0x456168][k] }),
      scene,
    );
  }
  const random = randomSequence(),
    count = 96;
  const pines = new T.InstancedMesh(new T.ConeGeometry(1, 1, 7), material(0xffffff), count);
  const trunks = new T.InstancedMesh(
    new T.CylinderGeometry(0.025, 0.04, 1, 6),
    material(0x514a30),
    count,
  );
  const local = new T.Object3D();
  for (let i = 0; i < count; i++) {
    const a = Math.floor(i / 12) * 0.8 + random() * 0.31;
    const x = 8 * Math.cos(a),
      z = 8 * Math.sin(a),
      h = 0.52 + random() * 0.94;
    const ground = 0.35 + Math.sin(4 * a) * 0.57 + 0.28 * Math.cos(9 * a) + Math.sin(20 * a) * 0.07;
    local.position.set(x, ground, z);
    local.scale.set(1, 0.8, 1);
    local.updateMatrix();
    trunks.setMatrixAt(i, local.matrix);
    local.scale.set(0.16 * h, h, 0.16 * h);
    local.position.y += h * 0.4 + 0.18;
    local.updateMatrix();
    pines.setMatrixAt(i, local.matrix);
    pines.setColorAt(i, new T.Color().setHSL(0.24 + random() * 0.1, 0.26, 0.12 + random() * 0.12));
  }
  scene.add(pines, trunks);
}

export async function cameraView(canvas) {
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(1.65, window.devicePixelRatio || 1));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const scene = new T.Scene();
  scene.background = new T.Color(0xb7c9c4);
  scene.fog = new T.FogExp2(0xe5e5ce, 0.058);
  const camera = new T.PerspectiveCamera(32, 1, 0.028, 94);
  landscape(scene);
  const environment = new RoomEnvironment(),
    pmrem = new T.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(environment, 0.04, 0.1, 100).texture;
  scene.environmentIntensity = 0.31;
  environment.dispose();
  pmrem.dispose();
  scene.add(new T.HemisphereLight(0xfff8ea, 0xbac19f, 1.0));
  const key = lamp(0xffedcf, 2.18);
  key.position.set(-2.4, 3.6, 1.6);
  key.castShadow = true;
  Object.assign(key.shadow.camera, {
    left: -1.32,
    right: 1.32,
    top: 1.32,
    bottom: -1.32,
    near: 0.2,
    far: 9,
  });
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.normalBias = 0.002;
  key.shadow.bias = -0.00022;
  scene.add(key);
  const rim = lamp(0xeaf9ff, 1.12);
  rim.position.set(1.2, 1.3, -1.6);
  scene.add(rim);
  const terrain = new T.Group();
  scene.add(terrain);
  const { tile, grass, sod } = cover();
  const ground = [tile.clone(), tile, tile.clone()];
  terrain.add(...ground);
  const rig = await new GLTFLoader().parseAsync(model.buffer, '');
  terrain.add(rig.scene);
  rig.scene.traverse((n) => {
    if (!n.isMesh) return;
    n.castShadow = !n.material.transparent;
    n.receiveShadow = !n.material.transparent;
    if (n.material.transparent) n.material.depthWrite = false;
  });
  const root = rig.scene.getObjectByName('SILEX');
  const water = root.getObjectByName('Water');
  const mixer = new T.AnimationMixer(rig.scene);
  const clip = T.AnimationClip.findByName(rig.animations, 'Walk');
  const action = mixer.clipAction(clip);
  action.play();
  const drops = new T.BufferGeometry(),
    positions = new Float32Array(420 * 3);
  drops.setAttribute('position', new T.BufferAttribute(positions, 3));
  const nozzle = root.getObjectByName('Nozzle');
  const axis = vec(...nozzle.userData.direction);
  const mist = new T.Points(
    drops,
    new T.PointsMaterial({
      color: 0xf0fffb,
      size: 0.012,
      opacity: 0.24,
      transparent: true,
      depthWrite: false,
    }),
  );
  nozzle.add(mist);
  mist.frustumCulled = false;
  let angle = 0.59,
    drag,
    last;
  const frame = () => {
    if (!last) return;
    const { metres, seconds, pitch, roll, surface, ended } = last;
    const dx = Math.tan(pitch * T.MathUtils.DEG2RAD),
      dz = Math.tan(roll * T.MathUtils.DEG2RAD);
    const forward = vec(1, dx, 0).normalize(),
      up = vec(-dx, 1, -dz).normalize();
    terrain.quaternion.setFromRotationMatrix(
      new T.Matrix4().makeBasis(forward, up, vec().crossVectors(forward, up)),
    );
    action.enabled = !ended;
    mixer.setTime(((metres / root.userData.strideM) % 1) * clip.duration);
    water.visible = last.water > 0.003;
    water.scale.y = Math.max(0.001, last.water / root.userData.tankL);
    mist.visible = last.mist;
    if (mist.visible) {
      for (let i = 0; i < positions.length; i += 3) {
        const d = ((i * 0.618 + seconds * 3) % 1) * 0.385;
        const r = Math.sqrt((i * 0.401) % 1) * d * 0.31;
        positions[i] = axis.x * d + r * Math.sin(i);
        positions[i + 1] = axis.y * d - 0.24 * d * d;
        positions[i + 2] = axis.z * d + r * Math.cos(i);
      }
      drops.attributes.position.needsUpdate = true;
    }
    for (let i = 0; i < 3; i++) {
      ground[i].position.x = (i - 1) * 6 - (((metres + 3) % 6) - 3);
      ground[i].children[1].visible = surface !== 'track';
    }
    grass.color.set(surface === 'wet' ? 0x95bec7 : 0xffffff);
    sod.color.set(surface === 'track' ? 0xffc296 : surface === 'wet' ? 0x94bbbf : 0xffffff);
    const range = Math.max(1.99, 2.2 / camera.aspect);
    const focus = vec(0.083, 0.296, 0).applyQuaternion(terrain.quaternion);
    const eye = vec(Math.sin(angle) * range, 0.19, Math.cos(angle) * range);
    camera.position
      .copy(focus)
      .add(eye.lerp(eye.clone().applyQuaternion(terrain.quaternion), 0.63));
    camera.lookAt(focus);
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
  canvas.onpointerdown = (e) => {
    drag = [e.clientX, angle];
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove = (e) => {
    if (drag) {
      angle = drag[1] - (e.clientX - drag[0]) * 0.009;
      frame();
    }
  };
  canvas.onlostpointercapture = () => {
    drag = null;
  };
  new ResizeObserver(resize).observe(canvas);
  resize();
  return {
    render(pose) {
      last = pose;
      frame();
    },
  };
}
