"""Run the dimOS simulator and inspect the actual plan without opening hardware."""

from pathlib import Path
import json
import math
import wave
import tempfile
import sys
import subprocess


def smoke():
    import stance, segments, fold_replay, summary, paper_survey
    import paper_pick, over6, place6
    from runpaths import require_live_scene
    from follow import simulated
    from wrist_alignment import band
    from jaw_profile import Gripper

    assert len(paper_pick.approach()) > 0
    assert [s.open_jaws for s in paper_pick.stages] == [False, True, True]
    assert paper_pick.source == "view-20261229-190926"
    assert 4.5 < Gripper().gap_mm(1564, "closing") < 4.8
    assert band(2796)[2] > band(2796)[0]
    try:
        require_live_scene()
    except RuntimeError:
        pass
    else:
        raise AssertionError("The example must stay offline")
    trajectory = simulated((0.116, 0.075), yaw=0)
    assert len(trajectory) > 1 and all(
        math.isfinite(float(x)) for x in trajectory[-1][2:4]
    )
    print("dimOS simulation, jaw calibration, paper approach and drop order OK")
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve().parent / "audio/line_clear.py"),
                "--render",
            ],
            check=True,
            cwd=d,
        )
        with wave.open(str(Path(d) / "SILEX-preview.wav")) as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (
                48000,
                2,
                2,
            )
            assert 3 < w.getnframes() / w.getframerate() < 4


if __name__ == "__main__":
    smoke()
