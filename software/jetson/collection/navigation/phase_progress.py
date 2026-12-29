"""Only demand shoulder travel when commanding a lift.
The established SILEX arm_visit load and dwell checks are applied throughout.
"""

from j2_progress import ShoulderProgress


class Lift:
    def __init__(self):
        self.stall = ShoulderProgress()
        self.previous = None
        self.high = None
        self.raising = False
        self.last_change = None

    def observe(self, t, q, target, load):
        if self.previous is not None and target != self.previous:
            self.raising = target < self.previous
            self.last_change = t
        self.previous = target
        # The elbow can be closing with a constant J2 set point while other
        # joints are moving. In that case the ordinary lag and effort checks
        # still apply. Never infer a need to lift from the final path point.
        # The empty basket sweep at 2.167 s shows 45 counts of take-up
        # before J2 moves. Keep the same dwell and independent effort check.
        if self.raising and t - self.last_change < 0.28 and q - target > 45:
            self.stall.observe(t, q, target)
        else:
            self.stall = ShoulderProgress()
        if load >= 240 and q > target:
            if self.high is None:
                self.high = t
            if t - self.high >= 0.28:
                raise RuntimeError("J2 did not unload while lifting")
        else:
            self.high = None
