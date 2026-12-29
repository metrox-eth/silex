"""Propose trackable physical objects in front of MOSS, independent of material or YOLO class.

The current workspace is a floor search with a stationary rover. Near objects without
enough depth are kept as unresolved image proposals. This code owns no motor interface.
"""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import time

import cv2
import numpy as np
import pyrealsense2 as rs

from proposals import iou, marked_crop
from range_replay import align_depth, intr


def read(path):
    return json.loads(path.read_text())


from functools import lru_cache


@lru_cache(maxsize=2)
def _calibrated_rays(key):
    """Only optical rays are invariant. All observations stay per frame."""
    k = json.loads(key)
    camera = intr(k)
    w, h = k["width"], k["height"]
    rays = [
        rs.rs2_deproject_pixel_to_point(camera, [float(x), float(y)], 1.0)
        for y in range(0, h, 2)
        for x in range(0, w, 2)
    ]
    out = np.asarray(rays, dtype=np.float32).reshape((h + 1) // 2, (w + 1) // 2, 3)
    out.flags.writeable = False
    return out


class FloorGeometry:
    def __init__(self, calibration, origin, pitch_deg=0.0):
        k = calibration["color"]
        w, h = k["width"], k["height"]
        self.origin = np.asarray(origin, float)
        angle = np.deg2rad(pitch_deg)
        self.cos_pitch = np.cos(angle)
        self.sin_pitch = np.sin(angle)
        self.shape = (h, w)
        self.rays = _calibrated_rays(json.dumps(k, sort_keys=True, allow_nan=False))

    def update(self, depth):
        d = depth[::2, ::2] * 0.001
        opt = self.rays * d[:, :, None]
        forward = self.cos_pitch * opt[:, :, 2] - self.sin_pitch * opt[:, :, 1]
        height = -self.sin_pitch * opt[:, :, 2] - self.cos_pitch * opt[:, :, 1]
        xyz = self.origin + np.stack((forward, -opt[:, :, 0], height), axis=2)
        self.xyz = xyz
        self.depth = d
        nearby = (d >= 0.12) & (d <= 0.80) & (np.abs(xyz[:, :, 1]) < 0.60)
        # The mechanical floor is z=0. Refine a small tilt only where the
        # stereo camera actually measures the floor over a broad area.
        near_plane = nearby & (np.abs(xyz[:, :, 2]) < 0.020)
        pts = xyz[near_plane][::3]
        self.floor = {"method": "mount geometry", "rms_mm": None}
        plane = np.zeros(3)
        if len(pts) >= 110 and np.ptp(pts[:, 0]) > 0.2 and np.ptp(pts[:, 1]) > 0.22:
            design = np.column_stack([pts[:, 0] - 0.4, pts[:, 1], np.ones(len(pts))])
            subset = np.ones(len(pts), bool)
            for _ in range(3):
                fit = np.linalg.lstsq(design[subset], pts[subset, 2], rcond=None)[0]
                resid = pts[:, 2] - design @ fit
                med = np.median(resid[subset])
                mad = np.median(np.abs(resid[subset] - med))
                subset = np.abs(resid - med) < max(0.0035, 2.5 * mad)
                if subset.sum() < 70:
                    break
            if (
                subset.sum() >= 70
                and np.max(np.abs(fit[:2])) < 0.066
                and abs(fit[2]) < 0.014
            ):
                plane = fit
                self.floor = {
                    "method": "stereo plane",
                    "points": int(subset.sum()),
                    "rms_mm": round(
                        float(1000 * np.sqrt(np.mean(resid[subset] ** 2))), 1
                    ),
                }
        self.height = xyz[:, :, 2] - (
            plane[0] * (xyz[:, :, 0] - 0.4) + plane[1] * xyz[:, :, 1] + plane[2]
        )
        self.near = nearby & (d <= 0.55) & (np.abs(xyz[:, :, 1]) < 0.42)
        self.relief = self.near & (self.height > 0.012) & (self.height < 0.22)

    def measured_centre(self, mask):
        """Return the median measured surface near the original mask's centroid, in chassis metres."""
        mask = np.asarray(mask, dtype=np.uint8)
        moments = cv2.moments(mask, binaryImage=True)
        if not moments["m00"]:
            return None
        cx, cy = (moments[key] / moments["m00"] for key in ("m10", "m01"))
        if not mask[round(cy), round(cx)]:
            return None
        y, x = np.where(self.relief & (mask[::2, ::2] != 0))
        if len(x) < 12:
            return None
        distance = np.hypot(2 * x - cx, 2 * y - cy)
        nearest = np.argsort(distance)[:32]
        _, _, width, _ = cv2.boundingRect(mask)
        if np.median(distance[nearest]) >= 0.22 * width:
            return None
        return np.median(self.xyz[y[nearest], x[nearest]], axis=0)

    def describe(self, mask):
        inner = (
            cv2.erode(mask.astype(np.uint8), np.ones((5, 5), np.uint8))[::2, ::2] > 0
        )
        if inner.sum() < 24:
            return None
        selected = inner & self.relief
        valid = inner & (self.depth > 0.0)
        count = int(selected.sum())
        if count < 30:
            return None
        if count < 0.045 * inner.sum():
            # Missing disparity is common on crumpled paper. Recover a sparse
            # mask only when the centre is on material and at least one fifth
            # of the measured interior lies above the floor.
            if count < 0.20 * valid.sum() or self.measured_centre(mask) is None:
                return None
        pts = self.xyz[selected]
        heights = self.height[selected]
        # A passing arm, a chair seat or a board on a table is not a
        # floor-supported target on this rover. Retain such masks outside
        # the pick queue as they can still be useful for re-observation.
        low, top = np.quantile(heights, [0.10, 0.94])
        if low > 0.065 or top < 0.018:
            return None
        med = np.median(pts, axis=0)
        spread = np.quantile(pts, 0.90, axis=0) - np.quantile(pts, 0.10, axis=0)
        if max(spread[:2]) > 0.31:
            return None
        return dict(
            surface_m=np.round(med, 4).tolist(),
            height_band_mm=np.round(1000 * np.array([low, top]), 1).tolist(),
            relief_samples=int(len(pts)),
            relief_fraction=round(selected.sum() / inner.sum(), 3),
            valid_fraction=round(valid.sum() / inner.sum(), 3),
        )

    def stereo_shapes(self):
        # Metric relief supplies an independent fallback when the RGB proposals
        # miss an unfamiliar item. A partial surface does not define a jaw width.
        support = (self.relief * 255).astype("uint8")
        support = cv2.morphologyEx(
            support,
            cv2.MORPH_CLOSE,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)),
        )
        support = cv2.morphologyEx(support, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        contours, _ = cv2.findContours(
            support, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        out = []
        for points in contours:
            if cv2.contourArea(points) < 75:
                continue
            poly = (2 * cv2.approxPolyDP(points, 1.0, True)).reshape(-1, 2)
            mask = np.zeros(self.shape, np.uint8)
            cv2.fillPoly(mask, [poly], 1)
            info = self.describe(mask)
            if info:
                out.append((mask, info))
        return sorted(out, key=lambda r: r[1]["relief_samples"], reverse=True)


def polygon_for(mask):
    polygons, _ = cv2.findContours(
        mask.astype("uint8"), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    p = max(polygons, key=cv2.contourArea)
    return cv2.approxPolyDP(p, 1.6, True).reshape(-1, 2).tolist()


def bounds(mask):
    x, y, w, h = cv2.boundingRect(mask.astype("uint8"))
    return [x, y, x + w, y + h]


def encode_grasp_mask(mask, box):
    x0, y0, x1, y1 = box
    ok, buffer = cv2.imencode(".png", mask[y0:y1, x0:x1].astype(np.uint8))
    if not ok:
        raise ValueError("Could not encode the grasp mask")
    return base64.b64encode(buffer).decode("ascii")


def grasp_mask(view, shape):
    mask = np.zeros(shape, dtype=np.uint8)
    if "mask_png" not in view:  # Recordings before December 5 only stored the exterior.
        cv2.fillPoly(mask, [np.int32(view["polygon"])], 1)
        return mask
    x0, y0, x1, y1 = view["xyxy"]
    if not (0 <= x0 < x1 <= shape[1] and 0 <= y0 < y1 <= shape[0]):
        raise ValueError("Mask bounds differ from the depth image")
    data = base64.b64decode(view["mask_png"], validate=True)
    roi = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if roi is None or roi.shape != (y1 - y0, x1 - x0):
        raise ValueError("Mask dimensions differ from its bounds")
    mask[y0:y1, x0:x1] = roi != 0
    return mask


def same_surface(a, b):
    overlap = np.count_nonzero(a[0] & b[0])
    min_area = min(np.count_nonzero(a[0]), np.count_nonzero(b[0]))
    if overlap < 0.76 * min_area:
        return False
    return np.linalg.norm(np.subtract(a[1]["surface_m"], b[1]["surface_m"])) < 0.055


def proposals(image, depth, geom, segmenter):
    geom.update(depth)
    stereo = geom.stereo_shapes()
    (prediction,) = segmenter.predict(
        image, imgsz=640, conf=0.25, iou=0.85, retina_masks=True, verbose=False
    )
    rich = []
    unresolved = []
    if prediction.masks is not None:
        for axis, raw in zip(prediction.boxes, prediction.masks.data):
            mask = raw.cpu().numpy().astype(np.uint8)
            area = mask.sum() / mask.size
            if not 0.001 < area < 0.48:
                continue
            geom_info = geom.describe(mask)
            if geom_info:
                rich.append((mask, geom_info, "rgb_and_depth"))
            else:
                # A candidate with few depth returns can be transparent or flat.
                # Keep its crop for a different view only if it lies at the near floor horizon.
                if bounds(mask)[3] > 0.58 * image.shape[0]:
                    unresolved.append(
                        dict(
                            xyxy=bounds(mask),
                            polygon=polygon_for(mask),
                            state="RGB only",
                        )
                    )
    # Group nested outlines of the same measured surface. A reflection can
    # enlarge an RGB outline dramatically while adding no solid material.
    # Prefer the smallest outline retaining 95% of the best-supported mask's
    # independent above-floor points. A printed label cannot replace a whole
    # container when most of its measured surface lies outside that label.
    rich.sort(key=lambda a: np.count_nonzero(a[0]), reverse=True)
    groups = []
    for candidate in rich:
        for group in groups:
            if same_surface(candidate, group[0]):
                group.append(candidate)
                break
        else:
            groups.append([candidate])
    accepted = []
    for group in groups:
        support = [(item[0][::2, ::2] > 0) & geom.relief for item in group]
        evidence = max(support, key=np.count_nonzero)
        eligible = [
            item
            for item, seen in zip(group, support)
            if np.count_nonzero(evidence & seen) >= 0.95 * np.count_nonzero(evidence)
        ]
        accepted.append(min(eligible, key=lambda item: np.count_nonzero(item[0])))
    for mask, info in stereo:
        if not any(
            np.count_nonzero(mask & r[0]) > 0.36 * np.count_nonzero(mask)
            for r in accepted
        ):
            accepted.append((mask, info, "depth_partial"))
    out = []
    for mask, info, source in accepted:
        box = bounds(mask)
        out.append(
            dict(
                xyxy=box,
                polygon=polygon_for(mask),
                mask_png=encode_grasp_mask(mask, box),
                source=source,
                **info,
            )
        )
    return (
        out,
        unresolved,
        [dict(xyxy=bounds(m), polygon=polygon_for(m), **i) for m, i in stereo],
        geom.floor,
    )


class Tracks:
    def __init__(self):
        self.rows = []

    def add(self, frame, items):
        used = set()
        for item in sorted(items, key=lambda a: -a["relief_samples"]):
            choices = []
            for i, tr in enumerate(self.rows):
                last = tr["views"][-1]
                if i in used or frame - last["frame"] > 2:
                    continue
                distance = np.linalg.norm(
                    np.subtract(item["surface_m"], last["surface_m"])
                )
                j = iou(last["xyxy"], item["xyxy"])
                if distance < 0.04 and j > 0.33:
                    choices.append((j - distance * 3, i))
            if choices:
                idx = max(choices)[1]
            else:
                idx = len(self.rows)
                self.rows.append({"id": idx, "views": []})
            self.rows[idx]["views"].append(dict(frame=frame, **item))
            used.add(idx)


def frames(folder):
    if (folder / "samples.json").exists():
        meta = read(folder / "camera.json")
        for i, s in enumerate(read(folder / "samples.json")):
            yield (
                i,
                cv2.imread(str(folder / f"f{i:02d}_nose.jpg")),
                cv2.imread(str(folder / f"f{i:02d}_range_mm.png"), -1),
                meta,
            )
    else:
        meta = read(folder / "manifest.json")
        for f in meta["frames"]:
            i = f["id"]
            d = cv2.imread(str(folder / f"f{i:03d}_vendor_mm.png"), -1)
            if d is None:
                raise ValueError("missing enhanced depth")
            depth, _ = align_depth(d, meta)
            yield i, cv2.imread(str(folder / f"f{i:03d}_color.png")), depth, meta
