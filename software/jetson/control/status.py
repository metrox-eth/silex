"""Read-only workshop view. Reopen after Select to see what happened away from the Mac."""

import json
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

STATE = Path(__file__).with_name("state.json")
LOG = STATE.with_name("session.jsonl")


def recent(path=LOG):
    """Read a bounded tail. Skip partial events and frequent telemetry."""
    lines = deque(maxlen=12)
    if path.is_file():
        with path.open("rb") as f:
            f.seek(max(0, f.seek(0, 2) - 65536))
            for row in f:
                try:
                    event = json.loads(row)
                except (ValueError, UnicodeError):
                    continue
                if event["state"] != "TELEMETRY":
                    lines.append(event)
    return lines


def display(event):
    detail = event["detail"]
    if "samples" in event:
        detail += f" · {event['samples']} commands in {event['seconds']:.2f} s"
        distance = event.get("odom_delta_m")
        if distance is not None:
            detail += f" · odometry {100 * distance:.1f} cm"
    return f"{event['time']}  {event['state']}  {detail}"


def main(history_only=False):
    print("SILEX V0.3   /   FIELD CONTROL", flush=True)
    print("Y   Home     B   Stop     Start   Connect     Select   Workshop", flush=True)
    history = recent()
    if history:
        print("RECENT EVENTS   /   Jetson time", flush=True)
        for event in history:
            print(display(event), flush=True)
    if history_only:
        print("Saved events only. Check the listener terminal for live status.")
        return
    last = None
    while True:
        if subprocess.run(
            ["systemctl", "--user", "is-active", "--quiet", "silex-pad-ready"],
            check=False,
        ).returncode:
            print("PAUSED   No active silex-pad-ready service. Foreground control is unknown.", flush=True)
            break
        if STATE.exists():
            data = json.loads(STATE.read_text())
            if data != last:
                print("LIVE", display(data), flush=True)
                if data["state"] == "CONNECTING":
                    print(
                        "The Mac will lose contact. Use Select on the pad to return.",
                        flush=True,
                    )
                last = data
        time.sleep(0.35)


if __name__ == "__main__":
    try:
        main(history_only="--history" in sys.argv[1:])
    except KeyboardInterrupt:
        pass
