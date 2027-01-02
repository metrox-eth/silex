// SPDX-License-Identifier: Apache-2.0
import * as T from 'three';

const V = (...a) => new T.Vector3(...a);
const C = (c) => new T.Color(c);
const TAU = Math.PI * 2;
function rng(n) {
  return () => {
    n = (Math.imul(1664525, n) + 1013904223) >>> 0;
    return n / 4294967296;
  };
}
function mesh(parent, geometry, material) {
  const child = new T.Mesh(geometry, material);
  parent.add(child);
  return child;
}

// One draw call per repeated primitive. All positions are in the DEM's frame.
function instances(root, geometry, items, shadow = false) {
  if (!items.length) return;
  const m = new T.InstancedMesh(geometry, new T.MeshLambertMaterial(), items.length);
  const transform = new T.Matrix4(),
    q = new T.Quaternion();
  items.forEach(([position, scale, color, rotation], i) => {
    transform.compose(position, rotation || q, scale);
    m.setMatrixAt(i, transform);
    m.setColorAt(i, color);
  });
  m.castShadow = shadow;
  m.receiveShadow = true;
  root.add(m);
  return m;
}
const heightAt = (farm, x, z) => {
  const a = T.MathUtils.clamp(x, 0, 144),
    b = T.MathUtils.clamp(z, 0, 80);
  const r = Math.hypot(x - a, z - b);
  return (
    farm.sample(a, b).y +
    Math.min(1, r * 0.04) *
      (2.7 * Math.sin(x * 0.063 + z * 0.12) + 1.6 * Math.cos(x * 0.19 - z * 0.08)) -
    0.024 * r
  );
};
function paint(surface, x, z) {
  const hue =
    0.27 * Math.sin(x * 0.56) * Math.cos(z * 0.47) +
    0.3 * Math.sin(z * 1.72 + x * 0.84) +
    0.25 * Math.sin(z * 0.19 + x * 0.041);
  const color =
    surface === 'track'
      ? 0xad915d
      : surface === 'wet'
        ? 0x547972
        : surface === 'blocked'
          ? 0x437689
          : 0x69894f;
  const c = C(color);
  if (surface === 'pasture') c.lerp(C(0x9e9c53), Math.min(1, 0.22 + hue * 0.46));
  return c.multiplyScalar(0.88 + 0.18 * hue);
}
function dirtTexture() {
  const random = rng(108),
    size = 256;
  const d = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const i = 4 * (y * size + x);
      const a =
        0.84 +
        0.019 * Math.sin((TAU * (3 * x + y)) / size) +
        0.025 * Math.sin((TAU * (x - 5 * y)) / size) +
        0.33 * (random() - 0.5);
      d[i] = d[i + 1] = d[i + 2] = Math.min(255, a * 255);
      d[i + 3] = 255;
    }
  const tex = new T.DataTexture(d, size, size);
  tex.wrapS = tex.wrapT = T.RepeatWrapping;
  tex.magFilter = T.LinearFilter;
  tex.minFilter = T.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.needsUpdate = true;
  return tex;
}
function earth(farm, scene) {
  // Split each visual square along its diagonal, using the same metre vertices
  // as the cost calculation. Distant scenery continues past the test field.
  const axis = (n) => {
    const v = [];
    for (let i = -96; i < 0; i += 4) v.push(i);
    for (let i = 0; i <= n; i++) v.push(i);
    for (let i = n + 4; i <= n + 96; i += 4) v.push(i);
    return v;
  };
  const xs = axis(144),
    zs = axis(80),
    verts = [],
    colors = [],
    uv = [],
    indices = [],
    wet = [];
  for (let j = 0; j < zs.length - 1; j++) {
    for (let i = 0; i < xs.length - 1; i++) {
      const x0 = xs[i],
        x1 = xs[i + 1],
        z0 = zs[j],
        z1 = zs[j + 1];
      const area = farm.sample((x0 + x1) * 0.5, (z0 + z1) * 0.5);
      const kind = area?.surface ?? 'pasture';
      const n = verts.length / 3;
      for (const [x, z] of [
        [x0, z0],
        [x0, z1],
        [x1, z1],
        [x1, z0],
      ]) {
        verts.push(x, heightAt(farm, x, z), z);
        uv.push(x * 0.48, z * 0.48);
        const c = paint(kind, x, z);
        colors.push(c.r, c.g, c.b);
        if (z0 >= 32 && z0 < 48 && x0 >= 40 && x0 < 96) wet.push([colors.length / 3 - 1, x, z]);
      }
      indices.push(n, n + 1, n + 2, n, n + 2, n + 3);
    }
  }
  const geo = new T.BufferGeometry();
  const tint = new T.Float32BufferAttribute(colors, 3);
  geo.setAttribute('position', new T.Float32BufferAttribute(verts, 3));
  geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  geo.setAttribute('color', tint);
  geo.setIndex(indices);
  geo.computeVertexNormals();
  const ground = mesh(
    scene,
    geo,
    new T.MeshLambertMaterial({ vertexColors: true, map: dirtTexture() }),
  );
  ground.receiveShadow = true;
  return (next) => {
    const surface = next.sample(50, 40).surface;
    for (const [j, x, z] of wet) {
      const c = paint(surface, x, z);
      tint.setXYZ(j, c.r, c.g, c.b);
    }
    tint.needsUpdate = true;
  };
}

function sky(scene) {
  const dome = mesh(
    scene,
    new T.SphereGeometry(340, 48, 20),
    new T.ShaderMaterial({
      side: T.BackSide,
      depthWrite: false,
      vertexShader: `varying vec3 v; void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `varying vec3 v;
    float hash(vec2 p){return fract(sin(dot(p,vec2(82.5,150.2)))*19744.36);}
    float noise(vec2 p){vec2 a=floor(p);vec2 f=fract(p);f=f*f*(3.-2.*f);
      return mix(mix(hash(a),hash(a+vec2(1,0)),f.x),mix(hash(a+vec2(0,1)),hash(a+1.),f.x),f.y);}
    void main(){
      vec3 d=normalize(v);
      float h=clamp(d.y*1.75,0.,1.);
      vec3 col=mix(vec3(.99,.904,.72),vec3(.12,.40,.685),pow(h,.62));
      vec2 uv=d.xz/(max(0.,d.y)+.12);
      float clouds=.62*noise(uv*2.)+.26*noise(uv*4.1)+.12*noise(uv*8.2);
      float light=pow(max(0.,dot(d,normalize(vec3(-.62,.36,-.69)))),8.);
      col=mix(col,vec3(1.,.973,.916),smoothstep(.48,.70,clouds)*.83*smoothstep(.035,.27,d.y));
      gl_FragColor=vec4(col+vec3(.29,.15,.05)*light,1.);
      #include <colorspace_fragment>
    }`,
    }),
  );
  dome.renderOrder = -9;
  for (let k = 0; k < 3; k++) {
    const verts = [],
      faces = [];
    for (let i = 0; i <= 270; i++) {
      const a = (TAU * i) / 270,
        r = 136 + k * 26;
      const y =
        6 +
        7 * k +
        4 * Math.sin(a * 5 + 1.72 * k) +
        3.25 * Math.cos(12 * a + 5 * k) +
        1.35 * Math.cos(19 * a) +
        1.1 * Math.sin(34 * a + k);
      verts.push(r * Math.cos(a), -45, r * Math.sin(a), r * Math.cos(a), y, r * Math.sin(a));
      const p = 2 * i;
      if (i) faces.push(p - 2, p - 1, p, p, p - 1, p + 1);
    }
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(verts, 3));
    g.setIndex(faces);
    const hills = mesh(
      dome,
      g,
      new T.MeshBasicMaterial({
        color: [0x839379, 0x9ba893, 0xafbcac][k],
        fog: false,
        side: T.DoubleSide,
      }),
    );
    hills.renderOrder = -8 + k;
  }
  return dome;
}

function farmDetails(farm, root) {
  const H = (x, z) => heightAt(farm, x, z),
    random = rng(292);
  const wood = [],
    wire = [],
    foliage = [],
    trees = [],
    pines = [],
    round = [],
    details = [];
  const up = V(0, 1, 0);
  const box = (x, y, z, w, h, d, color, rot) =>
    details.push([V(x, y, z), V(w, h, d), C(color), rot]);
  const beam = (arr, a, b, d, c) => {
    const delta = b.clone().sub(a);
    arr.push([
      a.clone().lerp(b, 0.5),
      V(d, delta.length(), d),
      C(c),
      new T.Quaternion().setFromUnitVectors(up, delta.normalize()),
    ]);
  };
  function fence(x, z, X, Z, gap = 2.9) {
    const n = Math.ceil(Math.hypot(X - x, Z - z) / gap);
    let prev;
    for (let j = 0; j <= n; j++) {
      const a = x + ((X - x) * j) / n,
        b = z + ((Z - z) * j) / n;
      const foot = V(a, H(a, b) - 0.04, b),
        stout = j === 0 || j === n || j % 6 === 0;
      const thick = stout ? 0.112 : 0.074,
        height = 1.04 + random() * 0.07;
      wood.push([
        foot.clone().add(V(0, height * 0.5, 0)),
        V(thick, height, thick),
        C(stout ? 0x665440 : 0x8e7b5d),
      ]);
      if (stout) box(a, foot.y + height - 0.064, b, thick + 0.003, 0.055, thick + 0.003, 0xf0cf7d);
      if (prev)
        for (const dy of [0.24, 0.5, 0.77, 0.97]) {
          const off = V(0, dy, 0);
          beam(wire, foot.clone().add(off), prev.clone().add(off), 0.004, 0x5b5e52);
        }
      prev = foot;
    }
  }
  fence(7.1, 2, 7.1, 38.05);
  fence(7.1, 42, 7.1, 73);
  fence(7.1, 2, 140, 2);
  fence(140, 2, 140, 73);
  fence(140, 73, 7.1, 73);
  fence(18, 36, 113, 36);
  fence(123, 36, 140, 36);
  fence(37, 6, 105, 6);
  fence(33, 55, 120, 55);
  // The open gate is alongside the entrance, clear of both paths.
  const gy = H(7.1, 38.05);
  for (const z of [38.05, 42]) box(7.1, H(7.1, z) + 0.64, z, 0.18, 1.36, 0.18, 0x4e4334);
  for (let i = 0; i < 6; i++) box(5.31, gy + 0.16 + i * 0.186, 38.05, 3.58, 0.032, 0.038, 0xc9cfc4);
  for (const x of [3.53, 5.3, 7.07]) box(x, gy + 0.626, 38.05, 0.04, 0.96, 0.04, 0x939e99);
  beam(wood, V(3.52, gy + 0.16, 38.05), V(7.07, gy + 1.09, 38.05), 0.03, 0x969f96);
  // Water trough just beyond the working strip.
  const tx = 136.6,
    tz = 38.28,
    ty = H(tx, tz);
  round.push([V(tx, ty + 0.191, tz), V(0.86, 0.566, 0.86), C(0x748686)]);
  for (const y of [0.065, 0.111, 0.345, 0.39, 0.48])
    round.push([V(tx, ty + y, tz), V(0.875, y === 0.48 ? 0.031 : 0.012, 0.875), C(0xc3c8bf)]);
  round.push([V(tx, ty + 0.493, tz), V(0.832, 0.012, 0.832), C(0x4d8591)]);
  box(tx + 0.76, ty + 0.39, tz, 0.16, 0.45, 0.25, 0x455c5e);
  // Low, flat-bottomed shadows give distant props a contact point without
  // spending the robot's high-resolution shadow map on the entire pasture.
  const shadows = [];
  function under(x, z, width, depth) {
    const sample = farm.sample(x, z);
    if (!sample) return;
    const up = V(-sample.dx, 1, -sample.dz).normalize();
    const rot = new T.Quaternion().setFromUnitVectors(V(0, 1, 0), up);
    shadows.push([V(x, sample.y + 0.025, z), V(width, 1, depth), C(0x13280a), rot]);
  }
  under(tx + 0.1, tz - 0.074, 0.96, 0.91);
  // Barn with a corrugated roof.
  const bx = 65,
    bz = 66,
    by = H(bx, bz);
  box(bx, by + 1.25, bz, 10, 4.0, 6, 0x964939);
  for (const sign of [-1, 1])
    box(
      bx,
      by + 3.76,
      bz + sign * 1.6,
      10.7,
      0.15,
      3.65,
      0x494d48,
      new T.Quaternion().setFromAxisAngle(V(1, 0, 0), sign * 0.31),
    );
  for (const dx of [-3.8, -2.1, 2.1, 3.8])
    box(bx + dx, by + 1.88, bz - 3.01, 0.73, 0.85, 0.05, 0x445455);
  box(bx, by + 1.34, bz - 3.04, 2.5, 2.82, 0.07, 0x403936);
  for (const dx of [-1.28, 1.28]) box(bx + dx, by + 1.38, bz - 3.09, 0.095, 2.92, 0.11, 0xe1d9c5);
  box(bx, by + 2.83, bz - 3.08, 2.7, 0.095, 0.11, 0xe1d9c5);
  function tree(x, z, conifer, h) {
    const y = H(x, z);
    under(x + h * 0.12, z - h * 0.065, h * 0.4, h * 0.27);
    trees.push([
      V(x, y + h * 0.22 - 0.1, z),
      V(h * 0.027, h * 0.45 + 0.35, h * 0.027),
      C(0x554433),
    ]);
    const hue = random() * 0.07 + (conifer ? 0.25 : 0.203);
    const palette = () =>
      new T.Color().setHSL(hue, 0.23 + random() * 0.22, 0.155 + random() * 0.137);
    if (conifer) {
      for (let i = 0; i < 4; i++) {
        const r = h * (0.15 - i * 0.026);
        pines.push([
          V(x, y + h * (0.417 + i * 0.127), z),
          V(r, h * (0.464 - 0.036 * i), r),
          palette(),
        ]);
        for (let j = 0; j < 7; j++) {
          const t = (TAU * (j + 0.44 * i)) / 7;
          const l = r * (0.44 + random() * 0.27),
            k = r * (0.31 + random() * 0.32);
          pines.push([
            V(
              x + l * Math.cos(t),
              y + h * (0.323 + i * 0.135 + 0.055 * random()),
              z + l * Math.sin(t),
            ),
            V(k, k * 1.7, k),
            palette(),
          ]);
        }
      }
    } else
      for (let i = 0; i < 11; i++) {
        const a = (TAU * i) / 10,
          r = i === 10 ? 0 : h * (0.095 + random() * 0.15);
        const b = h * (0.145 + random() * 0.09);
        const p = V(
          x + r * Math.cos(a),
          y + (i === 10 ? 0.82 : 0.54 + random() * 0.214) * h,
          z + r * Math.sin(a),
        );
        foliage.push([p, V(b, b * (0.8 + random() * 0.4), b * 0.94), palette()]);
        beam(trees, V(x, y + h * 0.26, z), p, h * 0.014, 0x574939);
      }
  }
  for (let i = 0; i < 180; i++) {
    const x = -37 + random() * 229,
      z = -31 + random() * 153;
    if (z < 1 || z > 75 || x < 0.5 || x > 145) tree(x, z, random() < 0.5, 3 + random() * 7);
  }
  for (let j = 0; j < 6; j++) {
    const [x, z] = [
      [26, 50],
      [96, 27],
      [51, 23],
      [110, 30],
      [80, 62],
      [123, 49],
    ][j];
    for (let k = 0; k < 4; k++)
      tree(x + k * 2.4, z + random() * 2, k % 3 !== 1, 3.8 + random() * 3.7);
  }
  const block = new T.BoxGeometry(1, 1, 1);
  instances(root, block, wood, true);
  instances(root, block, wire);
  instances(root, block, details, true);
  instances(root, new T.CylinderGeometry(1, 1, 1, 48), round, true);
  instances(root, new T.CylinderGeometry(0.74, 1, 1, 7), trees);
  instances(root, new T.ConeGeometry(1, 1, 8), pines);
  instances(root, new T.DodecahedronGeometry(1, 0), foliage);
  const ao = instances(root, new T.CircleGeometry(1, 20).rotateX(-Math.PI / 2), shadows);
  ao.receiveShadow = false;
  ao.material = new T.MeshBasicMaterial({ transparent: true, opacity: 0.19, depthWrite: false });
}

// Keep vegetation fixed in metre coordinates. Only refresh the newly exposed
// strips when the camera crosses a tile edge.
function meadow(scene) {
  const size = 3.2,
    count = 6900,
    tiles = [];
  const centre = { value: new T.Vector2() };
  const mat = new T.MeshLambertMaterial({ vertexColors: true, side: T.DoubleSide });
  // Taper the blades into the base texture before a tile is recycled.
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.centre = centre;
    shader.vertexShader =
      'attribute float bladeHeight;uniform vec2 centre;\n' +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        'vec3 transformed=position; transformed.y-=bladeHeight*smoothstep(1.8,3.12,distance(position.xz,centre));',
      );
  };
  for (let n = 0; n < 9; n++) {
    const g = new T.BufferGeometry();
    g.setAttribute('bladeHeight', new T.BufferAttribute(new Float32Array(count * 3), 1));
    for (const a of ['position', 'color', 'normal'])
      g.setAttribute(a, new T.BufferAttribute(new Float32Array(count * 9), 3));
    const m = mesh(scene, g, mat);
    m.receiveShadow = true;
    tiles.push({ g, m });
  }
  function fill(t, x, z, farm) {
    const random = rng((x * 61187 + z * 17747) * 113 + 31049);
    const { position: p, color, normal, bladeHeight } = t.g.attributes;
    t.x = x;
    t.z = z;
    t.farm = farm;
    let i = 0;
    for (let k = 0; k < count; k++) {
      const a = (x + random()) * size,
        b = (z + random()) * size;
      const sample = farm.sample(a, b);
      if (!sample || sample.surface === 'track' || sample.surface === 'blocked') continue;
      const angle = TAU * random(),
        width = 0.002 + random() * 0.0034;
      const dx = Math.cos(angle) * width,
        dz = Math.sin(angle) * width;
      const edge = Math.min(Math.abs(40 - b), Math.abs(41.6 - b));
      const patch = Math.sin(a * 3 + b * 0.7) * Math.sin(b * 2.4 - a * 0.36);
      const h =
        (0.024 + 0.072 * random() ** 2) * (0.32 + 0.68 * smoothEdge(edge)) * (1 + 0.25 * patch);
      const green =
        sample.surface === 'wet'
          ? C(0x4a7773)
          : new T.Color().setHSL(
              0.187 + random() * 0.064 + 0.026 * patch,
              0.34 + random() * 0.21,
              0.27 + random() * 0.15,
            );
      const xLean = h * (0.16 + random() * 0.38 - 0.12 * patch),
        zLean = h * (random() - 0.5) * 0.55;
      p.setXYZ(i, a - dx, sample.y - 0.004, b - dz);
      p.setXYZ(i + 1, a + dx, sample.y - 0.004, b + dz);
      p.setXYZ(i + 2, a + xLean, sample.y + h, b + zLean);
      bladeHeight.setX(i + 2, h + 0.009);
      for (const f of [0.51, 0.62, 1.4]) {
        color.setXYZ(i, green.r * f, green.g * f, green.b * f);
        normal.setXYZ(i++, 0, 1, 0);
      }
    }
    t.g.setDrawRange(0, i);
    p.needsUpdate = color.needsUpdate = normal.needsUpdate = bladeHeight.needsUpdate = true;
    t.g.boundingSphere = new T.Sphere(
      V((x + 0.5) * size, heightAt(farm, (x + 0.5) * size, (z + 0.5) * size), (z + 0.5) * size),
      size,
    );
  }
  function smoothEdge(e) {
    return T.MathUtils.smoothstep(e, 0.18, 0.92);
  }
  let last;
  return (farm, origin, visible) => {
    centre.value.set(origin.x, origin.z);
    const x = Math.floor(origin.x / size),
      z = Math.floor(origin.z / size);
    if (last && last.x === x && last.z === z && last.farm === farm && last.visible === visible)
      return;
    last = { farm, x, z, visible };
    for (let i = x - 1; i <= x + 1; i++)
      for (let j = z - 1; j <= z + 1; j++) {
        const t = tiles[((i + 3) % 3) * 3 + ((j + 3) % 3)];
        t.m.visible = visible;
        if (visible && (t.farm !== farm || t.x !== i || t.z !== j)) fill(t, i, j, farm);
      }
  };
}

export function landscape(scene, farm) {
  const skyDome = sky(scene),
    updateGrass = meadow(scene),
    changeSurface = earth(farm, scene);
  farmDetails(farm, scene);
  let last = farm;
  return (newFarm, origin, cam, visible) => {
    skyDome.position.set(cam.x, 0, cam.z);
    if (newFarm !== last) {
      changeSurface(newFarm);
      last = newFarm;
    }
    updateGrass(newFarm, origin, visible);
  };
}
