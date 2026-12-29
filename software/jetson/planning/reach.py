"""Offline kinematic comparison using the printed R2 dimensions. No port or command output."""

import numpy as np
from pathlib import Path
import xml.etree.ElementTree as et
from scipy.spatial.transform import Rotation
import sys, json, math

HERE = Path(__file__).resolve().parent

from elrobot_model import ROOT, ElRobot

ref = json.loads((HERE.parent / "control/references.json").read_text())
m = ElRobot()
cad = et.parse(ROOT / "elrobot_follower.urdf")
# MM. R2 places the back face at x=339,z=79.5. Model optical offset 22 mm.
# D455f left imager x=-47.5 mm in image-right coordinates, RGB another 59.1 mm right.
# ElRobot base axes are right, forward and normal to the tilted seat.
theta = np.radians(20)
c, s = np.cos(theta), np.sin(theta)
f = np.array([c, 0, -s])
vert = np.array([s, 0, c])
right = np.array([0, -1, 0])
arm_origin = np.array([258.0, 0, 104.0])
R = np.column_stack((right, f, vert))
camera_axes = np.column_stack((right, -vert, f))
vertices = {}
for n in cad.findall("link"):
    name = n.get("name")
    if "Jaw" not in name:
        continue
    part = n.find("visual")
    mesh = part.find("geometry/mesh")
    v = np.fromfile(
        ROOT / mesh.get("filename"),
        offset=84,
        dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("c", "<u2")],
    )["v"].reshape(-1, 3)
    vector = lambda n, key: np.fromstring(n.get(key), sep=" ")
    vertices[name] = (v * vector(mesh, "scale")) @ Rotation.from_euler(
        "xyz", vector(part.find("origin"), "rpy")
    ).as_matrix().T + vector(part.find("origin"), "xyz")


def jaws(q):
    angles = []
    for i, (lo, hi) in enumerate(ref["joint_limits"]):
        limits = m.joints[f"rev_motor_{i + 1:02}"].find("limit")
        a, b = float(limits.get("lower")), float(limits.get("upper"))
        frac = (q[i] - lo) / (hi - lo)
        angles.append(b - (b - a) * frac if i == 7 else a + (b - a) * frac)
    stroke = angles[-1] * 1000 * abs(m.factor[0]) * 2
    frames = m.forward(angles[:-1], stroke)
    palms = []
    for name, v in vertices.items():
        t = frames[name]
        palms.append((v @ t[:3, :3].T + t[:3, 3]) * 1000)
    tool = frames["Gripper_Base_v1_1"]
    # The actuator racks cross further back. Compute the aperture from the
    # leading 8 mm of each fingertip in the tool frame.
    tips = []
    for block in palms:
        local = (block - 1000 * tool[:3, 3]) @ tool[:3, :3]
        tips.append(block[local[:, 1] > local[:, 1].max() - 8])
    closing_axis = tool[:3, 0]
    gap = sorted([(np.min(v @ closing_axis), np.max(v @ closing_axis)) for v in tips])
    return np.vstack(tips) @ R.T + arm_origin, float(gap[1][0] - gap[0][1])


def predict(scene, q, offset=22):
    g = json.loads((HERE / scene / "plane.json").read_text())
    camera = np.array([339.0, 0.0, 79.5]) + f * offset + right * 11.6
    world, gap = jaws(q)
    cam = (world - camera) @ camera_axes
    local = np.column_stack(
        (cam @ g["forward"], cam @ g["right"], g["height_mm"] - cam @ g["floor_normal"])
    )
    tips = local[local[:, 2] < np.min(local[:, 2]) + 6]
    return {
        "model_gap_mm": round(gap, 1),
        "lowest_jaw_mm": round(float(np.min(local[:, 2])), 1),
        "tip_region_mm": np.median(tips, axis=0).round(1).tolist(),
        "xyz_min": local.min(0).round(1).tolist(),
        "xyz_max": local.max(0).round(1).tolist(),
    }
