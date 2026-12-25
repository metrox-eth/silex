"""Regenerate the ten-piece, unverified SILEX fit model from the print meshes.
Run with Python 3.12, numpy and trimesh 4. The placements use millimetres.
"""
import json
from pathlib import Path
import trimesh as tr
from numpy import array

root = Path(__file__).resolve().parent
plates = json.loads((root / 'plates.json').read_text())['plates']
parts = {p['file']: (p['name'], pl['PLA']) for pl in plates
         if pl['id'] != '00' and not pl['alternative'] for p in pl['parts']}
placements = json.loads((root / 'placements.json').read_text())
assert parts.keys() == placements.keys()
scene = tr.Scene()
for file, matrix in placements.items():
    name, color = parts[file]
    mesh = tr.load(root / file)
    assert mesh.is_volume and mesh.body_count == 1
    mesh.apply_transform(array(matrix))
    mesh.apply_scale(.001)  # glTF uses metres
    mesh.apply_transform(tr.transformations.rotation_matrix(-1.5707963267948966, [1, 0, 0]))
    mesh.visual.face_colors = [237, 238, 242, 255] if color == 'White' else [54, 62, 74, 255]
    scene.add_geometry(mesh, node_name=name, geom_name=name)
scene.export(root / 'WIP-SILEX-R2.glb')
