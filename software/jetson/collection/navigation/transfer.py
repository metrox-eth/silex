"""Only for the elevated arm transfer, after the normal, monitored dimOS ascent."""

import time

REFERENCE = (2076, 2152, 1959, 2837, 2054, 1749, 2050)
NOMINAL = (2076, 2110, 1939, 2840, 2052, 1750, 2045)


RIM = (2084, 1383, 1495, 1536, 463, 2397, 1871)
OBSERVED_RIM = (2082, 1342, 1485, 1533, 469, 2408, 1868)
EMPTY_TRANSFER = (2079, 2152, 1942, 2837, 2048, 1749, 2050)
HOLD = {NOMINAL: REFERENCE, RIM: OBSERVED_RIM}
# The predicted offset is specific to the two fingertip models and this approach.
CROSS = (1932, 3030, 1636, 1578, 1883, 2561, 3035)
HOLD[CROSS] = tuple(t + v for t, v in zip(CROSS, (9, 4, 30, 22, 4, 8, 2)))


def plateau(frames, goal):
    if tuple(goal[:7]) not in HOLD or len(frames) < 3:
        return False
    for frame in frames[-3:]:
        if tuple(d["goal"] for d in frame) != tuple(goal):
            return False
        if not all(d["on"] and not d["state"] and d["load"] < 250 for d in frame):
            return False
        poses = (
            (REFERENCE, EMPTY_TRANSFER)
            if tuple(goal[:7]) == NOMINAL
            else (HOLD[tuple(goal[:7])],)
        )
        if not any(
            all(abs(d["q"] - ref) <= 12 for d, ref in zip(frame, pose))
            for pose in poses
        ):
            return False
        if abs(frame[-1]["q"] - goal[7]) > 34:
            return False
    return all(
        max(q) - min(q) <= 3 for q in zip(*[[d["q"] for d in a] for a in frames[-3:]])
    )


def transfer_goal(link, goal, stop, arm, require):
    if tuple(goal[:7]) not in HOLD:
        return goal
    t0 = time.monotonic()
    samples = []
    while time.monotonic() - t0 < arm.profile.SETTLE:
        stop()
        a = link.sample()
        require(arm.targets(a) == goal, "Changed target")
        if all(abs(d["q"] - v) <= 34 and not d["moving"] for d, v in zip(a, goal)):
            return goal
        samples.append(a)
        if plateau(samples, goal):
            stop()
            if tuple(goal[:7]) != NOMINAL:
                # Preserve the measured holding effort. Do not reset the target
                # and let the shoulder sag while releasing the paper.
                print("Measured tool hold", arm.measured(a), flush=True)
                return None
            held = arm.measured(a)[:7] + goal[7:]
            link.send({i + 1: v for i, v in enumerate(held[:7])})
            print("Measured carry", held, flush=True)
            return held
        time.sleep(0.018)
    raise RuntimeError("No stable transfer pose")
