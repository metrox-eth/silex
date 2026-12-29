"""A single listener for a supervised SILEX session. Starts without commanding hardware."""

import json
import os
import sys
import time
from contextlib import closing
from pathlib import Path

import arm
from pad import Reader

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "state.json"
LOG = ROOT / "session.jsonl"


def report(state, detail, **data):
    event = json.dumps(
        dict(time=time.strftime("%Y-%m-%d %T"), state=state, detail=detail, **data),
        allow_nan=False,
    )
    with LOG.open("a") as f:
        f.write(event + "\n")
    if state != "TELEMETRY":
        tmp = STATE.with_suffix(".new")
        tmp.write_text(event + "\n")
        tmp.replace(STATE)
        print(event, flush=True)


def describe(a):
    if arm.home(a):
        return "WALK", "Fold confirmed. Start connects to the Go2."
    if arm.stage(a):
        return "READY", "Stopped mid-return. Y requests the taught WALK. B interrupts."
    for j, (d, ref) in enumerate(zip(a, arm.OBSERVED), 1):
        if abs(d["q"] - ref) > 8:
            return (
                "CHECK",
                f"J{j} reads {d['q']}, expected near {ref} at this start. No motion.",
            )
        if d["on"] != int(j != 4):
            return "CHECK", f"J{j} holding torque differs from the setup. No motion."
    return "CHECK", "The servo profile has changed. No motion."


def idle_status(a, pad):
    result = describe(a)
    if result[0] == "CHECK":
        return result
    if pad.p.sleeping():
        return "WAKE", "Wake the Fantech. The USB receiver is present."
    return result


def inspect():
    with arm.open_bus() as link:
        a = link.sample()
        state, _ = describe(a)
        with closing(Reader()) as pad:
            status, detail = idle_status(a, pad)
            print(
                json.dumps(
                    {
                        "read_only": True,
                        "state": status,
                        "arm": state,
                        "detail": detail,
                        "device": pad.p.dev,
                        "start": pad.p.start,
                        "select": pad.p.select,
                        "neutral": pad.p.centered(),
                        "q": arm.measured(a),
                        "torque": [d["on"] for d in a],
                        "temp": [d["temp"] for d in a],
                        "target": arm.targets(a),
                        "ram_speed_acc_cap": [arm.profile.values(d) for d in a],
                    }
                )
            )
        return state in ("READY", "WALK")


def handle(
    events,
    pad,
    blocked,
    link_factory=arm.open_bus,
    connect=None,
    fold=arm.fold,
    say=report,
):
    if pad.p.quit or "B" in events:
        pad.p.quit = False
        say("LOCAL", "Workshop Wi-Fi. No base command.")
        return
    if "center" in events:
        say("PAD", "Center both sticks and release the triggers.")
        return
    if any(k in events for k in ("lookup:OBSERVE", "lookup:PRE_GRASP")):
        say("DEMO", "Collection poses are offline during the walking trial.")
        return
    if not ("connect" in events or "lookup:WALK" in events):
        return
    if pad.p.sleeping():
        say("WAKE", "Wake the Fantech")
        return
    if blocked:
        say("STOPPED", blocked)
        return

    def guard():
        actions = pad.poll()
        arm.require(
            "B" not in actions and not pad.p.quit and pad.p.centered(), "Operator stop"
        )

    with link_factory() as link:
        a = link.sample()
        if "connect" in events:
            if not arm.home(a):
                say(*describe(a))
                return
            pad.close()
            if connect is None:
                from base import field

                connect = field
            connect(link, say)
            say("LOCAL", "Session ended. Workshop network requested.")
            return "reopen"
        if arm.home(a) or not arm.stage(a):
            say(*describe(a))
            return
        if not pad.p.centered() or pad.p.on:
            say("PAD", "Center sticks and release R1.")
            return
        say("HOMING", "Y received. Checking the arm.")
        if fold is arm.fold and isinstance(link, arm.Bus):
            trace = arm.RecordingLink(link)
            try:
                fold(trace, guard, say)
            finally:
                with (ROOT / "arm-trace.jsonl").open("a") as f:
                    f.write(
                        json.dumps(
                            {"time": time.strftime("%Y-%m-%d %T"), "rows": trace.rows}
                        )
                        + "\n"
                    )
        else:
            fold(link, guard, say)
        a = link.sample()
        arm.require(arm.home(a), "WALK not confirmed")
        say("WALK", "Arm folded. Start connects to the Go2.", q=arm.measured(a))
        return "reopen"


def run():
    # A disconnect or dropped event must never repeat a motion.
    blocked = ""

    def note(state, detail, **data):
        nonlocal blocked
        if state == "ELBOW":
            blocked = "HOME interrupted. Check the last arm reading."
        if state == "WALK":
            blocked = ""
        report(state, detail, **data)

    while True:
        try:
            with closing(Reader()) as pad:
                if blocked:
                    report("STOPPED", blocked)
                else:
                    with arm.open_bus() as link:
                        a = link.sample()
                        report(
                            *idle_status(a, pad), q=arm.measured(a), device=pad.p.dev
                        )
                asleep = pad.p.sleeping()
                while True:
                    events = pad.poll()
                    if not blocked and asleep != pad.p.sleeping():
                        asleep = pad.p.sleeping()
                        with arm.open_bus() as link:
                            report(*idle_status(link.sample(), pad))
                    if events and handle(events, pad, blocked, say=note) == "reopen":
                        break
                    time.sleep(0.015)
        except Exception as exc:  # noqa: BLE001 - report a driver fault and do not replay the command
            reason = (
                str(exc)[:230]
                if isinstance(exc, (RuntimeError, OSError))
                else type(exc).__name__
            )
            if blocked and blocked.startswith("HOME interrupted"):
                blocked = reason
            if blocked:
                reason = blocked
            if (
                not blocked
                and isinstance(exc, (FileNotFoundError, PermissionError))
                and "/input/" in reason
            ):
                reason = "Waiting for the Fantech receiver"
            report("STOPPED" if blocked else "WAITING", reason)
            time.sleep(0.7)


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["--check"]:
        sys.exit(0 if inspect() else 2)
    if sys.argv[1:] == ["--listen"]:
        run()
    else:
        sys.exit(
            "Use --check for a passive diagnostic or --listen for local operator control."
        )
