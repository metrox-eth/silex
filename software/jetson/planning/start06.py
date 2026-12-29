"""Only simulate. Determine the local lift direction at the measured support."""

from pathlib import Path
import sys

from local_geometry import *
from coarse_bin import points
from side_arc import rad


def detail(x):
    q = read_pose(list(x))
    mm = metrics(q)
    p, d = points(rad(np.array(x[:7]))[None])
    cam = p[-2, 0] + 42 * d[0, :, 1] + 74 * d[0, :, 2]
    return np.round(
        [*mm["point_mm"], *mm["lowest_by_jaw_mm"], mm["shoulder_Nm"], *cam], 2
    )


x = np.array([q["q"] for q in read(Path("navigation/passive06.json"))])
