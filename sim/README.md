# SILEX on the farm

Can SILEX get over the ridge and back to the gate on one charge?

[**Download the offline demo**](https://github.com/metrox-eth/silex/raw/refs/heads/main/sim/SILEX-Farm.zip) · [**Animated GLB**](https://github.com/metrox-eth/silex/raw/refs/heads/main/sim/silex.glb) · [Parameters](silex.json) · [Example](example.mjs)

Unzip and open `SILEX-Farm.html` in a browser. The default is Unitree’s **15 Ah long-endurance battery (BT2-06, 432 Wh)**. Drag the robot to orbit or use the timeline to jump ahead. The 3D view uses WebGL 2. Everything runs locally.

**Walk animation update.** If the scenery moves while the legs stay still, download the ZIP again. The current version starts walking automatically unless your device requests reduced motion.

Try **Dry → Ridge** at 6% charge. SILEX gets back to the gate with about 5 Wh left. Switch to **8 Ah** at the same percentage and the battery runs out on the way home. Reset the charge to 100%, choose **After rain** and compare the two routes.

[![Mission 001 design render showing the two-litre tank, four-axis arm and short lance on SILEX](field.png)](https://github.com/metrox-eth/silex/raw/refs/heads/main/sim/SILEX-Farm.zip)

[David Booth](https://x.com/davidbooth/status/2139073227708321992) suggested adding SILEX to [his farm simulator](https://x.com/davidbooth/status/2137657350177903052). This example uses his grid spacing on a synthetic hill. All geometry and routes here are independent of the farm. The host can keep its map, weather, animals and pathfinding private.

## A first experiment

Both routes start with 2 L of water. They visit the same trough, run the wand for the final 16 m of the outbound leg and return to the gate. The longer route climbs less and uses a section of firm track.

| Synthetic run | Distance | Ascent | Go2 | Accessories | Outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| Dry ridge | 261.5 m | 20.6 m | 20.89 Wh | 2.72 Wh | Back in 6 min 31 s |
| Dry contour | 296.4 m | 4.8 m | 19.28 Wh | 2.60 Wh | Back in 6 min 13 s |
| Wet ridge | 37.2 m | 3.6 m | 3.00 Wh | 0.37 Wh | Stops before a 15.2° wet patch |
| Wet contour | 296.4 m | 4.8 m | 19.28 Wh | 2.60 Wh | Avoids the wet strip |

At each complete dry trip’s mean draw, the simulation projects **135 min over the ridge and 140 min around it** on the long-endurance pack. The standard battery gives 74 and 77 min respectively. Both use the same 108 Wh accessory pack.

**These are illustrative outputs.** The motor loads, wet-ground thresholds and water flow still need field measurements. The wet case changes only the exposed strip. A stopped run reports consumption up to the stop. Real endurance can be shorter due to heat, battery condition and foot slip.

## Use your own terrain

The route model has no runtime dependencies. Run from the repository root with Node.js 18 or newer.

```sh
node sim/example.mjs
node sim/example.mjs --standard
node --test sim/test.mjs
```

To try it in an existing JavaScript project, copy [silex.mjs](silex.mjs), [terrain.mjs](terrain.mjs), [silex.json](silex.json) and [silex.glb](silex.glb). The example below runs as an ES module from inside `sim/` on a web server. Other engines can use the same GLB, JSON and [equations](model.md).

```js
import { createSilex } from './silex.mjs';
import { field } from './terrain.mjs';

const profile = await (await fetch('./silex.json')).json();
const dog = createSilex(profile);

// A 16 × 8 m strip, with one elevation sample at each metre, including both edges.
const farm = field({
  cols: 17, rows: 9,
  heights: Float32Array.from({length: 17 * 9}, (_, i) => (i % 17) * 0.1),
  surfaces: ['track', 'pasture']
});
const trip = dog.run(farm.route([
  {x: 0, z: 4}, {x: 8, z: 4, spray: true, speedMps: 0.5},
  {x: 16, z: 4}, {x: 0, z: 4}
]), {go2Wh: profile.go2Wh * 0.8, waterL: 2});
console.log(trip.complete, trip.reason, trip.remaining, trip.endurance);
```

- Coordinates are local metres. Elevation is **Y**, columns follow **+X** and rows **+Z**. Set `x0`, `z0` to the first sample position. For pixel-centred elevation rasters, use the first pixel centre. Convert no-data sentinels to `NaN`.
- Supply row-major elevation vertices, then row-major surface cells aligned with the same origin. At the default 1 m spacing and 8 m pasture size, a 1,000 × 500 m field takes 1,001 × 501 heights and 125 × 63 surface values. The last row may be partial.
- Map cells to `track`, `pasture`, `wet`, `mud` or `blocked`. Update the surface array when the weather changes. No plant density is inferred from the elevations. Handle fences, gates and other obstacles in the host route planner.
- A point's optional speed and spray settings apply until the next point. Include the trip back explicitly. Each trace entry gives elapsed time at entry, distance, speed, signed grades, watts, remaining resources and the fraction completed. Interpolate `segment.from` to `segment.to` by `fraction` for the stop location.
- Already have grade and surface data? Use `dog.advance(state, segment)` directly. [Model and calibration notes](model.md) include the interface and assumptions.
- For the standard battery use `createSilex({ ...profile, ...profile.standardGo2 })`. To set a partial charge, multiply the selected robot's `begin().go2Wh` by the charge fraction.

## Attach the model

The GLB uses metres, **+X forward, +Y up, +Z right**. Put the root on the ground. The neutral pose spans approximately 0.93 × 0.32 m and reaches 0.70 m with the hose. The backpack carries the Mission 001 concept tank and the shortened NormaCore ElRobot with its lance. The arm stays in a fixed pose.

- `Walk` is a looping, in-place diagonal gait. Use the model's `SILEX` node extras, `strideM = 0.36` and `cycleS = 0.5`. For a moving root, set clip time to `(distanceM / strideM % 1) * cycleS`. Stop the clip to restore the standing pose.
- Align the body to the local slope. The demo shows the current patch underfoot with a separate plan view. It does not model individual footholds, joint forces or turning time.
- `Nozzle` marks the outlet. Its local `extras.direction` vector points down the spray axis. `Water` scales along local Y from the tank floor for a visual fill indicator. The geometry is simplified for rendering.
- Use the host’s own collision and navigation systems. SILEX uses [dimOS](https://github.com/dimensionalOS/dimos) on the real Go2. This offline example connects to no device.

## Rebuild the demo

```sh
cd sim/demo
npm ci
npm test
npm run build
```

Open the resulting `SILEX-Farm.html`. It embeds the GLB, profile, JavaScript, styles and licences. [Source](demo/) · [Calibration](model.md) · [Project notices](../NOTICE)

## Credits and terms

Dimensional supplied the Unitree Go2 Air. The animated asset adapts the [Unitree Go2 visuals and joint frames](https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_go2) with mesh reduction, coordinate conversion, materials and a walk cycle ([Unitree licence](../licenses/unitree.txt)). The [NormaCore ElRobot](https://github.com/norma-core/norma-core) visuals are simplified through J4 with a new tool ([Apache 2.0](../licenses/normacore.txt)). The demo embeds [Three.js](../licenses/three.txt).

Original code is [Apache 2.0](../LICENSE). The original SILEX hardware designs in the model are [CC BY-NC-SA 4.0](../LICENSE-HARDWARE). Original text and the Mission 001 reference render are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Laurent Genoud / Show Robotics. Retain the notices with redistributed copies.
