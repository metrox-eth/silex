"""Find the exposed relief on the nearest recognized paper with MOSS geometry. No hardware I/O."""

import sys, json, os, cv2, numpy as np
from pathlib import Path

from object_first import read, grasp_mask, FloorGeometry
from moss_dimos.floor_support import deproject, intr
from moss_dimos.fold_contact import supported_centre
from moss_dimos.near_material import contact_axis
from proposals import iou


class IncompleteView(ValueError):
    pass


def clouds_for(root, paper):
    g = read(root / "minz/objects.json")["ground"]
    views = read(root / "minz/tracked.json")["frames"]
    cam = read(root / "camera.json")
    basis = np.array(
        [g["forward"], -np.array(g["right"]), -np.array(g["floor_normal"])]
    )
    k = intr(cam["color"])
    geom = FloorGeometry(cam, [0.0, 0.0, 0.0])
    clouds = []
    for i, row in enumerate(views):
        if row["frame"] != i or not row["items"]:
            raise IncompleteView("Track incomplete")
        item = max(row["items"], key=lambda x: iou(paper["box"], x["xyxy"]))
        if iou(item["xyxy"], paper["box"]) <= 0.6 or item["source"] != "rgb_and_depth":
            raise IncompleteView("Five-view association lost")
        depth = cv2.imread(str(root / f"pairs/f{i:02}_range_mm.png"), -1)
        if depth is None:
            raise IncompleteView("Depth missing")
        mask = grasp_mask(item, depth.shape)
        y, x = np.nonzero((depth > 120) & (depth < 400) & (mask > 0))
        p = deproject(k, geom, depth, y, x)
        q = np.column_stack((-p[:, 1], -p[:, 2], p[:, 0])) @ basis.T
        q[:, 2] += g["height_mm"] / 1000
        clouds.append(q[(q[:, 2] > 0.006) & (q[:, 2] < 0.055)])
    if len(clouds) != 5:
        raise IncompleteView("Need all five exposures")
    return clouds


if __name__ == "__main__":
    root = Path(sys.argv[1])
    doc = read(root / "minz/survey.json")
    paper = next(v for v in doc["front"] if v["name"] == "Paper")
    clouds = clouds_for(root, paper)
    report = []
    for height in [8, 12, 15, 18, 20, 22, 24, 26, 28, 30]:
        subset = [q[q[:, 2] > height * 0.001] for q in clouds]
        fold = supported_centre(subset)
        axis = contact_axis([q[:, :2] for q in subset], minimum_length=0.043)
        med = np.array([np.median(q, axis=0) for q in subset if len(q)])
        if len(med) != 5:
            continue
        measured = np.vstack(subset)
        principal = np.linalg.eigh(np.cov(measured[:, :2].T))[1][:, -1]
        uv = measured[:, :2] @ np.column_stack(
            (principal, [-principal[1], principal[0]])
        )
        dims = np.round(1000 * np.ptp(np.percentile(uv, [5, 95], axis=0), axis=0), 1)
        msg = dict(
            above=height,
            samples=list(map(len, subset)),
            median_mm=np.round(1000 * np.median(med, axis=0), 1).tolist(),
            spread_mm=np.round(1000 * np.ptp(med, axis=0), 1).tolist(),
            supported_mm=None if fold is None else np.round(fold[0] * 1000, 1).tolist(),
            axis_left_deg=axis,
            span_mm=dims.tolist(),
            pca_left_deg=round(
                np.degrees(np.arctan2(principal[1], principal[0])) % 180, 1
            ),
        )
        report.append(msg)
        print(msg)
    np.savez_compressed(
        root / "paper.npz", **{"frame" + str(i): a for i, a in enumerate(clouds)}
    )
    (root / "ridge.json").write_text(json.dumps(report, indent=2))
