"""Passive Go2 positioning advice. No bus, network, or velocity output."""

from pathlib import Path
import math, json, sys


def read(p):
    return json.loads(p.read_text())


def propose(folder):
    # MOSS object tracks and calibrated five-frame surfaces belong to this view only.
    d = Path(folder) / "minz"
    data = read(d / "objects.json")
    frames = read(d / "tracked.json")
    patches = read(d / "fold-replay.json")["results"]
    subjects = []
    for track in frames["tracks"]:
        rows = track["views"]
        if [v["frame"] for v in rows] != list(range(5)):
            continue
        if not all(x["source"] == "rgb_and_depth" for x in rows):
            continue
        sample = rows[2]
        patch = next(
            (
                x
                for x in patches
                if x["box"] == sample["xyxy"] and x["support_forward_right_up_mm"]
            ),
            None,
        )
        xyz = (
            patch["support_forward_right_up_mm"]
            if patch
            else [round(1000 * s, 1) for s in sample["surface_m"]]
        )
        if not patch:
            xyz[1] = -xyz[1]
        if not all(math.isfinite(x) for x in xyz) or xyz[0] <= 0:
            continue
        clipped = any(
            v["xyxy"][3] >= 479 or v["xyxy"][0] <= 1 or v["xyxy"][2] >= 847
            for v in rows
        )
        subjects.append(
            dict(
                forward_right_up_mm=xyz,
                partial=clipped,
                box=sample["xyxy"],
                support="local patch" if patch else "surface only",
            )
        )
    # Treat untracked near patches as occupancy, never let a far label hide a close object.
    for patch in patches:
        xyz = patch["support_forward_right_up_mm"]
        if not xyz or any(
            math.dist(xyz[:2], s["forward_right_up_mm"][:2]) < 24 for s in subjects
        ):
            continue
        subjects.append(
            dict(
                forward_right_up_mm=xyz,
                partial=patch["box"][3] >= 479,
                box=patch["box"],
                support="unassociated",
            )
        )
    subjects.sort(key=lambda s: math.hypot(*s["forward_right_up_mm"][:2]))
    result = dict(
        observation=d.parent.name,
        motion=False,
        ordered=subjects,
        decision="observe",
        source="MOSS five-view tracks and supported_centre",
    )
    if not subjects or not (160 < data["ground"]["height_mm"] < 215):
        return result
    front = subjects[0]
    x, y, _ = front["forward_right_up_mm"]
    if front["partial"] and x < 210:
        result.update(
            decision="reverse_then_reobserve", camera_recession_mm=round(230 - x, 1)
        )
    elif (
        not front["partial"]
        and front["support"] == "local patch"
        and 210 <= x <= 260
        and abs(y) < 80
    ):
        result.update(decision="stationary_arm_survey")
    return result


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        r = propose(folder)
        print(folder, r["decision"], r.get("camera_recession_mm"), len(r["ordered"]))
        (Path(folder) / "minz/positioning.json").write_text(
            json.dumps(r, indent=2) + "\n"
        )
