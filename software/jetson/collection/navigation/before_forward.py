"""Compare the paper in a new D455f frame to the retained five-frame survey."""

import sys, json, os
from pathlib import Path
import numpy as np
import cv2
import pyrealsense2 as rs

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from minz import config


def check(source, out):
    folder = source / "minz"
    survey = json.loads((folder / "near-paper.json").read_text())
    x, y, u, v = np.rint(survey["source_label"]["box"]).astype(int)
    ref = cv2.imread(str(folder / "front.jpg"), 0)
    assert ref.shape == (480, 848)
    pipe = rs.pipeline()
    pipe.start(config())
    try:
        for _ in range(23):
            bundle = pipe.wait_for_frames(2000)
        rgb = np.asarray(bundle.get_color_frame().get_data()).copy()
    finally:
        pipe.stop()
    img = cv2.cvtColor(rgb, cv2.COLOR_BGR2GRAY)
    if img.shape != ref.shape:
        raise ValueError("Camera stream changed")
    val = cv2.matchTemplate(img, ref[y:v, x:u], cv2.TM_CCOEFF_NORMED)
    _, peak, _, (a, b) = cv2.minMaxLoc(val)
    report = dict(
        offset=[int(a - x), int(b - y)],
        peak=round(peak, 4),
        same=bool(peak > 0.9 and abs(a - x) <= 6 and abs(b - y) <= 6),
    )
    report["scene"] = float(cv2.matchTemplate(img, ref, cv2.TM_CCOEFF_NORMED)[0, 0])
    report["same"] = report["same"] and report["scene"] > 0.95
    cv2.imwrite(str(out.with_suffix(".jpg")), rgb)
    out.with_suffix(".json").write_text(json.dumps(report))
    print(report)
    return report["same"]


if __name__ == "__main__":
    os.umask(0o077)
    sys.exit(0 if check(Path(sys.argv[1]), Path(sys.argv[2])) else 1)
