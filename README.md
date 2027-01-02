# SILEX

I pick up litter on my walks. I built [MOSS](https://github.com/metrox-eth/moss), a tracked rover, to help me. SILEX is my attempt to do the same thing with a Unitree Go2 Air and a 3D-printed backpack.

**[Watch the first basket pickup with sound · 31 seconds](https://github.com/metrox-eth/silex/releases/download/v0.3.0-workshop.1/SILEX-V03-Promotion.mp4)** · [English captions](media/v0.3/SILEX-V03-Promotion.en.srt) · [Workshop release](https://github.com/metrox-eth/silex/releases/tag/v0.3.0-workshop.1)

<p><a href="https://github.com/metrox-eth/silex/releases/download/v0.3.0-workshop.1/SILEX-V03-Promotion.mp4"><img src="media/v0.3/silex.jpg" width="61%" alt="SILEX with the backpack basket, facing crumpled paper and two wrappers"></a> <a href="docs/first-basket.md"><img src="media/v0.3/first-basket.webp" width="36.6%" alt="Edited clip of the pickup, side transfer and release over the basket"></a></p>

## Farm simulation

Can SILEX make it over the ridge and back with two litres of water? [Try the offline demo or import the animated robot](sim/). The example compares two routes on synthetic pasture and tracks both batteries. The power and terrain parameters still need field measurements.

## Software

[Jetson setup and controls](software/jetson/) · [Rebuild the grasp plan](software/jetson/planning/) · [Replay the measurements with Python](software/collection/)

The Jetson runs the Fantech listener, dimOS Go2 connection, ElRobot arm control, cameras, perception and speech. The workshop computer calculated the arm path. The repository includes the code for both sides and an offline example from the first basket pickup.

## V0.4 · Print files

[Download the V0.4 upgrade](https://github.com/metrox-eth/silex/releases/download/v0.4.0-workshop.2/SILEX-V04.zip) · [Print and assemble](hardware/v0.4/) · [3D model](hardware/v0.4/SILEX-V04-Fit.glb)

The deck follows the saddle with no side tabs. One removable white basket sits above the backpack. The revised cover screws into four rounded blocks and leaves the USB ports clear. The front bridge has a cable exit on each side.

[![SILEX V0.4 with the white top basket shown above its seat](hardware/v0.4/top-basket.png)](hardware/v0.4/)

## V0.3 · First paper in the basket

On 29 December 2026, SILEX stepped diagonally towards a crumpled piece of paper, lay down and picked it up. The arm carried the paper around the left side of the dog, cleared the rim and let go. I checked the basket. The paper was inside.

This was one supervised workshop run. We resumed the arm twice in software while it held the paper. The film cuts out those pauses. [See the wrist camera frames and the test notes](docs/first-basket.md) or [replay the measurements offline](software/collection/).

| What came from MOSS | What changed on SILEX |
|---|---|
| Litter detection, close-range depth processing and the order of movements for a side drop. | The camera moves when the dog crouches. The arm has seven joints and a stock parallel gripper. We taught new poses and calibrated the jaws again. |
| A Jetson Orin Nano Super shared between the two robots. | The Jetson talks directly to the Go2 over its hotspot. Dimensional’s [dimOS](https://github.com/dimensionalOS/dimos) provides the Go2 driver and the holonomic pose follower. |

## Building SILEX

The arm sits above the front sensors, ahead of the shoulders, so it can reach the floor. Shaped pads and straps secure the backpack. No screws go into the Go2. A separate six-cell battery powers the add-ons.

| I want to… | Start here |
|---|---|
| Print a camera mount | [RealSense D455f bracket](hardware/v0.3/depth/) · [ElRobot wrist camera mount](hardware/v0.3/wrist/) |
| Inspect the robot in the film | [V0.3 hardware](hardware/v0.3/) · [US cost estimate](docs/v0.3-cost.md) · [Test record](docs/validation.md) |
| Understand the original saddle | [Show Robotics build guide](https://www.showrobotics.ai/silex/build/) · [3D assembly](https://www.showrobotics.ai/silex/build/#model) · [Fasteners](BOM.md) · [Assembly](Assembly.md) |
| See the separate 3S2P pack | [Build record](hardware/power/) · [Wiring PDF](hardware/power/silex-3s2p-changfa.pdf) · [Interactive view](https://www.showrobotics.ai/silex/build/pack.html) |
| Use an iPhone with a mainland-China Go2 Air | [Go2 Direct setup](Software.md) · [Scriptable source](software/go2-direct/) |

## Partners and friends

Thank you to **[Dimensional](https://x.com/dimensionalos)** for the Go2 Air and **[NormaCore](https://x.com/norma_core_dev)** for the ElRobot arms.

We share a workshop and a community with MOSS. Thanks to OpenAI (Codex Physical Builds), [Dimensional](https://x.com/dimensionalos) (dimOS), [NormaCore](https://x.com/norma_core_dev), [Tnkr](https://x.com/tnkrdotai), [Dirac Robotics](https://x.com/diracrobotics), [microduck-lab](https://github.com/jonathanhawkins/microduck-lab) and [Snapmaker](https://www.snapmaker.com/).

## Supporters

Thank you to [Richard Burton](https://x.com/Ricburton) and [Ben Syne](https://x.com/BenSyne) for supporting MOSS and keeping the workshop going. [GitHub Sponsors](https://github.com/sponsors/metrox-eth) · [Discord](https://discord.com/invite/x2MeNmgveT) · [@metrox_eth](https://x.com/metrox_eth)

## Safety and licensing

This is an independent prototype. Check the [validation record](docs/validation.md) before fitting or powering anything. All electrical and motion tests remain the builder's responsibility.

Original code is under [Apache 2.0](LICENSE). SILEX hardware is shared under [CC BY-NC-SA 4.0](LICENSE-HARDWARE) for noncommercial use with attribution and share-alike. Original documentation and media are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party material keeps its own terms. See [NOTICE](NOTICE).
