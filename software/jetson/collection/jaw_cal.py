import os

"""Attended SILEX empty-gripper measurement. Only writes the J8 RAM goal."""

from pathlib import Path
import sys, json, time
from contextlib import closing
import cv2 as cv

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "control"))
import arm
from arm import require
from pad import Reader

lo, hi = arm.LIMITS[7]
BASE = 2450


def read(bus):
    d = arm.decode(8, bus.read(8, 40, 31))
    require(
        d["state"] == 0 and d["on"] == 1 and d["cap"] == 500,
        "J8 alarm or profile change",
    )
    if not (108 <= d["v"] <= 126 and 0 < d["temp"] < 50):
        data = []
        require(d["load"] < 250, "J8 effort")
        for _ in range(7):
            time.sleep(0.005)
            v, t, _, status = bus.read(8, 62, 4)
            require(status == 0, "J8 alarm")
            data.append((v, t))
        good = [(v, t) for v, t in data if 110 <= v <= 126 and 0 < t < 47]
        require(len(good) >= 6 and data[-1] == good[-1], f"J8 repeat {data}")
        d.update(v=good[-1][0], temp=good[-1][1])
    return d


def set_jaw(bus, tick):
    require(type(tick) == int and lo <= tick <= hi, "outside stored arc")
    status, alarm = bus.sdk.write2ByteTxRx(bus.port, 8, 42, tick)
    require(status == 0 and alarm == 0, f"J8 response {status} / {alarm}")


def empty_sweep(bus, pad, goal, trace):
    d = read(bus)
    start = d["q"]
    last = start
    t0 = changed = time.monotonic()
    require(abs(start - goal) <= 300, "increment too large for measurement")

    def stop():
        events = pad.poll()
        require(
            "B" not in events and not pad.p.quit and pad.p.stop not in pad.p.keys,
            "B stop",
        )

    stop()
    try:
        set_jaw(bus, goal)
        while True:
            stop()
            d = read(bus)
            now = time.monotonic()
            trace.append(
                [round(now - t0, 4), goal, d["q"], d["load"], d["v"], d["temp"]]
            )
            require(d["goal"] == goal and lo - 5 <= d["q"] <= hi + 5, "readback")
            if abs(last - d["q"]) >= 2:
                changed = now
                last = d["q"]
            require(
                d["load"] < 250 and now - changed < 0.28 and now - t0 < 1.5,
                "J8 resisted movement",
            )
            if not d["moving"] and abs(d["q"] - goal) <= 15:
                time.sleep(0.06)
                final = read(bus)
                require(
                    not final["moving"]
                    and final["load"] < 90
                    and abs(final["q"] - goal) <= 15,
                    "J8 not resting",
                )
                return final
            time.sleep(0.015)
    except BaseException:
        a = read(bus)
        if lo <= a["q"] <= hi:
            set_jaw(bus, a["q"])
        raise


def run(folder, goals, expected=BASE):
    out = Path(folder)
    out.mkdir(mode=0o700, exist_ok=False)
    with closing(Reader()) as pad, arm.open_bus() as bus:
        a = bus.sample()
        start = read(bus)
        require(
            arm.targets(a)[:7] == arm.HOME[:7]
            and all(d["on"] == 1 and not d["moving"] for d in a)
            and max(abs(d["q"] - q) for d, q in zip(a[:7], arm.HOME[:7])) < 39
            and abs(start["q"] - expected) <= 15,
            "not held",
        )
        saved = bus.read(8, 3, 37)
        cam = cv.VideoCapture(
            str(
                next(
                    Path("/dev/v4l/by-id").glob(
                        os.getenv("SILEX_WRIST_ID", "*Sonix*index0")
                    )
                )
            ),
            cv.CAP_V4L2,
        )
        rows = []
        try:
            cam.set(cv.CAP_PROP_FOURCC, cv.VideoWriter_fourcc(*"MJPG"))
            cam.set(cv.CAP_PROP_FRAME_WIDTH, 1280)
            cam.set(cv.CAP_PROP_FRAME_HEIGHT, 720)
            cam.set(cv.CAP_PROP_BUFFERSIZE, 1)
            for _ in range(14):
                cam.grab()
            for ix, g in enumerate([None, *goals]):
                trace = []
                row = dict(trace=trace)
                rows.append(row)
                d = empty_sweep(bus, pad, g, trace) if g is not None else start
                for _ in range(4):
                    cam.grab()
                ok, f = cam.read()
                name = f"{ix:02d}-{d['q']}.jpg"
                require(
                    ok
                    and f.shape[:2] == (720, 1280)
                    and cv.imwrite(str(out / name), f, [cv.IMWRITE_JPEG_QUALITY, 96]),
                    "camera",
                )
                settled = read(bus)
                require(
                    abs(settled["q"] - d["q"]) <= 5 and settled["load"] < 90, "unstable"
                )
                row.update(
                    image=name,
                    actual=settled["q"],
                    goal=d["goal"],
                    load=settled["load"],
                    peak=max([s[3] for s in trace] + [0]),
                )
                print(name, "rest", row["load"], "peak", row["peak"], flush=True)
            require(
                bus.read(8, 3, 37) == saved and arm.home(bus.sample()), "final feedback"
            )
            print("WALK and EEPROM verified")
        finally:
            cam.release()
            (out / "samples.json").write_text(json.dumps(rows, indent=2))
