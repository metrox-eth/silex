from local_geometry import *

# Differential visual registration of the observed jaw end in PRE_GRASP.
real = np.array([1999, 2517, 1946, 2034, 2054, 2610, 2054, 2454])
at = read_pose(real)
optical = read(Path("positioning/measure/tip-bounds.json"))
mid = np.median(
    np.array([r["bounds_mm"] for r in optical["views"] if "bounds_mm" in r])
    .mean(axis=2)
    .reshape(-1, 2, 3)
    .mean(axis=1),
    axis=0,
)
correction = mid - np.array(metrics(at)["point_mm"])
print("registration", mid, metrics(at), correction)


def ticks(q):
    t = []
    for k in range(7):
        if k in (4, 6):
            v = round(2048 + q[k] * 2048 / math.pi)
        else:
            v = mapper.angle_to_steps(
                k,
                q[k],
                MotorSnapshot(k + 1, 0, *ref["joint_limits"][k], True, 12.0, True),
            )
        t.append(v)
    return t + [2450]


def make(x, y, h, tilt, theta, seed):
    a = -math.radians(theta)
    run = np.array([math.cos(a), math.sin(a), 0.0])
    closing = np.array([math.sin(a), -math.cos(a), 0.0])
    t = math.radians(tilt)
    direction = run * math.sin(t) + np.array([0.0, 0.0, -1.0]) * math.cos(t)
    xyz = (np.array([x, -y, h]) - correction) * [0.001, -0.001, 0.001]
    T = make_transform(
        np.column_stack((closing, direction, np.cross(closing, direction))), xyz
    )
    solver = IKSolver(robot)

    def accept(q):
        if not within(q) or np.max(np.abs(np.subtract(q, seed))) > 1.0:
            return False
        return not score_path(seed, q)["collisions"]

    result = solver.solve_pose(urdf_to_world(Ai @ T), seed, accept=accept)
    if result.accepted:
        return result.angles


def inspect(q):
    a = metrics(q)
    return [ticks(q)[:7], a["lowest_by_jaw_mm"], a["shoulder_Nm"]]
