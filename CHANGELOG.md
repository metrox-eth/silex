# SILEX workshop log

## Farm simulation · 2 January 2027

[Mission 001](sim/) adds a walking GLB, two battery budgets and a route model
for hills, cross slopes and changing ground. The demo uses synthetic terrain.
The default Go2 pack is the 15 Ah BT2-06. The 8 Ah BT2-05 is available for
comparison. The coefficients are provisional. The robot software is unchanged.

Fixed a scene-name collision that froze the legs and water level in the first
build. The updated demo places the feet on the terrain, sweeps the wand during
the water pass and follows a curved return at the trough. The map and energy
budget include the turn. Both the standalone GLB and the offline ZIP have been
updated in place.

## Jetson software · 29 December 2026

[Workshop source](software/jetson/) for the Fantech, dimOS, eight servos, perception and audio. The [planning example](software/jetson/planning/) reconstructs the V0.3 grasp and basket transfer.

## V0.4 · 29 December 2026

[Print plates 02, 05 and 06](hardware/v0.4/) for the tab-free deck, screw-on cover, USB clearance and twin cable exits. Plate 07 is the 121 mm white top basket.

## V0.3 · Workshop prototype · 29 December 2026

- SILEX picked up crumpled paper and deposited it in a temporary basket on its back. The [field report](docs/first-basket.md) records the two software resumes and the operator's confirmation.
- Added the [recorded-data replay](software/collection/) and the shoulder regression cases. The live robot controller and scene-specific commands are outside this release.
- Added [both camera mounts, the neck and the audio carrier](hardware/v0.3/), plus reference STEP files for the failed clip design. WIP 02 plate geometry is preserved.
- Added the [US cost estimate](docs/v0.3-cost.md).

## WIP 02 · 26 December 2026

- Plate 04 now matches the printed H2S orientation. The ElRobot mounting face rests on the bed and the recess faces up. The 3MF and STL use the same pose. The assembled geometry is unchanged.
- Bambu Studio estimates 108 g and 6 h 37 for the arm mount, down from 127 g and 8 h 54. The estimates include supports.
- Plate 06 is on hold after three cover prints with broken screw columns. The existing geometry is retained for reference.

## WIP 01 · 25 December 2026

- First public snapshot. Printing is underway. Physical fit and operation are unverified.
- Two contoured strap-mounted pads, R2 right-hand surface, low arm mount and reinforced one-piece cover.
- Six fit checks, ten installed parts, seven main 3MF projects and one optional right-pad replacement.
- Auxiliary 3S2P battery build record, two-page diagram and offline viewer.
- Go2 Direct 1.3.1 SILEX edition with an account-specific selector and a separate local profile.
