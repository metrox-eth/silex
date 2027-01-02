# Route and battery model

This is a route cost model for comparing candidate paths. It assumes the robot follows the path. It has no actuator commands and makes no claim that the physical robot can traverse a particular slope.

## One segment at a time

```js
const start = dog.begin({waterL: 2});
const leg = dog.advance(start, {
  runM: 8, riseM: 0.8, crossDeg: -4, surface: 'pasture', speedMps: 0.6, spray: false
});
if (!leg.reason) {
  const pause = dog.advance(leg.remaining, {waitS: 15});
  console.log(pause.remaining);
}
```

Use either positive horizontal `runM` or positive stationary `waitS`. Rise is signed in metres. Positive cross slope means the ground rises to the right. `speedMps` caps the along-ground speed. A missing speed uses the surface speed adjusted for slope. The model treats waiting as standing. The step returns a fresh state and leaves the input unchanged.

For raster input, the adapter cuts each leg at every elevation-grid edge. It uses the bilinear gradient at each subsegment midpoint. Projecting it along the travel direction gives the rise, and projecting it to the right gives the cross grade. This integrates rise across each bilinear patch exactly. Slope limits apply at the midpoint, so sub-grid obstacles and slope peaks can be missed. The host can supply finer segments.

## Calculation

For horizontal run **r**, rise **h** and signed cross angle **c**, define the ground length **d** and gradient magnitude as follows. Trigonometric functions here operate on radians. The public interface uses degrees.

```text
d         = hypot(r, h)
pitch     = atan(h / r)
slope     = atan(hypot(h / r, tan(c)))
load      = max(slope / maxSlope, abs(c) / maxCross)
speed     = min(requestedSpeed, surfaceSpeed × (1 − 0.60 × load²))
seconds   = d / speed
walk      = d × walkingCost × surfaceCost × (1 + crossCost × tan(c)²)
climb     = max(0, h) / climbEfficiency
braking   = max(0, −h) × descentCost
go2WhUsed = (standingW × seconds + meanMassKg × 9.80665 × (walk + climb + braking)) / 3600
auxWhUsed = accessoriesW × seconds / 3600
```

A blocked cell, point off the map, missing elevation or exceeded angle stops the trace before that segment. Unknown surface names raise an error. `reason` is `null`, `blocked`, `slope`, `cross-slope`, `go2`, `aux` or `water`. Reaching a limit exactly at the end of the requested job counts as completion.

While spraying water the flow is fixed. Water used equals `flowLMin × seconds / 60`. Slower travel deposits more per metre. Mean mass is the robot plus dry equipment plus the mean of the starting and ending water load at 1 kg/L. This keeps results consistent when a segment is subdivided. During a partial segment, the module integrates to the earliest empty resource. Bisection accounts for the changing water mass when the drive battery runs out.

On a completed job, `endurance.seconds` projects the time from the starting charge at each pack's mean load. The first depleted battery sets the result. This assumes repeated work at the same mean load, with water replenished. A stopped or empty trace has no endurance forecast. No energy is recovered downhill.

## What moves in the demo

The [sample routes](paddock.mjs) round the intermediate corners and include a semicircle near the trough. The centre of the robot follows that trace. The curve has a radius of 0.8 m and a requested speed of 0.55 m/s. Its length, gradient and travel time count towards energy. There is no extra term for yaw torque. Water flow stops before the turn.

The replay estimates the body orientation from nearby heights and the direction of travel. Each foot targets the ground at the middle of its next stance. The leg solver uses the joint offsets from the GLB and keeps that target fixed during contact. Swing height and body motion are artistic approximations. The leg poses do not feed back into battery estimates.

The preview uses a generated 144 × 80 m elevation grid with 1 m intervals and 8 × 8 m surface cells. The map, 3D view and energy model share one simulated clock. Fences, trees, the gate and the trough are scenery. The rain switch changes the centre strip, leaving the contour track usable.

## Evidence and assumptions

| Input | Default | Basis |
| --- | ---: | --- |
| Go2 including battery | 15 kg | [Unitree](https://www.unitree.com/go2/) lists about 15 kg with either configuration. Hold mass fixed for comparison until the actual assembly is weighed. |
| Go2 long endurance, BT2-06 (default) | 432 Wh | 15 Ah × 28.8 V. [Unitree Go2 battery manual, p. 3](https://static.generation-robots.com/media/Go2-Battery-and-Charger.pdf#page=3). |
| Go2 standard, BT2-05 (option) | 236.8 Wh | 8 Ah × 29.6 V. [Unitree battery specification](https://www.unitree.com/go2/battery/). |
| SILEX accessory pack | 108 Wh | Assumes six 5 Ah cells at 3.6 V in [the independent 3S2P build](../hardware/power/). Usable energy is unmeasured. |
| Dry backpack including empty tank, arm, lance and electronics | 4.5 kg | Scenario assumption pending a scale reading. |
| Water | 0–2 L | Mission 001 design target. The earlier garden test used a different tank. |
| Standing and accessories | 75 W and 25 W | Example loads. The rechargeable wand has a separate battery outside this model. |
| Flow | 0.30 L/min | Example water flow, to be measured. |

The charge slider scales the selected drive battery's rated energy linearly. At 6%, the long-endurance pack starts with 25.92 Wh and the standard pack with 14.208 Wh. The auxiliary pack starts full in both cases. This setting is specific to the simulator.

All walking, braking, efficiency, speed and terrain coefficients in [the profile](silex.json) are editable hypotheses. Even the firm-track angle is an illustrative upper bound based on the [published Go2 Air climb figure](https://www.unitree.com/go2/). There is no measured loaded slope rating here. Rain changes the cell class in the example. Soil, weather and traction are not physically simulated.

## Replace the estimates

1. Weigh the empty assembly, then the same configuration with a known volume of water. Measure water discharged over a timed pass. Record speed separately.
2. Log timestamp, position, elevation and each pack's voltage and discharge current separately. Integrate watt-hours as the sum of average watts between samples times elapsed seconds divided by 3,600. The existing [Jetson telemetry](../software/jetson/control/telemetry.py) reports Go2 state of charge. It does not measure auxiliary pack energy.
3. Estimate standing and accessory loads from stationary intervals. For a level, firm, straight run with the pump off, use `(3600 × driveWh − standingW × seconds) / (kg × 9.80665 × metres)` as the initial walking cost.
4. Compare paired uphill and downhill runs with similar loads, then repeats on different surfaces. Fit surface multipliers only where you have data. Keep another route for comparison. Record interruptions and motor temperatures since overheating can end a run before either pack is empty.

Use reduced starting Wh in `begin()` for partial charges or an energy reserve. No automatic reserve is deducted.
