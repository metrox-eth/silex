"""SILEX prototype. Use the MOSS ordered transfer with the stock eight-axis jaw.
No pose or motion dispatch on import. All positions are local to this one scene."""

import os, sys, time, json, signal
from pathlib import Path
from contextlib import closing

from runpaths import scene

here = scene() / "navigation"

from continue_fold import (
    arm,
    WithReadRetry,
    Views,
    Reader,
    interrupted,
    path,
    require,
    grip,
    silex,
)
from pick import bin_routine, BIN_CLEAR_POSE, BIN_DROP_POSE
from transfer_motion import advance

plan = json.loads((here / "pick-plan.json").read_text())
way = list(map(tuple, plan["side"]["knots"]))
proof = plan["geometry"]
checks = proof["from_hold"] + proof["return_observe"] + proof["from_nominal"]
require(
    len(way) == 9
    and all(
        not r["contacts"] and min(r[k] for k in ("arm", "camera", "paper", "floor")) > 0
        for r in checks
    ),
    "path review",
)
W, O = list(map(tuple, plan["knots"][:2]))
require(W == arm.HOME[:7], "WALK")
stages = bin_routine(
    dict(travel=way[2], drive=O), {BIN_CLEAR_POSE: way[-2], BIN_DROP_POSE: way[-1]}
)
travel, clear, over = [v for name, v in stages[0].moves]
back, drive = [v for name, v in stages[2].moves]
require(
    (travel, clear, over, back, drive) == (way[2], way[7], way[8], way[7], O)
    and stages[1].open_jaws,
    "MOSS order",
)
outgoing = [travel, *way[3:7], clear, over]
returning = [back, *way[6:1:-1], drive, W]


def follow(link, stop, camera, name, poses):
    camera.stage = name
    start = arm.targets(link.sample())
    seq = []
    prev = start
    for n, dest in enumerate(poses):
        goal = tuple(dest) + (start[7],)
        print(name, n, goal, time.strftime("%T"), flush=True)
        stop()
        seq.extend(path(prev, goal))
        prev = goal
    return advance(link, stop, start, goal, seq)


def empty(resume=False):
    from runpaths import require_live_scene

    require_live_scene()
    folder = here / ("empty02" if resume else "empty_travel")
    folder.mkdir(mode=0o700)
    with Views(folder) as camera, closing(Reader()) as pad, arm.open_bus() as raw:
        bus = WithReadRetry(raw.port)
        b = arm.RecordingLink(bus)

        def stop():
            interrupted(pad)
            require(not (folder / "STOP").exists(), "Operator stop")

        def cancel(*args):
            raise RuntimeError("Interrupted")

        for sig in [signal.SIGHUP, signal.SIGTERM]:
            signal.signal(sig, cancel)
        stop()
        a = b.sample()
        if resume:
            require(
                arm.targets(a) == (2645, 1919, 1789, 2233, 1533, 2667, 2713, 2452)
                and arm.matches(arm.measured(a), arm.targets(a), 16)
                and all(d["load"] < 150 and not d["moving"] for d in a),
                "Expected held approach",
            )
        else:
            require(arm.home(a), "Expected WALK")
        try:
            follow(b, stop, camera, "out", outgoing[1:] if resume else [O, *outgoing])
            camera.stage = "rim"
            t0 = time.monotonic()
            while time.monotonic() - t0 < 0.63:
                stop()
                b.sample()
                time.sleep(0.02)
            follow(b, stop, camera, "back", returning[:-1])
            follow(b, stop, camera, "fold", [W])
            require(arm.home(b.sample()), "WALK hold")
            silex.report(
                "WALK",
                "Empty basket approach returned to WALK.",
                q=arm.measured(b.sample()),
            )
        except BaseException as e:
            bus.halt(range(1, 8))
            silex.report("STOPPED", str(e))
            raise
        finally:
            (folder / "arm.json").write_text(json.dumps(b.rows))


if __name__ == "__main__":
    poses = [W, O, *outgoing, *returning]
    print(
        "Empty sweep",
        len(poses),
        sum(t for a, b in zip(poses, poses[1:]) for t, _ in path(a, b)),
        flush=True,
    )
    if sys.argv[1:] == ["--continue-empty01"]:
        empty(resume=True)
