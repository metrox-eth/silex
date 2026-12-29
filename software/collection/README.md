# SILEX V0.3 collection replay

Reproduce the measurements behind [the first basket pickup](../../docs/first-basket.md). Run these commands from the repository root with Python 3.9 or later. The replay uses the standard library and local files. It opens no network, camera or servo connection.

```sh
python3 software/collection/replay.py
python3 -m unittest discover -s software/collection -v
```

For the code that ran on the robot, see the [Jetson software](../jetson/) and the [offline geometry solver](../jetson/planning/).

## What to expect

The replay rotates the odometry change into the starting body frame, reports the three jaw traces and checks the final error against the taught `WALK` pose. Look for 96.89 mm forward, 58.44 mm left and a steady reading of 1,564 ticks during the carry. The landing is a human observation recorded separately.

| Data | Contents |
|---|---|
| [trial.json](data/trial.json) | Initial and final crouched poses in metres and radians, signed errors relative to WALK in encoder ticks, final status, software resumes and the landing report. |
| [basket.csv](data/basket.csv) | 2,394 samples. Time starts again for each segment. The gripper is axis 8, the shoulder is axis 2. Duty is a raw reading, not a force measurement. |
| [shoulder.csv](data/shoulder.csv) · [expected.json](data/expected.json) | Ten separate regression recordings with time in seconds, shoulder position, commanded position in encoder ticks and duty. Three should trigger a stop in the replay. |

## The shoulder check

We saw a false stop when the elbow was moving and the shoulder target was fixed. [phase_progress.py](phase_progress.py) distinguishes a commanded lift from a stationary target. It uses the [shoulder progress check](j2_progress.py) and a separate sustained-load check. The final revision was used on the last segment. The regression traces include earlier attempts and empty sweeps. A matching replay only shows how this revision responds to recorded inputs.

The physical run used dimOS for the Go2 connection and pose follower, MOSS perception and transfer sequencing, and a SILEX-specific arm trajectory. This folder contains the offline checks and selected measurements. It omits the machine-specific motion scripts, full joint targets, private connection profiles and trained model files. Go2 Direct on iPhone is a separate project in [this repository](../go2-direct/).
