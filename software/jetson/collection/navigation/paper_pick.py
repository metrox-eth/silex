"""One attended attempt for a freshly localized fold with empty-return logic."""

import os, sys, json, time, signal
from pathlib import Path
from contextlib import closing

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "positioning"))
from continue_fold import (
    arm,
    WithReadRetry,
    interrupted,
    Views,
    Reader,
    path,
    require,
    silex,
)
from transfer_motion import advance
from gentle_close import grip
from approach_profile import verified_approach
from pick import set_jaw
from side_drop import outgoing, returning, stages, way, follow
from transfer import OBSERVED_RIM, HOLD
from wrist_alignment import observe, decision, gpu_model, lab, cv

from runpaths import scene

here = scene() / "navigation"
plan = json.loads((here / "pick-plan.json").read_text())
source = plan["source"]
require(source.startswith("view-") and "/" not in source, "survey source")
camref = here.parent / source / "minz"
local = json.loads((camref / "reviewed.json").read_text())
require(local["selected"] and local["source"] == source, "Survey has changed")

knots = list(map(tuple, plan["knots"]))
require(
    all(
        not r["pairs"] and r["min_mm"] > 0 and r.get("min_125", 1) > 0
        for r in plan["report"]
    ),
    "Check path",
)
HOLD[knots[4]] = tuple(v + e for v, e in zip(knots[4], [0, 8, 32, 22, 4, 10, 5]))
curves = [path(a, c) for a, c in zip(knots, knots[1:])]


return_empty = [
    (2076, 2156, 1944, 2840, 2052, 1750, 2045),
    (2076, 1990, 1944, 2710, 2052, 2000, 2045),
    (2052, 1990, 1520, 2940, 2048, 2380, 2050),
    knots[13],
]


def approach():
    comparison = json.loads((here / "early_roll.json").read_text())
    a, b = verified_approach(plan, comparison)
    return path(a, b)


def run():
    from runpaths import require_live_scene

    require_live_scene()
    direct = approach()
    out = here / ("pick-" + source)
    out.mkdir(mode=0o700)
    with (
        gpu_model(lab, lab / "models/FastSAM-s.pt") as model,
        Views(out) as camera,
        closing(Reader()) as pad,
        arm.open_bus() as raw,
    ):
        bus = WithReadRetry(raw.port)
        b = arm.RecordingLink(bus)

        def stop():
            interrupted(pad)
            require(not (out / "STOP").exists(), "Operator stop")

        def cancel(*args):
            raise RuntimeError("Interrupted")

        for sig in [signal.SIGHUP, signal.SIGTERM]:
            signal.signal(sig, cancel)

        def wait(d):
            t = time.monotonic()
            while time.monotonic() - t < d:
                stop()
                b.sample()
                time.sleep(0.015)

        def snap(phase):
            files = sorted(out.glob(f"wrist-*-{phase}.jpg"))
            require(len(files) >= 4, "Wrist stream")
            return files[-4:-1]

        def move(name, i, j):
            stop()
            camera.stage = name
            jaw = b.sample()[7]["goal"]
            print(name, i, j, time.strftime("%T"), flush=True)
            seq = (
                direct if (i, j) == (1, 3) else [a for leg in curves[i:j] for a in leg]
            )
            return advance(b, stop, knots[i] + (jaw,), knots[j] + (jaw,), seq)

        stop()
        require(arm.home(b.sample()), "WALK expected")
        image = cv.imread(str(sorted(out.glob("nose*before.jpg"))[-2]))
        ref = cv.imread(str(camref / "front.jpg"))
        x, y, u, v = map(round, local["source_label"]["box"])
        roi = (slice(max(0, y - 22), v + 22), slice(max(0, x - 22), u + 22))
        score = float(cv.matchTemplate(image[roi], ref[roi], cv.TM_CCOEFF_NORMED)[0, 0])
        whole = float(cv.matchTemplate(image, ref, cv.TM_CCOEFF_NORMED)[0, 0])
        require(score > 0.9 and whole > 0.94, f"Changed scene {score} {whole}")
        print("scene correlation", score, flush=True)
        try:
            move("observe", 0, 1)
            move("pregrasp", 1, 3)
            camera.stage = "opening"
            grip(b, stop, 2800)
            move("descend", 3, 4)
            camera.stage = "check"
            wait(0.67)
            frames = []
            for p in snap("check"):
                stop()
                v = observe(cv.imread(str(p)), b.sample()[7]["q"], model)
                v["image"] = p.name
                frames.append(v)
            verdict = decision(frames)
            (out / "alignment.json").write_text(
                json.dumps(dict(views=frames, **verdict), indent=2)
            )
            print("Wrist", verdict, [v.get("center_rows") for v in frames], flush=True)
            got = (
                verdict["recommendation"] == "check_depth"
                and sum(v["result"] == "possible_overlap" for v in frames) >= 2
            )
            if got:
                camera.stage = "pinch"
                grip(b, stop, 1434)
                wait(0.24)
            else:
                print("No centered fold. No closure", flush=True)
            # Keep J2 at its target while J6 and J4 shorten the reach.
            move("extract", 4, 9)
            held_at = arm.targets(b.sample())
            knots[9] = knots[11] = held_at[:7]
            curves[11] = path(knots[11], knots[12])
            camera.stage = "inspect"
            wait(0.65)
            held = False
            if got:
                evidence = []
                for p in snap("inspect"):
                    stop()
                    im = cv.imread(str(p))[380:575, 552:740]
                    h, s, v = cv.split(cv.cvtColor(im, cv.COLOR_BGR2HSV))
                    evidence.append(
                        float(((h >= 5) & (h <= 30) & (s > 46) & (v >= 32)).mean())
                    )
                    b.sample()
                print(
                    "Brown support after lift",
                    evidence,
                    "J8",
                    b.sample()[7],
                    flush=True,
                )
                hold = b.sample()[7]["q"]
                held = min(evidence) > 0.10 and hold >= 1434
                if held:
                    follow(b, stop, camera, "side", [*way[:2], *outgoing])
                    camera.stage = "rim"
                    wait(0.25)
                    s = b.sample()
                    require(
                        all(abs(d["q"] - v) <= 15 for d, v in zip(s, OBSERVED_RIM))
                        and abs(s[7]["q"] - hold) < 32
                        and max(d["load"] for d in s) < 250,
                        "Check actual release position",
                    )
                    camera.stage = "release"
                    grip(b, stop, 2800)
                    wait(stages[1].dwell_s)
                    follow(b, stop, camera, "back", returning[:-1])
                elif max(evidence) > 0.08 or hold > 1560:
                    raise RuntimeError("Uncertain payload at clearance")
            camera.stage = "reset"
            grip(b, stop, arm.HOME[7])
            if not held:
                # Reverse from measured carry via the tested shortened sequence.
                follow(b, stop, camera, "withdraw", return_empty)
            else:
                move("fold", 12, 13)
            wait(0.3)
            a = b.sample()
            require(arm.home(a), "WALK hold")
            silex.report(
                "WALK",
                "Arm held after paper trial. Check the camera record.",
                q=arm.measured(a),
                on=[v["on"] for v in a],
                basket_release_commanded=held,
                closure=got,
            )
        except BaseException as error:
            bus.halt(range(1, 8))
            try:
                j = arm.decode(8, bus.read(8, 40, 31))
                if j["on"] and not j["state"]:
                    set_jaw(bus, j["q"])
            except Exception:
                pass
            silex.report("STOPPED", str(error))
            raise
        finally:
            (out / "arm.json").write_text(json.dumps(b.rows))


if __name__ == "__main__":
    os.umask(0o077)
    os.environ.update(
        YOLO_OFFLINE="True",
        YOLO_AUTOINSTALL="False",
        YOLO_CONFIG_DIR=str(here.parent / "yconfig"),
        MPLCONFIGDIR=str(here.parent / "mpl"),
    )
    if (
        sys.argv[1:] == ["--attended-basket"]
        and plan.get("drop") == "top_basket_left_approach"
    ):
        run()
    else:
        print([len(c) for c in curves])
