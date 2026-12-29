"""Compare raw and official short-range depth on the same exposure, in RGB coordinates. No robot interfaces."""

import argparse, json
from pathlib import Path
import cv2
import numpy as np
import pyrealsense2 as rs


def intr(k):
    a = rs.intrinsics()
    for f in ("width", "height", "fx", "fy", "ppx", "ppy", "coeffs"):
        setattr(a, f, k[f])
    a.model = getattr(rs.distortion, k["model"].split(".")[-1])
    return a


def project(xyz, k):
    x = xyz[:, 0] / xyz[:, 2]
    y = xyz[:, 1] / xyz[:, 2]
    r = x * x + y * y
    c = k["coeffs"]
    scale = 1 + c[0] * r + c[1] * r * r + c[4] * r * r * r
    if k["model"].endswith(("inverse_brown_conrady", "modified_brown_conrady")):
        x = x * scale
        y = y * scale
        xd = x + 2 * c[2] * x * y + c[3] * (r + 2 * x * x)
        yd = y + 2 * c[3] * x * y + c[2] * (r + 2 * y * y)
    elif k["model"].endswith("brown_conrady"):
        xd = x * scale + 2 * c[2] * x * y + c[3] * (r + 2 * x * x)
        yd = y * scale + 2 * c[3] * x * y + c[2] * (r + 2 * y * y)
    elif k["model"].endswith(".none"):
        xd, yd = x, y
    else:
        raise ValueError("unsupported RGB distortion")
    return np.column_stack((xd * k["fx"] + k["ppx"], yd * k["fy"] + k["ppy"]))


def align_depth(mm, meta):
    y, x = np.nonzero(mm)
    d = meta["depth"]
    k = meta["color"]
    z = mm[y, x].astype(float) * 0.001
    if any(abs(v) > 1e-6 for v in d["coeffs"]):
        raise ValueError("native IR rays are not rectified")
    xyz = np.column_stack(
        ((x - d["ppx"]) / d["fx"] * z, (y - d["ppy"]) / d["fy"] * z, z)
    )
    rot = np.array(meta["depth_to_color_rotation_column_major"]).reshape(
        3, 3, order="F"
    )
    xyz = xyz @ rot.T + meta["depth_to_color_translation_m"]
    xyz = xyz[xyz[:, 2] > 0.02]
    uv = project(xyz, k)
    api = intr(k)
    idx = np.linspace(0, len(xyz) - 1, min(64, len(xyz)), dtype=int)
    err = (
        np.max(
            np.abs(uv[idx] - [rs.rs2_project_point_to_pixel(api, p) for p in xyz[idx]])
        )
        if len(idx)
        else 0.0
    )
    if err > 0.04:
        raise ValueError(f"projection differs from RealSense SDK by {err:.3f}px")
    u, v = np.floor(uv).astype(int).T
    H, W = k["height"], k["width"]
    out = np.full(H * W, np.inf)
    mmc = xyz[:, 2] * 1000
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        uu, vv = u + dx, v + dy
        ok = (uu >= 0) & (uu < W) & (vv >= 0) & (vv < H)
        np.minimum.at(out, vv[ok] * W + uu[ok], mmc[ok])
    out[~np.isfinite(out)] = 0
    return np.rint(out.reshape(H, W)).astype(np.uint16), float(err)
