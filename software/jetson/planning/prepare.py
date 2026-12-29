"""Package only a geometrically checked route for an attended test."""

import sys, json
from pathlib import Path

scene = Path(sys.argv[1])
name = sys.argv[2]
read = lambda p: json.loads(p.read_text())
plan = read(scene / "candidate.json")
s = read(Path("navigation", name + ".json"))
g = read(scene / (name + "-check.json"))
assert g["source"] == name and plan["source"] == scene.name
assert all(
    not r["contacts"] and min(r[k] for k in ("arm", "camera", "paper", "floor")) > 0
    for r in (g["from_hold"] + g["return_observe"] + g["from_nominal"])
)
assert all(
    not r["pairs"] and r["min_mm"] > 0 and r["min_125"] > 0 for r in plan["report"]
)
plan.update(
    side=s, geometry=g, drop="top_basket_left_approach", classification="visual"
)
Path("navigation/pick-plan.json").write_text(json.dumps(plan, indent=2))
