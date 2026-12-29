import contextlib
import unittest
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch

from replay_arm import sample
from replay_drive import pad_for

import base
import silex
from arm import HOME


class Session(unittest.TestCase):
    def test_missing_adapter(self):
        pad = NS(p=pad_for("20bc:5001"))
        for j in pad.p.sticks:
            pad.p.axes[j] = -32767
        self.assertEqual(silex.idle_status(sample(), pad)[0], "WAKE")
        f = MagicMock()
        silex.handle(["connect"], pad, None, link_factory=f, say=MagicMock())
        f.assert_not_called()

    def test_close_during_motion(self):
        p = pad_for("20bc:5001")
        p.feed(1, 1, p.enable, 1)
        p.feed(1, 2, p.sticks[3], -23500)
        from replay_drive import FakeGo

        t = NS(
            pos=[0.0, 0.0, 0.31],
            vel=[0.05, 0, 0],
            battery=39,
            feet=[25] * 4,
            temps=[47] * 12,
            fresh=lambda: True,
            summary=dict,
        )
        r = FakeGo()
        say = MagicMock()
        d = base.Drive(r, t, say)
        d.tick(p, [], 1.0)
        t.pos[0] = 0.012
        d.tick(p, ["B"], 1.2)
        data = say.call_args_list[-2].kwargs
        self.assertAlmostEqual(data["odom_delta_m"], 0.012)
        self.assertEqual(data["samples"], 1)
        self.assertAlmostEqual(data["seconds"], 0.2)

    def test_operator_start_required(self):
        a = sample()
        for d, x in zip(a, HOME):
            d.update(goal=x, q=x, on=1)
        pad = NS(p=pad_for("20bc:5001"), close=MagicMock())
        link = NS(sample=lambda: a)
        field = MagicMock()
        arm_move = MagicMock()
        for event in (
            [],
            ["release"],
            ["lookup:PRE_GRASP"],
            ["lookup:WALK"],
            ["lookup:OBSERVE"],
        ):
            silex.handle(
                event,
                pad,
                "",
                lambda: contextlib.nullcontext(link),
                field,
                arm_move,
                MagicMock(),
            )
        field.assert_not_called()
        arm_move.assert_not_called()
        silex.handle(
            ["connect"],
            pad,
            "",
            lambda: contextlib.nullcontext(link),
            field,
            arm_move,
            MagicMock(),
        )
        field.assert_called_once()

    def test_wifi_missing_no_autoretry(self):
        seen = []

        def nm(cmd, **kw):
            seen.append(cmd)
            return NS(
                stdout="abc" if "connection.uuid" in cmd else "old",
                returncode=int("up" in cmd),
            )

        with self.assertRaises(RuntimeError), base.wifi(nm):
            raise AssertionError()
        self.assertEqual(sum("up" in c for c in seen), 1)
        self.assertFalse(any("scan" in c for c in seen))

    def test_disconnect_while_idle(self):
        import pad

        with (
            patch.object(pad, "ident", return_value="20bc:5001"),
            patch("pad.os.open", return_value=123),
            patch("pad.os.close") as close,
            patch.object(pad.Controls, "network_keys"),
            patch("pad.os.read", return_value=b""),
        ):
            with self.assertRaises(ConnectionError):
                pad.Reader()
            close.assert_called_once_with(123)
