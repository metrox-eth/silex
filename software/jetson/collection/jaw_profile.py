"""SILEX camera/encoder calibration. Pure conversion, no serial or motion I/O."""

from pathlib import Path
import json
import math
import numpy as np

ROOT = Path(__file__).resolve().parent
FILE = ROOT / "jaw" / "calibration.json"


def fit(rows):
    arc = json.loads((ROOT.parent / "control" / "references.json").read_text())[
        "joint_limits"
    ][7]
    # The URDF prismatic multiplier is 11.5 mm per radian per jaw.
    scale = (2 * 11.5 * 2.2028) / (arc[1] - arc[0])
    result = dict(
        model="SILEX ElRobot stock parallel gripper",
        id=8,
        axes=7,
        limits_ticks=arc,
        commanded_and_tested_ticks=[1422, 2920],
        measured_encoder_range=[
            min(r["actual"] for r in rows),
            max(r["actual"] for r in rows),
        ],
        width_source="MOSS silhouette check plus SILEX wrist inner edges, rows 611 through 641. Millimeters use the nominal URDF stroke. No external gauge.",
        samples=len(rows),
        largest_observed_px=max(r["gap_px"] for r in rows),
        moss_pairs=sum(bool(r["moss_tips"]) for r in rows),
        wrist_px=[1280, 720],
        scale_mm_per_tick=scale,
        walk_goal=2450,
        zero_evidence="No resolved gap at the 1422 close command. Contact force and zero clearance are not established.",
        references={},
    )
    for name in ("opening", "closing"):
        data = []
        for prev, row in zip(rows, rows[1:]):
            if Path(prev["file"]).parent != Path(row["file"]).parent:
                continue
            if (row["actual"] > prev["actual"]) != (name == "opening"):
                continue
            if row["gap_px"] <= 8:
                continue
            data.append(
                [
                    float("repeat" in row["file"]),
                    row["actual"],
                    row["command"],
                    row["gap_px"],
                ]
            )
        a = np.array(data)
        x = a[:, 1]
        target = a[:, 3]
        train = a[:, 0] == 0
        p = np.polyfit(x[train], target[train], 1)
        test_err = np.abs(np.polyval(p, x[~train]) - target[~train])
        slope, intercept = np.polyfit(x, target, 1)
        zero = -intercept / slope
        result["references"][name] = dict(
            count=len(data),
            px_per_tick=float(slope),
            zero_fit_tick=float(zero),
            direction_lag_ticks=float(np.median(a[:, 2] - x)),
            holdout_samples=len(test_err),
            holdout_mae_px=round(float(test_err.mean()), 2),
            holdout_max_px=round(float(test_err.max()), 2),
            width_at_walk_nominal_mm=round(max(0, (2450 - zero) * scale), 2),
        )
    return result


class Gripper:
    def __init__(self):
        self.data = json.loads(FILE.read_text())
        if (self.data["id"], self.data["axes"]) != (8, 7):
            raise ValueError("Wrong actuator profile")

    def gap_mm(self, ticks, direction):
        a, b = self.data["limits_ticks"]
        if not a <= ticks <= b:
            raise ValueError("Encoder outside calibrated range")
        return max(
            0.0,
            (ticks - self.data["references"][direction]["zero_fit_tick"])
            * self.data["scale_mm_per_tick"],
        )

    def wrist_estimate(self, gap_px, pads):
        if not pads or gap_px is None or not math.isfinite(gap_px) or gap_px <= 8:
            return None
        if gap_px > self.data["largest_observed_px"] or pads[0][0] >= pads[1][0]:
            return None
        return dict(
            observed_px=gap_px,
            tips_px=pads,
            nominal_mm={
                name: round(
                    gap_px * self.data["scale_mm_per_tick"] / v["px_per_tick"], 2
                )
                for name, v in self.data["references"].items()
            },
            note="Empty-jaw estimate only. Direction unknown in a still. URDF scale, no gauge.",
        )

    def nominal_command(self, wanted_mm, direction):
        if not math.isfinite(wanted_mm) or wanted_mm < 0:
            raise ValueError("Invalid gap")
        ref = self.data["references"][direction]
        lo, hi = self.data["commanded_and_tested_ticks"]
        if wanted_mm == 0 and direction == "closing":
            return lo
        target = round(
            ref["zero_fit_tick"]
            + wanted_mm / self.data["scale_mm_per_tick"]
            + ref["direction_lag_ticks"]
        )
        if not lo <= target <= hi:
            raise ValueError("Gap outside measured travel")
        return target


if __name__ == "__main__":
    rows = json.loads((ROOT / "jaw" / "optical.json").read_text())
    result = fit(rows)
    FILE.write_text(json.dumps(result, indent=2) + "\n")
    g = Gripper()
    for action in ["opening", "closing"]:
        widths = [g.gap_mm(q, action) for q in range(1422, 2999)]
        assert np.all(np.diff(widths) >= 0)
        assert result["references"][action]["holdout_max_px"] < 6
        try:
            g.nominal_command(90, action)
        except ValueError:
            pass
        else:
            raise AssertionError("Unexpected NC90 gap")
    print(json.dumps(result, indent=2))
