"""Share the installed dimOS planner with the crouched collector. No launch entry point."""

from pathlib import Path
import sys
import time

from j2_progress import ShoulderProgress

sys.path.append(str(Path(__file__).resolve().parents[1] / "positioning"))
from arm_visit import arm, require, path as path, W as W, O as O, P as P


def advance(link, stop, from_q, to_q, seq):
    prev = from_q[:7]
    shoulder = ShoulderProgress()
    lifting = to_q[1] < from_q[1]

    def feedback():
        a = link.sample()
        require(arm.targets(a)[:7] == prev, "unexpected target")
        if lifting:
            shoulder.observe(time.monotonic(), a[1]["q"], prev[1])
        return a

    for dt, q in seq:
        tick = time.monotonic()
        stop()
        a = feedback()
        # A moving joint can lag under load. Wait for it to catch up before
        # advancing the spline. Stop on a stall, alarm or sustained overload.
        lag = lambda a: max(abs(d["q"] - v) for d, v in zip(a, prev))
        while lag(a) > 85:
            stop()
            require(time.monotonic() - tick < 0.40, "stalled during trajectory")
            time.sleep(0.01)
            a = feedback()
        if dt > time.monotonic() - tick:
            time.sleep(max(0, dt - (time.monotonic() - tick)))
        stop()
        link.send({i + 1: y for i, (x, y) in enumerate(zip(prev, q)) if x != y})
        prev = q
    a = arm.arrive(link, to_q, stop)
    print("reached", arm.measured(a), [d["load"] for d in a], flush=True)
    return a
