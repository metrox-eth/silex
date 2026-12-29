import cv2
import numpy as np


def contact_axis(footprints, *, minimum_length=0.075):
    """Find a common, undirected major axis of elongated floor contours."""
    if len(footprints) != 5:
        return
    axes = []
    for points in footprints:
        if len(points) < 40 or not np.isfinite(points).all():
            return
        axis = np.linalg.eigh(np.cov(points.T))[1][:, -1]
        frame = np.column_stack((axis, [-axis[1], axis[0]]))
        length, width = np.ptp(np.percentile(points @ frame, [5, 95], axis=0), axis=0)
        if not (
            minimum_length <= length <= 0.22 and width < 0.065 and length > 1.8 * width
        ):
            return
        axes.append(np.arctan2(axis[1], axis[0]))
    mean = np.mean(np.exp(2j * np.array(axes)))
    if (
        abs(mean) < 0.99
        or np.ptp([np.median(p, axis=0) for p in footprints], axis=0).max() > 0.012
    ):
        return
    return float(np.degrees(np.angle(mean) / 2) % 180)
