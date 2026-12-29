"""Test a left-hand detour from the elbow-first lift to the bin. No device commands."""

from coarse_bin import *
from envelope import ref

arc = np.array(ref["joint_limits"][:7])
rad = lambda u: (
    bounds[:, 0] + (u - arc[:, 0]) * np.ptp(bounds, axis=1) / np.ptp(arc, axis=1)
)
ticks = lambda q: np.rint(
    (q - bounds[:, 0]) * np.ptp(arc, axis=1) / np.ptp(bounds, axis=1) + arc[:, 0]
).astype(int)


def calibrated():
    for j in (4, 6):
        bounds[j, :] = (arc[j] - 2048) * np.pi / 2048


calibrated()
lo, hi = bounds.T
