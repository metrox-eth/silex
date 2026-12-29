"""Compact passive report from the MOSS camera and object modules."""

from pathlib import Path
import sys
import json
import cv2

from jaw_fit import measure
from jaw_profile import Gripper


def summary(d):
    masks = json.loads((d / "objects.json").read_text())
    camera = json.loads((d.parent / "camera.json").read_text())
    fields = (
        "xyxy",
        "source",
        "partial",
        "forward_right_up_mm",
        "height_band_mm",
        "depth_120_330_mm_pct",
    )
    result = dict(
        motion=False,
        depth=camera["processor"],
        segmentation=masks["model"],
        pipeline=masks["module"],
        camera_height_mm=round(masks["ground"]["height_mm"], 1),
        frame="Camera ground projection. Visible surfaces only. No grasp commands.",
        surfaces=[{k: v[k] for k in fields} for v in masks["objects"]],
        unresolved_rgb_masks=len(masks["rgb_only"]),
    )
    folds = json.loads((d / "fold-replay.json").read_text())
    result["five_frame_patches"] = [
        v for v in folds["results"] if v["support_forward_right_up_mm"] is not None
    ]
    result["patch_scope"] = folds["scope"]
    for eye in ("front", "wrist"):
        result[eye] = json.loads((d / (eye + ".json")).read_text())["detections"]
    result["jaw"] = Gripper().wrist_estimate(*measure(cv2.imread(str(d / "wrist.jpg"))))
    return result


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    report = json.dumps(summary(folder), indent=2, allow_nan=False)
    (folder / "survey.json").write_text(report + "\n")
    print(report)
