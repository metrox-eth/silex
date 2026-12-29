"""Continue one verified paper lift using the MOSS ordering and the direct SILEX transfer."""

from paper_pick import (
    arm,
    WithReadRetry,
    os,
    sys,
    signal,
    time,
    closing,
    Reader,
    interrupted,
    require,
    silex,
    Views,
    here,
    cv,
    follow,
    way,
    returning,
    stages,
    grip,
    outgoing,
    OBSERVED_RIM,
    knots,
    json,
    source,
    path,
)

proof = json.loads((here / "carry6.json").read_text())
start = tuple(proof["start"])
nodes = [tuple(r["exit_pose"][:7]) for r in proof["legs"]]
require(
    source == "view-20261229-190926"
    and nodes == knots[8:10]
    and all(
        r["up"]
        and not r["pairs"]
        and not r["lag_pairs"]
        and min(r["camera_margin"], r["arm_bin"], r["camera_bin"]) > 0
        for r in proof["legs"]
    ),
    "Saved path",
)


def run():
    from runpaths import require_live_scene

    require_live_scene()
    out = here / "place-top6"
    out.mkdir(mode=0o700)
    with Views(out) as camera, closing(Reader()) as pad, arm.open_bus() as raw:
        bus = WithReadRetry(raw.port)
        b = arm.RecordingLink(bus)

        def stop():
            interrupted(pad)
            require(not (out / "STOP").exists(), "STOP")

        def abort(*args):
            raise RuntimeError("Interruption")

        for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            signal.signal(sig, abort)

        def wait(d):
            t = time.monotonic()
            while time.monotonic() - t < d:
                stop()
                b.sample()
                time.sleep(0.016)

        def visible(phase):
            files = sorted(out.glob(f"wrist-*-{phase}.jpg"))
            require(len(files) >= 4, "Wrist unavailable")
            evidence = []
            for f in files[-4:-1]:
                h, s, v = cv.split(
                    cv.cvtColor(cv.imread(str(f))[380:575, 552:740], cv.COLOR_BGR2HSV)
                )
                evidence.append(
                    float(((h >= 5) & (h <= 30) & (s > 46) & (v >= 32)).mean())
                )
            print(phase, evidence, flush=True)
            require(min(evidence) > 0.1, "Payload uncertain")

        def check():
            a = b.sample()
            require(abs(a[7]["q"] - start[7]) < 30, "Grip changed")
            return a

        stop()
        a = check()
        require(
            arm.targets(a) == start
            and arm.matches(arm.measured(a), start, 16)
            and all(d["load"] < 165 and not d["moving"] for d in a),
            "Initial pose",
        )
        visible("before")
        front = cv.imread(str(sorted(out.glob("nose*before.jpg"))[-2]), 0)
        ref = cv.imread(str(here / "check-grip6/front.jpg"), 0)
        require(
            cv.matchTemplate(front, ref, cv.TM_CCOEFF_NORMED)[0, 0] > 0.94,
            "Scene changed",
        )
        try:
            follow(b, stop, camera, "clear", nodes)
            camera.stage = "inspect"
            wait(0.68)
            check()
            visible("inspect")
            follow(b, stop, camera, "side", [*way[:2], *outgoing])
            camera.stage = "rim"
            wait(0.65)
            a = check()
            visible("rim")
            require(
                all(abs(d["q"] - v) <= 15 for d, v in zip(a, OBSERVED_RIM))
                and max(d["load"] for d in a) < 250,
                "Rim pose",
            )
            print("Above basket", arm.measured(a), flush=True)
            camera.stage = "release"
            grip(b, stop, 2800)
            wait(max(1.4, stages[1].dwell_s))
            print("Released", arm.measured(b.sample()), flush=True)
            follow(b, stop, camera, "back", returning[:-1])
            camera.stage = "reset"
            grip(b, stop, arm.HOME[7])
            follow(b, stop, camera, "fold", [arm.HOME[:7]])
            wait(0.32)
            a = b.sample()
            require(arm.home(a), "WALK")
            silex.report(
                "WALK",
                "Released over the basket, check the landing footage.",
                q=arm.measured(a),
                load=[d["load"] for d in a],
            )
        except BaseException as e:
            bus.halt(range(1, 8))
            silex.report("STOPPED", str(e))
            raise
        finally:
            (out / "arm.json").write_text(json.dumps(b.rows))


if __name__ == "__main__":
    os.umask(0o077)
    print("Transfer", len(nodes), len(way), len(returning), flush=True)
    if sys.argv[1:] == ["--verified-hold-once"]:
        run()
