import cv2
import numpy as np


def supported_centre(clouds):
    if len(clouds) != 5 or any(
        p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all() for p in clouds
    ):
        return
    usable = [p for p in clouds if len(p) >= 35]
    if len(usable) < 3:
        return
    # Give each frame one vote, even if a glint returns many extra pixels.
    median = np.median([np.median(p, axis=0) for p in usable], axis=0)
    local = [p[np.linalg.norm(p - median, axis=1) < 0.018] for p in clouds]
    stable = [l for l, p in zip(local, clouds) if len(l) >= max(30, 0.30 * len(p))]
    if len(stable) < 3:
        return
    centres = np.array([np.median(p, axis=0) for p in stable])
    # A curled face alternates between the low fold and the raised edge.
    # Reject lateral drift, and vote on height independently of mask area.
    agreement = np.abs(centres[:, 2] - np.median(centres[:, 2])) <= 0.010
    if (
        np.ptp(centres[:, :2], axis=0).max() > 0.016
        or agreement.sum() < 3
        or np.median([len(v) for v in stable]) < 70
    ):
        return
    return np.median(centres[agreement], axis=0), local
