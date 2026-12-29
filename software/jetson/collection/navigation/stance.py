"""One supervised SILEX forward alignment. No arm writes, no auto-retry."""

import sys, os, math, json, contextlib, time, logging, threading
from pathlib import Path
from observe_go import View, wifi, request
from hotspot import connect
from approach_nav import corridor, paper
from follow import Follow, transform
from base import Twist, SPORT_CMD_MCF
from arm import home, open_bus, require
from pad import Reader

sys.path.append(str(Path(__file__).resolve().parents[1] / "positioning"))
import reverse

clock = time.monotonic


def record(out, phase, **info):
    with (out / "events.jsonl").open("a") as f:
        print(
            json.dumps(
                dict(phase=phase, time=time.strftime("%T"), **info), allow_nan=False
            ),
            file=f,
        )


def exercise(r, v, bus, pad, out, goal):
    t = v.data
    rows = []
    last = -1

    def mon():
        nonlocal last
        evt = pad.poll()
        require(
            "B" not in evt and pad.p.stop not in pad.p.keys and not pad.p.quit,
            "Operator stop",
        )
        require(
            t.fresh() and len(t.temps) == 12 and max(t.temps) < 68 and t.battery >= 22,
            "Go2 telemetry",
        )
        if clock() - last > 0.22:
            require(home(bus.sample()), "Arm left WALK")
            last = clock()

    def pose():
        require(v.od and clock() - v.start - v.od[-1][0] < 0.25, "Stale dimOS odometry")
        _, x, y, z, yaw = v.od[-1]
        require(all(map(math.isfinite, (x, y, z, yaw))), "Odometry")
        return (x, y, yaw)

    def rest(up, seconds):
        t0 = clock()
        stable = None
        while clock() - t0 < 8:
            mon()
            if (
                (0.235 < t.pos[2] < 0.43 and len(t.feet) == 4 and min(t.feet) > 15)
                if up
                else (0.02 < t.pos[2] < 0.14)
            ) and math.hypot(*t.vel) < 0.06:
                stable = stable or clock()
                if clock() - t0 >= seconds and clock() - stable >= 0.27:
                    return
            else:
                stable = None
            time.sleep(0.04)
        raise RuntimeError("Pose not settled")

    def geometry():
        require(v.clouds and clock() - v.start - v.clouds[-1][0] < 0.45, "LiDAR stream")
        x, y, yaw = pose()
        a = corridor(
            v.clouds[-1][1],
            (x, y, yaw + math.atan2(0.075, goal) - math.pi / 2),
            math.hypot(goal, 0.075),
        )
        a["axis"] = "toward paper"
        a["path_floor_returns"] = a.pop("side_floor_returns")
        return a

    def note(phase, **kwargs):
        record(
            out, phase, pose=pose(), seconds=clock() - v.start, **t.summary(), **kwargs
        )

    def stop():
        r.stop_movement()
        r.sport_command(SPORT_CMD_MCF["StopMove"])

    require(
        SPORT_CMD_MCF["StopMove"] == 1003 and SPORT_CMD_MCF["FreeWalk"] == 2045,
        "Unexpected mode",
    )
    require(
        json.loads(request(r, "MOTION_SWITCHER", 1001, {})["data"]).get("name")
        == "mcf",
        "MCF",
    )
    require(
        json.loads(request(r, "OBSTACLES_AVOID", 1002, {})["data"]).get("enable")
        == True,
        "Avoidance",
    )
    for _ in range(80):
        if t.fresh() and len(v.od) >= 12:
            break
        time.sleep(0.05)
    mon()
    require(
        0.02 < t.pos[2] < 0.14 and math.hypot(*t.vel) < 0.06, "Expected crouched base"
    )
    note("before")
    require(r.standup(), "StandUp")
    rest(True, 3.1)
    request(r, "SPORT_MOD", 2045, {})
    rest(True, 2)
    require(
        json.loads(request(r, "OBSTACLES_AVOID", 1002, {})["data"]).get("enable")
        == True,
        "Avoidance changed",
    )
    rest(True, 0.35)
    note("standing")
    try:
        screen = geometry()
        origin = pose()
        tracker = Follow(origin, (goal, 0.075), speed=0.22, tol=0.046)
        note("start", goal_forward=goal, goal_left=0.075, screen=screen)
        entered = clock()
        while True:
            mon()
            now = clock()
            x, y, a = pose()
            dx, dy = transform(-origin[2], x - origin[0], y - origin[1])
            da = math.remainder(a - origin[2], 2 * math.pi)
            require(
                0.22 < t.pos[2] < 0.43
                and abs(da) < 0.19
                and abs(dy) < 0.110
                and -0.035 < dx < 0.16,
                "Forward corridor exceeded",
            )
            geometry()
            cmd = tracker.tick(now, (x, y, a))
            status = tracker.phase()
            rows.append([now - entered, status, dx, dy, da, *cmd, list(t.feet)])
            if status in ("arrived", "aborted"):
                break
            # Forward the actual dimOS output during settling as well as tracking.
            # Use zero Twist during the native rest check. StopMove only at exit.
            if status == "tracking" and now - entered > 1.0:
                note("handoff", status="initial tracking timeout")
                break
            if now - entered > 5.5:
                note("handoff", status="end of correction window")
                break
            if cmd[0] < -1e-4:
                note("handoff", status="reverse correction withheld", proposed=cmd)
                break
            require(
                math.hypot(*cmd[:2]) < 0.34 and abs(cmd[2]) < 0.15,
                "Trajectory envelope",
            )
            tw = Twist()
            tw.linear.x, tw.linear.y, tw.angular.z = cmd
            require(r.move(tw), "Driver rejected command")
            time.sleep(max(0.001, 0.025 - (clock() - now)))
    finally:
        stop()
        (out / "progress.json").write_text(json.dumps(rows))
    rest(True, 0.65)
    x, y, a = pose()
    dx, dy = transform(-origin[2], x - origin[0], y - origin[1])
    note(
        "settled",
        dx=dx,
        dy=dy,
        yaw_change=math.remainder(a - origin[2], math.tau),
        controller=tracker.phase(),
    )
    mon()
    require(r.liedown(), "StandDown")
    rest(False, 2.25)
    note("resting", walk=home(bus.sample()))


def run(before, out):
    detail = json.loads((before / "minz/near-paper.json").read_text())
    p = detail["paper_forward_left_up_mm"]
    require(
        267 < p[0] < 278 and 68 < p[1] < 81 and detail["source"] == before.name,
        "Target moved",
    )
    goal = (p[0] - 155.6) / 1000.0
    require(0.1 <= goal <= 0.12, "One small forward approach")
    v = View()
    with contextlib.closing(Reader()) as pad, open_bus() as bus:
        require(home(bus.sample()), "WALK")
        with wifi():
            import subprocess

            probe = subprocess.run(
                ["ping", "-c", "3", "-W", "1", "192.168.12.1"],
                capture_output=True,
                text=True,
            )
            require(probe.returncode == 0, "Go2 not reachable")
            record(out, "network", ping=probe.stdout.splitlines()[-2:])
            r = connect()
            subs = []
            end = threading.Event()
            reverse.start = v.start = clock()
            reverse.out = out
            thread = threading.Thread(target=reverse.video, args=(end,), daemon=True)
            try:
                subs = v.subscribe(r)
                thread.start()
                exercise(r, v, bus, pad, out, goal)
            finally:
                end.set()
                for sub in subs:
                    sub.dispose()
                r.disconnect()
                if thread.is_alive():
                    thread.join(timeout=1)
                v.dump(out)
    record(out, "done")


if __name__ == "__main__" and sys.argv[1:] == ["--attended-forward-once"]:
    os.umask(0o077)
    logging.disable(logging.CRITICAL)
    d = Path(os.environ.get("SILEX_APPROACH_LOG", "oblique04"))
    d.mkdir(exist_ok=False)
    with (
        open(os.devnull, "w") as s,
        contextlib.redirect_stdout(s),
        contextlib.redirect_stderr(s),
    ):
        try:
            run(Path(os.environ["SILEX_APPROACH_VIEW"]), d)
        except Exception as exc:
            record(
                d,
                "stop",
                error=type(exc).__name__,
                reason=str(exc)[:130]
                if isinstance(exc, (RuntimeError, ValueError))
                else "driver",
            )
            sys.exit(1)
