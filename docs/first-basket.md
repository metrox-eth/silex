# The first basket pickup

[Watch *Promotion* · 31 s, English audio](https://github.com/metrox-eth/silex/releases/download/v0.3.0-workshop.1/SILEX-V03-Promotion.mp4) · [Captions](../media/v0.3/SILEX-V03-Promotion.en.srt) · [Offline replay](../software/collection/) · [Hardware](../hardware/v0.3/)

**29 December 2026 · One supervised indoor trial.** The basket sat on the backpack. The Go2 approached, crouched and stayed down while the arm worked. The arm returned to the folded walking pose after release. The two wrappers were still on the floor.

| Holding the paper | Above the rim | Jaws opening | After release |
|---|---|---|---|
| ![Crumpled paper between the jaws, above the floor](../media/v0.3/lift.jpg) | ![Paper above the blue rim](../media/v0.3/rim.jpg) | ![Paper falling below the open jaws](../media/v0.3/release.jpg) | ![Empty gripper above the basket](../media/v0.3/open.jpg) |

The wrist camera caught the release at about 25.9 seconds in the edit. The bottom of the basket was outside its field of view. Laurent checked the landing in person. The English voice is narration added for the film.

## How we got there

**Moving the dog.** The Jetson connected to the Go2 hotspot. We used Dimensional’s Go2 WebRTC driver and holonomic pose follower from dimOS 0.0.14b1. SILEX supplied the target and fed odometry back to the follower. The trial used that task directly. The full navigation stack and autonomous route selection were outside this test.

**Finding the paper.** The D455f sits below the rotating arm base. When the Go2 lies down, that view changes. We reused MOSS’s RealSense Min-Z processing, FastSAM proposals and litter detector. After the last approach the paper extended below the frame. We checked the target visually and used five earlier depth observations to estimate the fold, assuming the paper had stayed still.

**Picking it up.** We kept the order of MOSS’s side transfer and taught the ElRobot new poses. Its seven arm joints and the stock parallel gripper have different geometry from the rover’s setup. The gripper stayed closed as the arm swung out to the left. The jaws opened only after clearing the rim.

## What the logs show

| Observation | Result | How to read it |
|---|---|---|
| Approach | 96.89 mm forward, 58.44 mm left, −0.04° yaw | Go2 odometry between two crouched poses, relative to the starting heading. |
| Carry | 548 measurements over 15.981 s, all at 1,564 jaw ticks | The closing calibration suggests a gap of about 4.7 mm. Encoder counts alone cannot confirm a grip. |
| Release | Jaw reading rose from 1,564 to 2,794 ticks | The wrist view shows the paper falling. |
| Return to `WALK` | Largest error across eight servos was 11 ticks | All eight status bytes were zero at the final readback. |

## Why the edit has two cuts in the transfer

An earlier attempt stopped on a shoulder overload. We recovered, folded the arm and revised the approach before trying again. On the successful attempt the shoulder progress check paused the arm twice, once after pickup and once during the side sweep. At each pause we checked the hold and resumed from measured joint positions. We saw no further overload alarm during this pickup.

The [recordings](../software/collection/data/) keep those three segments separate. The next test is to repeat the entire pickup without a software restart, then try other objects and positions. We have yet to establish a success rate, outdoor performance or autonomous collection.

## Reproduce the run offline

[Replay the measured events](../software/collection/) with Python or [rebuild the arm trajectory](../software/jetson/planning/) with the NormaCore solver. The [Jetson guide](../software/jetson/) covers the controller, cameras and audio.

The workshop replay reproduced the four saved motion plans and all six perception outputs from the original capture. The repository includes the planner inputs and expected plans. The raw camera frames stay private. The transfer in this run uses the blue MOSS basket. Measure the rim of the lower white basket before planning a new drop.

[Back to SILEX](../README.md)
