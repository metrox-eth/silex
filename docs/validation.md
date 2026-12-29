# SILEX validation record

## V0.3 · 29 December 2026

[First basket test](first-basket.md) · [Changes to the build](../hardware/v0.3/) · [Replay the recorded measurements](../software/collection/)

| System | Observed on this build | Still open |
|---|---|---|
| Backpack | The Go2 stood, moved and crouched with the strapped backpack. The builder could remove the factory battery with the straps routed beside the underside protrusions. | Fatigue, loads, weather exposure and fit on other shells. |
| Cover | The new clips failed. The builder fitted three screws, removed a block that obstructed USB and widened cable exits. | The [V0.4 cover and bridge](../hardware/v0.4/) incorporate the workshop changes. Physical fit of this revision is pending. |
| Cameras | D455f RGB, depth and both infrared streams ran at about 30 fps alongside the 1080p wrist camera. The recorded wrist view includes both jaws. | Confirm the new views after any change to the gripper or mount. Parts of close objects can fall below the front frame. |
| Audio | The onboard I²S amplifier and speaker played intelligible speech and music after a broken wire was replaced. | The film uses a new narration track. The onboard voice is a separate setting. |
| Locomotion | The Jetson used the dimOS holonomic task and Go2 driver directly on the robot hotspot. The diagonal approach measured 96.89 mm forward and 58.44 mm left from crouch to crouch. | Repeated approaches and independent ground truth. The telemetry cannot resolve the individual footfalls. |
| Arm and gripper | An earlier attempt stopped on a shoulder overload. A later supervised attempt put paper in the basket and returned to WALK with two software resumes. | Uninterrupted runs, repeatability and other types of litter. |
| Auxiliary power | A separate six-cell 3S2P pack with internal BMS powered the build. | Protection, thermal limits, energy delivered and runtime remain unverified. |

## WIP 02 · 26 December 2026

These checks describe the [original plate set](../3DPrinting.md). The following table records what was known at that point. The V0.3 changes above supersede it for the assembled prototype.

| Item | Evidence so far | Still needed |
|---|---|---|
| Saddle | Two raised areas removed from the right pad. Left pad unchanged. | Check full-length bearing on the actual Go2 Air, beyond the two section gauges. |
| Battery access | The reference model left 6.68 mm to the webbing in a 120 × 80 mm swept opening and 3.37 mm in a larger 140 × 86 mm opening. | Check both catches, removal and locking with the actual buckle and rear offset. |
| Printed parts | Closed solids, positive volumes, STL geometry compared with the slicer meshes. The seven main projects and optional replacement sliced in Bambu Studio. | Print, remove supports and check dimensions on the real parts. |
| Cover | The screw columns broke on three prints despite the thicker walls. | Test the replacement retention system on a small sample before printing a full lid. |
| Front mount | Printed with the ElRobot mounting face down. The curved recess faces up. The new slice matches the workshop job at 239 layers and 107.67 g. | Check base contact, nut access, field of view, load and usable reach. |
| Harness | 6 mm illustrative route checked in CAD without plugs. | Validate plug access, isolation, strain relief and fan clearance. |
| Power | One wrapped auxiliary pack photographed. | Record dimensions, cell model, protection, charge system, branch voltages, temperature, energy and runtime. |
| Go2 Direct | The original workshop app was used on a mainland-China Go2 Air. Public device selection and startup were exercised with simulated data in WebKit. | Repeat pairing and view-only checks on an actual iPhone and robot with the public build. |

### Slicer log

Bambu Studio 02.09.02.65 returned success with an empty plate warning field. The H2S G-code analyser also logged an invalid T command for `T65535` in the stock end-of-print filament sequence. The machine profile is unchanged. Check the slice preview and the installed machine profile before printing. No executable G-code is distributed. Time and material are slicer estimates and can vary on a fresh slice.

## Share a useful report

Copy these fields into a [GitHub issue](https://github.com/metrox-eth/silex/issues). Remove serials, network names, QR codes, account data and access keys from any images.

- Robot variant, shell differences and firmware
- Release, plate, part ID, printer, nozzle, material and scaling
- Contact location, gap in millimetres and whether the part rocks before tensioning
- Fastener length, head profile, insert model, engagement and protrusion
- Strap path and measured clearance during stock battery removal
- Photo taken square to the issue with a scale, and any change you tested

Please report static observations first. Avoid powering or loading a questionable assembly.
