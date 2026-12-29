"""Optional passive step of survey.sh for the nearest fully visible paper."""

from pathlib import Path
import json, sys
from ridge import clouds_for, read, IncompleteView, iou
from paper_target import score, Gripper


def paper_view(folder):
    folder = Path(folder)
    info = read(folder / "minz/positioning.json")
    result = dict(
        outputs_to_robot=0,
        selected=None,
        source=folder.name,
        instruction=info["decision"],
    )
    survey = read(folder / "minz/survey.json")
    if not 160 < survey["camera_height_mm"] < 215:
        return dict(result, instruction="reobserve")
    # Choose the nearest complete paper with its own depth track. A
    # closer wrapper is still an obstacle, never the paper's range.
    for subject in info["ordered"]:
        if subject["partial"] or subject["support"] != "local patch":
            continue
        labels = [
            o
            for o in survey["front"]
            if o["name"] == "Paper" and iou(o["box"], subject["box"]) > 0.6
        ]
        if len(labels) == 1:
            break
    else:
        return (
            result
            if info["decision"] != "stationary_arm_survey"
            else dict(result, instruction="no_unique_paper")
        )
    x, right, up = subject["forward_right_up_mm"]
    result.update(paper_forward_left_up_mm=[x, -right, up], source_label=labels[0])
    if not (210 <= x <= 260 and abs(right) < 80):
        return dict(result, instruction="position_for_paper")
    try:
        frames = clouds_for(folder, labels[0])
    except IncompleteView as exc:
        return dict(result, instruction="reobserve", reason=str(exc))
    # At survey time the jaws may be folded. Use the measured open template
    # only as a projected envelope, never as a live reading or motor command.
    reference = 2796
    data = score(frames, folder.name, reference, Gripper().gap_mm(reference, "opening"))
    data["template_j8"] = data.pop("j8")
    data["frame"] = "camera ground projection, forward left up, mm"
    data.update(paper_forward_left_up_mm=[x, -right, up], source_label=labels[0])
    return data


if __name__ == "__main__":
    for src in sys.argv[1:]:
        result = paper_view(src)
        (Path(src) / "minz/paper-plan.json").write_text(
            json.dumps(result, indent=2, allow_nan=False)
        )
        print(src, result["instruction"], result.get("selected"))
