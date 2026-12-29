"""Model-only reach study. No servo addresses, waypoint exports or hardware calls."""

from reach import *
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
import itertools
from math import pi
from functools import lru_cache

axis = np.array([0.0, 1.0, 0.0])
grip = "Gripper_Base_v1_1"
# Arc conversion based on the NormaCore follower mapping for the seven rotary axes.
bounds = np.array(
    [
        [
            float(m.joints["rev_motor_%02d" % i].find("limit").get(k))
            for k in ["lower", "upper"]
        ]
        for i in range(1, 8)
    ]
)


def to_rad(q):
    p = np.array(q[:7])
    lo, hi = np.array(ref["joint_limits"][:7]).T
    return bounds[:, 0] + (p - lo) / (hi - lo) * (bounds[:, 1] - bounds[:, 0])


limits = bounds.T
pre = to_rad(ref["poses"]["PRE_GRASP"]["median"])
walk = to_rad(ref["poses"]["WALK"]["median"])
obs = to_rad(ref["poses"]["OBSERVE"]["median"])


# Kinematic chain, collapsed fixed transforms, evaluated in millimetres.
def T(j):
    t = np.eye(4)
    o = j.find("origin")
    t[:3, 3] = np.fromstring(o.get("xyz"), sep=" ") * 1000
    t[:3, :3] = Rotation.from_euler(
        "xyz", np.fromstring(o.get("rpy"), sep=" ")
    ).as_matrix()
    return t


chain = []
t = np.eye(4)
for j in m.chain:
    t = t @ T(j)
    if j.get("type") == "revolute":
        a = np.fromstring(j.find("axis").get("xyz"), sep=" ")
        chain.append((t.copy(), a / np.linalg.norm(a)))
        t = np.eye(4)
        if j.find("child").get("link") == grip:
            break


def fk(q):
    t = np.eye(4)
    for (fixed, a), x in zip(chain, q):
        t = t @ fixed
        t[:3, :3] = t[:3, :3] @ Rotation.from_rotvec(a * x).as_matrix()
    return t


def place(q, ground, offset=22):
    xyz = fk(q)
    pos = arm_origin + R @ (xyz[:3, 3] + xyz[:3, 1] * 104)
    cam = np.array([339.0, 0.0, 79.5]) + offset * f + right * 11.6
    transform = (
        np.asarray(
            [ground["forward"], ground["right"], -np.array(ground["floor_normal"])]
        )
        @ camera_axes.T
    )
    return transform @ (pos - cam) + [0, 0, ground["height_mm"]], transform @ R @ xyz[
        :3, 1
    ]


def moment(q, ground, extra=0.0):
    frames = m.forward(q, 17.62)
    joint = m.joints["rev_motor_02"]
    child = joint.find("child").get("link")
    origin = frames[child][:3, 3]
    axis = frames[child][:3, :3] @ np.fromstring(joint.find("axis").get("xyz"), sep=" ")
    gravity = R.T @ camera_axes @ np.array(ground["floor_normal"]) * 9.80665
    names = {child}
    for j in m.chain:
        if j.find("parent").get("link") in names:
            names.add(j.find("child").get("link"))
    z = 0.0
    for name in names:
        node = cad.find(f"link[@name='{name}']/inertial")
        w = float(node.find("mass").get("value"))
        v = np.fromstring(node.find("origin").get("xyz"), sep=" ")
        pos = (frames[name] @ np.r_[v, 1])[:3]
        z += np.dot(np.cross(pos - origin, w * gravity), axis)
    z += np.dot(np.cross(frames[grip][:3, 3] - origin, extra * gravity), axis)
    return abs(z)


def solve(g, point, angle):
    r = np.radians(angle)
    direct = np.array([np.sin(r), 0.0, -np.cos(r)])

    def fun(q):
        p, v = place(q, g)
        return np.r_[p - point, 130 * (v - direct), 0.7 * (q - pre)]

    def estimate(q):
        p, d = place(q, g)
        return dict(
            miss_mm=round(float(np.linalg.norm(p - point)), 1),
            angle_error_deg=round(
                float(np.degrees(np.arccos(np.clip(d @ direct, -1, 1)))), 2
            ),
            shoulder_no_camera_Nm=round(float(moment(q, g)), 3),
            shoulder_test_mass_Nm=round(float(moment(q, g, 0.045)), 3),
        )

    res = [
        least_squares(fun, start, bounds=limits, max_nfev=80)
        for start in [pre, obs, np.zeros(7), np.mean(bounds, axis=1)]
    ]
    return estimate(min(res, key=lambda sol: sol.cost).x)


for q in (walk, obs, pre):
    mat = m.forward(q, 0)[grip].copy()
    mat[:3, 3] *= 1000
    assert np.max(abs(mat - fk(q))) < 0.01
