"""Explicit one-shot command for the SILEX arm. No Go2 transport, motion on import or automatic retry."""

import json
import os
import sys
import time
from contextlib import closing
from pathlib import Path

import arm
from pad import Reader
from silex import report


def direct():
    with closing(Reader()) as listener, arm.open_bus() as bus:

        def interrupt():
            events = listener.poll()
            arm.require(
                "B" not in events
                and listener.p.stop not in listener.p.keys
                and not listener.p.quit,
                "Operator stop",
            )

        interrupt()
        initial = bus.sample()
        print("initial", arm.measured(initial), "WALK", arm.HOME, flush=True)
        if arm.home(initial):
            report("WALK", "Already holding WALK", q=arm.measured(initial))
            return
        arm.require(arm.stage(initial), "Check actual posture")
        trace = arm.RecordingLink(bus)
        try:
            arm.fold(trace, interrupt, report)
            for _ in range(5):
                time.sleep(0.10)
                final = trace.sample()
                arm.require(arm.home(final), "WALK hold not confirmed")
            report(
                "WALK",
                "Direct return confirmed by encoders",
                q=arm.measured(final),
                goal=arm.targets(final),
                on=[d["on"] for d in final],
                load=[d["load"] for d in final],
            )
        except Exception as exc:
            report("STOPPED", str(exc))
            raise
        finally:
            with Path(__file__).with_name("direct-trace.jsonl").open("a") as f:
                f.write(
                    json.dumps(
                        {"time": time.strftime("%Y-%m-%d %T"), "rows": trace.rows}
                    )
                    + "\n"
                )


if __name__ == "__main__" and sys.argv[1:] == ["--walk"]:
    os.umask(0o077)
    direct()
