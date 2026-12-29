"""Bridge SILEX near-field goals to the INSTALLED dimOS full-pose tracker. SI units."""

import math
from dimos.control.task import JointStateSnapshot, CoordinatorState
from dimos.control.tasks.holonomic_pose_follower_task.holonomic_pose_follower_task import (
    HolonomicPoseFollowerTask,
    HolonomicPoseFollowerTaskConfig,
    DEFAULT_ARTIFACT_PATH,
)
from dimos.control.benchmarking.plant import TwistBasePlantSim
from dimos.control.benchmarking.tuning import TuningConfig
from dimos.msgs.geometry_msgs.PoseStamped import PoseStamped
from dimos.msgs.geometry_msgs.Quaternion import Quaternion
from dimos.msgs.geometry_msgs.Vector3 import Vector3
from dimos.msgs.nav_msgs.Path import Path


def transform(phi, x, y):
    c, s = math.cos(phi), math.sin(phi)
    return c * x - s * y, s * x + c * y


def pose(x, y, theta):
    return PoseStamped(
        position=Vector3(x, y, 0.0),
        orientation=Quaternion.from_euler(Vector3(0.0, 0.0, theta)),
    )


class Follow:
    def __init__(self, start, xy, speed=0.22, tol=0.045):
        self.start = start
        x, y, heading = start
        dx, dy = transform(heading, *xy)
        self.end = (x + dx, y + dy, heading)
        self.cfg = HolonomicPoseFollowerTaskConfig(
            speed=speed, goal_tolerance=tol, orientation_tolerance=0.12
        )
        self.controller = HolonomicPoseFollowerTask("silex-go2", self.cfg)
        path = Path(poses=[pose(*start), pose(*self.end)])
        if not self.controller.start_path(path, path.poses[0]):
            raise ValueError("path rejected")
        self.last = None

    def tick(self, now, feedback):
        dt = 0 if self.last is None else now - self.last
        self.last = now
        joints = JointStateSnapshot(
            joint_positions=dict(zip(self.cfg.joint_names, feedback)), timestamp=now
        )
        out = self.controller.compute(CoordinatorState(joints=joints, t_now=now, dt=dt))
        return tuple(map(float, out.velocities)) if out is not None else (0.0, 0.0, 0.0)

    def phase(self):
        return self.controller.get_state()


def simulated(xy, speed=0.22, tol=0.045, yaw=0.055, dt=0.025):
    plant = TwistBasePlantSim(TuningConfig.from_json(DEFAULT_ARTIFACT_PATH).plant)
    plant.reset(0.003, 0.005, yaw, dt)
    initial = (plant.x, plant.y, plant.yaw)
    f = Follow(initial, xy, speed, tol)
    rows = []
    for i in range(round(6 / dt)):
        cmd = f.tick(1 + i * dt, (plant.x, plant.y, plant.yaw))
        plant.step(*cmd, dt)
        x, y = transform(-yaw, plant.x - initial[0], plant.y - initial[1])
        rows.append([round(i * dt, 3), f.phase(), x, y, *cmd])
        if f.phase() == "arrived":
            break
    return rows


if __name__ == "__main__":
    import json

    rows = []
    for target in ((0, 0.12), (0.08, 0), (-0.08, 0), (-0.04, 0.14)):
        for tol in (0.20, 0.035, 0.045, 0.055, 0.065):
            a = simulated(target, tol=tol)
            rows.append(
                dict(
                    target=target,
                    tol=tol,
                    end=a[-1][:4],
                    peak=max(math.hypot(*r[4:6]) for r in a),
                    glide=max(math.hypot(r[2], r[3]) for r in a),
                    phase=[
                        r[:4] for j, r in enumerate(a) if j == 0 or r[1] != a[j - 1][1]
                    ],
                )
            )
    print(json.dumps(rows))
