"""ElRobot follower. Feetech transport and the measured SILEX HOME path only."""

import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

import scservo_sdk as sdk

import servo_profile as profile

IDS = tuple(range(1, 9))
REFERENCES = json.loads(Path(__file__).with_name("references.json").read_text())
LIMITS = REFERENCES["joint_limits"]
HOME = tuple(REFERENCES["poses"]["WALK"]["median"])
# Sensor snapshot from the interrupted return. Used only to identify a supported arm.
OBSERVED = (1999, 988, 1434, 3259, 2054, 1284, 2054, 2450)
ENTRY = (2000, 992, 1432, 3158, 2054, 1285, 2052, 2450)


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def matches(q, ref, tol):
    return len(q) == len(ref) == 8 and all(abs(x - y) <= tol for x, y in zip(q, ref))


def measured(s):
    return tuple(d["q"] for d in s)


def targets(s):
    return tuple(d["goal"] for d in s)


def home(s):
    return (
        matches(targets(s), HOME, 3)
        and matches(measured(s), HOME, 39)
        and all(d["on"] and not d["moving"] for d in s)
    )


def held_on_return(s):
    # Measured after the wrist stop. Never used as a commanded pose.
    return (
        targets(s) == (2000, 992, 1432, 3122, 2054, 1380, 2052, 2450)
        and matches(measured(s), targets(s), 8)
        and all(
            d["on"] == 1 and not d["moving"] and d["load"] < profile.OVERLOAD * 10
            for d in s
        )
    )


def stage(s):
    return held_on_return(s) or (
        matches(measured(s), OBSERVED, 8)
        and targets(s) == ENTRY
        and all(
            d["on"] == int(i != 4)
            and not d["moving"]
            and d["load"] < profile.OVERLOAD * 10
            for i, d in enumerate(s, 1)
        )
    )


def decode(i, b):
    u = lambda a: b[a - 40]
    w = lambda a: u(a) + 256 * u(a + 1)
    return {
        "on": u(40),
        "goal": w(42),
        "q": w(56),
        "moving": u(66),
        "acc": u(41),
        "speed": w(46),
        "cap": w(48),
        "load": w(60) & 1023,
        "temp": u(63),
        "v": u(62),
        "state": u(65),
    }


def inspect(s, short):
    require(len(s) == 8, "incomplete arm feedback")
    for i, d in enumerate(s, 1):
        require(d["state"] == 0, f"J{i} alarm {d['state']}")
        require(
            0 < d["cap"] <= profile.CAP and d["load"] <= profile.CAP,
            f"J{i} load {d['load']} cap {d['cap']}",
        )
    suspects = [
        (i, d)
        for i, d in enumerate(s, 1)
        if not (107 <= d["v"] <= 126 and 0 < d["temp"] < 50)
    ]
    for i, d in suspects:
        label = f"J{i} {d['v'] / 10:.1f} V, {d['temp']} C"
        require(
            len(suspects) == 1
            and 100 <= d["v"] <= 126
            and 0 < d["temp"] < 60
            and d["load"] < profile.OVERLOAD * 10,
            label,
        )
        # Check the original anomaly before allowing another target. No alarm is filtered.
        # J8 sometimes alternates a low voltage and a high temperature in
        # adjacent packets. Only accept once five clean readings agree.
        voltage_bad = d["v"] < 107
        temp_bad = d["temp"] >= 50
        clean = 0
        for _ in range(6):
            v, t, _, alarm = short(i, 62, 4)
            cross = (
                i == 8
                and d["load"] == 0
                and (
                    (voltage_bad and 110 <= v <= 126 and 50 <= t < 60)
                    or (temp_bad and 100 <= v < 107 and 0 < t < 47)
                )
            )
            require(
                alarm == 0 and ((110 <= v <= 126 and 0 < t < 47) or cross),
                f"{label}, repeat {v / 10:.1f} V, {t} C, alarm {alarm}",
            )
            clean = 0 if cross else clean + 1
            if clean == 5:
                break
            time.sleep(0.004)
        require(clean == 5, f"J{i} unstable voltage or temperature")
        d.update(v=v, temp=t)
    return s


class Bus:
    def __init__(self, port):
        self.port = port
        self.sdk = sdk.PacketHandler(0)
        self.high_since = {}

    def read(self, i, address, n):
        data, status, alarm = self.sdk.readTxRx(self.port, i, address, n)
        require(
            status == 0 and not alarm and len(data) == n,
            f"J{i} receive {status}, alarm {alarm}",
        )
        return data

    def check_ids(self):
        for i in IDS:
            b = self.read(i, 3, 31)
            word = lambda j, data=b: int.from_bytes(
                bytes(data[j - 3 : j - 1]), "little"
            )
            require(
                (word(3), b[2], b[30], word(9), word(11))
                == (777, i, 0, *LIMITS[i - 1]),
                f"J{i} wrong profile",
            )

    def sample(self):
        # GroupSyncRead discards the per-servo error byte. Keep it via the SDK's readRx.
        require(
            self.sdk.syncReadTx(self.port, 40, 31, list(IDS), len(IDS)) == 0,
            "sync read failed",
        )
        replies = [self.sdk.readRx(self.port, i, 31) for i in IDS]
        frames = []
        for i, (buf, status, alarm) in enumerate(replies, 1):
            require(
                status == 0 and not alarm and len(buf) == 31,
                f"J{i} receive {status}, alarm {alarm}",
            )
            frames.append(decode(i, buf))
        result = inspect(frames, self.read)
        self.check_effort(result, time.monotonic())
        return result

    def check_effort(self, frames, now):
        # The load field is PWM duty, not a force sensor. A brief peak is normal.
        # Stop on persistent overload before the stored hardware trip. Never clear an alarm.
        for j, d in enumerate(frames, 1):
            if d["load"] < 10 * profile.OVERLOAD:
                self.high_since.pop(j, None)
                continue
            since = self.high_since.setdefault(j, now)
            require(
                now - since < profile.TRIP_TIME * 0.01 - profile.SETTLE,
                f"J{j} sustained overload",
            )

    def send(self, goals):
        if not goals:
            return
        group = sdk.GroupSyncWrite(self.port, self.sdk, 42, 2)
        for i, q in goals.items():
            require(
                1 <= i <= 7 and LIMITS[i - 1][0] <= q <= LIMITS[i - 1][1],
                f"J{i} outside travel",
            )
            require(group.addParam(i, list(q.to_bytes(2, "little"))), "duplicate joint")
        require(group.txPacket() == 0, "target packet failed")

    def enable_elbow(self):
        # The in-range target is already stored. A repeated position write did not
        # enable the passive elbow on the real arm.
        a = self.sample()
        require(
            stage(a)
            and not a[3]["on"]
            and a[3]["goal"] == LIMITS[3][1]
            and a[3]["state"] == 0
            and 0 < a[3]["speed"]
            and 0 < a[3]["acc"],
            "Unexpected elbow start",
        )
        status, alarm = self.sdk.write1ByteTxRx(self.port, 4, 40, 1)
        require(status == 0 and alarm == 0, f"J4 enable response {status}/{alarm}")

    def halt(self, active):
        # Never move a passive axis on cancellation. Re-read before holding.
        hold = {}
        for i in active:
            try:
                d = decode(i, self.read(i, 40, 31))
                if not d["on"] or d["state"]:
                    continue
                if i == 4 and d["q"] > LIMITS[3][1]:
                    self.sdk.write1ByteTxRx(self.port, 4, 40, 0)
                elif LIMITS[i - 1][0] <= d["q"] <= LIMITS[i - 1][1]:
                    hold[i] = d["q"]
            except (OSError, RuntimeError, ValueError) as e:
                print("Stop feedback", i, e, flush=True)
        self.send(hold)


@contextmanager
def open_bus():
    paths = list(
        Path("/dev/serial/by-id").glob(
            os.environ.get("SILEX_SERVO_ID", "usb-1a86_USB_Single_Serial*")
        )
    )
    require(len(paths) == 1, "Expected one Waveshare adapter")
    import fcntl
    import subprocess
    import termios

    path = str(paths[0].resolve())
    require(
        path.startswith("/dev/ttyACM")
        and subprocess.run(["fuser", path], capture_output=True, check=False).returncode
        == 1,
        "Servo bus busy",
    )
    port = sdk.PortHandler(path)
    require(port.setBaudRate(1000000), "Servo port unavailable")
    try:
        fcntl.ioctl(port.ser.fileno(), termios.TIOCEXCL)
        link = Bus(port)
        link.check_ids()
        yield link
    finally:
        try:
            fcntl.ioctl(port.ser.fileno(), termios.TIOCNXCL)
        finally:
            port.closePort()


class RecordingLink:
    """Keep recent measurements in memory. Write them only after a stop or completion."""

    def __init__(self, bus):
        self.bus = bus
        self.rows = []
        self.start = time.monotonic()

    def sample(self):
        a = self.bus.sample()
        self.rows.append(
            [
                round(time.monotonic() - self.start, 3),
                measured(a),
                targets(a),
                [d["load"] for d in a],
                [d["on"] for d in a],
                [d["temp"] for d in a],
            ]
        )
        return a

    def send(self, goals):
        self.bus.send(goals)

    def enable_elbow(self):
        self.bus.enable_elbow()

    def halt(self, active):
        self.bus.halt(active)


def arrive(link, goal, poll, align_wrist=False):
    """Watch the actual joint response. The servos own the motion timing."""
    progress = {}
    while True:
        poll()
        a = link.sample()
        require(targets(a) == goal, "Target readback changed")
        now = time.monotonic()
        ready = True
        for j, (d, tgt) in enumerate(zip(a, goal), 1):
            require(d["on"] == 1, f"J{j} lost holding torque")
            error = abs(d["q"] - tgt)
            if error <= 34 and not d["moving"]:
                continue
            ready = False
            best, since = progress.setdefault(j, (error, now))
            if error < best - 2:
                progress[j] = (error, now)
            elif now - since >= profile.SETTLE:
                raise RuntimeError(
                    f"J{j} stalled at {d['q']}, target {tgt}, load {d['load']}"
                )
        if ready or (
            align_wrist and abs(a[5]["q"] - HOME[5]) <= abs(a[2]["q"] - HOME[2])
        ):
            return a
        time.sleep(0.01)


def fold(link, poll, report):
    """The only position targets written here are the original taught WALK angles."""
    a = link.sample()
    if home(a):
        return
    require(stage(a), "Unrecognized start. No motion.")
    active = set()
    goals = list(targets(a))

    def command(*joints, align_wrist=False):
        poll()
        active.update(joints)
        for j in joints:
            goals[j - 1] = HOME[j - 1]
        link.send({j: HOME[j - 1] for j in joints})
        return arrive(link, tuple(goals), poll, align_wrist)

    try:
        poll()
        report("ELBOW", "Engaging J4 from the measured stop")
        poll()
        if not held_on_return(a):
            active.add(4)
            link.enable_elbow()
            # Enabling torque alone did not start the servo. Confirm enable,
            # then immediately issue the taught target instead of awaiting the old goal.
            enabled = link.sample()
            require(
                enabled[3]["on"] == 1 and targets(enabled) == tuple(goals),
                "J4 enable or target readback failed",
            )
        a = command(4)
        require(a[3]["q"] <= LIMITS[3][1], "Elbow clearance incomplete")
        report("FOLDING", "Returning to the taught WALK angles")
        # Start the longer wrist motion first. Start the other joints as their
        # remaining distance catches up. No invented waypoint or timer.
        command(6, align_wrist=True)
        end = command(1, 2, 3, 5, 7)
        require(home(end), "WALK not held")
    except BaseException:
        if active:
            link.halt(active)
        raise
