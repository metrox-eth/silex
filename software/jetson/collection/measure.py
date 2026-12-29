"""Estimate floor orientation and robust 3D locations in the D455f frame. No actuator interface."""

from pathlib import Path
import numpy as np
import sys, json, warnings


def cloud(folder):
    d = Path(folder)
    k = json.loads((d / "intrinsics.json").read_text())
    z = np.load(d / "depth.npz")["raw"]
    valid = (z > 0) & (z < 4000)
    count = valid.sum(axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med = np.nanmedian(np.where(valid, z.astype("f"), np.nan), axis=0)
        mad = np.nanmedian(np.abs(np.where(valid, z.astype("f"), np.nan) - med), axis=0)
    v, u = np.indices(med.shape, dtype=float)
    x = (u - k["cx"]) / k["fx"]
    y = (v - k["cy"]) / k["fy"]
    # Aligned depth. Use normalized pinhole rays for this local floor fit.
    rays = np.dstack([x, y, np.ones_like(x)])
    if (d / "rays.npy").exists():
        grid = np.load(d / "rays.npy")
        for i in (0, 1):
            interp = np.array(
                [
                    np.interp(
                        np.arange(med.shape[1]),
                        np.linspace(0, med.shape[1] - 1, grid.shape[1]),
                        line,
                    )
                    for line in grid[:, :, i]
                ]
            )
            rays[:, :, i] = np.stack(
                [
                    np.interp(
                        np.arange(med.shape[0]),
                        np.linspace(0, med.shape[0] - 1, grid.shape[0]),
                        line,
                    )
                    for line in interp.T
                ],
                axis=1,
            )
    xyz = rays * med[:, :, None] * k["scale"]
    return xyz, (count >= int(np.ceil(len(z) * 0.65))) & (mad <= 6), count / len(z), mad


def floor(xyz, valid):
    v, u = np.indices(valid.shape)
    H, W = valid.shape
    region = (
        valid
        & (v > 0.48 * H)
        & (v < 0.84 * H)
        & (u > 0.15 * W)
        & (u < 0.82 * W)
        & (xyz[:, :, 2] < 1.5)
    )
    candidates = xyz[region][::6]
    rng = np.random.default_rng(29)
    best = 0
    fit = None
    if len(candidates) < 200:
        raise ValueError("Not enough stable stereo samples")
    for _ in range(100):
        a, b, c = candidates[rng.integers(0, len(candidates), 3)]
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-6:
            continue
        n = n / np.linalg.norm(n) * np.sign(n[1])
        if n[1] < 0.7:
            continue
        h = n @ a
        err = np.abs(candidates @ n - h)
        score = int((err < 0.008).sum())
        if score > best:
            best = score
            fit = (n, h)
    if fit is None or best < 0.4 * len(candidates):
        raise ValueError("Unreliable ground surface")
    n, h = fit
    for _ in range(3):
        pts = candidates[np.abs(candidates @ n - h) < 0.008]
        centre = pts.mean(axis=0)
        n = np.linalg.eigh(np.cov(pts.T))[1][:, 0]
        n *= np.sign(n[1])
        h = n @ centre
    forward = np.array([0.0, 0.0, 1.0]) - n * n[2]
    forward /= np.linalg.norm(forward)
    right = np.cross(n, forward)
    return n, h, forward, right, np.std(pts @ n - h), len(pts) / len(candidates)


def assess(folder):
    xyz, ok, coverage, mad = cloud(folder)
    n, h, f, r, sigma, ratio = floor(xyz, ok)
    return (
        xyz,
        ok,
        coverage,
        mad,
        dict(
            floor_normal=n.tolist(),
            height_mm=float(h * 1000),
            floor_std_mm=float(sigma * 1000),
            inlier_ratio=ratio,
            forward=f.tolist(),
            right=r.tolist(),
        ),
    )


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        xyz, ok, c, mad, ground = assess(arg)
        print(arg, ground)
        for x, y in [
            (608, 658),
            (646, 636),
            (555, 686),
            (728, 561),
            (759, 580),
            (278, 676),
            (333, 670),
        ]:
            view = np.s_[y - 10 : y + 11, x - 10 : x + 11]
            p = xyz[view][ok[view]]
            if len(p):
                a = np.median(p, axis=0) * 1000
                print(
                    x,
                    y,
                    len(p),
                    "forward, right, height mm",
                    np.round(
                        [
                            a @ ground["forward"],
                            a @ ground["right"],
                            ground["height_mm"] - a @ ground["floor_normal"],
                        ],
                        1,
                    ),
                )
        Path(arg, "plane.json").write_text(json.dumps(ground, indent=2))
