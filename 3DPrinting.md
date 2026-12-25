# Printing SILEX

> [!WARNING]
> **Printing in progress · physical fit unverified.** This is a workshop prototype. Start with plate 00 on an unpowered robot. Keep the arm and both power systems disconnected during fitting.

[Visual guide](https://www.showrobotics.ai/silex/build/#print) · [3MF projects](hardware/mechanical/3mf/) · [STL parts](hardware/mechanical/stl/) · [3D assembly](hardware/mechanical/WIP-SILEX-R2.glb) · [Fasteners](BOM.md)

**Print the six checks on plate 00 first.** The full set is ten installed pieces on plates 01–06. The separate 01D file replaces the right pad alone. Skip it if you print 01. The R2 right pad omits two raised areas absent on our Go2 Air.

Open each 3MF **as a project** in Bambu Studio. Check the target machine, loaded filament, support type and orientation before slicing. All seven main projects use a 0.4 mm nozzle, textured PEI and Bambu PLA Basic. Individual STL files use millimetres. Filenames retain the workshop part IDs so the STL matches the object in the slicer.

| Plate | Project | Printer | PLA | Layer | Supports | Estimate | Time |
|---|---|---|---|---:|---|---:|---:|
| 00 | [Fit checks](hardware/mechanical/3mf/WIP-00-P1S-White-Fit-checks.3mf) | P1S | White | 0.20 mm | None | 42 g | 1 h 15 |
| 01 | [Saddle pads R2](hardware/mechanical/3mf/WIP-01-H2S-Black-Saddle-R2.3mf) | H2S | Black | 0.20 mm | Snug | 202 g | 6 h 43 |
| 02 | [Deck and clamps](hardware/mechanical/3mf/WIP-02-H2S-Black-Deck.3mf) | H2S | Black | 0.20 mm | None | 162 g | 4 h 20 |
| 03 | [Front cradle and inlay](hardware/mechanical/3mf/WIP-03-P1S-White-Cradle.3mf) | P1S | White | 0.20 mm | None | 117 g | 3 h 38 |
| 04 | [Arm mount](hardware/mechanical/3mf/WIP-04-H2S-Black-Arm-mount.3mf) | H2S | Black | 0.16 mm | Tree | 127 g | 8 h 54 |
| 05 | [Front bridge](hardware/mechanical/3mf/WIP-05-H2S-Black-Bridge.3mf) | H2S | Black | 0.16 mm | None | 98 g | 4 h 13 |
| 06 | [One-piece cover](hardware/mechanical/3mf/WIP-06-P1S-White-Cover.3mf) | P1S | White | 0.12 mm | Tree | 341 g | 29 h 35 |
| 01D | [Right pad only R2](hardware/mechanical/3mf/WIP-01D-H2S-Black-Right-pad-R2.3mf) | H2S | Black | 0.20 mm | Snug | 101 g | 3 h 24 |

Slicer estimates include supports. The main projects total about 500 g white and 589 g black. The P1S estimate is 34 h 28 and the H2S estimate is 24 h 10. Both include only the main jobs for that machine. Allow for setup and retries.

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
| 04 | `Porte_bras` | [Angled arm mount](hardware/mechanical/stl/WIP-Porte_bras.stl) | 137 × 108 × 52.3 |
| 05 | `Pont_avant` | [Vented bridge](hardware/mechanical/stl/WIP-Pont_avant.stl) | 190.7 × 178 × 37.6 |
| 06 | `Capot_renforce` | [Reinforced cover](hardware/mechanical/stl/WIP-Capot_renforce.stl) | 218.8 × 194 × 65 |

## Keep the visible faces clean

- **01** Place the flat faces down. Clear each strap channel and nut pocket without grinding the curved contact face.
- **02** Keep both clamps. The deck carries twelve inserts. Test one on the spare gauge first.
- **03** Keep the shaped face up. The small white strip with two pins belongs on the black bridge.
- **04** Print the arm mounting face up. Work from underneath to cut away the trees. Clear the inclined nut seats before installing the fork.
- **05** The four standoffs are integral. Clear the cable exit and all eight vents.
- **06** Print the cover in one piece with its opening down. Cut the trees in small sections. Never lever against the six columns. Stop if a column cracks or separates.

![Arm mount support projection](media/supports-04.png)
![One-piece cover support projection](media/supports-06.png)

The projections show part paths in grey, supports in green and interfaces in orange. Inspect the sliced result on your own machine. The cover and arm mount both print upright to protect their visible surfaces.

[Check fit and assemble](Assembly.md) · [Read the test record](docs/validation.md)
