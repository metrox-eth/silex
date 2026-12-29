"""Local SILEX correction relative to the supported fold in the successful run."""

from pathlib import Path
import sys

from paper_fit import (
    read_pose,
    readf,
    read,
    robot,
    metrics,
    within,
    score_path,
    scene,
    least_squares,
    np,
    json,
)

reference = read(Path("positioning/fold-pick-sim.json"))["knots"]
last = read(Path("positioning/view-20261229-155017/minz/paper-plan.json"))["selected"]
now = read(scene / "minz/reviewed.json")["selected"]
d = np.subtract(now["centroid_mm"], last["centroid_mm"]) * [1, -1, 1]
z = reference
error = np.array([0, 8, 32, 22, 4, 10, 5, 0])
seed = np.array(z[4] + [2800], dtype=float)
p0, forward, across = readf(seed + error)


# Reference close-range grasp based on the actual D455f pose, with a lower
# tool tilt for a nearer contact. The 16.5 mm target height is above the tile.
origin = np.array(read(scene / "registered.json")["projection_forward_left_up_mm"]) * [
    1.0,
    -1.0,
    1.0,
]
tilt = np.deg2rad(np.clip((origin[0] - 157) * 0.435, 2.0, 39.0))
yaw = np.arctan2(-origin[1] - 7, origin[0] + 110.0)
forward = np.array(
    [np.cos(yaw) * np.sin(tilt), np.sin(yaw) * np.sin(tilt), -np.cos(tilt)]
)
phi = np.deg2rad(
    read(
        Path("navigation")
        / read(scene / "registered.json")["prior"]
        / "minz/reviewed.json"
    )["selected"]["axis_left_deg"]
)
across = np.array([np.sin(phi), -np.cos(phi), 0.0])
across -= forward * (across @ forward)
across /= np.linalg.norm(across)
desired = origin.copy()
desired[0] += 3
desired[2] = 16.5
d = desired - p0
print("aim", desired, "initial", p0, "tilt", np.rad2deg(tilt), flush=True)


def loss(delta):
    q = seed.copy()
    q[:7] += delta
    p, f, a = readf(q + error)
    return np.r_[
        p - p0 - d,
        (f - forward) * 88,
        (a - across) * 50,
        delta * [0.036, 0.032, 0.032, 0.032, 0.06, 0.025, 0.008],
    ]


def evaluate(shift):
    chain = [list(x) for x in reference]
    for i in (3, 4, 5, 6, 7):
        inc = np.rint(shift * {3: 0.9, 4: 1, 5: 1, 6: 0.45, 7: 0}[i]).astype(int)
        chain[i] = (np.array(chain[i]) + inc).tolist()
    for i in [5, 6]:
        chain[i][1] = chain[4][1]
    # Use measured elbow clearance before shoulder travel, as in carry02.
    chain[6] = [2076, chain[4][1], 1970, 2340, 2052, 1215, 2045]
    # Clear the floor before bringing J7 back.
    chain[5][5] = max(1230, chain[4][5] - 150)
    chain[6][6] = round(chain[5][6] * 0.56 + 2045 * 0.44)
    chain[6][2] = round(0.35 * chain[4][2] + 0.65 * 1970)
    if chain[4][1] > 2880:
        raise RuntimeError("Would need a separate elbow path")
    if chain[4][1] < 2735:
        chain[7][1] = chain[4][1] - 45
    print(
        "candidate",
        chain[3:8],
        "actual FK",
        readf(np.r_[chain[4], 2800] + error),
        flush=True,
    )
    rows = []
    for i, (x, y) in enumerate(zip(chain, chain[1:])):
        hits = set()
        minz = 1e6
        peak = 0.0
        for jaw in (1434, 2800):
            a, b = [read_pose(v + [jaw]) for v in (x, y)]
            if not within(a) or not within(b):
                raise ValueError("joint arcs")
            hits.update(score_path(a, b)["collisions"])
            for Q in np.linspace(a, b, 12):
                m = metrics(Q)
                minz = min(minz, *m["lowest_by_jaw_mm"])
                peak = max(peak, m["shoulder_Nm"])
        nominal = minz
        if 3 <= i <= 7:
            for qs in np.linspace(x, y, 18):
                for offset in (
                    error * 1.25,
                    np.array([0, 8, 31, 19, -4, 8, 6, 0]) * 1.25,
                ):
                    m = metrics(read_pose([*qs, 2800] + offset))
                    minz = min(minz, *m["lowest_by_jaw_mm"])
        rows.append(
            dict(leg=i, min_mm=nominal, min_125=minz, peak=peak, pairs=sorted(hits))
        )
        print(
            i,
            "min clearance",
            minz,
            "max static moment",
            peak,
            "model contacts",
            hits,
            flush=True,
        )
    return dict(
        source=scene.name,
        offset_mm=d.tolist(),
        predicted_tracking_error_mm=loss(shift)[:3].tolist(),
        knots=chain,
        report=rows,
    )


try:
    shift = np.rint(
        least_squares(
            loss, np.zeros(7), bounds=([-375] * 6 + [-1000], [375] * 6 + [1000])
        ).x
    )
    print("fold change", d, "increments", shift, "error", loss(shift)[:3], flush=True)
    r = evaluate(shift)
    (scene / "ridge-solution.json").write_text(json.dumps(r, indent=2))
finally:
    robot.close()
