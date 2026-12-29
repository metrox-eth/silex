"""Cover the operator's resting configuration. No network or servo device."""

import unittest
from unittest.mock import patch

from replay_arm import Arm

import arm


class Trial(Arm):
    def advance(self, dt):
        super().advance(dt)
        if not self.sent:
            return
        if self.fail == "slip":
            self.s[3]["q"] = 3272
        if self.fail == "stuck-j3":
            self.s[2]["q"] = 1898
        if self.fail == "observed" and self.s[3]["on"]:
            self.s[3]["q"] = max(3247, self.s[3]["q"])
        if self.fail == "loaded":
            for j, lag in ((2, 25), (3, 27)):
                if self.s[j]["on"] and self.s[j]["q"] <= self.s[j]["goal"] + lag:
                    self.s[j]["q"] = self.s[j]["goal"] + lag
                    self.s[j]["moving"] = 0

    def poll(self):
        if self.fail == "cancel" and self.t > 0.55:
            raise RuntimeError("Operator stop")
        super().poll()


class Support(unittest.TestCase):
    def test_coordinated_path(self):
        for mode in (None, "loaded"):
            a = Trial(mode)
            a.fold()
            self.assertTrue(arm.home(a.s))
            j = a.sent.index({4: 3158})
            self.assertEqual(j, 0)
            self.assertEqual(len(a.sent), 4)
            self.assertEqual(a.sent[j + 1], {4: 3104})
            self.assertTrue(all(8 not in c for c in a.sent))

    def test_cancel_slip_and_blocked_joint(self):
        for mode in ("cancel", "slip", "stuck-j3"):
            a = Trial(mode)
            with self.assertRaises(RuntimeError):
                a.fold()
            self.assertTrue(a.halted)
            self.assertFalse(arm.home(a.s))
            if mode == "slip":
                self.assertFalse(any(6 in w for w in a.sent))

    def test_no_intermediate_target_or_gripper_write(self):
        import json
        from pathlib import Path

        measured = json.loads(
            (Path(__file__).resolve().parents[1] / "references.json").read_text()
        )["poses"]["WALK"]["median"]
        self.assertEqual(tuple(measured), arm.HOME)
        a = Trial()
        a.fold()
        self.assertEqual(a.sent[0], {4: 3158})  # torque on with unchanged target
        for command in a.sent[1:]:
            for j, value in command.items():
                self.assertNotEqual(j, 8)
                self.assertEqual(value, measured[j - 1])
        self.assertEqual(arm.targets(a.s)[:7], tuple(measured[:7]))

    def test_prior_failure_keeps_wrist_still(self):
        a = Trial("observed")
        with self.assertRaisesRegex(RuntimeError, "3247"):
            a.fold()
        self.assertTrue(a.halted)
        self.assertEqual(a.sent[-1], {4: 3104})
        self.assertTrue(all(6 not in v for v in a.sent))

    def test_trace_contains_readings(self):
        a = Trial()
        with (
            patch.object(arm.time, "sleep", a.advance),
            patch.object(arm.time, "monotonic", lambda: a.t),
        ):
            trace = arm.RecordingLink(a)
            arm.fold(trace, a.poll, lambda *args: None)
            self.assertEqual(trace.rows[0][1], arm.OBSERVED)
            self.assertEqual(trace.rows[-1][2][:7], arm.HOME[:7])
            self.assertTrue(arm.home(a.s))
            print(
                "Simulated nominal duration", round(a.t, 2), "s", len(a.sent), "packets"
            )

    def test_enable_alone_does_not_move_physical_elbow(self):
        class WaitingForTarget(Arm):
            def advance(self, dt):
                if len(self.sent) == 1:
                    self.t += dt
                    return
                super().advance(dt)

        a = WaitingForTarget()
        a.fold()
        self.assertTrue(arm.home(a.s))
        self.assertEqual(a.sent[:2], [{4: 3158}, {4: 3104}])

    def test_enable_not_confirmed(self):
        class Disabled(Arm):
            def enable_elbow(self):
                pass

        a = Disabled()
        with self.assertRaisesRegex(RuntimeError, "enable"):
            a.fold()
        self.assertFalse(a.sent)
