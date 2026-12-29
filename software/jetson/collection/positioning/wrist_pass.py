"""SILEX stock gripper wrist replay. No motor, controller or live camera access."""

import json, sys, os
from pathlib import Path
import numpy as np
import cv2 as cv

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from jaw_fit import measure, lab
from jaw_profile import Gripper
from fastsam_gpu import gpu_model
from object_first import bounds

cv.setNumThreads(1)
G = Gripper()


def inspect(im, model):
    gap, tips = measure(im)
    row = dict(gap=gap, tips=tips, proposals=[])
    if not gap or gap < 8:
        return row
    reduced = cv.resize(im, (848, 480), interpolation=cv.INTER_AREA)
    result = model.predict(
        reduced, imgsz=640, conf=0.25, iou=0.85, retina_masks=True, verbose=False
    )[0]
    if result.masks is None:
        return row
    h, s, v = cv.split(cv.cvtColor(im, cv.COLOR_BGR2HSV))
    for box, m in zip(result.boxes, result.masks.data):
        mask = cv.resize(
            m.cpu().numpy().astype("uint8"), (1280, 720), interpolation=cv.INTER_NEAREST
        )
        x1, y1, x2, y2 = [int(x) for x in bounds(mask)]
        if (
            y2 < 210
            or x2 < 250
            or x1 > 940
            or mask.mean() > 0.72
            or mask.mean() < 0.004
        ):
            continue
        u, yy = np.nonzero(mask)
        paper = ((h >= 5) & (h <= 30) & (s > 46) & (v >= 32)) & (mask > 0)
        warm = round(float(np.sum(paper) / len(u)), 3)
        roi = paper[494:641, round(646 - gap * 0.45) : round(646 + gap * 0.45)]
        if not roi.size:
            continue
        mid = roi[:, int(0.35 * roi.shape[1]) : int(0.65 * roi.shape[1])]
        row["proposals"].append(
            dict(
                box=[x1, y1, x2, y2],
                score=round(float(box.conf.item()), 3),
                warm=warm,
                center=int(mid.sum()),
                mid_area=mid.size,
                total=int(roi.sum()),
                frac=round(float(roi.mean()), 3),
            )
        )
    return row


if __name__ == "__main__":
    os.environ.update(
        YOLO_OFFLINE="True",
        YOLO_AUTOINSTALL="False",
        YOLO_CONFIG_DIR=str(root / "yconfig"),
        MPLCONFIGDIR=str(root / "mpl"),
    )
    d = root / "positioning/pick01"
    log = {}
    with gpu_model(lab, lab / "models/FastSAM-s.pt") as model:
        for filename in sorted(d.glob("wrist*.jpg")):
            n = float(filename.name.split("-")[1])
            if not 8.90 <= n <= 13.97:
                continue
            row = inspect(cv.imread(str(filename)), model)
            print(
                filename.name,
                row["gap"],
                row["tips"],
                [
                    (p["box"], p["warm"], p["center"], p["total"])
                    for p in row["proposals"]
                    if p["warm"] > 0.15
                ],
                flush=True,
            )
            log[filename.name] = row
    (d / "open-gap.json").write_text(json.dumps(log, indent=2))
