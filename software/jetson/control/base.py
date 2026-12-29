"""Go2 operator events via the installed dimOS driver. No gait or navigation implementation."""

import json
import math
import os
import subprocess
import sys
import time
from contextlib import contextmanager, suppress
from pathlib import Path

from dimos.msgs.geometry_msgs.Twist import Twist
from dimos.robot.unitree.connection import RTC_TOPIC, UnitreeWebRTCConnection
from unitree_webrtc_connect.constants import SPORT_CMD_MCF

from arm import home, require
from pad import Reader
from telemetry import Telemetry, check_route, vec


@contextmanager
def wifi(call=subprocess.run):
    """Use the already paired NetworkManager profile. No credential setup or scanning."""
    dev = os.getenv("SILEX_WIFI_DEVICE", "wlP1p1s0")

    def nm(*args, change=False):
        cmd = (["sudo", "-n"] if change else []) + ["nmcli", "-w", "22", *args]
        r = call(cmd, capture_output=True, text=True, timeout=26)
        require(
            r.returncode == 0,
            "NetworkManager could not "
            + ("change Wi-Fi" if change else "read the profile"),
        )
        return r.stdout.strip()

    def active():
        return nm("-g", "GENERAL.CON-UUID", "dev", "show", dev)

    old = active()
    target = nm(
        "-g",
        "connection.uuid",
        "connection",
        "show",
        os.getenv("SILEX_WIFI_PROFILE", "SILEX-Go2"),
    )
    require(target and target != "--", "Go2 Wi-Fi profile missing")

    def up(uid):
        nm("connection", "up", "uuid", uid, "ifname", dev, change=True)

    try:
        if old != target:
            up(target)
        require(active() == target, "Go2 Wi-Fi unavailable")
        yield
    finally:
        if old and old not in ("--", target) and active() != old:
            up(old)
            require(active() == old, "Workshop network did not return")


def request(robot, topic, api, params):
    out = robot.publish_request(RTC_TOPIC[topic], {"api_id": api, "parameter": params})[
        "data"
    ]
    require(out["header"]["status"]["code"] == 0, f"Go2 rejected {topic} {api}")
    return out


class Drive:
    def __init__(self, robot, t, say):
        self.robot, self.t, self.say = robot, t, say
        self.mode = "idle"
        self.transition = None
        self.last_pose = None
        self.next_pose = 0
        self.origin = None
        self.count = 0
        self.peak = self.last_time = self.began = 0.0

    def body(self, axes):
        r, p, y = axes
        require(
            abs(r) <= 0.09 and abs(p) <= 0.11 and abs(y) <= 0.19, "Invalid body input"
        )
        request(
            self.robot, "SPORT_MOD", SPORT_CMD_MCF["Euler"], {"x": r, "y": p, "z": y}
        )
        self.last_pose = axes

    def stop(self):
        previous = self.mode
        self.mode = "idle"
        if previous == "move":
            self.robot.stop_movement()
            distance = (
                math.dist(self.origin, self.t.pos[:2]) if self.t.fresh() else None
            )
            self.say(
                "STOP",
                "Zero velocity sent",
                odom_delta_m=distance,
                samples=self.count,
                seconds=round(max(0.0, self.last_time - self.began), 3),
                peak_reported_m_s=round(self.peak, 3),
            )
        elif previous == "pose":
            self.body((0.0, 0.0, 0.0))
            self.say("STOP", "Torso centered")

    def tick(self, p, events, now):
        r, t = self.robot, self.t
        self.last_time = now
        if p.quit or "B" in events:
            if self.mode == "idle":
                r.stop_movement()
            else:
                self.stop()
            self.say(
                "WORKSHOP" if p.quit else "STOP",
                "Leaving field mode" if p.quit else "Stop requested",
            )
            return not p.quit
        require(
            t.fresh()
            and vec(t.temps, 12)
            and vec(t.feet, 4)
            and isinstance(t.battery, (float, int))
            and 0 < t.battery <= 100,
            "Telemetry lost",
        )
        up = 0.235 < t.pos[2] < 0.43
        down = 0.02 < t.pos[2] < 0.2
        stationary = math.hypot(*t.vel) < 0.065
        can_run = max(t.temps) < 68 and t.battery >= 22
        if self.transition:
            kind, began = self.transition
            if (
                kind == "up"
                and now - began >= 3
                and stationary
                and up
                and min(t.feet) > 15
                and can_run
            ):
                require(r.balance_stand(), "BalanceStand unavailable")
                self.transition = None
                p.wait_neutral = True
                self.say("STANDING", "Ready for R1 and the right stick", **t.summary())
            elif kind == "down" and down and stationary:
                self.transition = None
                self.say("DOWN", "Resting", **t.summary())
            elif now - began > 8:
                self.transition = None
                p.on = False
                self.say("CHECK", "Posture not confirmed", **t.summary())
        if "down" in events or "up" in events:
            self.stop()
            kind = "down" if "down" in events else "up"
            if self.transition or not stationary:
                self.say("WAIT", "Wait until the base is still")
            elif kind == "down" and up and min(t.feet) > 15 and t.battery > 15:
                require(r.liedown(), "StandDown unavailable")
                self.transition = ("down", now)
                self.say("LOWERING", "StandDown requested")
            elif kind == "up" and down and can_run:
                require(r.standup(), "StandUp unavailable")
                self.transition = ("up", now)
                self.say("RISING", "StandUp requested")
            else:
                self.say("CHECK", "Posture unchanged", **t.summary())
            return True
        if any(v.startswith("lookup:") for v in events):
            self.say("WALK", "Arm stays folded in drive mode")
        mode, x, y, z = p.demand()
        if not can_run or not up or self.transition:
            if mode != "idle" and not self.transition:
                p.wait_neutral = True
                self.say(
                    "CHECK",
                    "Stand first" if not up else "Battery or motor temperature",
                    **t.summary(),
                )
            mode = "idle"
        if mode != "idle" and now - p.last > 0.45:
            self.stop()
            p.wait_neutral = True
            self.say(
                "PAD QUIET", "Center the sticks. The receiver stopped sending changes."
            )
            return True
        if mode != self.mode:
            self.stop()
            if mode != "idle":
                self.origin = t.pos[:2]
                self.began, self.peak, self.count = now, 0.0, 0
                self.say(
                    mode.upper(), "Operator input", command=[x, y, z], **t.summary()
                )
            self.mode = mode
        if mode == "move":
            v = Twist()
            v.linear.x = x
            v.linear.y = y
            v.angular.z = z
            require(r.move(v), "Driver refused input")
            self.count += 1
            self.peak = max(self.peak, math.hypot(*t.vel[:2]))
        elif (
            mode == "pose"
            and now >= self.next_pose
            and (self.last_pose is None or math.dist((x, y, z), self.last_pose) > 0.004)
        ):
            self.body((x, y, z))
            self.next_pose = now + 0.06
        return True


def field(link, say):
    key = Path.home() / ".config/silex/go2.key"
    require(
        not key.is_symlink()
        and key.stat().st_uid == os.getuid()
        and not key.stat().st_mode & 0o077,
        "Check the paired profile",
    )
    say("CONNECTING", "Joining the Go2 Wi-Fi")
    with wifi():
        check_route()
        say("LINK", "Go2 Wi-Fi connected. Opening dimOS.")
        t = Telemetry()
        subs = []
        pad = driver = None
        r = UnitreeWebRTCConnection(
            "192.168.12.1",
            mode="mcf",
            aes_128_key=key.read_text().strip(),
            velocity_api=False,
        )
        try:
            subs.append(
                r.unitree_sub_stream(RTC_TOPIC["LF_SPORT_MOD_STATE"]).subscribe(t.pose)
            )
            subs.append(r.lowstate_stream().subscribe(t.low))
            for topic, api, name, val in [
                ("MOTION_SWITCHER", 1001, "name", "mcf"),
                ("OBSTACLES_AVOID", 1002, "enable", True),
            ]:
                require(
                    json.loads(request(r, topic, api, {})["data"]).get(name) == val,
                    "Check " + topic,
                )
            for _ in range(50):
                if t.fresh() and t.pose_n >= 12:
                    break
                time.sleep(0.08)
            require(
                t.fresh() and home(link.sample()), "Check base telemetry and arm hold"
            )
            try:
                result = subprocess.run(
                    [sys.executable, "line_clear.py", "--once"],
                    cwd=Path(__file__).resolve().parents[1] / "audio",
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=12,
                    check=False,
                )
                if result.returncode:
                    say("AUDIO", "Voice unavailable", result=result.returncode)
            except (OSError, subprocess.TimeoutExpired):
                say("AUDIO", "Voice unavailable")
            pad = Reader()
            driver = Drive(r, t, say)
            say("CONNECTED", "Local control ready", **t.summary())
            arm_at = log_at = 0.0
            while r.conn.isConnected:
                now = time.monotonic()
                if now >= arm_at:
                    require(home(link.sample()), "Arm left WALK")
                    arm_at = now + 0.35
                if not driver.tick(pad.p, pad.poll(), now):
                    break
                if now >= log_at:
                    say("TELEMETRY", driver.mode, **t.summary())
                    log_at = now + 2
                time.sleep(max(0.001, 0.02 - (time.monotonic() - now)))
            if not r.conn.isConnected:
                say("LINK LOST", "Go2 disconnected")
        finally:
            if driver:
                with suppress(Exception):
                    driver.stop()
            if pad:
                pad.close()
            for sub in subs:
                with suppress(Exception):
                    sub.dispose()
            r.disconnect()
