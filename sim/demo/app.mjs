// SPDX-License-Identifier: Apache-2.0
import { createSilex } from '../silex.mjs';
import { paddock, routes } from '../paddock.mjs';
import profile from '../silex.json';
import { cameraView } from './view.mjs';
import { playback } from './motion.mjs';

const $ = (id) => document.getElementById(id);
const packs = [profile, { ...profile, ...profile.standardGo2 }];
let pack = packs[0];
let model = createSilex(pack);
let view,
  track,
  shot = 'side',
  previousShot = 'side',
  trip,
  farm,
  path,
  seconds = 0,
  mode = 'ridge',
  wet = false,
  playing = false,
  resumeOnChange = false,
  rate = 1,
  frame = 0;
const fmt = (seconds) =>
  Math.floor(Math.round(seconds) / 60)
    .toString()
    .padStart(2, '0') +
  ':' +
  (Math.round(seconds) % 60).toString().padStart(2, '0');
const show = (key, str) => {
  const node = $(key);
  if (node.textContent !== str) node.textContent = str;
};
const angleText = (deg) => (Math.abs(deg) < 0.05 ? 0 : deg).toFixed(1) + '°';
const map = $('map'),
  ctx = map.getContext('2d');
const land = document.createElement('canvas');
land.width = map.width;
land.height = map.height;
const W = map.width,
  H = map.height;
const xy = ({ x, z }) => [(x * W) / 144, (z * H) / 80];
const lime = '#d5ff62',
  orange = '#ffae64';
const clamp = (x) => Math.max(0, Math.min(1, x));
const lerp = (a, b, t) => a + (b - a) * t;

function contours() {
  const c = land.getContext('2d'),
    image = c.createImageData(W, H);
  for (let j = 0; j < H; j++) {
    for (let i = 0; i < W; i++) {
      const x = ((i + 0.5) * 144) / W,
        z = ((j + 0.5) * 80) / H;
      const g = farm.sample(x, z),
        y = g.y;
      const h = clamp(y / 13);
      const rgb = { track: [141, 119, 88], blocked: [45, 79, 92], wet: [54, 109, 126] }[
        g.surface
      ] || [lerp(44, 141, h), lerp(77, 144, h), lerp(62, 89, h)];
      const shade = 1 + g.dx * 0.72 + g.dz * 0.65;
      const delta = Math.abs(y - Math.round(y)) / (0.00001 + Math.hypot(g.dx, g.dz) / 7.3);
      const iso =
        g.surface === 'blocked' ? 0 : clamp(1.6 - delta) * (Math.round(y) % 5 === 0 ? 32 : 16);
      const index = (j * W + i) * 4;
      for (let k = 0; k < 3; k++) image.data[index + k] = rgb[k] * shade + iso;
      image.data[index + 3] = 255;
    }
  }
  c.putImageData(image, 0, 0);
  c.strokeStyle = '#edf6db21';
  c.lineWidth = 1;
  c.beginPath();
  for (let i = 0; i <= 18; i++) {
    c.moveTo((i * W) / 18, 0);
    c.lineTo((i * W) / 18, H);
  }
  for (let i = 0; i <= 10; i++) {
    c.moveTo(0, (i * H) / 10);
    c.lineTo(W, (i * H) / 10);
  }
  c.stroke();
  c.font = 'bold 20px ui-monospace, monospace';
  c.fillStyle = '#def0e0';
  c.fillText('20 m', 36, H - 48);
  c.fillRect(36, H - 36, (20 * W) / 144, 3);
  for (const x of [36, 35 + (20 * W) / 144]) c.fillRect(x, H - 42, 2, 9);
  c.textAlign = 'center';
  c.font = 'bold 23px ui-monospace, monospace';
  c.fillText('+ 12 m', W * 0.5, H * 0.66);
  c.fillStyle = '#f0f7f4';
  c.font = 'bold 22px ui-monospace, monospace';
  c.fillText('GATE', W / 18 + 6, H * 0.5 + 54);
  c.fillText('TROUGH', W - 74, H * 0.5 + 54);
  c.fillStyle = '#183125';
  c.fillRect(W - 85, 25, 54, 54);
  c.fillStyle = '#e9f3e0';
  c.fillText('N', W - 58, 59);
  c.beginPath();
  c.moveTo(W - 58, 13);
  c.lineTo(W - 52, 23);
  c.lineTo(W - 64, 23);
  c.fill();
}

function point(step, f) {
  const { from: a, to: b } = step.segment;
  return { x: lerp(a.x, b.x, f), z: lerp(a.z, b.z, f) };
}
function drawMap(position, forward) {
  ctx.drawImage(land, 0, 0);
  function route(pts, col, lw, dash) {
    ctx.beginPath();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.setLineDash(dash);
    for (const p of pts) ctx.lineTo(...xy(p));
    ctx.lineWidth = lw;
    ctx.strokeStyle = col;
    ctx.stroke();
    ctx.setLineDash([]);
  }
  function dot(p, r, c, border) {
    ctx.beginPath();
    ctx.arc(...xy(p), r, 0, Math.PI * 2);
    ctx.fillStyle = c;
    ctx.fill();
    ctx.strokeStyle = border;
    ctx.lineWidth = 4;
    ctx.stroke();
  }
  const end = trip.trace.at(-1);
  route(routes[mode === 'ridge' ? 'contour' : 'ridge'], '#e3eed4b0', 4, [7, 12]);
  route(path, '#17231eb0', 10, []);
  route(path, trip.complete ? lime : '#e3d6be90', 5, trip.complete ? [] : [8, 12]);
  if (!trip.complete) {
    const stop = point(end, end.fraction);
    route([...trip.trace.map((k) => k.segment.from), stop], lime, 6, []);
    dot(stop, 13, orange, '#402b17');
  }
  dot(path[0], 9, '#202627', '#eefff2');
  dot({ x: 136, z: 40 }, 9, '#cedef4', '#213844');
  ctx.save();
  ctx.translate(...xy(position));
  ctx.rotate(Math.atan2((forward.z * H) / 80, (forward.x * W) / 144));
  ctx.fillStyle = '#111b16cf';
  ctx.beginPath();
  ctx.arc(0, 0, 23, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.moveTo(18, 0);
  ctx.lineTo(-13, -12);
  ctx.lineTo(-8, 0);
  ctx.lineTo(-13, 12);
  ctx.closePath();
  ctx.fillStyle = !trip.complete && seconds === trip.seconds ? orange : lime;
  ctx.fill();
  ctx.restore();
}
function play(v) {
  cancelAnimationFrame(frame);
  playing = v;
  show('play', playing ? 'Ⅱ Pause' : '▶ Play');
}
function render() {
  const f = track.sample(seconds);
  const { step, ended, mist, returning, turning, origin, forward } = f;
  const phase = ended
    ? trip.complete
      ? 'Home'
      : 'Stopped'
    : turning
      ? 'Turning'
      : returning
        ? 'Returning'
        : mist
          ? 'Spraying'
          : 'Outbound';
  show('place', step.surface);
  show('phase', phase);
  const charge = (100 * f.go2Wh) / pack.go2Wh;
  show('currentCharge', charge.toFixed(1) + '%');
  show('currentWater', f.water.toFixed(2) + ' L');
  $('level').setAttribute('width', String(14 * clamp(charge / 100)));
  show('pitch', angleText(step.pitchDeg));
  show('cross', angleText(step.crossDeg));
  show('speed', (ended ? 0 : step.speedMps).toFixed(2) + ' m/s');
  show('draw', ended ? '—' : Math.round(step.go2W) + ' W');
  show('clock', fmt(seconds) + ' / ' + fmt(trip.seconds));
  $('time').value = Math.round((seconds / trip.seconds) * 10000) || 0;
  drawMap(origin, forward);
  view?.render(track, f, shot);
}
function recompute(rebuild = false) {
  const resume = playing || resumeOnChange;
  play(false);
  const frac = trip?.seconds ? seconds / trip.seconds : 0.105;
  if (rebuild) {
    farm = paddock(wet);
    contours();
  }
  const waterL = Number($('tank').value),
    pct = Number($('battery').value);
  path = routes[mode].map((pt) => (waterL > 0 ? pt : { ...pt, spray: false }));
  trip = model.run(farm.route(path), { waterL, go2Wh: (pack.go2Wh * pct) / 100 });
  track = playback(farm, trip, waterL);
  seconds = trip.complete
    ? trip.seconds * (frac >= 1 ? 0.105 : frac)
    : resume
      ? Math.max(0, trip.seconds - 5)
      : trip.seconds;
  for (const b of $('jumps').querySelectorAll('button')) {
    const t = track.stages[b.dataset.stage];
    b.disabled = t === null || t >= trip.seconds;
  }
  show('charge', pct + '%');
  show('go2Label', 'Go2 · ' + pack.go2Wh + ' Wh');
  show('packName', pack.go2Battery + ' (' + pack.go2Ah + ' Ah, ' + pack.go2Wh + ' Wh)');
  show('litres', waterL ? waterL.toFixed(1) + ' L' : 'Dry run');
  const last = trip.trace.at(-1);
  const messages = {
    slope: 'Slope limit',
    'cross-slope': 'Side slope',
    water: 'Tank empty',
    go2: 'Go2 empty',
    aux: 'Aux empty',
    blocked: 'Blocked',
  };
  $('summary').dataset.blocked = String(!trip.complete);
  show('outcome', trip.complete ? 'Trip forecast' : 'Stops early');
  show('result', trip.complete ? 'Back at gate' : messages[trip.reason]);
  const terrainStop = ['slope', 'cross-slope'].includes(trip.reason);
  show(
    'detail',
    terrainStop
      ? last.slopeDeg.toFixed(1) + '° on ' + last.surface + ' grass'
      : fmt(trip.seconds) + ' · ' + trip.ascentM.toFixed(1) + ' m ascent',
  );
  show('distance', Math.round(trip.distanceM) + ' m');
  show('drive', trip.used.go2Wh.toFixed(1) + ' Wh');
  show('aux', trip.used.auxWh.toFixed(2) + ' Wh');
  show('left', trip.remaining.waterL.toFixed(2) + ' L');
  show('limit', trip.endurance ? Math.round(trip.endurance.seconds / 60) + ' min' : '—');
  render();
  if (resume && trip.seconds > 0) togglePlayback();
}
for (const key of ['route', 'weather', 'pack']) {
  const buttons = Array.from($(key).querySelectorAll('button'));
  if (key === 'pack') {
    buttons.forEach((button, i) => {
      button.textContent = packs[i].go2Ah + ' Ah';
      button.title = 'Unitree ' + packs[i].go2Battery + ' · ' + packs[i].go2Wh + ' Wh';
    });
  }
  buttons.forEach(
    (button, i) =>
      (button.onclick = () => {
        for (const b of buttons) b.setAttribute('aria-pressed', String(b === button));
        if (key === 'route') mode = i ? 'contour' : 'ridge';
        else if (key === 'weather') wet = !!i;
        else {
          pack = packs[i];
          model = createSilex(pack);
        }
        recompute(key === 'weather');
      }),
  );
}
for (const id of ['tank', 'battery']) $(id).oninput = () => recompute();
$('about').onclick = () => $('info').showModal();
function changeCamera(mode) {
  shot = mode;
  for (const b of $('angles').querySelectorAll('button'))
    b.setAttribute('aria-pressed', String(shot === b.dataset.shot));
  view?.reset();
  render();
}
for (const button of $('angles').querySelectorAll('button')) {
  button.onclick = () => changeCamera(button.dataset.shot);
}
function setRate(value) {
  if (rate === 1 && value > 1) {
    previousShot = shot;
    changeCamera('aerial');
  }
  if (rate > 1 && value === 1 && shot === 'aerial') changeCamera(previousShot);
  rate = value;
  show('rate', rate + '×');
}
$('rate').onclick = () => setRate(rate === 1 ? 8 : rate === 8 ? 32 : 1);
for (const b of $('jumps').querySelectorAll('button')) {
  b.onclick = () => {
    const stage = b.dataset.stage;
    const t = track.stages[stage];
    if (t === null) return;
    play(false);
    setRate(1);
    const lead = { hill: -1, water: -0.45, turn: -1, home: 7 }[stage];
    seconds = Math.max(0, Math.min(t + lead, trip.seconds - 1));
    render();
    togglePlayback();
  };
}
$('time').oninput = () => {
  resumeOnChange = false;
  play(false);
  seconds = (trip.seconds * Number($('time').value)) / 10000;
  render();
};
$('reset').onclick = () => {
  resumeOnChange = false;
  play(false);
  seconds = 0;
  render();
};
function togglePlayback() {
  if (seconds >= trip.seconds - 1e-8) seconds = 0;
  resumeOnChange = !playing;
  play(!playing);
  if (playing) {
    let then = performance.now();
    const move = (now) => {
      if (!playing) return;
      seconds = Math.min(
        trip.seconds,
        seconds + rate * Math.max(0, Math.min(0.1, (now - then) / 1000)),
      );
      then = now;
      render();
      if (seconds >= trip.seconds) play(false);
      else frame = requestAnimationFrame(move);
    };
    frame = requestAnimationFrame(move);
  }
}
$('play').onclick = togglePlayback;
recompute(true);
cameraView($('scene'), farm)
  .then((camera) => {
    view = camera;
    render();
    if (
      !playing &&
      seconds > 0 &&
      seconds < trip.seconds &&
      !window.matchMedia('(prefers-reduced-motion: reduce)').matches
    )
      togglePlayback();
  })
  .catch((err) => {
    $('fallback').hidden = false;
    console.warn('3D is unavailable', err);
  });
