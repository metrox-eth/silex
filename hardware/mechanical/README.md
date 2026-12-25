# SILEX · Mechanical files

> [!WARNING]
> **Printing in progress · physical fit unverified.** This is a workshop prototype. Start with plate 00 on an unpowered robot. Keep the arm and both power systems disconnected during fitting.

[Print plan](../../3DPrinting.md) · [Bill of materials](../../BOM.md) · [Assembly](../../Assembly.md)

Plate 00 contains six test pieces. Use 01–06 for one backpack. The separate 01D replacement already appears on plate 01. All dimensions are in mm.

## Mesh source

The print-oriented STL files and editable Bambu projects are the current geometry. The GLB shows the ten printed components in their assembled positions. It omits the robot, electronics and fasteners. No native parametric CAD or supplier reference solids are included. Earlier concept geometries are superseded.

`placements.json` maps each print mesh to the common Z-up assembly frame by a 4 × 4 matrix in mm. Install NumPy and trimesh in a Python environment, then run `python assemble.py` here to regenerate the Y-up GLB in metres. See [the plate manifest](plates.json) for quantities, print bounds and 3MF checksums.
