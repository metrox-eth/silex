# SILEX

A 3D-printed backpack for the Unitree Go2 Air, designed to help pick up litter on our walks.

**[Build guide](https://www.showrobotics.ai/silex/build/) · [3D assembly](https://www.showrobotics.ai/silex/build/#model) · [BOM](BOM.md) · [Print files](3DPrinting.md) · [Battery](hardware/power/) · [Go2 Direct for iPhone](Software.md)**

> [!WARNING]
> **Printing is in progress. The revised parts have not been verified on the robot.** Start with [plate 00](hardware/mechanical/3mf/WIP-00-P1S-White-Fit-checks.3mf) and check the fit before printing the full set. Hold plate 06. The screw columns broke on three cover prints. A new retention design is under review.

![SILEX design rendering showing the low forward arm on a Go2 Air](media/silex.jpg)

*CAD view of the intended assembly. The first walk was with the bare Go2.*

I pick up litter by hand when I walk. With [MOSS](https://github.com/metrox-eth/moss), I built a tracked rover to help. With SILEX, I want to find out whether a robot dog can do the same job.

Dimensional gave me a Go2 Air. NormaCore gave me a set of ElRobot arms. The first idea put the arm too high to reach the ground, so I moved the base forward, above the front sensors and ahead of the shoulders. Two shaped pads and textile straps hold the backpack without drilling the robot.

## Where we are

| Built or tried | Still to verify |
|---|---|
| Paired a mainland-China Go2 Air and drove it from an iPhone with the workshop version of Go2 Direct. | The public version matches the serial suffix of your paired robot. Only simulated account data has been tested. |
| Built and wrapped a separate six-cell battery with its BMS inside. | Verify protection, electrical loads, heat, capacity and runtime. |
| Revised the printed saddle, removed two bumps from the right pad and reinforced the lid columns. | Check the real shell, stock battery access, cable clearances and structural loads. |
| Modelled the low arm position, Jetson and servo adapter. | Mount the hardware, bring up dimOS and test ground reach. No autonomous pickup has been demonstrated on SILEX. |

## Build with us

1. [Download the WIP package](https://github.com/metrox-eth/silex/releases/download/v0.1.0-wip.2/SILEX-WIP-02.zip) or [browse the STL and Bambu Studio files](hardware/mechanical/). The six test pieces come first. Plates 01–06 contain ten installed parts, without collection bins.
2. [Check the parts and fasteners](BOM.md) and [try an unpowered assembly](Assembly.md). On [plate 04](3DPrinting.md#plate-04--arm-mount), put the flat ElRobot mounting face on the bed. The curved recess faces up.
3. [Inspect the pack in 3D](https://www.showrobotics.ai/silex/build/pack.html) or [open the wiring PDF](hardware/power/silex-3s2p-changfa.pdf). SILEX uses **3S2P**, with six 21700 cells. The larger MOSS battery has a different layout.
4. [Set up a mainland-China Go2 Air](Software.md) and [review the Scriptable app](software/go2-direct/). You can use the phone guide independently of the backpack.
5. [Send a fit report](docs/validation.md). A measured gap and a photo with a ruler are particularly useful.

![Jetson, auxiliary battery, Waveshare adapter and the servo bus path in CAD](media/routing.jpg)

The deck carries a Jetson Orin Nano Super Developer Kit, a Waveshare Bus Servo Adapter (A) and a separate wrapped pack. The green line shows the proposed bus route. The robot keeps its factory power system.

## Partners and friends

Thank you to **[Dimensional](https://x.com/dimensionalos)** for the Go2 Air and **[NormaCore](https://x.com/norma_core_dev)** for the ElRobot arms.

We share a workshop and a community with MOSS. Thanks to OpenAI (Codex Physical Builds), [Dimensional](https://x.com/dimensionalos) (dimOS), [NormaCore](https://x.com/norma_core_dev), [Tnkr](https://x.com/tnkrdotai), [Dirac Robotics](https://x.com/diracrobotics), [microduck-lab](https://github.com/jonathanhawkins/microduck-lab) and [Snapmaker](https://www.snapmaker.com/).

## Supporters

Thank you to [Richard Burton](https://x.com/Ricburton) and [Ben Syne](https://x.com/BenSyne) for supporting MOSS and keeping the workshop going. [GitHub Sponsors](https://github.com/sponsors/metrox-eth) · [Discord](https://discord.com/invite/x2MeNmgveT) · [@metrox_eth](https://x.com/metrox_eth)

## Safety and licensing

This is an independent prototype. Check the [validation record](docs/validation.md) before fitting or powering anything. All electrical and motion tests remain the builder's responsibility.

Original code is under [Apache 2.0](LICENSE). SILEX hardware is shared under [CC BY-NC-SA 4.0](LICENSE-HARDWARE) for noncommercial use with attribution and share-alike. Original documentation and media are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party material keeps its own terms. See [NOTICE](NOTICE).
