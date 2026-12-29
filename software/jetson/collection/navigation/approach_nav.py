"""Plan a local paper alignment in metres. No actuator handles."""

from pathlib import Path
import math, json, numpy as np
from scipy.ndimage import distance_transform_edt
from follow import transform, simulated
from dimos.navigation.replanning_a_star.min_cost_astar import min_cost_astar
from dimos.msgs.nav_msgs.OccupancyGrid import OccupancyGrid


def read(p):
    return json.loads(p.read_text())


def paper(d):
    view = read(d / "minz/survey.json")
    ranked = read(d / "minz/positioning.json")
    if not 160 < view["camera_height_mm"] < 215:
        return None
    for p in ranked["ordered"]:
        if p["partial"] or p["support"] != "local patch":
            continue
        x, y, z = p["forward_right_up_mm"]
        a, b, c, e = p["box"]
        matching = []
        for o in view["front"]:
            u, v, r, t = o["box"]
            if o["name"] == "Paper" and u < (a + c) / 2 < r and v < (b + e) / 2 < t:
                matching.append(o)
        if len(matching) == 1:
            return [x / 1000.0, -y / 1000.0, z / 1000.0]
    return None


def body_cloud(points, pose):
    x, y, yaw = pose
    u, v = transform(-yaw, points[:, 0] - x, points[:, 1] - y)
    return np.column_stack((u, v, points[:, 2]))


def corridor(points, pose, goal):
    # Native dimOS lidar is in odom. The small field test is strictly lateral.
    q = body_cloud(points, pose)
    if len(q) < 1000 or not np.isfinite(q).all():
        raise ValueError("Incomplete LiDAR")
    obs = q[(q[:, 2] > 0.05) & (q[:, 2] < 1.1)]
    close = obs[
        (np.abs(obs[:, 0]) < 0.52) & (obs[:, 1] > -0.30) & (obs[:, 1] < goal + 0.35)
    ]
    floor = q[(q[:, 2] >= -0.14) & (q[:, 2] <= 0.05)]
    strip = floor[
        (abs(floor[:, 0]) < 0.30) & (floor[:, 1] >= 0.36) & (floor[:, 1] < 0.58)
    ]
    if len(close) or len(strip) < 15:
        raise ValueError("Near obstacle or insufficient side observations")
    cell = 0.05
    center = 50
    grid = np.full((101, 101), -1, dtype=np.int8)

    def put(a, value):
        pix = np.rint(a[:, :2] / cell).astype(int) + center
        keep = ((pix >= 0) & (pix < 101)).all(axis=1)
        grid[pix[keep, 1], pix[keep, 0]] = value

    put(floor, 0)
    # Only the local line at the present footprint can be externally confirmed.
    # Do not infer general free space across the under-body LiDAR gap.
    n = round(goal / cell)
    grid[center : center + n + 1, center] = 0
    put(obs, 100)
    clearance = distance_transform_edt(grid != 100) * cell
    grid[clearance < 0.46] = 100
    start = (center * cell + 0.001, center * cell + 0.001)
    end = (start[0], start[1] + n * cell)
    costs = OccupancyGrid(grid=grid, resolution=cell, frame_id="body")
    route = min_cost_astar(costs, end, start, unknown_penalty=1.0)
    cells = (
        []
        if route is None
        else [
            (round(p.position.x / cell) - center, round(p.position.y / cell) - center)
            for p in route.poses
        ]
    )
    if cells != [(0, i) for i in range(n + 1)]:
        raise ValueError("No direct lateral path")
    return dict(
        cells=cells,
        resolution_m=cell,
        side_floor_returns=len(strip),
        closest_high_return_m=float(np.linalg.norm(obs[:, :2], axis=1).min()),
        uses_local_floor_confirmation=True,
    )


if __name__ == "__main__":
    root = Path("..")
    before = paper(root / "view-20261229-180145")
    ref = paper(root / "view-20261229-155017")
    goal = round(before[1] - ref[1], 4)
    od = read(Path("first/log.json"))["odom"][-1]
    cloud = np.load("first/lidar.npz")["cloud20"]
    cal = []
    for tol in [0.20, 0.042, 0.045, 0.055, 0.065, 0.075, 0.085]:
        rows = simulated((0, goal), tol=tol)
        cal.append(
            dict(
                tol=tol,
                peak=max(math.hypot(*x[4:6]) for x in rows),
                max_y=max(x[3] for x in rows),
                final=rows[-1][:4],
            )
        )
    report = dict(
        before=before,
        reference=ref,
        requested_left_m=goal,
        simulation=cal,
        screen=corridor(cloud, (od[1], od[2], od[4]), goal),
    )
    print(report)
    Path("target.json").write_text(json.dumps(report, indent=2))
