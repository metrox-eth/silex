"""Screen an alternate dimOS approach to this fold. This module only writes an offline report."""

import sys, json
from pathlib import Path

from local_geometry import *
from side_arc import rad
from coarse_bin import points

c = read(scene / "candidate.json")
a, b, t, h, j = c["knots"][:5]
# Turn before reaching. J2 should descend monotonically from observe to contact.
early = b.copy()
early[-1] = h[-1]
old = [b, t, h, j]
new = [b, early, h, j]
direct = [b, h, j]


def inspect(route):
    rows = []
    for i, (x, y) in enumerate(zip(route, route[1:])):
        m = metrics(read_pose(x + [2452]))
        contacts = set()
        height = 1000
        peak = 0.0
        for jaw in (2452, 2800):
            q0, q1 = [read_pose(k + [jaw]) for k in (x, y)]
            assert within(q0) and within(q1)
            contacts.update(score_path(q0, q1)["collisions"])
            for q in np.linspace(x, y, 20):
                for delta in ([0] * 8, [0, 10, 40, 28, 5, 13, 6, 0]):
                    mm = metrics(read_pose(np.r_[q, jaw] + delta))
                    height = min(height, *mm["lowest_by_jaw_mm"])
                    peak = max(peak, mm["shoulder_Nm"])
        q = np.linspace(rad(np.array(x)), rad(np.array(y)), 51)
        p, D = points(q)

        def box(v):
            return np.maximum.reduce(
                [v[..., 0] - 117, abs(v[..., 1]) - 144, v[..., 2] - 308]
            )

        camera = min(
            np.min(box(p[-2] + k * D[:, :, 1] + 74 * D[:, :, 2])) - 33
            for k in (8, 42, 73)
        )
        arm = min(
            np.min(box(np.linspace(p[k - 1], p[k], 7))) - (43 if k < 7 else 38)
            for k in range(1, 8)
        )
        rows.append(
            dict(
                step=i,
                J2_delta=y[1] - x[1],
                J7_delta=y[6] - x[6],
                self_or_base=sorted(contacts),
                jaw_floor_mm=height,
                arm_rim_mm=round(float(arm), 1),
                camera_rim_mm=round(float(camera), 1),
                peak_static_J2_Nm=peak,
            )
        )
    return rows


try:
    doc = {
        "simulation_only": True,
        "scene": scene.name,
        "elapsed_feedback": False,
        "hardware_outputs": 0,
    }
    for k, route in dict(original=old, early=new, direct=direct).items():
        rows = inspect(route)
        print(k, rows, flush=True)
        doc[k] = dict(waypoints=route, analysis=rows)
    (scene / "early_roll.json").write_text(json.dumps(doc, indent=2))
finally:
    robot.close()
