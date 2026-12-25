# The SILEX auxiliary pack

**Six 21700 cells · 3S2P · Changfa 3S board marked 30 A.** This prototype is for the accessory system. The Go2 retains its own battery. Keep the two systems separate. This build provides no connection to the robot's motherboard or XT30.

![The completed auxiliary pack in blue heat shrink with its two leads](wrapped.jpg)

[Workshop video, 4.7 seconds, silent](bench.mp4) · [PDF guide](silex-3s2p-changfa.pdf) · [3D viewer](https://www.showrobotics.ai/silex/build/pack.html) · [Battery parts list](../../BOM.md#auxiliary-pack)

> [!WARNING]
> **Build record · electrical validation pending.** A wrapped prototype exists. Its insulation, protection, actual capacity, charge behaviour, thermal performance, safe current and runtime have not been verified for release. Have a qualified pack builder specify and check the complete system. Use an inert dummy for fitting.

## What we built

The [bench video](bench.mp4) shows the holders, board, insulating rings, leads and cells before assembly. The two square links go around the plastic bosses. The BMS sits inside the outer sleeve. The two pack straps are independent of the straps around the dog.

![Changfa board with B−, C− and four marked sense pins above the cell holders](bms.jpg)

Turn this photo a quarter-turn clockwise to put the white connector at the top, matching page 2 of the guide. Check the printed labels before interpreting the connector. The board's 30 A marking alone cannot establish a safe current for this assembly.

![Pack during assembly, with the charger next to it and the metal links still exposed](workbench.jpg)

This is an intermediate workshop state with exposed conductors. The photograph cannot establish charger compatibility, fuse installation or polarity. The diagram shows the intended protective fuse. Verify it independently. Keep conductors covered and use only a charger specified for the finished pack. Stop use if it is damaged, swells, leaks or heats abnormally. [Lithium-ion battery safety guidance](https://www.cheshirefire.gov.uk/your-safety/home-safety/stay-safe-at-home/rechargeable-lithium-ion-battery-safety-advice/)

## What the saddle has room for

The working allowance is **80 × 80 × 59 mm** including the BMS and wrap. This is a CAD envelope. Measure the actual finished pack, cable exits and connector bends. A 3S lithium-ion pack reaches 12.6 V only under the assumed 4.20 V per cell charge limit. Its voltage varies with load and state of charge. Keep the accessory branches disconnected until their power requirements and protection are verified.

## Wiring reference

This is one six-cell pack viewed from both ends. Each column contains two parallel 21700 cells. The three pairs connect in series. Turn the pack **top to bottom** to switch ends while keeping G1 on the left.

![Two 3D views of the six-cell pack, square links around the plastic holders, and wiring to the Changfa BMS](silex-3s2p-changfa.png)

## Inspect the pack

- Download the [offline 3D viewer](silex-3s2p-viewer.html) and open it in a browser. Drag to orbit, select End A or End B to reset the view, or select a pin to highlight its link.
- The [two-page A4 guide](silex-3s2p-changfa.pdf) includes the marked-up workshop photo.
- The [SVG diagram](silex-3s2p-changfa.svg) contains embedded 3D renders and editable labels and wiring. The [GLB model](silex-3s2p.glb) contains the pack, holders and conductive links.

## Read the links

| End | Link | Terminals connected | Sense lead |
| --- | --- | --- | --- |
| A | Left strip | Both G1 negatives | B− |
| A | Right square | Both G2 positives and both G3 negatives | B2 |
| B | Left square | Both G1 positives and both G2 negatives | B1 |
| B | Right strip | Both G3 positives | B3 |

Each square joins its four terminals around the perimeter. Keep the plastic boss in the center clear. Colors identify electrical nodes. The actual sense harness in the workshop photo has **one black and three red wires**.

## Check before connecting

This diagram assumes the **Changfa 3S 30 A Li-ion common-port board** with the markings shown in the PDF. With the metal cover facing you and the white connector at the top, the marked pins run from left to right in the order **B−, B1, B2, B3**. Check the markings on your own board before proceeding.

The thin B− sense wire and the heavy lead to the B− pad both connect to pack negative. Load and charger negatives go to **C−**. Never bridge B− and C−. The positive power lead runs through a fuse close to pack positive. The B3 sense tap is on the cell side of that fuse.

Disconnect the load and charger. With the sense plug disconnected, verify every step with a DC voltmeter. Each adjacent step must equal the voltage of its corresponding pair. Stop if a step is reversed, zero or unexpected. Follow the instructions for the exact board revision for connection order.

The 12.6 V limit assumes 4.20 V Li-ion cells. Use matched cells at nearly equal voltage before paralleling. Insulate positive rims, exposed conductors and the BMS underside. Check the actual holder geometry, strip sizing, welds, wiring, connectors and fuse for the intended current. The board marking alone does not establish a safe pack current. This model illustrates connections and is not a fabrication template.

## References

- [Changfa seller listing from the workshop](https://www.lazada.co.th/products/i5333364901-s22669715856.html)
- [MOSS workshop reference for the same board](https://github.com/metrox-eth/moss/tree/main/hardware/power/custom-3s4p-battery) · The MOSS reference uses a different cell count.
- [General 3S sense-lead check](https://www.dalybms.com/3s-bms-wiring-tutorial/) · Use the Changfa markings for the power pads.

Workshop photo © Laurent Genoud / Show Robotics. The offline viewer includes Three.js r170 and its MIT license notice.
