"""Run MOSS depth support and footprint tests on registered SILEX views."""

import sys
import os
from pathlib import Path
import json
import numpy as np
import cv2

lab = Path(os.environ.get("MOSS_DEPTH_LAB", "~/moss-phase2-lab/20261129")).expanduser()
sys.path[:0] = [
    str(Path(__file__).resolve().parents[0] / "perception"),
    str(Path(__file__).resolve().parents[1] / "perception"),
]
from moss_dimos.fold_contact import supported_centre
from moss_dimos.near_material import contact_axis
from proposals import iou
from moss_dimos.floor_support import deproject, intr
from object_first import FloorGeometry, grasp_mask, read


def replay(d):
    doc = read(d / "objects.json")
    camera = read(d.parent / "camera.json")
    k = intr(camera["color"])
    level = FloorGeometry(camera, [0.0, 0.0, 0.0], 0.0)
    g = doc["ground"]
    # Map level forward/left/up from MOSS to the measured Go2 camera orientation.
    basis = np.array(
        [g["forward"], -np.array(g["right"]), -np.array(g["floor_normal"])]
    )
    depth = np.load(d / "depth.npz")["raw"]
    path = d / "tracked.json"
    tracking = read(path) if path.exists() else None
    if (d.parent / "pairs").exists() and not tracking:
        raise ValueError("Run MOSS segmentation on the paired frames first")
    if tracking:
        stamps = read(d.parent / "pairs/samples.json")
        if (
            len(stamps) != 5
            or len(tracking["frames"]) != 5
            or any(abs(p["skew_ms"]) > 101 for p in stamps)
            or any(
                not np.all(np.diff([p[key] for p in stamps]) > 0)
                for key in ("rgb_ts", "depth_ts")
            )
        ):
            raise ValueError("Incomplete or unordered MOSS inputs")
    result = []
    for item in doc["objects"] + doc["rgb_only"]:
        samples, boxes = [], []
        for idx, frame in enumerate(depth[::2]):
            segment = item
            if tracking:
                view = tracking["frames"][idx]
                ranked = [
                    (iou(v["xyxy"], item["xyxy"]), v)
                    for v in view["items"] + view["unresolved"]
                ]
                overlap, segment = max(ranked, key=lambda t: t[0], default=(0, None))
                if overlap <= 0.33:
                    boxes.append(None)
                    samples.append(np.empty((0, 3)))
                    continue
            boxes.append(segment["xyxy"])
            mask = (
                cv2.erode(
                    grasp_mask(segment, depth.shape[1:]), np.ones((5, 5), np.uint8)
                )
                > 0
            )
            iy, ix = np.nonzero(mask & (frame > 120) & (frame < 290))
            if len(ix):
                a = deproject(k, level, frame, iy, ix)
                xyz = np.column_stack((-a[:, 1], -a[:, 2], a[:, 0])) @ basis.T
                xyz[:, 2] += g["height_mm"] * 0.001
                samples.append(xyz[(xyz[:, 2] > 0.010) & (xyz[:, 2] < 0.054)])
            else:
                samples.append(np.empty((0, 3)))
        value = supported_centre(samples)
        axis = contact_axis([cloud[:, :2] for cloud in samples]) if tracking else None
        dimensions = None
        if axis is not None:
            a = np.deg2rad(axis)
            basis_xy = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
            dims = np.array(
                [
                    np.ptp(
                        np.percentile(pts[:, :2] @ basis_xy, [5, 95], axis=0), axis=0
                    )
                    * 1000
                    for pts in samples
                ]
            )
            dimensions = np.round(dims, 1).tolist()
        result.append(
            dict(
                box=item["xyxy"],
                boxes=boxes,
                major_deg_from_forward_toward_right=None
                if axis is None
                else round((-axis) % 180, 2),
                visible_p05_p95_length_width_mm=dimensions,
                source=item.get("source", "rgb_only"),
                counts=[len(c) for c in samples],
                support_forward_right_up_mm=None
                if value is None
                else np.round(value[0] * [1000, -1000, 1000], 1).tolist(),
            )
        )
    (d / "fold-replay.json").write_text(
        json.dumps(
            dict(
                method="moss_dimos.fold_contact.supported_centre",
                frames=[0, 2, 4, 6, 8],
                scope=(
                    "Individual FastSAM and stereo proposals for five exposures. Only visible relief. No object ID or grasp inferred."
                    if tracking
                    else "Historical single-mask replay. No grasp or object ID inferred."
                ),
                results=result,
            ),
            indent=2,
        )
    )
    print(d, [(x["box"], x["support_forward_right_up_mm"]) for x in result])


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        replay(Path(arg))
