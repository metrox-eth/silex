"""Visual selection must identify an existing depth track. No hardware interfaces."""

from pathlib import Path
import sys, json, numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "positioning"))
from ridge import clouds_for, read
from paper_target import score, Gripper

root = Path(sys.argv[1])
box = [int(x) for x in sys.argv[2:]]
assert len(box) == 4 and 1 < box[0] < box[2] < 846 and 1 < box[1] < box[3] < 479
label = dict(name="Paper", box=box, source="Reviewed current color and wrist images")
clouds = clouds_for(root, label)
result = score(clouds, root.name, 2796, Gripper().gap_mm(2796, "opening"))
result["template_j8"] = result.pop("j8")
result["source_label"] = label
result["frame"] = "camera ground projection, forward left up, mm"
np.savez_compressed(
    root / "paper.npz", **{"frame" + str(i): z for i, z in enumerate(clouds)}
)
(root / "minz/reviewed.json").write_text(json.dumps(result, indent=2))
print(result["selected"])
print(
    [(i["cut_mm"], i["centroid_mm"], i["axis_left_deg"]) for i in result["scans"][::4]]
)
