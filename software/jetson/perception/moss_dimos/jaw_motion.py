"""Follow measured gripper motion past the last scheduled sample, with no new commands."""

import math


class JawMotion:
    def __init__(self, goal_m, closing):
        self.goal = goal_m
        self.closing = closing
        self.history = []

    def update(self, elapsed, gap):
        if not (math.isfinite(gap) and -0.001 <= gap <= 0.100):
            raise ValueError("Invalid measured jaw gap")
        if abs(gap - self.goal) <= 0.0006:
            return "reached"
        self.history.append((elapsed, gap))
        while len(self.history) > 1 and self.history[1][0] <= elapsed - 0.28:
            self.history.pop(0)
        span = [value for _, value in self.history]
        if (
            elapsed - self.history[0][0] >= 0.28
            and len(span) >= 4
            and max(span) - min(span) < 0.0007
        ):
            # A bulky object may hold the jaws apart. This is not evidence of a pickup.
            if self.closing and gap < 0.082:
                return "resting"
            if not self.closing and gap >= 0.084:
                return "open"
            raise RuntimeError("Jaw travel stalled before the next arm move")
        if elapsed > 3.8:
            raise RuntimeError("Jaw travel still in progress")
        return None
