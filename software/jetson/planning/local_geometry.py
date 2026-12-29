"""Offline only. Localize NormaCore's model on the Go2 and evaluate the measured wrapper.
This analysis has no station, servo connection, or joint-command output.
"""

from pathlib import Path
import sys, json, math
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
from elrobot_ik.kinematics.model import ElrobotModel, TCP_FRAME
from elrobot_ik.kinematics.ik import IKSolver
from elrobot_ik.kinematics.transforms import urdf_to_world, make_transform
from elrobot_ik.station.arms import MotorSnapshot
from elrobot_ik.calibration.mapper import MotorMapper
import placo
from envelope import (
    ROOT,
    ref,
    vertices,
    f,
    right,
    vert,
    camera_axes,
    arm_origin,
    R,
    moment,
)

scene = Path(sys.argv[2])


def read(f):
    return json.loads(f.read_text())


g = read(scene / "minz/objects.json")["ground"]
patch = read(scene / "minz/reviewed.json")["selected"]
if not patch:
    raise ValueError("Missing fold")
p = dict(
    major_deg_from_forward_toward_right=-patch["axis_left_deg"],
    support_forward_right_up_mm=np.multiply(patch["centroid_mm"], [1, -1, 1]).tolist(),
)
# Use a right-handed frame forward, left, up. All metric data are in metres internally.
ground = np.array([g["forward"], -np.array(g["right"]), -np.array(g["floor_normal"])])
camera = np.array([339.0, 0, 79.5]) + 22 * f + 11.6 * right
G = ground @ camera_axes.T
A = make_transform(
    G @ R, (G @ (arm_origin - camera) + [0.0, 0.0, g["height_mm"]]) / 1000
)
assert np.isclose(np.linalg.det(A[:3, :3]), 1.0)
Ai = np.linalg.inv(A)
robot = ElrobotModel(ROOT / "elrobot_follower.urdf")
mapper = MotorMapper(robot.joint_limits)


def read_pose(q):
    angles = [
        mapper.steps_to_angle(
            i, x, MotorSnapshot(i + 1, x, *ref["joint_limits"][i], True, 12.0, True)
        )
        for i, x in enumerate(q)
    ]

    # J5 and J7 roll zeros disagree with the limb frame in the nominal URDF.
    # Keep relative increments referenced to the measured front-facing pose.
    for k in (4, 6):
        angles[k] = (q[k] - 2048) * math.pi / 2048
    return angles


def taught(n):
    return read_pose(ref["poses"][n]["median"][:7] + [2450])


walk, obs, pre = map(taught, ("WALK", "OBSERVE", "PRE_GRASP"))
report = dict(
    run=scene.name,
    simulation_only=True,
    source="NormaCore ElRobot IK 78dd9f3774f1",
    floor_height_below_urdf_mm=A[2, 3] * 1000,
    target_forward_right_up_mm=p["support_forward_right_up_mm"],
    angle_deg=p["major_deg_from_forward_toward_right"],
    desktop_assumption=robot.collisions(pre).table_pairs,
)


def vec(a):
    return " ".join(str(float(v)) for v in a)


def put(node, T):
    node.set("xyz", vec(T[:3, 3]))
    node.set("rpy", vec(Rotation.from_matrix(T[:3, :3]).as_euler("xyz")))


# Only the generated temporary URDF is edited. Keep the factory collision rules.
tree = ET.parse(robot.urdf_path)
put(tree.find("joint[@name='table_surface_joint']/origin"), Ai)
base = tree.find("link[@name='base_link']")


def attach(xyz, rot, kind, **fields):
    col = ET.SubElement(base, "collision")
    put(
        ET.SubElement(col, "origin"),
        make_transform(R.T @ rot, R.T @ (np.array(xyz) - arm_origin) / 1000),
    )
    ET.SubElement(ET.SubElement(col, "geometry"), kind, **fields)


attach(
    [314.0, 0, 73.35],
    np.eye(3),
    "mesh",
    filename=str(
        Path(__file__).resolve().parents[3] / "hardware/v0.3/depth/SILEX_D455f_R2.stl"
    ),
    scale="0.001 0.001 0.001",
)
attach(
    np.array([339.0, 0.0, 79.5]) + 13.75 * f,
    np.column_stack([f, -right, vert]),
    "box",
    size=".0275 .1245 .0295",
)
tree.write(robot.urdf_path)
robot.robot = placo.RobotWrapper(str(robot.urdf_path))
robot._prune_ignored_collision_pairs()
robot.set_angles(pre)
assert np.allclose(A @ robot.frame_urdf("table_surface"), np.eye(4), atol=1.0e-6)


def metrics(q):
    robot.set_angles(q)
    tcp = A @ robot.frame_urdf(TCP_FRAME)
    pos = tcp[:3, 3] * [1000, -1000, 1000]
    tips = []
    for name, v in vertices.items():
        H = A @ robot.frame_urdf(name)
        tips.append(round(float((np.min(v @ H[2, :3]) + H[2, 3]) * 1000), 2))
    return dict(
        point_mm=pos.round(2).tolist(),
        lowest_by_jaw_mm=tips,
        shoulder_Nm=round(float(moment(q[:7], g)), 3),
    )


def line(a, b):
    # Sampling is for collision scoring only and does not prescribe motion.
    n = max(1, math.ceil(np.max(abs(np.subtract(a, b))) / np.deg2rad(3)))
    return np.linspace(a, b, n + 1)


def score_path(a, b):
    checks = line(a, b)
    pairs = set()
    for q in checks:
        r = robot.collisions(q)
        pairs.update(r.self_pairs + r.table_pairs)
    return dict(samples=len(checks), collisions=sorted(list(pairs)))


report["reference"] = dict(
    pre=metrics(pre),
    walk_to_observe=score_path(walk, obs),
    observe_to_pre=score_path(obs, pre),
)
print(report, flush=True)
target = np.array(p["support_forward_right_up_mm"]) * [0.001, -0.001, 0.001]
theta = -np.deg2rad(p["major_deg_from_forward_toward_right"])
run = np.array([np.cos(theta), np.sin(theta), 0.0])
closing = np.array([np.sin(theta), -np.cos(theta), 0.0])
nominal_error = np.subtract(
    read_pose([2000, 1632, 1939, 2054, 2054, 3069, 2054, 2450]), obs
)


def within(q):
    return all(
        lim.lower <= a <= lim.upper
        for a, lim in zip(q, robot.joint_limits, strict=True)
    )


def solve(tilt, height):
    t = np.deg2rad(tilt)
    direction = run * np.sin(t) + np.array([0.0, 0.0, -1.0]) * np.cos(t)
    point = target.copy()
    point[2] = height * 0.001
    T = make_transform(
        np.column_stack((closing, direction, np.cross(closing, direction))), point
    )
    solver = IKSolver(robot)
    result = solver.solve_pose(
        urdf_to_world(Ai @ T),
        pre,
        accept=lambda q: within(q) and not score_path(pre, q)["collisions"],
    )
    row = dict(
        tilt=tilt,
        height=height,
        reachable=bool(result.reachable),
        sampled_path_clear=bool(result.accepted),
        error_mm=round(float(result.position_error * 1000), 2),
        angle_error_deg=round(float(np.degrees(result.angle_error)), 3),
    )
    row["inside_joint_arcs"] = within(result.angles)
    if result.reachable and row["inside_joint_arcs"]:
        q = result.angles
        row.update(metrics(q))
        row.update(score_path(pre, q))
        row["offset_case_min_z_mm"] = [
            min(metrics(alt)["lowest_by_jaw_mm"]) if within(alt) else None
            for alt in (np.add(q, nominal_error), np.subtract(q, nominal_error))
        ]
    print(row, flush=True)
    return row
