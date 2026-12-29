"""Staged crouched collector. Shares the dimOS path generator, bus and stall handling.
Importing this file never opens a port. Only an existing, already active session can
request a return. A raw passive reference is never a servo target.
"""

import time
from statistics import median

from rest_motion import arm, require, path, advance, W, O, P

# Engineering choice for this trial. The limit itself comes from each servo.
LEAD_C = 10
# Tested in park_study.py from the two manually taught poses.
gravity = list(arm.REFERENCES["poses"]["GRAVITY_REST"]["median"])
gravity[3] = min(gravity[3], arm.LIMITS[3][1])
APPROACH = tuple(round(0.2 * a + 0.8 * b) for a, b in zip(O, gravity))


class ReturnRequested(RuntimeError):
    """Normal operation yields once. A second task cannot replay the interrupted move."""


def confirm(i, d, limit, read):
    """Confirm a suspect ADC packet independently. An alarm always wins."""
    warn = limit - LEAD_C
    if 107 <= d["v"] <= 126 and 0 < d["temp"] < warn:
        return
    values = []
    # Space short reads to avoid polling the same transient packet. A
    # confirmed warm reading requests return. Do not retry an alarm.
    for n in range(12):
        time.sleep(0.008)
        v, t, _, status = read(i, 62, 4)
        require(not status, f"J{i} alarm {status}")
        require(0 < t and 107 <= v <= 126, f"J{i} invalid independent feedback")
        values.append(t)
        if len(values) >= 2 and min(values[-2:]) >= limit:
            raise RuntimeError(f"J{i} thermal limit")
        if len(values) >= 5 and max(values[-5:]) - min(values[-5:]) <= 2:
            require(max(values[-5:]) < limit, f"J{i} thermal limit")
            d.update(v=v, temp=max(median(values[-5:]), values[-1]))
            return
    raise RuntimeError(f"J{i} unstable temperature {values}")


class ThermalBus(arm.Bus):
    """Read the maximum temperature once per servo. No register writes here."""

    returning = False
    finished = False

    def __init__(self, port):
        super().__init__(port)
        self.limits = tuple(self.read(j, 13, 1)[0] for j in arm.IDS)
        require(
            all(LEAD_C < t <= 70 for t in self.limits),
            "Check the servo thermal profile",
        )

    def sample(self):
        require(not self.finished, "Thermal session closed")
        frames = []
        hot = []
        for i, limit in zip(arm.IDS, self.limits):
            a = self.read(i, 40, 10)
            c = self.read(i, 56, 11)
            d = arm.decode(i, list(a) + [0] * 6 + list(c))
            require(
                not d["state"] and d["on"] == 1,
                f"J{i} alarm {d['state']} torque {d['on']}",
            )
            require(
                0 < d["cap"] <= arm.profile.CAP and d["load"] <= arm.profile.CAP,
                f"J{i} effort",
            )
            confirm(i, d, limit, self.read)
            if d["temp"] >= limit - LEAD_C:
                hot.append((i, d["temp"]))
            frames.append(d)
        self.check_effort(frames, time.monotonic())
        if hot and not self.returning:
            raise ReturnRequested(f"Temperature confirmed {hot}")
        return frames


def route(a):
    """Choose a path only from an unloaded, settled reference. Preserve J8."""
    require(
        len(a) == 8 and all(d["on"] == 1 and not d["state"] for d in a),
        "Arm unavailable",
    )
    require(
        all(not d["moving"] and d["load"] < arm.profile.OVERLOAD * 10 for d in a),
        "Moving or loaded joint",
    )
    q = arm.targets(a)
    require(arm.matches(arm.measured(a), q, 34), "Arm not settled")
    require(q[7] in (2450, 2452), "Jaw outside empty travel setting")
    for start in (W, O, P):
        if q[:7] == start[:7]:
            steps = (O, APPROACH) if start == W else (APPROACH,)
            return [q] + [v[:7] + (q[7],) for v in steps]
    raise RuntimeError("No tested return path for the current arm position")


def supervise(link, stop, task, park_clear):
    """Inside an existing collection session, yield on heat and abandon the task.
    park_clear checks the current base and payload state. No reconnect or torque control.
    """
    require(not link.bus.returning and not link.bus.finished, "Thermal session closed")
    try:
        try:
            return task()
        except ReturnRequested as warning:
            link.bus.returning = True
            stop()
            require(park_clear(), "Base must be down and stationary, gripper empty")
            steps = route(link.sample())

            def poll():
                stop()
                require(park_clear(), "Base or gripper state changed")

            for x, y in zip(steps, steps[1:]):
                advance(link, poll, x, y, path(x, y))
            final = link.sample()
            require(
                arm.targets(final) == steps[-1]
                and arm.matches(arm.measured(final), steps[-1], 34)
                and not any(d["moving"] for d in final),
                "Rest approach not held",
            )
            link.bus.finished = True
            return {
                "state": "AT_REST_APPROACH",
                "reason": str(warning),
                "q": arm.measured(final),
                "torque_released": False,
            }
    except BaseException:
        link.bus.finished = True
        link.halt(range(1, 8))
        raise
