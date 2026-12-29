import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import status


class WorkshopView(unittest.TestCase):
    def test_reconnect_shows_stop_and_cause(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "session.jsonl"
            stop = {
                "state": "STOP",
                "detail": "Zero requested",
                "time": "12:30:04",
                "samples": 23,
                "seconds": 0.46,
                "odom_delta_m": 0.021,
            }
            quiet = {
                "state": "PAD QUIET",
                "detail": "Center the sticks.",
                "time": "12:30:04",
            }
            path.write_text(
                "x" * 66000
                + "\n"
                + "\n".join(map(json.dumps, [stop, quiet, {"state": "TELEMETRY"}]))
                + '\n{"partial":'
            )
            self.assertEqual(list(status.recent(path)), [stop, quiet])
            rendered = status.display(stop)
            self.assertIn("23 commands", rendered)
            self.assertIn("odometry 2.1 cm", rendered)
            self.assertNotIn("step", rendered)
            self.assertNotIn("odometry", status.display(dict(stop, odom_delta_m=None)))

    def test_history_only_skips_service_lookup(self):
        with (
            patch.object(status, "recent", return_value=[]),
            patch("status.subprocess.run") as run,
            patch("builtins.print") as output,
        ):
            status.main(history_only=True)
        run.assert_not_called()
        self.assertIn("Saved events only", output.call_args.args[0])

    def test_paused_history_is_not_live(self):
        past = [{"state": "WALK", "detail": "Arm folded", "time": "12:30:00"}]
        with (
            patch.object(status, "recent", return_value=past),
            patch("status.subprocess.run") as run,
            patch("builtins.print") as output,
        ):
            run.return_value.returncode = 3
            status.main()
        msg = " ".join(str(c.args) for c in output.call_args_list)
        self.assertIn("RECENT EVENTS", msg)
        self.assertIn("PAUSED", msg)
        self.assertNotIn("LIVE", msg)
