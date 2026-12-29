"""Local inverse solve near the previous measured approach with the same brown paper."""

from choice import *
from scipy.optimize import least_squares

target = read(Path("positioning/view-20261229-155017/minz/paper-plan.json"))["selected"]
xyz = np.array(target["centroid_mm"]) * [1, -1, 1]
orig = np.array([2081, 2719, 2012, 1922, 2082, 2020, 2044, 2800])
delta = np.array([-4, 8, 31, 19, -4, 8, 6, 0])
H = np.array([2080, 2521, 2072, 2037, 2082, 2036, 2046, 2800])


def readf(q):
    a = read_pose(list(map(float, q)))

    robot.set_angles(a)
    T = A @ robot.frame_urdf(TCP_FRAME)
    return T[:3, 3] * [1000, -1000, 1000] + correction, T[:3, 1], T[:3, 0]


def angles(q):
    x, y, z = readf(q)
    return round(float(np.degrees(np.arctan2(y[0], -y[2]))), 1), round(
        float(np.degrees(np.arctan2(z[1], z[0]))) % 180, 1
    )


def fit(point, pitch):
    axis = math.radians(7)
    t = math.radians(pitch)
    v = np.array(
        [math.cos(axis) * math.sin(t), math.sin(axis) * math.sin(t), -math.cos(t)]
    )
    c = np.array([math.sin(axis), -math.cos(axis), 0])
    if readf(orig)[2] @ c < 0:
        c = -c

    def fun(dx):
        q = orig.astype(float)
        q[:7] += dx
        p, d, r = readf(q + delta)
        return np.r_[p - point, (d - v) * 80, (r - c) * 80, dx * 0.022]

    sol = least_squares(fun, np.zeros(7), diff_step=1e-4, bounds=(-180, 180))
    res = orig.copy()
    res[:7] += np.rint(sol.x).astype(int)
    return res


def details(q):
    a = read_pose(q.tolist())
    m = metrics(a)
    return list(np.round(readf(q)[0], 1)), min(m["lowest_by_jaw_mm"]), m["shoulder_Nm"]
