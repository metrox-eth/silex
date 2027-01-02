# SILEX on the farm

[**Download the animated robot (.glb)**](https://github.com/metrox-eth/silex/raw/refs/heads/main/sim/silex.glb) · [**Run the offline demo (.zip)**](https://github.com/metrox-eth/silex/raw/refs/heads/main/sim/SILEX-Farm.zip) · [Parameters](silex.json) · [Code example](example.mjs)

[![SILEX climbing, spraying water and turning back in the Mission 001 simulator](walk.webp)](https://github.com/metrox-eth/silex/raw/refs/heads/main/sim/SILEX-Farm.zip)

Can SILEX get over a ridge and back on one charge? With two litres of water, **the longer route uses about 7% less drive energy** on this synthetic hill. Try changing the pack, route or ground conditions.

Unzip and open `SILEX-Farm.html` in a WebGL 2 browser. No server or sign-in needed. SILEX starts walking automatically unless the device requests reduced motion. For the terrain-aware gait and moving lance, replace earlier downloads with the latest ZIP.

- **Climb**, **Water pass**, **U-turn** and **Return** jump directly to the action at normal speed. Unreachable scenes are disabled. Set the starting water to zero for a dry run.
- Switch between **Side**, **Follow** and **Aerial**. Drag to orbit, scroll to zoom and double-click to reset. Press **1×** to cycle through 8× and 32× in the wide view. The timeline also works while paused. The map shows charge and water at the current position. The bottom row forecasts the whole trip.
- Try **Dry → Ridge** at 6% charge. The default Unitree **15 Ah long-endurance pack** (BT2-06, 432 Wh) gets back with about 4.8 Wh left. Pick **8 Ah** at the same percentage and the battery runs out on the way home. Reset to 100%, then try **After rain** on both routes.

[David Booth](https://x.com/davidbooth/status/2139073227708321992) suggested adding SILEX to [his farm simulator](https://x.com/davidbooth/status/2137657350177903052). This example uses his grid spacing on a synthetic hill. All geometry and routes here are independent of the farm. The host can keep its map, weather, animals and pathfinding private.

## A first experiment

Both routes start with 2 L of water. They visit the same trough, run the wand for the final 16 m of the outbound leg and return to the gate. The longer route climbs less and uses a section of firm track. Each round trip includes a 0.8 m radius U-turn near the trough.

| Synthetic run | Distance | Ascent | Go2 | Accessories | Outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| Dry ridge | 264.1 m | 20.6 m | 21.08 Wh | 2.75 Wh | Back in 6 min 36 s |
| Dry contour | 300.8 m | 4.7 m | 19.59 Wh | 2.65 Wh | Back in 6 min 21 s |
| Wet ridge | 37.2 m | 3.6 m | 3.00 Wh | 0.37 Wh | Stops before a 15.2° wet patch |
| Wet contour | 300.8 m | 4.7 m | 19.59 Wh | 2.65 Wh | Avoids the wet strip |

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

The GLB uses metres, **+X forward, +Y up, +Z right**. Put the root on the ground. The neutral pose spans approximately 0.93 × 0.32 m and reaches 0.70 m with the hose. The backpack carries the [Mission 001 tank, shortened NormaCore ElRobot and lance](field.png).

- `Walk` is a looping, in-place diagonal gait. Use the model's `SILEX` node extras, `strideM = 0.36` and `cycleS = 0.5`. For a moving root, set clip time to `(distanceM / strideM % 1) * cycleS`. Stop the clip to restore the standing pose.
- With Three.js, [bindSilex](demo/rig.mjs) finds the robot by metadata even if the loader renames the scene. Call `rig.pose(metres, litres, standing)` on a loaded model for the flat-ground clip.
- The [3D replay](demo/motion.mjs) uses terrain-aware inverse kinematics. It samples the same trace as the map, holds each diagonal pair in world space during stance and lifts the other feet through a 46 mm arc. The stride adjusts slightly to finish on four feet, even on an interrupted route.
- For a moving lance, rotate `ShoulderYaw` and `WristPitch` around their local `extras.axis` vectors. The demo drives these pivots during the water pass. The GLB alone contains only the leg and body clip.
- `Nozzle` marks the outlet and its local `extras.direction` points along the spray axis. `Water` scales along local Y from the tank floor. These are visual cues. The model does not compute spray deposition, joint torque or ground reaction forces.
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

Original code is [Apache 2.0](../LICENSE). The original SILEX hardware designs in the model are [CC BY-NC-SA 4.0](../LICENSE-HARDWARE). Original text, the preview animation and the Mission 001 reference render are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Laurent Genoud / Show Robotics. Retain the notices with redistributed copies.
