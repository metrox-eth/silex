"""Cross-check the two visible jaw tips against their top silhouettes in real wrist images."""

import cv2
import numpy as np


def top_of_pad(image, approximate, side):
    cx, cy = map(int, approximate)
    x0, y0 = cx - 55, cy - 44
    patch = image[y0 : cy + 63, x0 : cx + 56].astype("float32")
    if patch.shape != (107, 111, 3):
        return None
    yy, xx = np.indices(patch.shape[:2])
    dx, dy = xx - (cx - x0), yy - (cy - y0)
    direction = -1 if side == 0 else 1
    seed = (dy >= 29) & (dy <= 51) & (dx * direction >= 4) & (dx * direction <= 23)
    background = (dy <= -27) & (abs(dx) < 30)
    B, G, R = patch.transpose(2, 0, 1)
    light = 0.114 * B + 0.587 * G + 0.299 * R
    chroma = (B - R) / (B + G + R + 1)
    material = np.median(light[seed])
    floor = np.percentile(light[background], 65)
    contrast = floor - material
    if contrast < 18:
        return None
    thresh = material + 0.52 * contrast
    min_chroma = max(0.013, np.percentile(chroma[seed], 12) - 0.048)
    binary = np.uint8((light < thresh) & (chroma >= min_chroma))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(binary)
    ids = labels[seed]
    ids = ids[ids != 0]
    if len(ids) < 0.60 * seed.sum():
        return None
    label = int(np.argmax(np.bincount(ids)))
    obj = labels == label
    if np.mean(obj[seed]) < 0.65 or np.mean(obj[background]) > 0.09:
        return None
    edge_y, edge_x = np.nonzero(obj)
    top = int(edge_y.min())
    if top < 3 or top > 67:
        return None
    strip = edge_x[edge_y <= top + 3]
    if not 3 <= len(np.unique(strip)) <= 37:
        return None
    x = int(round(np.median(strip)))
    y = top + 1
    if abs(x + x0 - cx) > 25:
        return None
    lower = edge_x[edge_y == top + 18]
    if len(lower) < 10 or np.ptp(lower) > 60:
        return None
    return dict(
        tip=[x + x0, y + y0],
        contrast=round(float(contrast), 1),
        span_top_px=len(np.unique(strip)),
        span_below_px=int(np.ptp(lower) + 1),
        seed_fraction=round(float(np.mean(obj[seed])), 2),
    )
