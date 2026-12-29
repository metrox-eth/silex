# SILEX on the Jetson

This is the workshop software from the [first basket pickup](../../docs/first-basket.md). The Fantech receiver, serial adapter, D455f, wrist camera and I²S amplifier connect to the Jetson. The Go2 provides its own hotspot. Manual operation runs on the Jetson after the listener starts. The workshop computer ran the offline arm solver.

**Start without a robot.** The [portable replay](../collection/) uses only Python. From the repository root run `python3 software/collection/replay.py`. For the actual control and perception code use this folder. The [planning example](planning/) reconstructs the approach, transfer and two resumes from recorded geometry.

| Task | Implementation |
|---|---|
| Gamepad and Go2 | [Input](control/pad.py), [session](control/silex.py), [dimOS WebRTC driver integration](control/base.py) and [telemetry](control/telemetry.py) |
| ElRobot | [Feetech bus and WALK](control/arm.py), [taught references](control/references.json), [stock jaw calibration](collection/jaw/calibration.json), [trajectories](collection/positioning/arm_visit.py) |
| Navigation | [dimOS holonomic pose follower](collection/navigation/follow.py), [LiDAR corridor](collection/navigation/approach_nav.py) and [attended diagonal approach](collection/navigation/stance.py) |
| Perception | [RealSense Min-Z and wrist capture](collection/minz.py), [FastSAM proposals](collection/segments.py), [dimOS litter detection](collection/detect.py) and [five-view fold selection](collection/positioning/ridge.py) |
| Pickup | [Wrist alignment](collection/positioning/wrist_alignment.py), [grasp](collection/navigation/paper_pick.py), [side transfer](collection/navigation/place6.py), [release and return](collection/navigation/over6.py) |
| Speech | [Onboard voice](audio/SILEX-online.wav), [levelling](audio/line_clear.py), [I²S routing](audio/front.py) and [PCM writer](audio/level395.c) |

## Environment

The test system used a Jetson Orin Nano Super, Ubuntu 22.04, L4T 36.4.3, Python 3.12.14, dimOS 0.0.14b1 and the Feetech servo SDK. Use a separate environment on a new installation. If you have a working dimOS Jetson environment, select it with `SILEX_PYTHON`. No reflash is needed by this code.

```bash
cd software/jetson
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

[requirements.txt](requirements.txt) records the application packages. The board image also needs matching PyTorch and torchvision builds, a working `pyrealsense2` binding, the RealSense Enhanced Depth SDK for new Min-Z captures, and Linux device access. Our main interpreter used torch 2.13.0+cpu, torchvision 0.28.0+cpu and pyrealsense2 2.56.5. TensorRT ran in a separate interpreter. The host tools are Bash, a C compiler with Linux sound headers, Make, SoX, ALSA utilities, NetworkManager, iproute2, ping and fuser.

```bash
make -C audio
bash test.sh
bash run.sh simulate
bash run.sh voice-wav
```

These tests use fake devices, the installed dimOS simulation, the example trajectory and a WAV file. They do not send movement commands, change Wi-Fi or play sound. The WAV goes to `SILEX-preview.wav` in the working directory.

## Cameras and models

Run `python models.py --fetch` to download the two reference checkpoints into the paths below. Without that flag the script only verifies files. The source links and SHA-256 digests are in [models.py](models.py). The Jetson used [MOSS’s detector](https://github.com/metrox-eth/moss/blob/main/docs/litter.md) and [FastSAM-s](https://github.com/ultralytics/assets/releases/tag/v8.3.0). Checkpoints, SDKs, TensorRT engines and raw camera recordings are external.

| Setting | Default or expected value |
|---|---|
| `MOSS_DEPTH_LAB` | `~/moss-phase2-lab/20261129`. The FastSAM checkpoint goes in `models/FastSAM-s.pt` below this path. The included [perception code](perception/) runs without a MOSS checkout. |
| `SILEX_LITTER_WEIGHTS` | `~/.local/state/moss/models/litter.pt` |
| `MOSS_DEPTH_PREFIX` | Enhanced Depth 1.0.45 installation prefix containing `python/rs_depth` and `lib/librs_depth_range.so`. Defaults to `vendor/extracted/opt/librealsense2-enhanced-depth` under the lab directory. |
| `SILEX_SEGMENTER` | `trt` for the workshop engine. Set `torch` to use the PyTorch checkpoint directly if you have no matching engine. |
| `SILEX_TRT_PYTHON`, `SILEX_TRT_PACKAGES` | Worker interpreter and TensorRT bindings. See [the worker launcher](perception/fastsam_gpu.py) and its CUDA 12 library search path. |
| `SILEX_ENGINE_SHA256` | Digest of your own trusted `models/FastSAM-s-384x640-fp16.engine`. The default identifies the workshop build. The [worker](perception/fastsam_worker.py) defines the exact input and output tensors. |
| `SILEX_WRIST_ID` | Filename pattern under `/dev/v4l/by-id`, default `*Sonix*index0`. |

`bash run.sh survey` creates a new stationary capture in `~/.local/state/silex/scans`. Override with `SILEX_RUNS`. It saves the native depth, Min-Z depth, five paired exposures and wrist view, then runs the perception stages. `bash run.sh analyze DIR` reruns analysis on a copy of a recording with `camera.json`, `pairs/`, `native/` and `minz/`. It writes results into that copy. Neither command drives the robot.

## Manual control

Use a paired Go2 and your own local credentials. Provision a NetworkManager profile named `SILEX-Go2`, or set `SILEX_WIFI_PROFILE`. Set `SILEX_WIFI_DEVICE` to the Jetson Wi-Fi interface (workshop default `wlP1p1s0`). The driver expects the Go2 access point at `192.168.12.1`. The existing local key belongs in `~/.config/silex/go2.key`, owned by the operator with mode 600. This package does not register robots or distribute pairing data. The control process uses noninteractive `sudo nmcli` for profile changes. A Wi-Fi switch can interrupt an SSH session.

The Fantech receiver defaults to `/dev/input/js0` (`SILEX_PAD`). `SILEX_SERVO_ID` selects one Waveshare adapter under `/dev/serial/by-id`. Check the device names and the [bus implementation](control/arm.py) for your board. The listener and collection experiments each need exclusive use of the bus.

**Before motion**, compare the servo IDs, joint directions, limits, gripper and recorded references with your own build. The stored WALK return starts from a particular supported elbow state. It is not a universal homing procedure. Keep an independent stop available. The arm has a separate supply from the dog.

- `bash run.sh check` inspects the connected hardware. `bash run.sh status` shows recorded events.
- `bash run.sh listen` starts the foreground listener. It waits for input. Start it locally on the Jetson or in a session that survives the Wi-Fi change.

| Control | Action |
|---|---|
| Y | Request the taught WALK return from the supported starting posture. |
| Start / Select | Connect to the Go2 / return to the previous Wi-Fi profile. |
| R1 with D-pad up / down | Stand / lie down. |
| R1 with right stick | Translate. The left stick steers while moving. |
| R1 with left stick at rest, LT / RT | Adjust posture and roll. |
| B | Request a stop or hold through software. |

X and A remain unused in this walking build. After a silent receiver or a stop, recenter the controls. Confirm the measured arm pose before driving. The demo used scripted alignment and a supervised grasp, not a single controller button.

## Audio

The onboard line says “Silex online, standing by.” The film narration was recorded separately. `bash run.sh voice` uses the Jetson APE card, ADMAIF13 and I²S2 with a MAX98357A. The [mixer context](audio/front.py) checks the workshop routing and restores it afterwards. It expects the pinmux already configured and read access to the corresponding debug status through `sudo -n`. Use `voice-wav` to check the waveform without the hardware.

## Scope and licensing

This release preserves a supervised research run. The folded paper was selected visually when part of it fell outside the front image. We paused twice and recomputed the remaining motion. The [planning guide](planning/) explains what must change for a new scene. The basket in the V0.3 film differs from the white V0.4 basket.

Original code is [Apache 2.0](../../LICENSE). The MOSS routines in `perception/` were extracted from our workshop checkout for this project. The [hardware terms](../../LICENSE-HARDWARE) apply to the mechanical designs. External libraries, weights, models and SDKs retain their own terms.
