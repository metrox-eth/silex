"""Collect dimOS joystick packets locally without a network or a physical device."""

import json
from types import SimpleNamespace as NS

from replay_drive import FakeGo, pad_for

from base import Drive


def stream(axis, sign, refresh):
    t = NS(
        pos=[0.0, 0.0, 0.31],
        vel=[0.0, 0.0, 0.0],
        temps=[43] * 12,
        battery=39,
        feet=[44] * 4,
        summary=dict,
        fresh=lambda: True,
    )
    pad = pad_for("20bc:5001")
    r = FakeGo()
    d = Drive(r, t, lambda *args, **kwargs: None)
    cmds = []
    pad.feed(0, 1, pad.enable, 1)
    for i in range(105):
        tm = i * 0.02
        if i == 0 or (i < 55 and refresh):
            pad.feed(tm, 2, pad.sticks[axis], sign * (32767 - i % 2))
        events = [pad.feed(tm, 1, pad.enable, 0)] if i == 55 else []
        d.tick(pad, events, tm)
        j = r.log[-1][1]
        cmds.append([j["ly"], -j["lx"], -j["rx"]])
    assert all(not any(x) for x in cmds[55:])
    return cmds


if __name__ == "__main__":
    cases = {
        "idle": [[0, 0, 0]] * 105,
        "old_pulse": [[0, -0.17, 0]] * 55 + [[0, 0, 0]] * 50,
    }
    for name, axis, sgn in [
        ("right", 2, 1),
        ("left", 2, -1),
        ("backward", 3, 1),
        ("forward", 3, -1),
    ]:
        cases[name] = stream(axis, sgn, True)
    cases["quiet_stick"] = stream(2, 1, False)
    print(json.dumps(cases))
