"""Real dimOS message types and installed packer. In-memory transport only."""

import struct
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from base import RTC_TOPIC, Drive, UnitreeWebRTCConnection, wifi
from pad import LAYOUT, Controls, Reader
from telemetry import Telemetry


def pad_for(dev):
    p = Controls(dev)
    for j in range(8):
        p.feed(0, 130, j, -32767 if j in p.triggers else 0)
    return p


class FakeGo:
    def __init__(self):
        self.log = []
        self._velocity_api = False
        self.conn = NS(datachannel=NS(pub_sub=NS(publish_without_callback=self.record)))

    def record(self, topic, data):
        assert topic == RTC_TOPIC["WIRELESS_CONTROLLER"]
        self.log.append(("joy", data))

    def move(self, v):
        UnitreeWebRTCConnection._publish_movement(
            self, v.linear.x, v.linear.y, v.angular.z
        )
        return True

    def stop_movement(self):
        UnitreeWebRTCConnection._publish_movement(self, 0.0, 0.0, 0.0)

    def standup(self):
        self.log.append("up")
        return True

    def balance_stand(self):
        self.log.append("balance")
        return True

    def liedown(self):
        self.log.append("down")
        return True

    def publish_request(self, topic, req):
        assert req["api_id"] == 1007 and topic == RTC_TOPIC["SPORT_MOD"]
        self.log.append(("body", req["parameter"]))
        return {"data": {"header": {"status": {"code": 0}}}}


class DriveTests(unittest.TestCase):
    def setUp(self):
        self.r = FakeGo()
        self.p = pad_for("20bc:5001")
        self.t = Telemetry()
        self.t.pose({"data": {"position": [0, 0, 0.31], "velocity": [0.0, 0.0, 0.0]}})
        self.t.low(
            {
                "data": {
                    "foot_force": [53] * 4,
                    "motor_state": [{"temperature": 45}] * 12,
                    "bms_state": {"soc": 38},
                }
            }
        )
        self.notes = []
        self.driver = Drive(self.r, self.t, lambda *a, **kw: self.notes.append(a))

    def tick(self, now, *events):
        return self.driver.tick(self.p, [v for v in events if v], now)

    def test_physical_traces(self):
        for path in Path(__file__).with_name("traces").glob("*.log"):
            lines = path.read_text().splitlines()
            p = pad_for(lines[0].split()[2])
            seen = []
            for line in lines[1:]:
                vals = line.split()
                if not vals or vals[0] not in ("BTN", "AX"):
                    continue
                evt = p.feed(
                    float(vals[1]),
                    1 if vals[0] == "BTN" else 2,
                    int(vals[2]),
                    int(vals[3]),
                )
                if evt:
                    seen.append(evt)
            self.assertEqual(
                [e for e in seen if e.startswith("lookup")],
                ["lookup:WALK", "lookup:OBSERVE", "lookup:PRE_GRASP"],
            )
            self.assertEqual([e for e in seen if e in ("down", "up")], ["down", "up"])
            self.assertIn("B", seen)

    def test_wake_does_not_drive(self):
        for dev in LAYOUT:
            p = pad_for(dev)
            for j in p.sticks:
                p.feed(0, 2, j, -32767)
            self.assertTrue(p.sleeping())
            p.feed(1, 1, p.enable, 1)
            for j in p.sticks:
                p.feed(2, 2, j, 0)
            self.assertFalse(p.sleeping())
            self.assertEqual(p.demand()[0], "idle")
            self.assertFalse(p.on)

    def test_one_up_stand_and_one_down(self):
        self.t.pos[-1] = 0.049
        self.tick(0.5, "up")
        self.tick(1.1, "up")
        self.t.pos[-1] = 0.31
        self.tick(3.6)
        self.tick(4, "down")
        self.t.pos[-1] = 0.049
        self.tick(7)
        self.assertEqual(self.r.log, ["up", "balance", "down"])
        self.assertIsNone(self.driver.transition)

    def test_slow_or_failed_stand_not_replayed(self):
        self.t.pos[-1] = 0.049
        self.tick(1, "up")
        self.tick(12)
        self.assertIsNone(self.driver.transition)
        self.assertEqual(self.r.log, ["up"])

    def test_fresh_stick_does_not_end_after_one_step(self):
        p = self.p
        p.feed(0, 1, p.enable, 1)
        for i in range(150):
            p.feed(i / 50, 2, p.sticks[2], 17000 + i)
            self.tick(i / 50)
        self.assertEqual(len(self.r.log), 150)
        self.assertTrue(all(v["lx"] > 0 and not v["ly"] for k, v in self.r.log))
        self.tick(3, p.feed(3, 1, p.enable, 0))
        self.tick(3.1)
        self.assertEqual(len(self.r.log), 151)
        self.assertFalse(any(self.r.log[-1][1].values()))

    def test_stale_input_causes_zero(self):
        p = self.p
        p.feed(0, 1, p.enable, 1)
        p.feed(0.01, 2, p.sticks[3], -32000)
        self.tick(0.02)
        self.tick(0.49)
        self.tick(0.5)
        self.assertGreater(self.r.log[0][1]["ly"], 0)
        self.assertFalse(any(self.r.log[-1][1].values()))
        self.assertEqual(len(self.r.log), 2)
        self.assertIn("PAD QUIET", [s[0] for s in self.notes])

    def test_turn_while_walking(self):
        p = self.p
        p.feed(0, 1, p.enable, 1)
        p.feed(0, 2, p.sticks[3], -26200)
        p.feed(0, 2, p.sticks[0], 18000)
        self.tick(0)
        data = self.r.log[-1][1]
        self.assertGreater(data["ly"], 0)
        self.assertGreater(data["rx"], 0)

    def test_torso_recenters(self):
        p = self.p
        p.feed(0, 1, p.enable, 1)
        p.feed(0.01, 2, p.sticks[0], 21000)
        self.tick(0.01)
        self.tick(0.02, "B")
        self.assertTrue(self.r.log[0][1]["z"] < 0)
        self.assertFalse(any(self.r.log[-1][1].values()))
        self.assertTrue(self.tick(0.03))

    def test_trigger_does_not_connect(self):
        p = self.p
        p.feed(0, 1, p.enable, 1)
        self.tick(0.01, p.feed(0.01, 2, p.triggers[0], 20000))
        self.assertEqual(self.r.log[0][0], "body")
        self.assertLess(self.r.log[0][1]["x"], 0)

    def test_select_exits(self):
        p = self.p
        self.assertFalse(self.tick(0.1, p.feed(0.1, 1, p.select, 1)))
        self.assertFalse(any(self.r.log[-1][1].values()))

    def test_thermal_pause_still_allows_rest(self):
        p = self.p
        self.t.temps[5] = 70
        p.feed(0.1, 1, p.enable, 1)
        p.feed(0.2, 2, p.sticks[2], 24000)
        self.tick(0.2)
        self.assertFalse(self.r.log)
        p.feed(0.3, 2, p.sticks[2], 0)
        self.tick(0.3, "down")
        self.assertEqual(self.r.log, ["down"])

    def test_missing_telemetry(self):
        self.t.low_at = 0
        with self.assertRaises(RuntimeError):
            self.tick(0.1, "up")
        self.assertFalse(self.r.log)

    def test_commands_before_ready_suppressed(self):
        p = self.p
        r = Reader.__new__(Reader)
        r.p = p
        r.fd = -1
        r.diff = 0
        data = struct.pack("<IhBB", 1000, 1, 1, p.enable) + struct.pack(
            "<IhBB", 1000, 32767, 2, 2
        )
        with (
            patch("pad.ident", return_value=p.dev),
            patch("pad.os.read", side_effect=[data, BlockingIOError]),
            patch("pad.time.monotonic", return_value=1.4),
        ):
            self.assertEqual(r.poll(), ["release"])
        self.assertFalse(p.on)

    def test_idle_session_never_rises(self):
        self.t.pos[-1] = 0.049
        for t in range(50):
            self.tick(t)
        self.assertFalse(self.r.log)

    def test_no_tricks(self):
        for dev in LAYOUT:
            for btn in range(16):
                p = pad_for(dev)
                p.feed(0, 1, p.enable, 1)
                action = p.feed(0.1, 1, btn, 1)
                self.assertIn(
                    action,
                    [
                        None,
                        "B",
                        "workshop",
                        "connect",
                        "lookup:WALK",
                        "lookup:OBSERVE",
                        "lookup:PRE_GRASP",
                    ],
                )

    def test_restore_network_on_error(self):
        switches = []

        def run(cmd, **kw):
            if "up" in cmd:
                switches.append(cmd[cmd.index("uuid") + 1])
            ans = (
                "go2"
                if "connection.uuid" in cmd
                else (switches[-1] if switches else "workshop")
            )
            return NS(stdout=ans, returncode=0)

        with self.assertRaisesRegex(RuntimeError, "fixture"), wifi(run):
            raise RuntimeError("fixture")
        self.assertEqual(switches, ["go2", "workshop"])
