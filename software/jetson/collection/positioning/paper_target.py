"""Select a visible fold that fits between the installed SILEX fingers, using MOSS five-view votes.
A report is a suggestion for alignment. It never writes a servo or commands the base.
"""

from pathlib import Path
import json, sys, math
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(Path(__file__).resolve().parents[2] / "perception")]
from moss_dimos.fold_contact import supported_centre
from jaw_profile import Gripper


def rank(frames, opening_mm):
    if len(frames) != 5 or not all(
        p.ndim == 2 and p.shape[1] == 3 and np.isfinite(p).all() for p in frames
    ):
        raise ValueError("Expected five point clouds in forward, left, up coordinates")
    if not all(len(p) for p in frames):
        return []
    variants = []
    for h in range(8, math.ceil(1000 * max(p[:, 2].max() for p in frames))):
        layer = [p[p[:, 2] > h / 1000] for p in frames]
        if min(map(len, layer)) < 35:
            continue
        fold = supported_centre(layer)
        if fold is None:
            continue
        center = fold[0] * 1000
        directions = []
        for p in layer:
            v = np.linalg.eigh(np.cov(p[:, :2].T))[1][:, -1]
            directions.append(math.atan2(v[1], v[0]))
        vote = np.mean(np.exp(2j * np.array(directions)))
        angle = np.angle(vote) * 0.5
        close = np.array([-np.sin(angle), np.cos(angle)])
        intervals = np.array(
            [
                np.percentile((p[:, :2] * 1000 - center[:2]) @ close, [5, 95])
                for p in layer
            ]
        )
        residual = opening_mm * 0.5 - np.max(np.abs(intervals))
        variants.append(
            dict(
                cut_mm=h,
                centroid_mm=np.round(center, 1).tolist(),
                axis_left_deg=round(float(np.degrees(angle)), 2),
                closing_left_deg=round(float(np.degrees(angle) + 90), 2),
                angular_agreement=round(float(abs(vote)), 5),
                per_view_span_mm=np.round(np.ptp(intervals, axis=1), 1).tolist(),
                min_side_margin_mm=round(float(residual), 2),
                support_counts=[len(p) for p in layer],
                candidate=bool(abs(vote) >= 0.985 and residual > 0),
            )
        )
    return variants


def propose(file, ticks):
    g = Gripper()
    lo, hi = g.data["measured_encoder_range"]
    if not lo <= ticks <= hi:
        raise ValueError("Outside measured gripper range")
    opening = g.gap_mm(ticks, "opening")
    with np.load(file, allow_pickle=False) as z:
        frames = [z[f"frame{i}"] for i in range(5)]
    return score(frames, str(file), ticks, opening)


def score(frames, file, ticks, opening):
    rows = rank(frames, opening)
    # Start at the lowest stable visible cross-section to retain as much material as possible.
    pick = next((s for s in rows if s["candidate"]), None)
    return dict(
        source=str(file),
        j8=ticks,
        nominal_open_mm=round(opening, 2),
        selected=pick,
        instruction="inspect_from_wrist" if pick else "reobserve",
        scans=rows,
        outputs_to_robot=0,
    )


if __name__ == "__main__":
    src = Path(sys.argv[1])
    report = propose(src / "paper.npz", int(sys.argv[2]))
    print(report["selected"])
    (src / "paper-target.json").write_text(json.dumps(report, indent=2))
