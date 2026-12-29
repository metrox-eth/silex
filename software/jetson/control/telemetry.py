import os

"""Jetson-local Go2 telemetry. No drive, no automatic stand and no mode change."""

import json
import math
import subprocess as sp
import time


def check_route():
    route = json.loads(
        sp.check_output(["ip", "-j", "-4", "route", "get", "192.168.12.1"])
    )[0]
    if (
        route["dev"] != os.getenv("SILEX_WIFI_DEVICE", "wlP1p1s0")
        or "gateway" in route
        or not route.get("prefsrc", "").startswith("192.168.12.")
    ):
        raise RuntimeError("Direct link absent")


def vec(d, n):
    return (
        isinstance(d, list)
        and len(d) == n
        and all(type(x) in (float, int) and math.isfinite(x) for x in d)
    )


class Telemetry:
    def __init__(self):
        self.pos = []
        self.vel = []
        self.feet = []
        self.temps = []
        self.battery = None
        self.pose_at = self.low_at = 0.0
        self.pose_n = self.low_n = 0

    def pose(self, msg):
        d = msg.get("data")
        if not isinstance(d, dict) or not (
            vec(d.get("position"), 3) and vec(d.get("velocity"), 3)
        ):
            return
        self.pos = d["position"]
        self.vel = d["velocity"]
        self.pose_at = time.monotonic()
        self.pose_n += 1

    def low(self, msg):
        d = msg.get("data")
        if not isinstance(d, dict):
            return
        self.feet = d.get("foot_force") or []
        self.battery = (d.get("bms_state") or {}).get("soc")
        self.temps = [
            m.get("temperature")
            for m in (d.get("motor_state") or [])[:12]
            if isinstance(m, dict)
        ]

        self.low_at = time.monotonic()
        self.low_n += 1

    def fresh(self):
        now = time.monotonic()
        return 0 <= now - self.pose_at < 0.3 and 0 <= now - self.low_at < 1.6

    def summary(self):
        return {
            "height_cm": round(100 * self.pos[2], 1) if self.pos else None,
            "speed": round(math.hypot(*self.vel), 3) if self.vel else None,
            "battery": self.battery,
            "legs": len(self.feet),
            "peak_motor_C": max(self.temps) if vec(self.temps, 12) else None,
            "pose_messages": self.pose_n,
            "low_messages": self.low_n,
            "live": self.fresh(),
        }
