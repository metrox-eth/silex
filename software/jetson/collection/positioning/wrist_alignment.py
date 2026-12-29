"""Open gripper check for the brown paper on SILEX. This module cannot move hardware."""

from wrist_pass import cv, np, G, lab, root, gpu_model, measure, bounds
import os, json
from collections import deque


def band(ticks):
    # J8 is a parallel gripper. Register to the stock wrist at the measured
    # opening, not a threshold on dark tiles or the MOSS NC90 crop.
    slope = G.data["references"]["opening"]
    width = round(slope["px_per_tick"] * (ticks - slope["zero_fit_tick"]))
    if width <= 8 or width > G.data["largest_observed_px"]:
        raise ValueError("Outside optical fit")
    x0, x1 = round(646 - width * 0.45), round(646 + width * 0.45)
    return x0, 505, x1, 641


def paper_strength(im, model):
    # MOSS FastSAM GPU expects 848x480. Use the mask at original wrist scale.
    reduced = cv.resize(im, (848, 480), interpolation=cv.INTER_AREA)
    result = model.predict(
        reduced, imgsz=640, conf=0.25, iou=0.85, retina_masks=True, verbose=False
    )[0]
    if result.masks is None:
        return None
    h, s, v = cv.split(cv.cvtColor(im, cv.COLOR_BGR2HSV))
    brown = (h >= 5) & (h <= 30) & (s > 46) & (v >= 32)
    proposals = []
    for box, m in zip(result.boxes, result.masks.data):
        mask = cv.resize(
            m.cpu().numpy().astype("uint8"), (1280, 720), interpolation=cv.INTER_NEAREST
        )
        x1, y1, x2, y2 = map(int, bounds(mask))
        if not (x1 < 646 < x2 and y1 < 365 and y2 > 370):
            continue
        paper = brown & (mask > 0)
        if paper.sum() < mask.sum() * 0.5:
            continue
        proposals.append((int(paper.sum()), paper, (x1, y1, x2, y2)))
    if not proposals:
        return None
    _, p, b = max(proposals, key=lambda k: k[0])
    return p, b


def observe(im, ticks, model):
    x, y, u, v = band(ticks)
    mid = round((x + u) / 2)
    w = round((u - x) / 8)
    detector_gap, tips = measure(im)
    row = dict(
        band=[x, y, u, v],
        center_band=[mid - w, y, mid + w, v],
        observed_gap=detector_gap,
        tips=tips,
        j8=ticks,
        nominal_open_mm=round(G.gap_mm(ticks, "opening"), 2),
    )
    item = paper_strength(im, model)
    if item is None:
        return dict(row, result="no_association")
    mask, box = item
    strip = mask[y:v, mid - w : mid + w]
    hits = strip.sum(axis=1) >= max(1, w // 4)
    left = mask[y:v, x:mid]
    right = mask[y:v, mid:u]
    # Distance to the projected leading edge. One-sided evidence only.
    indices = np.flatnonzero(mask[:, mid - w : mid + w].sum(axis=1) >= max(1, w // 4))
    depth = int(indices[-1] + 1 - y) if indices.size else None
    side = "left" if left.sum() > right.sum() else "right"
    row.update(
        paper=box,
        center_rows=int(hits.sum()),
        depth_px=depth,
        left_pixels=int(left.sum()),
        right_pixels=int(right.sum()),
        side=side,
    )
    # Require support deeper than the very leading edge. This screen
    # cannot prove a grasp or map an image offset to a physical motion.
    if not hits[strip.shape[0] // 3 :].any():
        return dict(row, result="miss_in_projection")
    return dict(row, result="possible_overlap")


def replay():
    d = root / "positioning/pick01"
    data = json.loads((d / "arm.json").read_text())
    # Servo log and video have separate clocks. The 'descend' images are
    # all after full opening and before the close request in the source.
    samples = [a for a in data if a[2][7] == 2800]
    q = [a[1][7] for a in samples if a[2][1] > 2521]
    assert len(q) > 10 and min(q) == max(q)
    views = []
    with gpu_model(lab, lab / "models/FastSAM-s.pt") as model:
        for file in sorted(d.glob("wrist-*-descend.jpg")):
            row = observe(cv.imread(str(file)), q[0], model)
            row["image"] = file.name
            views.append(row)
            print(file.name, row, flush=True)
    result = decision(views)
    output = dict(
        scope="Recorded brown paper and fixed wrist mount, no motor commands",
        views=views,
        **result,
    )
    (d / "alignment.json").write_text(json.dumps(output, indent=2))
    print(result)


def decision(views):
    group = deque(maxlen=3)
    first = None
    for v in views:
        group.append(v)
        if len(group) == 3 and all(x["result"] == "miss_in_projection" for x in group):
            if first is None:
                first = group[0].get("image")
    if len(group) < 3 or any(x["result"] == "no_association" for x in group):
        status = "reobserve"
    elif all(x["result"] == "miss_in_projection" for x in group):
        status = "realign"
    else:
        status = "check_depth"
    return dict(first_miss_window=first, recommendation=status)


if __name__ == "__main__":
    os.environ.update(
        YOLO_OFFLINE="True",
        YOLO_AUTOINSTALL="False",
        YOLO_CONFIG_DIR=str(root / "yconfig"),
        MPLCONFIGDIR=str(root / "mpl"),
    )
    replay()
