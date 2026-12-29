"""Track candidate objects locally during one stationary view. One decision per stable track."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def iou(a, b):
    x = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    y = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    overlap = x * y
    return overlap / max(
        1, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - overlap
    )


def consistent_tracks(primary, backup=None):
    tracks = []
    alternate = {r["id"]: r["detections"] for r in (backup or {}).get("frames", [])}
    for row in primary["frames"]:
        frame = row["id"]
        group = []
        for d in sorted(row["detections"], key=lambda x: -x["conf"]):
            if d["conf"] < 0.20 or not d["polygon"]:
                continue
            # Wrapping paper can produce two nested masks in one image. Do not merge adjacent items just because boxes intersect.
            same = False
            for prior in group:
                overlap = iou(d["xyxy"], prior["xyxy"])
                if overlap < 0.35 or (d["label"] != prior["label"] and overlap < 0.72):
                    continue
                a, b = d["xyxy"], prior["xyxy"]
                x0, y0 = min(a[0], b[0]), min(a[1], b[1])
                shape = (max(a[3], b[3]) - y0 + 2, max(a[2], b[2]) - x0 + 2)
                masks = []
                for obj in (d, prior):
                    mask = np.zeros(shape, np.uint8)
                    cv2.fillPoly(
                        mask, [np.array(obj["polygon"], dtype=np.int32) - [x0, y0]], 1
                    )
                    masks.append(mask)
                if (
                    np.count_nonzero(masks[0] & masks[1])
                    / max(1, min(np.count_nonzero(m) for m in masks))
                    > 0.78
                ):
                    same = True
                    break
            if not same:
                group.append(dict(d, source="mask"))
        for d in sorted(alternate.get(frame, []), key=lambda x: -x["conf"]):
            if d["conf"] >= 0.30 and not any(
                iou(d["xyxy"], p["xyxy"]) > 0.35 for p in group
            ):
                group.append(dict(d, source="box"))
        used = set()
        for d in sorted(group, key=lambda x: -x["conf"]):
            eligible = [
                (iou(d["xyxy"], t["views"][-1]["xyxy"]), t["id"])
                for t in tracks
                if t["id"] not in used and frame - t["views"][-1]["frame"] <= 3
            ]
            overlap, ix = max(eligible, default=(0, -1))
            if overlap < 0.38:
                ix = len(tracks)
                tracks.append({"id": ix, "views": []})
            tracks[ix]["views"].append(dict(frame=frame, **d))
            used.add(ix)
    return [
        t
        for t in tracks
        if len(t["views"]) >= max(3, (len(primary["frames"]) + 1) // 2)
    ]


def marked_crop(image, b):
    h, w = image.shape[:2]
    x, y, u, v = b
    side = max(80, round(max(u - x, v - y) * 1.40))
    cw, ch = min(w, side), min(h, side)
    left = min(max(0, (x + u - cw) // 2), w - cw)
    top = min(max(0, (y + v - ch) // 2), h - ch)
    crop = image[top : top + ch, left : left + cw].copy()
    length = max(5, int(min(u - x, v - y) * 0.17))
    for xi, dx in ((x, 1), (u, -1)):
        for yi, dy in ((y, 1), (v, -1)):
            a, b = xi - left, yi - top
            cv2.line(crop, (a, b), (a + dx * length, b), (240, 0, 255), 2)
            cv2.line(crop, (a, b), (a, b + dy * length), (240, 0, 255), 2)
    if min(crop.shape[:2]) < 280:
        factor = 280 / min(crop.shape[:2])
        crop = cv2.resize(
            crop, None, fx=factor, fy=factor, interpolation=cv2.INTER_CUBIC
        )
    return crop
