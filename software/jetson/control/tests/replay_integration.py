"""Run the production loop with real dimOS messages, fake devices and no sockets."""

import contextlib
import types
import unittest
from unittest.mock import MagicMock, patch

from replay_arm import sample
from replay_drive import FakeGo, pad_for

import base
import silex
from arm import HOME


class SessionDone(BaseException):
    pass


class Integration(unittest.TestCase):
    def test_end_to_end_field(self):
        pkt = FakeGo()
        pkt.disconnect = MagicMock()
        pkt.conn.isConnected = True

        def read(topic, request):
            assert request["api_id"] in (1001, 1002)
            return {
                "data": {
                    "header": {"status": {"code": 0}},
                    "data": '{"name":"mcf","enable":true}',
                }
            }

        pkt.publish_request = read

        class Observable:
            def __init__(self, payload):
                self.payload = payload

            def subscribe(self, cb):
                for i in range(13):
                    cb({"data": self.payload})
                return MagicMock()

        pkt.unitree_sub_stream = lambda _: Observable(
            {"position": [0, 0, 0.31], "velocity": [0, 0, 0]}
        )
        pkt.lowstate_stream = lambda: Observable(
            {
                "foot_force": [45] * 4,
                "bms_state": {"soc": 70},
                "motor_state": [{"temperature": 35}] * 12,
            }
        )
        arm = sample()
        for d, g in zip(arm, HOME):
            d.update(goal=g, q=g, on=1)
        pad = pad_for("20bc:5001")
        seq = iter(
            [(1, pad.enable, 1), (2, 2, 18000), (1, pad.enable, 0), (1, pad.select, 1)]
        )

        def poll():
            event = pad.feed(base.time.monotonic(), *next(seq))
            return [event] if event else []

        fixture = types.SimpleNamespace(p=pad, poll=poll, close=MagicMock())
        key = MagicMock()
        key.is_symlink.return_value = False
        key.stat.return_value = types.SimpleNamespace(
            st_uid=base.os.getuid(), st_mode=0o600
        )
        key.read_text.return_value = "fixture"
        say = MagicMock()
        with (
            patch.object(base, "wifi", return_value=contextlib.nullcontext()),
            patch.object(base, "check_route"),
            patch.object(base.Path, "home") as root,
            patch.object(base, "UnitreeWebRTCConnection", return_value=pkt),
            patch.object(base, "Reader", return_value=fixture),
            patch.object(
                base.subprocess, "run", return_value=types.SimpleNamespace(returncode=0)
            ),
        ):
            root.return_value.__truediv__.return_value = key
            base.field(types.SimpleNamespace(sample=lambda: arm), say)
        self.assertEqual(pkt.log[0][0], "joy")
        self.assertGreater(pkt.log[0][1]["lx"], 0)
        self.assertFalse(any(pkt.log[-1][1].values()))
        self.assertNotIn("up", pkt.log)
        pkt.disconnect.assert_called_once()
        fixture.close.assert_called_once()

    def test_hotplug_and_failed_return(self):
        states = []
        errors = []
        p = pad_for("20bc:5001")
        seq = iter([[], ["lookup:WALK"], ["lookup:WALK"], ["lookup:WALK"], ["B"]])

        def poll():
            try:
                return next(seq)
            except StopIteration:
                raise SessionDone

        reader = types.SimpleNamespace(p=p, poll=poll, close=MagicMock())
        link = types.SimpleNamespace(sample=sample)

        def fake_handle(events, pad, blocked, say):
            def failed(link, guard, say):
                say("ELBOW", "test")
                errors.append(1)
                raise RuntimeError("J2 alarm 32")

            return real_handle(
                events,
                pad,
                blocked,
                link_factory=lambda: contextlib.nullcontext(link),
                fold=failed,
                say=say,
            )

        real_handle = silex.handle
        with (
            patch.object(
                silex, "report", side_effect=lambda s, d, **kw: states.append((s, d))
            ),
            patch.object(
                silex,
                "Reader",
                side_effect=[
                    FileNotFoundError("/dev/input/js0"),
                    reader,
                    reader,
                    reader,
                ],
            ),
            patch.object(silex, "handle", side_effect=fake_handle),
            patch.object(
                silex.arm, "open_bus", return_value=contextlib.nullcontext(link)
            ),
            patch.object(silex.time, "sleep"),
            self.assertRaises(SessionDone),
        ):
            silex.run()
        self.assertEqual(len(errors), 1)
        self.assertIn(("STOPPED", "J2 alarm 32"), states)
        self.assertEqual(states[0][0], "WAITING")
