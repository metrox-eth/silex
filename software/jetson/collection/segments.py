"""Use the existing MOSS object-first pipeline with the measured SILEX camera pose."""

import json
import os
from pathlib import Path
import sys
import cv2
import numpy as np

from measure import assess

here = Path(__file__).resolve().parent
lab = Path(os.environ.get("MOSS_DEPTH_LAB", "~/moss-phase2-lab/20261129")).expanduser()

from object_first import FloorGeometry, proposals, read, grasp_mask, frames, Tracks
from fastsam_gpu import gpu_model, ENGINE_SHA


def analyze(d, model):
    frame = cv2.imread(str(d / "front.jpg"))
    camera = read(d.parent / "camera.json")
    xyz, ok, _, _, floor = assess(d)
    # The fixed MOSS transform is wrong on a crouching Go2. Express MOSS's
    # floor coordinates at the camera's ground projection and correct roll.
    nx, ny, nz = floor["floor_normal"]
    norm = np.hypot(nx, ny)
    pitch = np.degrees(np.arctan2(nz, norm))
    geom = FloorGeometry(camera, [0.0, 0.0, floor["height_mm"] / 1000], pitch)
    rot = np.array(
        [[ny / norm, -nx / norm, 0.0], [nx / norm, ny / norm, 0.0], [0.0, 0.0, 1.0]]
    )
    geom.rays = geom.rays @ rot.T
    depth = np.where(ok, np.rint(xyz[..., 2] * 1000), 0).astype("uint16")
    views, uncertain, stereo, plane = proposals(frame, depth, geom, model)
    aligned = {
        name: np.load(d.parent / name / "depth.npz")["raw"]
        for name in ("native", "minz")
    }
    pairs = d.parent / "pairs"
    if pairs.is_dir():
        tracks, samples = Tracks(), []
        for idx, image, z, _ in frames(pairs):
            if (
                image is None
                or z is None
                or not np.array_equal(z, aligned["minz"][2 * idx])
            ):
                raise ValueError("Camera pair mismatch")
            items, unknown, _, fit = proposals(image, z, geom, model)
            tracks.add(idx, items)
            samples.append(dict(frame=idx, plane=fit, items=items, unresolved=unknown))
        if len(samples) != 5:
            raise ValueError("Expected five registered pairs")
        result = dict(
            pipeline="MOSS object_first.proposals + Tracks",
            frames=samples,
            tracks=tracks.rows,
        )
        (d / "tracked.json").write_text(json.dumps(result, allow_nan=False))
        for rec in samples:
            print(
                rec["frame"],
                [a["xyxy"] for a in rec["items"]],
                "unresolved",
                [a["xyxy"] for a in rec["unresolved"]],
            )
    for v in views:
        mask = grasp_mask(v, depth.shape).astype(bool)
        v["depth_120_330_mm_pct"] = {
            name: round(
                float(np.mean((raw[:, mask] >= 120) & (raw[:, mask] <= 330))) * 100, 1
            )
            for name, raw in aligned.items()
        }
        f, left, up = v["surface_m"]
        v["forward_right_up_mm"] = np.round(
            [1000 * f, -1000 * left, 1000 * up], 1
        ).tolist()
        x1, y1, x2, y2 = v["xyxy"]
        v["partial"] = (
            x1 == 0 or y1 == 0 or x2 >= frame.shape[1] - 1 or y2 >= frame.shape[0] - 1
        )
    report = dict(
        module="MOSS object_first.proposals",
        model="FastSAM-s PyTorch"
        if os.getenv("SILEX_SEGMENTER") == "torch"
        else "FastSAM-s TensorRT",
        engine_sha256=None
        if os.getenv("SILEX_SEGMENTER") == "torch"
        else os.getenv("SILEX_ENGINE_SHA256", ENGINE_SHA),
        frame="Camera ground projection. MOSS surface_m axes are forward, left, up.",
        pitch_deg=pitch,
        ground=floor,
        refinement=plane,
        objects=views,
        rgb_only=uncertain,
        stereo=stereo,
    )
    (d / "objects.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(
        d,
        [(x["xyxy"], x["source"], x["forward_right_up_mm"]) for x in views],
        "RGB only",
        [v["xyxy"] for v in uncertain],
        flush=True,
    )


if __name__ == "__main__":
    os.environ.update(
        YOLO_OFFLINE="True",
        YOLO_AUTOINSTALL="False",
        YOLO_CONFIG_DIR=str(here / "yconfig"),
        MPLCONFIGDIR=str(here / "mpl"),
    )
    with gpu_model(lab, lab / "models/FastSAM-s.pt") as model:
        for folder in sys.argv[1:]:
            analyze(Path(folder), model)
