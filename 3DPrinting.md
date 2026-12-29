# Printing SILEX

**[V0.4 print projects](hardware/v0.4/) · [Download ZIP](https://github.com/metrox-eth/silex/releases/download/v0.4.0-workshop.2/SILEX-V04.zip)**

For a V0.3 upgrade print only [02 · black deck](hardware/v0.4/plates/02_H2S_Black_Deck_V04.3mf), [05 · black bridge](hardware/v0.4/plates/05_H2S_Black_Bridge_V04.3mf) and [06 · white cover](hardware/v0.4/plates/06_P1S_White_Cover_V04.3mf).

For a first build, combine those three with the following parts.

- Use [the R2 saddle pads](hardware/mechanical/3mf/WIP-01-H2S-Black-Saddle-R2.3mf) and [the arm support](hardware/mechanical/3mf/WIP-04-H2S-Black-Arm-mount.3mf). Print the two Jetson clamps [Bride 1](hardware/mechanical/stl/WIP-Bride_1.stl) and [Bride 2](hardware/mechanical/stl/WIP-Bride_2.stl) separately.
- Use [the white neck and audio plate](hardware/v0.3/neck/) and [the white trim](hardware/mechanical/stl/WIP-Filet_blanc.stl).
- Choose the [wrist](hardware/v0.3/wrist/) and [front camera](hardware/v0.3/depth/) mounts for your cameras. Use [07 · white top basket](hardware/v0.4/plates/07_H2S_White_SILEX_Top_Basket_121.3mf) for the single removable basket.

## WIP 02 reference plates

[Visual guide](https://www.showrobotics.ai/silex/build/#print) · [3MF projects](hardware/mechanical/3mf/) · [STL parts](hardware/mechanical/stl/) · [3D assembly](hardware/mechanical/WIP-SILEX-R2.glb) · [Fasteners](BOM.md)

**Print the six checks on plate 00 first.** The full set is ten installed pieces on plates 01–06. The separate 01D file replaces the right pad alone. Skip it if you print 01. The R2 right pad omits two raised areas absent on our Go2 Air.

Open each 3MF **as a project** in Bambu Studio. Check the target machine, loaded filament, support type and orientation before slicing. All seven main projects use a 0.4 mm nozzle, textured PEI and Bambu PLA Basic. Individual STL files use millimetres. Filenames retain the workshop part IDs so the STL matches the object in the slicer.

| Plate | Project | Printer | PLA | Layer | Supports | Estimate | Time |
|---|---|---|---|---:|---|---:|---:|
| 00 | [Fit checks](hardware/mechanical/3mf/WIP-00-P1S-White-Fit-checks.3mf) | P1S | White | 0.20 mm | None | 42 g | 1 h 15 |
| 01 | [Saddle pads R2](hardware/mechanical/3mf/WIP-01-H2S-Black-Saddle-R2.3mf) | H2S | Black | 0.20 mm | Snug | 202 g | 6 h 43 |
| 02 | [Deck and clamps](hardware/mechanical/3mf/WIP-02-H2S-Black-Deck.3mf) | H2S | Black | 0.20 mm | None | 162 g | 4 h 20 |
| 03 | [Front cradle and inlay](hardware/mechanical/3mf/WIP-03-P1S-White-Cradle.3mf) | P1S | White | 0.20 mm | None | 117 g | 3 h 38 |
| 04 | [Arm mount](hardware/mechanical/3mf/WIP-04-H2S-Black-Arm-mount.3mf) | H2S | Black | 0.16 mm | Tree | 108 g | 6 h 37 |
| 05 | [Front bridge](hardware/mechanical/3mf/WIP-05-H2S-Black-Bridge.3mf) | H2S | Black | 0.16 mm | None | 98 g | 4 h 13 |
| 06 | [Original cover](hardware/mechanical/3mf/WIP-06-P1S-White-Cover.3mf) | P1S | White | 0.12 mm | Tree | 341 g | 29 h 35 |
| 01D | [Right pad only R2](hardware/mechanical/3mf/WIP-01D-H2S-Black-Right-pad-R2.3mf) | H2S | Black | 0.20 mm | Snug | 101 g | 3 h 24 |

Slicer estimates include supports. The main projects total about 500 g white and 569 g black. The P1S estimate is 34 h 28 and the H2S estimate is 21 h 53. Both include only the main jobs for that machine. Allow for setup and retries.

## Parts by plate

| Plate | Object in the slicer | STL · one of each | Print dimensions in mm |
|---|---|---|---|
| 00 | `Profil_AV_1` | [Front profile (one hole)](hardware/mechanical/stl/WIP-Profil_AV_1.stl) | 197 × 38.5 × 3.2 |
| 00 | `Profil_AR_2` | [Rear profile (two holes)](hardware/mechanical/stl/WIP-Profil_AR_2.stl) | 197 × 38.5 × 3.2 |
| 00 | `Nez_essai` | [Nose gauge](hardware/mechanical/stl/WIP-Nez_essai.stl) | 128.7 × 77 × 33.82 |
| 00 | `Centreur` | [Removable locator](hardware/mechanical/stl/WIP-Centreur.stl) | 62.55 × 51.1 × 11.8 |
| 00 | `Test_ecrou_M4` | [M4 nut gauge](hardware/mechanical/stl/WIP-Test_ecrou_M4.stl) | 16 × 19 × 14 |
| 00 | `Test_vis` | [Hole gauge](hardware/mechanical/stl/WIP-Test_vis.stl) | 38 × 12 × 6 |
| 01 | `Appui_G` | [Left saddle pad](hardware/mechanical/stl/WIP-Appui_G.stl) | 210 × 80.5 × 36.7 |
| 01 | `Appui_D` | [Right saddle pad R2](hardware/mechanical/stl/WIP-Appui_D-R2.stl) | 210 × 80.5 × 36.7 |
| 02 | `Platine` | [Deck](hardware/mechanical/stl/WIP-Platine.stl) | 249 × 194 × 13.6 |
| 02 | `Bride_1` | [Jetson clamp 1](hardware/mechanical/stl/WIP-Bride_1.stl) | 11 × 16.8 × 11 |
| 02 | `Bride_2` | [Jetson clamp 2](hardware/mechanical/stl/WIP-Bride_2.stl) | 11 × 16.8 × 11 |
| 03 | `Fond_avant` | [Front cradle](hardware/mechanical/stl/WIP-Fond_avant.stl) | 201.1 × 124.2 × 33.19 |
| 03 | `Filet_blanc` | [White inlay](hardware/mechanical/stl/WIP-Filet_blanc.stl) | 154.2 × 5.2 × 3.35 |
| 04 | `Porte_bras` | [Angled arm mount](hardware/mechanical/stl/WIP-Porte_bras.stl) | 146.05 × 108.1 × 38.24 |
| 05 | `Pont_avant` | [Vented bridge](hardware/mechanical/stl/WIP-Pont_avant.stl) | 190.7 × 178 × 37.6 |
| 06 | `Capot_renforce` | [Reinforced cover](hardware/mechanical/stl/WIP-Capot_renforce.stl) | 218.8 × 194 × 65 |

## Plate 04 · Arm mount

Place the **flat face that bolts to the ElRobot base directly on the build plate**. The sculpted recess that fits the Go2 faces up. Both fork arms rise away from the plate. Leave the stored orientation unchanged when opening either the STL or the 3MF.

![Plate 04 with the curved recess facing up and both fork arms raised](media/arm-orientation.png)

The workshop print used black PLA on the H2S, a 0.4 mm nozzle, 0.16 mm layers and trees from the bed. Check that the first layer shows the broad footprint with four holes. The trees support the two raised arms. Remove them from below and clear the nut pockets before assembly. Turn the part over for installation.

![Plate 04 toolpaths with the mounting face down and tree supports under the two arms](media/supports-04.png)

The projection shows part paths in grey, supports in green and interfaces in orange. The part has been printed in this orientation. The workshop robot carried the arm during a supervised pickup. Long-term retention remains unverified.

## Other plates

- **01** Place the flat faces down. Clear each strap channel and nut pocket without grinding the curved contact face.
- **02** Keep both clamps. The deck carries twelve inserts. Test one on the spare gauge first.
- **03** Keep the shaped face up. The small white strip with two pins belongs on the black bridge.
- **05** The four standoffs are integral. Clear the cable exit and all eight vents.
- **06** The original six-column cover is included for comparison with later builds.

![One-piece cover support projection](media/supports-06.png)

The cover projection documents the earlier build. Inspect all sliced parts on your own machine.

[Check fit and assemble](Assembly.md) · [Read the test record](docs/validation.md)
