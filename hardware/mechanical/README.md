# SILEX · Mechanical files

**[V0.4 plates 02, 05 and 06](../v0.4/)**

**WIP 02 reference geometry.** [V0.3 hardware](../v0.3/) describe the printed robot. Start with plate 00 on an unpowered robot. Keep the arm and both power systems disconnected during fitting.

[Print plan](../../3DPrinting.md) · [Bill of materials](../../BOM.md) · [Assembly](../../Assembly.md)

Plate 00 contains six test pieces. Plates 01–06 show the original design. The separate 01D replacement already appears on plate 01. All dimensions are in mm.

**04 · Printed orientation.** Flat ElRobot seat on the bed, curved recess facing up, tree supports under the raised arms. The V0.3 prototype used this orientation.

## Mesh source

The print-oriented STL files and editable Bambu projects describe WIP 02. The GLB shows the ten printed components in their assembled positions. It omits the robot, electronics and fasteners. No native parametric CAD or supplier reference solids are included. Earlier concept geometries are superseded.

`placements.json` maps each print mesh to the common Z-up assembly frame by a 4 × 4 matrix in mm. Install NumPy and trimesh in a Python environment, then run `python assemble.py` here to regenerate the Y-up GLB in metres. See [the plate manifest](plates.json) for quantities, print bounds and 3MF checksums.
