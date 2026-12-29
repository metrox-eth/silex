"""Measured SILEX jaw control with the MOSS grasp monitor and bin sequence."""

import time
from arm import require
from moss_dimos.bin_drop import bin_routine, BIN_CLEAR_POSE, BIN_DROP_POSE
from moss_dimos.jaw_motion import JawMotion
from jaw_profile import Gripper
from jaw_cal import set_jaw

G = Gripper()


def grip(b, stop, want):
    def sample():
        stop()
        d = b.sample()[7]
        require(1422 <= d["q"] <= 2998 and not d["state"], "J8 feedback")
        return d

    d = sample()
    start = d["goal"]
    closing = want < start
    direction = "closing" if closing else "opening"
    # The MOSS jaw monitor sees measured positions through SILEX's ID 8 profile.
    monitor = JawMotion(G.gap_mm(want, direction) / 1000, closing)
    first = time.monotonic()
    require(1500 <= want <= 2800, "unmeasured jaw command")
    # Follow J8 feedback as in the workshop pickup. Only advance the goal
    # while the pads are travelling. Keep the stock RAM speed and current cap.
    last_goal = start
    mode = None
    while True:
        stop()
        now = time.monotonic()
        d = sample()
        gap = G.gap_mm(d["q"], direction)
        mode = monitor.update(now - first, gap / 1000)
        if last_goal == want and abs(d["q"] - want) <= 16 and not d["moving"]:
            break
        if closing and (mode == "resting" or d["load"] >= 220):
            set_jaw(b.bus, int(max(want, d["q"] - 10)))
            time.sleep(0.075)
            d = sample()
            break
        require(d["load"] < 230 and now - first < 3.8, "jaw resistance")
        next_goal = max(want, d["q"] - 140) if closing else min(want, d["q"] + 190)
        if (closing and next_goal < last_goal) or (
            not closing and next_goal > last_goal
        ):
            set_jaw(b.bus, int(next_goal))
            last_goal = next_goal
        time.sleep(0.02)
    print("jaw", want, d["q"], d["goal"], d["load"], mode, flush=True)
    require(d["load"] < 175 and (closing or abs(d["q"] - want) <= 20), "jaw load")
    return d["goal"]
