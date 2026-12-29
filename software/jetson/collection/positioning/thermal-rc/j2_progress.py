"""Shoulder following error on ascent. Use encoder progress, not a raw PWM gate."""


class ShoulderProgress:
    def __init__(self):
        self.best = None

    def observe(self, now, q, target):
        # 34 counts and the two-count noise band match arm.arrive.
        if q - target <= 34:
            self.best = None
        elif self.best is None or q < self.best - 2:
            self.best = q
            self.since = now
        elif now - self.since >= 0.28:
            raise RuntimeError(f"J2 stalled on lift at {q}, target {target}")
