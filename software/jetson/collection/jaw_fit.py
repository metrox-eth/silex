"""Calibrate the installed stock J8, independently of the MOSS NC90 actuator."""

from pathlib import Path
import os, json, sys, numpy as np, cv2 as cv

lab = Path(os.environ.get("MOSS_DEPTH_LAB", "~/moss-phase2-lab/20261129")).expanduser()

from jaw_silhouette import top_of_pad

cv.setNumThreads(1)
root = Path("jaw")


def measure(im):
    if im is None or im.shape != (720, 1280, 3):
        return None, None
    # Median of the opening over the inner edges of both black jaw pads.
    mono = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
    spans = []
    for y in range(611, 642, 2):
        v = np.median(mono[y - 2 : y + 3], axis=0)
        left = np.where(v[320:648] < 58)[0]
        right = np.where(v[648:990] < 58)[0]
        if left.size and right.size:
            spans.append(648 + right[0] - 320 - left[-1] - 1)
    if not spans:
        return None, None
    width = round(float(np.median(spans)), 2)
    # SILEX's wrist camera sees the upper edge around row 500. Use MOSS's original
    # pad silhouette code on this geometry. Only return pairs of confirmed tips.
    pair = []
    for side in (0, 1):
        x0 = 646 + int((width / 2 + 8) * (-1 if side == 0 else 1))
        fit = None
        for off in (0, -8, 8, -16, 16):
            fit = top_of_pad(im, (x0 + off, 500), side)
            if fit:
                break
        if fit:
            pair.append([int(x) for x in fit["tip"]])
    return width, pair if len(pair) == 2 else None


def compute():
    rows = []
    for n in ["span", "repeat"]:
        values = json.load(open(root / n / "samples.json"))
        for a in values:
            f = root / n / a["image"]
            w, pair = measure(cv.imread(str(f)))
            row = dict(
                file=str(f),
                actual=a["actual"],
                command=a["goal"],
                load=a["load"],
                gap_px=w,
                moss_tips=pair,
            )
            print(n, a["actual"], w, pair)
            rows.append(row)
    return rows


if __name__ == "__main__":
    rows = compute()
    (root / "optical.json").write_text(json.dumps(rows, indent=2))
