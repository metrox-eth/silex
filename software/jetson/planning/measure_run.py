"""Offline evidence for the workshop run. Measurements, no motor output."""

from pathlib import Path
import numpy as np, json, math

root = Path.cwd()
read = lambda p: json.loads((root / p).read_text())


def odom(run):
    events = {
        e["phase"]: e
        for e in map(json.loads, (root / run / "events.jsonl").read_text().splitlines())
    }
    x, y, a = events["before"]["pose"]
    x1, y1, b = events["resting"]["pose"]
    dx = 1000 * ((x1 - x) * math.cos(a) + (y1 - y) * math.sin(a))
    dy = 1000 * ((y1 - y) * math.cos(a) - (x1 - x) * math.sin(a))
    return dict(
        forward_mm=round(dx, 2),
        left_mm=round(dy, 2),
        yaw_deg=round(math.degrees(b - a), 2),
        standing_left_mm=round(events["settled"]["dy"] * 1000, 2),
        walk=events["resting"]["walk"],
        height_cm=events["resting"]["height_cm"],
        battery_percent=events["resting"]["battery"],
    )
