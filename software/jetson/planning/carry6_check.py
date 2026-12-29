"""Offline only. Relative clearance from the measured pose of the supported gripper."""

from start06 import *
from envelope import moment

origin = detail(x)
W = np.asarray(ref["poses"]["WALK"]["median"]).copy()
W[-1] = x[-1]


def pose(*v):
    q = x.copy()
    q[1:4] = v[:3]
    q[5:7] = v[3:]
    return q


def test(nodes):
    data = []
    for i, (a, b) in enumerate(zip(nodes, nodes[1:])):
        m = score_path(read_pose(a), read_pose(b))
        assert within(read_pose(a)) and within(read_pose(b))
        ts = np.linspace(a, b, 33)
        # Key points along gripper shaft and camera mount, referenced to the stationary body.
        p, d = points(rad(ts[:, :7]))

        def box(v):
            return np.maximum.reduce(
                [v[..., 0] - 117, abs(v[..., 1]) - 144, v[..., 2] - 308]
            )

        cams = np.stack([p[-2] + k * d[:, :, 1] + d[:, :, 2] * 74 for k in [8, 42, 73]])
        camera = float(np.min(box(cams)) - 33)
        arm = min(
            float(np.min(box(np.linspace(p[k - 1], p[k], 7)))) - (43 if k < 7 else 38)
            for k in range(1, 8)
        )
        tip_mm = (p[-1] - np.asarray([339, 0, 79.5]) - 22 * f - 11.6 * right) @ G.T + [
            0,
            0,
            g["height_mm"],
        ]
        # Lower of the actual CAD vertices on both jaws.
        traj = np.array([detail(t) for t in ts])
        h = traj[:, 3:5].min(1) - min(origin[3:5])
        # Additional clearance check to the physical D455f shell, using three camera samples.
        axes = np.column_stack([f, right, vert])
        offset = (cams - np.array([339.0, 0.0, 79.5]) - 13.75 * f) @ axes
        dist = np.linalg.norm(
            np.maximum(abs(offset) - [13.75, 62.25, 14.75], 0), axis=2
        )
        rec = dict(
            index=i,
            exit_pose=b.tolist(),
            pairs=m["collisions"],
            h_start_end=h[[0, -1]].round(1).tolist(),
            min_rel_mm=round(float(h.min()), 2),
            up=bool(np.all(np.diff(h) > -0.05)),
            dx_min_max=[float(traj[:, 0].min()), float(traj[:, 0].max())],
            peak_Nm=float(traj[:, 5].max()),
            camera_margin=round(float(dist.min() - 33), 2),
            arm_bin=round(arm, 1),
            camera_bin=round(camera, 1),
        )
        offsets = []
        for j2lag, j4lag in ((45, -10), (56, 12), (30, 0), (0, -22)):
            qo = np.array([0, j2lag, 15, j4lag, 0, 10, 0, 0])
            start = qo * 0 if i == 0 else qo
            end = qo * 0 if i == 5 else qo
            offsets += score_path(read_pose(a + start), read_pose(b + end))[
                "collisions"
            ]
        rec["lag_pairs"] = sorted(set(offsets))
        print(rec, flush=True)
        data.append(rec)
    return data


try:
    x = np.array([v["goal"] for v in read(Path("navigation/holding6.json"))])
    origin = detail(x)
    nodes = [
        np.array(q + [int(x[-1])])
        for q in read(scene / "candidate.json")["knots"][8:10]
    ]
    print("loaded", x, origin, "final", detail(nodes[-1]))
    report = test([x, *nodes])
    (scene / "carry6.json").write_text(
        json.dumps(
            dict(
                start=x.tolist(), initial=origin.tolist(), simulation=True, legs=report
            ),
            indent=2,
        )
    )
finally:
    robot.close()
