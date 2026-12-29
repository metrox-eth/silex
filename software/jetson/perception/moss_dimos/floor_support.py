import cv2
import numpy as np
import pyrealsense2 as rs
from range_replay import intr as intr


def deproject(camera, geom, depth, y, x):
    optical = np.array(
        [
            rs.rs2_deproject_pixel_to_point(camera, [float(i), float(j)], 1.0)
            for i, j in zip(x, y)
        ]
    ) * (depth[y, x, None] * 0.001)
    right, down, forward = optical.T
    co, si = geom.cos_pitch, geom.sin_pitch
    return geom.origin + np.column_stack(
        (co * forward - si * down, -right, -si * forward - co * down)
    )
