"""Exercise the migration on an in-memory bus, including the passive elbow."""

import unittest
from unittest.mock import patch

import migration as profile
from replay_arm import Arm

import arm


class Model(Arm):
    def __init__(self):
        super().__init__()
        for j, d in enumerate(self.s, 1):
            d["speed"], d["acc"], d["cap"] = profile.legacy(j)
        self.config = []
        self.sdk = self
        self.port = None
        self.bad = False

    def read(self, j, address, n):
        if address == 13:
            raw = bytearray(24)
            raw[0] = 70
            raw[3:5] = (500 if not self.bad else 450).to_bytes(2, "little")
            raw[5] = 12
            raw[6] = 44
            raw[22:24] = bytes([200, 25])
            return raw
        return self.s[j - 1][{41: "acc", 46: "speed", 48: "cap"}[address]].to_bytes(
            n, "little"
        )

    def write1ByteTxRx(self, port, j, address, value):
        assert address == 41
        self.s[j - 1]["acc"] = value
        self.config.append((j, address, value))
        return 0, 0

    def write2ByteTxRx(self, port, j, address, value):
        assert address in (46, 48)
        self.s[j - 1][{46: "speed", 48: "cap"}[address]] = value
        self.config.append((j, address, value))
        return 0, 0

    def migrate(self):
        with patch.object(profile.time, "sleep"):
            return profile.stationary(self, arm.ENTRY)


class Bench(unittest.TestCase):
    def test_no_motion_no_enable_and_no_eeprom(self):
        m = Model()
        before = m.sample()
        s = m.migrate()
        self.assertTrue(arm.stage(s))
        for j, d in enumerate(s, 1):
            self.assertEqual(
                profile.values(d), profile.NORMAL if j != 4 else profile.legacy(4)
            )
            for key in ("on", "q", "goal"):
                self.assertEqual(before[j - 1][key], d[key])
        self.assertEqual({r for j, r, v in m.config}, {41, 46, 48})
        self.assertFalse(any(j == 4 for j, r, v in m.config))
        self.assertFalse(m.sent)
        m.config = []
        m.migrate()
        self.assertFalse(m.config)

    def test_first_button_and_deferred_elbow(self):
        m = Model()
        m.migrate()
        m.config = []
        profile.apply(m, 4, m.s[3], lambda: None)
        m.fold()
        self.assertTrue(arm.home(m.s))
        self.assertEqual(m.config, [(4, 41, 30), (4, 46, 600), (4, 48, 500)])
        self.assertTrue(all(8 not in goals for goals in m.sent))
        self.assertTrue(all(profile.values(d) == profile.NORMAL for d in m.s))

    def test_config_aborts_on_other_setup(self):
        for change in ("moving", "fault", "preset", "stale"):
            a = Model()
            if change == "moving":
                a.s[5]["moving"] = 1
            if change == "fault":
                a.s[1]["state"] = 32
            if change == "preset":
                a.bad = True
            if change == "stale":
                a.s[2]["goal"] = 1500
            with self.assertRaises(RuntimeError):
                a.migrate()
            self.assertFalse(a.config)

    def test_never_write_other_registers(self):
        m = Model()
        for reg in range(72):
            if reg in (41, 46, 48):
                continue
            with self.assertRaises(RuntimeError):
                profile.ram_only(m, 2, reg, 500)
        with self.assertRaises(RuntimeError):
            profile.ram_only(m, 4, 48, 1000)
        self.assertFalse(m.config)

    def test_short_peak_allowed_alarm_and_sustained_load_stop(self):
        s = Arm().sample()
        b = arm.Bus(None)
        for now, val in [(0, 315), (0.15, 290), (0.21, 144), (2, 319)]:
            s[3]["load"] = val
            b.check_effort(arm.inspect(s, None), now)
        with self.assertRaisesRegex(RuntimeError, "J4 sustained"):
            b.check_effort(s, 3.7)
        s[3]["state"] = 32
        with self.assertRaisesRegex(RuntimeError, "alarm 32"):
            arm.inspect(s, None)

    def test_slip_does_not_enable_elbow(self):
        a = Model()
        a.migrate()
        a.config = []
        with self.assertRaisesRegex(RuntimeError, "Operator stop"):
            profile.apply(a, 4, a.s[3], lambda: arm.require(False, "Operator stop"))
        self.assertFalse(a.config)
        self.assertEqual(a.s[3]["on"], 0)

    def test_direct_endpoints_no_interpolation_or_command_clock(self):
        for speed in (310, 600, 710):
            m = Arm()
            for d in m.s:
                d.update(speed=speed, acc=25)
            m.fold()
            self.assertTrue(arm.home(m.s))
            self.assertEqual(
                m.sent,
                [
                    {4: 3158},
                    {4: 3104},
                    {6: 3119},
                    {1: 2010, 2: 995, 3: 1020, 5: 2054, 7: 2054},
                ],
            )
            self.assertTrue(all(d["speed"] == speed and d["acc"] == 25 for d in m.s))
