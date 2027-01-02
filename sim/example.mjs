// SPDX-License-Identifier: Apache-2.0
import { readFileSync } from 'node:fs';
import { createSilex } from './silex.mjs';
import { paddock, routes } from './paddock.mjs';

const profile = JSON.parse(readFileSync(new URL('./silex.json', import.meta.url)));
const pack = process.argv.includes('--standard') ? { ...profile, ...profile.standardGo2 } : profile;
const robot = createSilex(pack);
console.log(`Unitree ${pack.go2Battery} · ${pack.go2Ah} Ah · ${pack.go2Wh} Wh`);
const table = [];
for (const wet of [false, true]) {
  const farm = paddock(wet);
  for (const [path, points] of Object.entries(routes)) {
    const trip = robot.run(farm.route(points));
    const last = trip.trace.at(-1);
    table.push({
      weather: wet ? 'after rain' : 'dry',
      path,
      status: trip.complete ? 'returned' : trip.reason,
      metres: +trip.distanceM.toFixed(1),
      minutes: +(trip.seconds / 60).toFixed(2),
      climbM: +trip.ascentM.toFixed(1),
      go2Wh: +trip.used.go2Wh.toFixed(2),
      auxWh: +trip.used.auxWh.toFixed(2),
      waterL: +trip.used.waterL.toFixed(2),
      energyLimitMin: trip.endurance ? Math.round(trip.endurance.seconds / 60) : '—',
      stop: trip.complete ? '' : last.segment.surface + ' · ' + last.slopeDeg.toFixed(1) + '°',
    });
  }
}
console.table(table);
