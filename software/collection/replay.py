"""Replay the SILEX V0.3 workshop measurements offline with Python 3.9+."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from phase_progress import Lift

DATA = Path(__file__).resolve().parent / "data"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def grouped(filename, field):
    groups = defaultdict(list)
    with (DATA / filename).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            groups[row[field]].append(row)
    return groups


def odometry(before, after):
    """Rotate the difference in world positions into the initial body frame."""
    x, y, yaw = before
    dx, dy = after[0] - x, after[1] - y
    forward = 1000 * (dx * math.cos(yaw) + dy * math.sin(yaw))
    left = 1000 * (dy * math.cos(yaw) - dx * math.sin(yaw))
    return round(forward, 2), round(left, 2), round(math.degrees(after[2] - yaw), 2)


def basket():
    trial = json.loads((DATA / "trial.json").read_text())
    movement = odometry(trial["before_xy_yaw"], trial["after_xy_yaw"])
    check(trial["arrival"] == "arrived", "Check the dimOS arrival record")
    check(movement == (96.89, 58.44, -0.04), "Check the approach measurements")
    print("Crouch to crouch: %.2f mm forward, %.2f mm left, %.2f degrees" % movement)
    phases = grouped("basket.csv", "phase")
    check(list(phases) == ["pickup", "carry", "release"], "Missing arm segment")
    for phase, rows in phases.items():
        times = [float(row["time_s"]) for row in rows]
        jaw = [int(row["jaw_ticks"]) for row in rows]
        duty = [int(row["shoulder_duty"]) for row in rows]
        check(all(a < b for a, b in zip(times, times[1:])), phase + " timestamps")
        if phase == "pickup":
            check(jaw[0] > 2400 and jaw[-1] < 1600, "Check the pinch")
        elif phase == "carry":
            check(set(jaw) == {1564}, "Check the hold")
        else:
            check(jaw[0] == 1564 and max(jaw) == 2794, "Check jaw reopening")
        print(f"{phase:8} {len(rows):4} samples | {times[-1]-times[0]:6.3f} s | "
              f"jaw {min(jaw)} to {max(jaw)} | peak J2 duty {max(duty)}")
    errors = trial["walk_error_ticks"]
    check(len(errors) == 8 and trial["servo_status"] == [0]*8, "Check final readback")
    maximum = max(map(abs, errors))
    check(maximum == 11, "Check the WALK return")
    print(f"WALK: maximum recorded error {maximum} ticks")
    print("Software resumes:", trial["software_resumes"])
    print("Human observation:", trial["landing"])


def replay_shoulder(rows):
    lift = Lift()
    for row in rows:
        t = float(row["time_s"])
        q, target, duty = (int(row[k]) for k in ("position", "goal", "duty"))
        try:
            lift.observe(t, q, target, duty)
        except RuntimeError as exc:
            return dict(t=t, err=str(exc), q=q, goal=target, duty=duty)
    return None


def regressions():
    expected = json.loads((DATA / "expected.json").read_text())
    runs = grouped("shoulder.csv", "run")
    check(runs.keys() == expected.keys(), "Check the shoulder recording names")
    for name, rows in runs.items():
        result = dict(samples=len(rows), stop=replay_shoulder(rows))
        check(result == expected[name], f"{name} changed: {result}")
    print(f"{len(runs)} shoulder regression traces matched the recorded outcomes.")


if __name__ == "__main__":
    basket()
    regressions()
