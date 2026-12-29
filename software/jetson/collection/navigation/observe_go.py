"""Jetson-local capture on the paired Go2. The stock driver selects MCF at connection.
No gait, posture, speed or arm command is sent by this recording program."""

import contextlib, json, logging, os, sys, time, math
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "control"))
from base import wifi, check_route, UnitreeWebRTCConnection, request, RTC_TOPIC
from telemetry import Telemetry


class View:
    def __init__(self):
        self.start = time.monotonic()
        self.data = Telemetry()
        self.clouds = []
        self.od = []
        self.err = []
        self.sport = []

    def pose(self, msg):
        self.data.pose(msg)
        d = msg.get("data", {})
        self.sport.append(
            [
                time.monotonic() - self.start,
                self.data.pos,
                self.data.vel,
                d.get("imu_state", {}).get("rpy", []),
                d.get("mode"),
                d.get("gait_type"),
            ]
        )

    def odom(self, m):
        p = m.position
        q = m.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        self.od.append([time.monotonic() - self.start, p.x, p.y, p.z, yaw])

    def cloud(self, m):
        a = np.asarray(m["data"]["data"]["points"], np.float32).reshape(-1, 3)
        if len(a):
            self.clouds.append((time.monotonic() - self.start, a.copy()))

    def subscribe(self, r):
        return [
            s.subscribe(fn, lambda e: self.err.append(type(e).__name__))
            for s, fn in (
                (r.unitree_sub_stream(RTC_TOPIC["LF_SPORT_MOD_STATE"]), self.pose),
                (r.lowstate_stream(), self.data.low),
                (r.odom_stream(), self.odom),
                (r.raw_lidar_stream(), self.cloud),
            )
        ]

    def dump(self, out):
        scans = list(self.clouds)
        np.savez_compressed(
            out / "lidar.npz", **{f"cloud{i}": p for i, (_, p) in enumerate(scans)}
        )
        (out / "log.json").write_text(
            json.dumps(
                dict(
                    odom=self.od,
                    sport=self.sport,
                    scan_times=[t for t, _ in scans],
                    errors=self.err,
                )
            )
        )


def connect():
    check_route()
    return UnitreeWebRTCConnection(
        "192.168.12.1",
        mode="mcf",
        velocity_api=True,
        aes_128_key=(Path.home() / ".config/silex/go2.key").read_text().strip(),
    )


def survey(out):
    out.mkdir(exist_ok=False)
    v = View()
    result = {}
    try:
        with wifi():
            r = connect()
            subs = []
            try:
                subs = v.subscribe(r)
                result["avoidance"] = json.loads(
                    request(r, "OBSTACLES_AVOID", 1002, {})["data"]
                ).get("enable")
                until = time.monotonic() + 8
                while time.monotonic() < until and (
                    len(v.clouds) < 24 or len(v.od) < 15 or not v.data.fresh()
                ):
                    time.sleep(0.04)
                result.update(
                    **v.data.summary(),
                    scans=len(v.clouds),
                    odom=len(v.od),
                    errors=v.err,
                    pose=v.od[-1:] or v.sport[-1:],
                )
            finally:
                for s in subs:
                    s.dispose()
                r.disconnect()
    except Exception as e:
        result.update(
            error=type(e).__name__,
            reason=str(e)[:120] if isinstance(e, RuntimeError) else "",
        )
    finally:
        v.dump(out)
        (out / "status.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    with (
        open(os.devnull, "w") as sink,
        contextlib.redirect_stdout(sink),
        contextlib.redirect_stderr(sink),
    ):
        survey(Path(sys.argv[1]))
