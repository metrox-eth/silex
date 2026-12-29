"""Assess side approach in CAD against photos. Does not load control software."""

import sys, json
from pathlib import Path

from local_geometry import *
from coarse_bin import points
from transfer import REFERENCE
from side_arc import rad
from envelope import m
import itertools

which = sys.argv[3]
carry = list(REFERENCE)


def score(chain):
    out = []
    for i, (s, e) in enumerate(itertools.pairwise(chain)):
        hits = set()
        level = 1000
        shoulder = 0
        camera = 1000
        paper = 1000
        floor = 1000
        for gap in (1500, 2800):
            q1, q2 = [read_pose(list(p) + [gap]) for p in (s, e)]
            assert within(q1) and within(q2)
            hits.update(score_path(q1, q2)["collisions"])
            for q in np.linspace(q1, q2, 12):
                mm = metrics(q)
                shoulder = max(shoulder, mm["shoulder_Nm"])
                floor = min(floor, *mm["lowest_by_jaw_mm"])
        q = np.linspace(rad(np.array(s)), rad(np.array(e)), 41)
        p, d = points(q)
        tip = p[-1]

        # Cover a conservative closed volume over the estimated bin including walls.
        def box(x):
            return np.maximum.reduce(
                [x[..., 0] - 117, abs(x[..., 1]) - 144, x[..., 2] - 308]
            )

        # Sample body of wrist camera and arm. Keep the print and lead away from rim.
        for a in (8, 42, 73):
            cam = p[-2] + a * d[:, :, 1] + d[:, :, 2] * 74
            camera = min(camera, np.min(box(cam)) - 33)
        for j in range(1, 8):
            level = min(
                level,
                np.min(box(np.linspace(p[j - 1], p[j], 6))) - (43 if j < 7 else 38),
            )
        paper = np.min(box(tip)) - 65
        row = dict(
            leg=i,
            contacts=sorted(hits),
            camera=round(float(camera), 1),
            arm=round(float(level), 1),
            paper=round(float(paper), 1),
            floor=floor,
            peak=shoulder,
            tip=tip[-1].round(1).tolist(),
        )
        print(row, flush=True)
        out.append(row)
    return out


try:
    c = read(scene / "candidate.json")
    way = read(Path("navigation/" + which + ".json"))["knots"]
    chain = [carry] + way + [way[-2]] + way[-3::-1] + [carry, c["knots"][12]]
    out = score(
        chain[: len(way) + 1] + [c["knots"][1]]
    )  # last direct leg is diagnostic only
    ret = score([way[2], c["knots"][1], c["knots"][0]])
    st = score([c["knots"][9], way[0]])
    bench = dict(
        source=which,
        simulated=True,
        from_hold=out[:-1],
        diagnostic_skip=out[-1],
        return_observe=ret,
        from_nominal=st,
    )
    (scene / (which + "-check.json")).write_text(json.dumps(bench, indent=2))
finally:
    robot.close()
