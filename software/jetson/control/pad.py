"""SILEX direct manual drive. R1 is an enable, not a timed gesture."""

import array
import fcntl
import math
import os
import struct
import time
from pathlib import Path

JS = Path(os.environ.get("SILEX_PAD", "/dev/input/js0"))
LAYOUT = {
    "20bc:5001": ((0, 1, 2, 3), (4, 5), 7, 1, 4, 3, 0),
    "0f0d:0162": ((0, 1, 2, 5), (3, 4), 5, 2, 3, 0, 1),
}


def ident():
    path = Path("/sys/class/input") / JS.name / "device/id"
    return ":".join((path / n).read_text().strip() for n in ("vendor", "product"))


class Controls:
    def __init__(self, dev):
        self.dev = dev
        self.sticks, self.triggers, self.enable, self.stop, y, x, a = LAYOUT[dev]
        self.keys = set()
        self.axes = {}
        self.on = False
        self.quit = False
        self.wait_neutral = False
        self.preview = {y: "WALK", x: "OBSERVE", a: "PRE_GRASP"}
        self.start, self.select = {"20bc:5001": (11, 10), "0f0d:0162": (9, 8)}[dev]
        self.last = 0.0

    def network_keys(self, fd):
        codes = array.array("H", [0] * 512)
        fcntl.ioctl(fd, 0x84006A34, codes)
        if 0x13B in codes and 0x13A in codes:
            self.start, self.select = codes.index(0x13B), codes.index(0x13A)
        if {self.start, self.select} & (set(self.preview) | {self.stop, self.enable}):
            raise RuntimeError("conflicting layout")

    def sleeping(self):
        return all(self.axes.get(j) == -32767 for j in self.sticks)

    def centered(self):
        return all(
            abs(self.axes.get(i, 32767)) < 3400 for i in (*self.sticks, 6, 7)
        ) and all(self.axes.get(i, 0) < -28500 for i in self.triggers)

    def feed(self, tm, typ, i, v):
        if typ & 1:
            pressed = bool(v) and i not in self.keys
            if v:
                self.keys.add(i)
            else:
                self.keys.discard(i)
        if typ & 2:
            if i == 7:
                prev = self.axes.get(7, 0)
            self.axes[i] = v
        if typ & 128:
            return None
        # Stop and leave are always usable, including during receiver wake.
        if typ == 1 and v and i in (self.stop, self.select):
            self.on = False
            self.wait_neutral = True
            self.quit = i == self.select
            return "workshop" if self.quit else "B"
        if typ == 1 and pressed and i == self.start:
            return "connect"
        if self.sleeping():
            self.on = False
            return "release"
        self.last = tm
        if self.quit:
            return None
        if typ == 1 and i == self.enable:
            if v and not pressed:
                return None
            self.on = bool(v) and self.centered() and self.keys == {i}
            self.wait_neutral = False
            return "enable" if self.on else "release"
        # Pose buttons are edge-triggered even with R1 released.
        if typ == 1 and pressed and i in self.preview:
            if not self.centered() or not self.keys <= {i, self.enable}:
                return "center"
            return "lookup:" + self.preview[i]
        if not self.on:
            return None
        if self.enable not in self.keys:
            self.on = False
            return "release"
        if typ == 2 and i == 7:
            if not v:
                return None
            if prev:
                return None
            self.wait_neutral = True
            return "down" if v > 0 else "up"
        return None

    def demand(self):
        z = ("idle", 0.0, 0.0, 0.0)
        if self.centered():
            self.wait_neutral = False
        if (
            not self.on
            or self.quit
            or self.wait_neutral
            or self.axes.get(7, 0)
            or self.enable not in self.keys
        ):
            return z

        def pair(i, j):
            x, y = (self.axes[n] / 32767 for n in [i, j])
            r = math.hypot(x, y)
            if r < 0.12:
                return 0.0, 0.0
            g = ((min(1.0, r) - 0.12) / 0.88) ** 1.35 / r
            return (g * x, g * y)

        lx, ly = pair(*self.sticks[:2])
        rx, ry = pair(*self.sticks[2:])
        hat = self.axes.get(6, 0)
        if hat or rx or ry:
            # Body frame +X forward, +Y left. The yaw channel only turns the gait while translating.
            return (
                "move",
                0.0 if hat else -0.24 * ry,
                -0.19 * hat / 32767 if hat else -0.24 * rx,
                -0.36 * lx,
            )
        a, b = [
            max(0.0, min(1.0, (self.axes[i] + 28000) / 60767)) for i in self.triggers
        ]
        if lx or ly or abs(b - a) > 0.025:
            return ("pose", 0.085 * (b - a), 0.105 * ly, -0.18 * lx)
        return z


class Reader:
    def __init__(self):
        self.p = Controls(ident())
        self.fd = os.open(JS, os.O_NONBLOCK | os.O_RDONLY)
        self.diff = None
        try:
            self.p.network_keys(self.fd)
            self.poll()
            self.p.on = False
        except BaseException:
            self.close()
            raise

    def poll(self):
        if ident() != self.p.dev:
            raise ConnectionError("controller changed")
        actions = []
        while True:
            try:
                data = os.read(self.fd, 4096)
            except BlockingIOError:
                break
            if not data:
                raise ConnectionError("no device")
            for ms, v, typ, i in struct.iter_unpack("<IhBB", data):
                now = time.monotonic()
                if self.diff is None:
                    if not typ & 128:
                        raise RuntimeError("No initial frame")
                    self.diff = int(now * 1000) - ms
                age = (
                    (int(now * 1000) - ms - self.diff + 2**31) % 2**32 - 2**31
                ) / 1000
                if (
                    abs(age) > 0.18
                    and not typ & 128
                    and not (typ == 1 and i in (self.p.stop, self.p.select) and v)
                ):
                    self.p.feed(now, typ | 128, i, v)
                    self.p.on = False
                    if "B" not in actions:
                        actions = ["release"]
                    continue
                r = self.p.feed(now - age, typ, i, v)
                if r:
                    actions.append(r)
        if self.p.quit:
            return ["workshop"]
        if "B" in actions:
            return ["B"]
        if "connect" in actions:
            return ["connect"]
        if "release" in actions:
            # A complete quick tap can fit inside one poll. Keep only a single valid posture.
            taps = [
                a for a in actions if a in ("up", "down") or a.startswith("lookup:")
            ]
            if len(taps) == 1 and taps[0].startswith("lookup:") and self.p.centered():
                return ["release"] + taps
            if (
                len(taps) == 1
                and not self.p.on
                and self.p.centered()
                and not self.p.keys
            ):
                return taps + ["release"]
            return ["release"]
        return actions

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
