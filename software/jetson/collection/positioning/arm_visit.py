"""Supervised elbow-camera alignment using the three taught references only."""

import os, sys, math, json, time, threading
from pathlib import Path
from contextlib import closing
import numpy as np, cv2, pyrealsense2 as rs

base = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(base), str(Path(__file__).resolve().parents[2] / "control")]
from minz import config
from pad import Reader
import arm
from arm import require
from dimos.manipulation.planning.trajectory_generator.joint_trajectory_generator import (
    JointTrajectoryGenerator,
)

cv2.setNumThreads(1)


def reference(name):
    return tuple(arm.REFERENCES["poses"][name]["median"][:7]) + (2450,)


W, O, P = map(reference, ("WALK", "OBSERVE", "PRE_GRASP"))


class Feedback(arm.Bus):
    def sample(self):
        rows = []
        for i in arm.IDS:
            a = self.read(i, 40, 10)
            c = self.read(i, 56, 11)
            d = arm.decode(i, list(a) + [0] * 6 + list(c))
            require(
                d["state"] == 0 and d["on"] == 1,
                f"J{i} state {d['state']} torque {d['on']}",
            )
            if not (107 <= d["v"] <= 126 and 0 < d["temp"] < 50):
                short = []
                for _ in range(12):
                    time.sleep(0.012)
                    row = self.read(i, 62, 4)
                    require(row[3] == 0, "servo status")
                    short.append(row)
                    if len(short) >= 5 and all(
                        107 <= v <= 126 and 0 < t < 47 for v, t, _, _ in short[-5:]
                    ):
                        break
                    time.sleep(0.004)
                else:
                    raise RuntimeError(f"J{i} electrical {short}")
                print("short confirmation", i, d["temp"], d["v"], short, flush=True)
                d.update(temp=short[-1][1], v=short[-1][0])
            rows.append(d)
        self.check_effort(rows, time.monotonic())
        return arm.inspect(rows, self.read)


def path(a, b):
    r = math.pi / 2048
    change = max(abs(x - y) for x, y in zip(a[:7], b[:7]))
    retract = b[1] < a[1] - 80 and a[1] > 1800
    rate = 145 if retract else 500
    rates = [max(1, abs(x - y)) / change for x, y in zip(a[:7], b[:7])]
    tr = JointTrajectoryGenerator(
        num_joints=7,
        max_velocity=[v * rate * r for v in rates],
        max_acceleration=[v * 1300 * r for v in rates],
        points_per_segment=math.ceil(change / (6 if retract else 14)) + 28,
    ).generate([[(x - 2048) * r for x in pose[:7]] for pose in (a, b)])
    last = 0.0
    seq = []
    for item in tr.points[1:]:
        q = tuple(round(v / r + 2048) for v in item.positions)
        require(all(lo <= s <= hi for s, (lo, hi) in zip(q, arm.LIMITS)), "travel")
        seq.append((item.time_from_start - last, q))
        last = item.time_from_start
    require(seq[-1][1] == b[:7], "endpoint")
    return seq


def advance(link, stop, from_q, to_q, seq):
    prev = from_q[:7]
    for dt, q in seq:
        tick = time.monotonic()
        stop()
        a = link.sample()
        require(arm.targets(a)[:7] == prev, "unexpected target")
        # A moving joint can lag under load. Wait for it to catch up before
        # advancing the spline. Stop on a stall, alarm or sustained overload.
        lag = lambda a: max(abs(d["q"] - v) for d, v in zip(a, prev))
        while lag(a) > 85:
            stop()
            require(time.monotonic() - tick < 0.40, "stalled during trajectory")
            time.sleep(0.01)
            a = link.sample()
            require(arm.targets(a)[:7] == prev, "changed target")
        if a[1]["load"] >= 240 and q[1] < prev[1]:
            # No new goal under sustained load. A stationary servo can sit
            # just below its reported overload threshold with a nonzero error.
            # Never leave the previous unreachable target applied indefinitely.
            since = time.monotonic()
            while a[1]["load"] >= 240:
                stop()
                if time.monotonic() - since >= 0.28:
                    raise RuntimeError("J2 lift did not unload")
                time.sleep(0.015)
                a = link.sample()
                require(arm.targets(a)[:7] == prev, "changed target")
        if dt > time.monotonic() - tick:
            time.sleep(max(0, dt - (time.monotonic() - tick)))
        stop()
        link.send({i + 1: y for i, (x, y) in enumerate(zip(prev, q)) if x != y})
        prev = q
    a = arm.arrive(link, to_q, stop)
    print("reached", arm.measured(a), [d["load"] for d in a], flush=True)
    return a


class Views:
    def __init__(self, out):
        self.out = out
        self.end = threading.Event()
        self.stage = "before"
        self.saved = []
        self.latest = 0.0
        self.pipe = rs.pipeline()
        self.cam = cv2.VideoCapture(
            str(
                next(
                    Path("/dev/v4l/by-id").glob(
                        os.getenv("SILEX_WRIST_ID", "*Sonix*index0")
                    )
                )
            ),
            cv2.CAP_V4L2,
        )
        self.cam.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cam.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    def record(self):
        prev = 0.0
        while not self.end.is_set():
            b = self.pipe.wait_for_frames(1200)
            now = time.monotonic()
            stage = self.stage
            if now - prev < 0.105 and stage not in ("pre", "hover", "pick"):
                continue
            prev = now
            rgb, l, r, d = (
                b.get_color_frame(),
                b.get_infrared_frame(1),
                b.get_infrared_frame(2),
                b.get_depth_frame(),
            )
            if not all((rgb, l, r, d)):
                continue
            self.latest = now
            if stage in ("pre", "hover", "pick"):
                self.saved.append(
                    (
                        stage,
                        now - self.zero,
                        [np.asanyarray(z.get_data()).copy() for z in (rgb, l, r, d)],
                    )
                )
            cv2.imwrite(
                str(self.out / f"nose-{now - self.zero:07.3f}-{stage}.jpg"),
                np.asanyarray(rgb.get_data()),
            )

    def record_wrist(self):
        last = 0.0
        while not self.end.is_set():
            ok, im = self.cam.read()
            now = time.monotonic()
            if not ok:
                break
            if now - last > 0.095:
                cv2.imwrite(
                    str(self.out / f"wrist-{now - self.zero:07.3f}-{self.stage}.jpg"),
                    im,
                )
                last = now

    def __enter__(self):
        self.pipe.start(config())
        self.zero = time.monotonic()
        self.threads = [
            threading.Thread(target=fn, daemon=True)
            for fn in (self.record, self.record_wrist)
        ]
        for t in self.threads:
            t.start()
        time.sleep(1.4)
        require(
            self.latest > 0 and time.monotonic() - self.latest < 0.25,
            "D455 unavailable",
        )
        return self

    def __exit__(self, *error):
        self.end.set()
        for t in self.threads:
            t.join(1.5)
        self.pipe.stop()
        self.cam.release()
        for i, (name, tm, ims) in enumerate(self.saved):
            for eye, im in zip(("nose", "left", "right", "depth"), ims):
                cv2.imwrite(str(self.out / f"{name}-{i:02d}_{eye}.png"), im)
        (self.out / "exposures.json").write_text(
            json.dumps([[v[0], v[1]] for v in self.saved])
        )


def interrupted(pad):
    require(
        "B" not in pad.poll() and not pad.p.quit and pad.p.stop not in pad.p.keys,
        "B stop",
    )


def alignment():
    plan = [(a, b, path(a, b)) for a, b in [(W, O), (O, P), (P, O), (O, W)]]
    return plan


def trial(out):
    plan = alignment()
    with Views(out) as camera, closing(Reader()) as pad, arm.open_bus() as raw:
        b = arm.RecordingLink(Feedback(raw.port))
        stop = lambda: interrupted(pad)
        stop()
        a = b.sample()
        require(
            arm.home(a)
            and arm.targets(a) == W
            and all(d["speed"] == 600 and d["acc"] == 30 for d in a),
            "initial WALK",
        )
        print("start", arm.measured(a), flush=True)
        try:
            for i, (src, dst, seq) in enumerate(plan):
                camera.stage = ["observe", "approach", "withdraw", "fold"][i]
                state = advance(b, stop, src, dst, seq)
                if dst == P:
                    camera.stage = "pre"
                    t = time.monotonic()
                    while time.monotonic() - t < 0.43:
                        stop()
                        d = b.sample()
                        require(arm.matches(arm.measured(d), P, 43), "pre drift")
                        time.sleep(0.012)
            camera.stage = "walk"
            time.sleep(0.2)
            require(arm.home(b.sample()), "WALK")
            print("complete", flush=True)
        except BaseException:
            b.halt(range(1, 8))
            raise
        finally:
            (out / "arm.json").write_text(json.dumps(b.rows))


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["--check"]:
        for a, b, seq in alignment():
            print(
                a,
                b,
                round(sum(dt for dt, q in seq), 2),
                max(
                    max(abs(x - y) for x, y in zip(q, r))
                    for (_, q), (_, r) in zip(seq, seq[1:])
                ),
            )
        with arm.open_bus() as bus:
            src = Feedback(bus.port)
            for _ in range(12):
                a = src.sample()
            print(arm.targets(a), arm.measured(a), arm.home(a))
    if sys.argv[1:] == ["--visit"]:
        d = base / "positioning/visit-from-walk"
        d.mkdir(exist_ok=False)
        trial(d)
