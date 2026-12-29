"""Reproject the last complete measured paper surface into the partial close RGB frame."""

import json, sys, numpy as np
from PIL import Image
from pathlib import Path
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares
from measure_run import odom

old, new, run = map(Path, sys.argv[1:])
read = lambda f: json.loads(f.read_text())


def camera(d):
    g = read(d / "minz/objects.json")["ground"]
    b = np.array([g["forward"], -np.array(g["right"]), -np.array(g["floor_normal"])])
    k = read(d / "minz/intrinsics.json")
    rgb = np.array(Image.open(d / "minz/front.jpg").convert("L"), float)

    def project(p):
        z = (p - [0, 0, g["height_mm"]]) @ b
        return np.array(
            [
                k["cy"] + k["fy"] * z[:, 1] / z[:, 2],
                k["cx"] + k["fx"] * z[:, 0] / z[:, 2],
            ]
        )

    def value(p):
        return map_coordinates(rgb, project(p), order=1, mode="nearest")

    return project, value


p0, v0 = camera(old)
p1, v1 = camera(new)
first = odom(run)


def solve(q):
    q = q * 1000
    q = q[q[:, 2] > 13]
    q = q[p1(q - [first["forward_mm"], first["left_mm"], 0])[0] < 470]
    intensity = v0(q)

    def err(x):
        p = q - [*x, 0]
        return v1(p) - intensity

    scores = [
        (np.median(abs(err([a, b]))), a, b)
        for a in range(88, 126, 2)
        for b in range(46, 95, 2)
    ]
    _, a, b = min(scores)
    fit = least_squares(err, [a, b], loss="soft_l1", f_scale=12)
    a, b = fit.x
    return [
        round(a, 1),
        round(b, 1),
        len(q),
        round(float(np.corrcoef(v1(q - [a, b, 0]), intensity)[0, 1]), 3),
    ]


rows = [solve(q) for q in np.load(old / "paper.npz").values()]
fold = read(old / "minz/reviewed.json")["selected"]
delta = np.median(rows, 0)[:2]
target = np.array(fold["centroid_mm"]) - [*delta, 0]
data = dict(
    prior=old.name,
    after=new.name,
    assumptions="Constant orientation, stationary paper. Selected upper surface on previous complete view.",
    dx_dy_samples_corr=rows,
    crouched_odom=first,
    projection_forward_left_up_mm=target.round(1).tolist(),
    pixel_yx=p1(target.reshape(1, -1))[:, 0].round(1).tolist(),
)
print(data)
(new / "registered.json").write_text(json.dumps(data, indent=2))
