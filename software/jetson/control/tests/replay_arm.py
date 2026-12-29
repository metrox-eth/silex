import contextlib
import types
import unittest
from unittest.mock import MagicMock, patch

import arm
import silex
from pad import Controls


def sample(q=arm.OBSERVED):
    return [
        {
            "on": int(i != 4),
            "q": v,
            "goal": arm.ENTRY[i - 1],
            "moving": 0,
            "acc": 30,
            "speed": 600,
            "cap": 500,
            "load": 28 if i == 2 else 0,
            "temp": 34,
            "v": 119,
            "state": 0,
        }
        for i, v in enumerate(q, 1)
    ]


class Arm:
    def __init__(self, fail=None):
        self.s = sample()
        self.t = 0
        self.sent = []
        self.halted = False
        self.fail = fail

    def sample(self):
        return [d.copy() for d in self.s]

    def enable_elbow(self):
        assert self.s[3]["on"] == 0 and self.s[3]["goal"] == 3158
        self.s[3]["on"] = 1
        self.s[3]["moving"] = 1
        self.sent.append({4: 3158})

    def send(self, changes):
        self.sent.append(changes)
        for i, g in changes.items():
            assert 1 <= i <= 7 and arm.LIMITS[i - 1][0] <= g <= arm.LIMITS[i - 1][1]
            assert self.s[i - 1]["on"]
            self.s[i - 1].update(goal=g)
            if i == 4:
                self.s[i - 1]["moving"] = 1
            if self.fail == "dropped":
                self.s[3]["goal"] = 3100

    def advance(self, dt):
        self.t += dt
        for i, d in enumerate(self.s, 1):
            if not self.sent or not d["on"] or (self.fail == "stuck" and i == 4):
                continue
            step = dt * d["speed"]
            d["q"] += min(step, max(-step, d["goal"] - d["q"]))
            d["moving"] = int(abs(d["goal"] - d["q"]) > 0.1)

    def halt(self, active):
        self.halted = True

    def poll(self):
        if self.fail == "B" and self.t > 2:
            raise RuntimeError("Operator stop")

    def fold(self):
        with (
            patch.object(arm.time, "sleep", self.advance),
            patch.object(arm.time, "monotonic", lambda: self.t),
        ):
            arm.fold(self, self.poll, lambda *args: None)


class ArmTests(unittest.TestCase):
    def test_recorded_state_not_home(self):
        self.assertFalse(arm.home(sample()))
        self.assertTrue(arm.stage(sample()))

    def test_real_profile_ideal_response(self):
        a = Arm()
        a.fold()
        self.assertTrue(arm.home(a.s))
        self.assertFalse(a.halted)
        self.assertEqual(len(a.sent), 4)
        self.assertTrue(any(len(c) > 1 for c in a.sent))

    def test_wrong_start_never_sends(self):
        a = Arm()
        a.s[3]["q"] = 3200
        with self.assertRaises(RuntimeError):
            a.fold()
        self.assertFalse(a.sent)

    def test_overloaded_shoulder_not_retried(self):
        a = Arm()
        a.s[1].update(q=2513, goal=2445, state=32, load=200)
        with self.assertRaises(RuntimeError):
            a.fold()
        self.assertFalse(a.sent)

    def test_stall_abort(self):
        for why in ("stuck", "B", "dropped"):
            a = Arm(why)
            with self.subTest(why):
                with self.assertRaises(RuntimeError):
                    a.fold()
                self.assertTrue(a.halted)
                self.assertFalse(arm.home(a.s))

    def test_interleaved_ADC(self):
        for i, v, temp in ((7, 105, 36), (8, 102, 35), (8, 118, 57), (8, 121, 55)):
            a = sample()
            a[i - 1].update(v=v, temp=temp)
            probes = MagicMock(return_value=[119, 34, 0, 0])
            with patch.object(arm.time, "sleep", return_value=None):
                self.assertTrue(arm.stage(arm.inspect(a, probes)))
            self.assertEqual(probes.call_count, 5)

    def test_overload_is_immediate(self):
        a = sample()
        a[1]["state"] = 32
        read = MagicMock()
        with self.assertRaisesRegex(RuntimeError, "J2 alarm 32"):
            arm.inspect(a, read)
        read.assert_not_called()

    def test_confirmed_faults(self):
        for values in ([119, 57, 0, 0], [104, 34, 0, 0], [119, 34, 0, 32]):
            a = sample()
            a[7]["temp"] = 57
            with self.assertRaises(RuntimeError):
                arm.inspect(a, lambda *args, values=values: values)

    def test_no_blind_writes(self):
        port = MagicMock()
        b = arm.Bus(port)
        for changes in ({8: 2450}, {4: 3266}, {2: 988}, {1: 3000}, {0: 2000}):
            with self.assertRaises(RuntimeError):
                b.send(changes)
        port.writePort.assert_not_called()

    def test_sdk_packet_on_fake_port(self):
        b = arm.Bus(None)
        with patch.object(b.sdk, "syncWriteTxOnly", return_value=0) as tx:
            b.send({2: 1010, 3: 1020, 4: 3104, 6: 3119})
            _, address, size, buf, n = tx.call_args.args
            self.assertEqual((address, size, n), (42, 2, 12))
            self.assertEqual(buf[::3], [2, 3, 4, 6])
            self.assertEqual(
                [a + 256 * c for a, c in zip(buf[1::3], buf[2::3])],
                [1010, 1020, 3104, 3119],
            )

    def test_foreign_frame(self):
        b = arm.Bus(None)
        with (
            patch.object(b.sdk, "syncReadTx", return_value=0),
            patch.object(
                b.sdk,
                "readRx",
                side_effect=lambda p, i, n: ([0] * n, 0, 32 if i == 2 else 0),
            ),
            self.assertRaisesRegex(RuntimeError, "J2 receive 0, alarm 32"),
        ):
            b.sample()

    def test_feedback_arrival_not_register_equality(self):
        a = sample()
        for d, v in zip(a, arm.HOME):
            d.update(q=v + 8, goal=v + 1, on=1)
        self.assertTrue(arm.home(a))
        a[3]["moving"] = 1
        self.assertFalse(arm.home(a))

    def test_error_handling_and_no_delayed_motion(self):
        p = Controls("20bc:5001")
        for j in range(8):
            p.feed(0, 130, j, -32767 if j in p.triggers else 0)
        pad = types.SimpleNamespace(p=p, poll=list)
        m = MagicMock()
        for msg in (
            ["B"],
            ["connect"],
            ["lookup:OBSERVE"],
            ["lookup:PRE_GRASP"],
            ["lookup:WALK"],
        ):
            silex.handle(msg, pad, "fault", link_factory=m, say=lambda *a: None)
        m.assert_not_called()
        fake = Arm()
        no_connect = MagicMock()
        with (
            patch.object(arm.time, "sleep", fake.advance),
            patch.object(arm.time, "monotonic", lambda: fake.t),
        ):
            for event in (["connect"], ["lookup:WALK"], ["lookup:WALK"]):
                silex.handle(
                    event,
                    pad,
                    "",
                    link_factory=lambda: contextlib.nullcontext(fake),
                    connect=no_connect,
                    say=lambda *a, **kw: None,
                )
        no_connect.assert_not_called()
        self.assertTrue(arm.home(fake.s))
        self.assertEqual(sum(cmd == {4: 3158} for cmd in fake.sent), 1)

    def test_measured_resume_without_repeating_j3(self):
        a = Arm()
        for d, v in zip(a.s, (1999, 988, 1434, 3259, 2054, 1284, 2054, 2450)):
            d["q"] = v
        a.s[2]["goal"] = 1432
        self.assertTrue(arm.stage(a.s))
        a.fold()
        self.assertEqual(a.sent[0], {4: 3158})
        self.assertEqual(len(a.sent), 4)
        self.assertTrue(arm.home(a.s))

    def test_enable_only_after_supported_tuck(self):
        b = arm.Bus(None)
        s = sample()
        with (
            patch.object(b, "sample", return_value=s),
            patch.object(b.sdk, "write1ByteTxRx", return_value=(0, 0)) as w,
        ):
            s[2].update(q=1898, goal=1896)
            with self.assertRaises(RuntimeError):
                b.enable_elbow()
            w.assert_not_called()
            s[2].update(q=1434, goal=1432)
            s[3]["goal"] = 3100
            with self.assertRaises(RuntimeError):
                b.enable_elbow()
            w.assert_not_called()
            s[3]["goal"] = 3158
            b.enable_elbow()
            w.assert_called_once_with(None, 4, 40, 1)

    def test_resume_after_real_gripper_interruption(self):
        a = Arm()
        for d, v in zip(a.s, (2000, 992, 1432, 3122, 2054, 1380, 2052, 2450)):
            d.update(q=v, goal=v, on=1)
        a.fold()
        self.assertEqual(a.sent[0], {4: 3104})
        self.assertTrue(arm.home(a.s))
        self.assertEqual(len(a.sent), 3)

    def test_gripper_cross_channel_observation(self):
        for extra, ok in (
            ([122, 35, 0, 0], True),
            ([122, 56, 0, 0], False),
            ([122, 35, 0, 32], False),
        ):
            s = sample()
            s[7]["v"] = 104
            short = MagicMock(side_effect=[[122, 56, 0, 0]] + [extra] * 5)
            with patch.object(arm.time, "sleep"):
                if ok:
                    self.assertEqual(arm.inspect(s, short)[7]["temp"], 35)
                else:
                    with self.assertRaises(RuntimeError):
                        arm.inspect(s, short)
