"""Compute the OEM jaw travel and kinematics from the follower URDF, in memory."""

import os, math, xml.etree.ElementTree as xml
from pathlib import Path

ROOT = Path(os.environ["ELROBOT_MODEL"]).expanduser().resolve()


class ElRobot:
    def __init__(self):
        doc = xml.parse(ROOT / "elrobot_follower.urdf")
        self.chain = doc.findall("joint")
        self.joints = {
            j.get("name"): j for j in self.chain if j.get("type") == "revolute"
        }
        self.jaws = [j for j in self.chain if j.get("type") == "prismatic"]
        if (
            list(self.joints) != [f"rev_motor_{i:02}" for i in range(1, 9)]
            or len(self.jaws) != 2
        ):
            raise ValueError("Expected seven links plus the stock parallel gripper")
        self.gear = "rev_motor_08"
        self.factor = []
        for j in self.jaws:
            m = j.find("mimic")
            if m.get("joint") != self.gear or float(m.get("offset", "0")) != 0:
                raise ValueError("Unknown tool")
            self.factor.append(float(m.get("multiplier")))
        if self.factor[0] * self.factor[1] >= 0:
            raise ValueError("Expected opposing jaws")
        self.scale = sum(abs(x) for x in self.factor)
        self.max_rad = float(self.joints[self.gear].find("limit").get("upper"))
        self.travel_mm = (
            min(
                self.max_rad * self.scale,
                sum(
                    abs(
                        float(j.find("limit").get("upper"))
                        - float(j.find("limit").get("lower"))
                    )
                    for j in self.jaws
                ),
            )
            * 1000
        )

    def simulated_state(self, angles, stroke_mm):
        if (
            len(angles) != 7
            or not math.isfinite(stroke_mm)
            or not 0 <= stroke_mm <= self.travel_mm
        ):
            raise ValueError("Outside nominal travel")
        u = stroke_mm / (1000 * self.scale)
        pos = dict(zip(self.joints, [*angles, u]))
        pos.update({j.get("name"): u * f for j, f in zip(self.jaws, self.factor)})
        for j in self.chain:
            if j.get("name") not in pos:
                continue
            a = pos[j.get("name")]
            lim = j.find("limit")
            if (
                not math.isfinite(a)
                or not float(lim.get("lower")) - 1e-9
                <= a
                <= float(lim.get("upper")) + 1e-9
            ):
                raise ValueError("Outside model limits")
        return pos

    def forward(self, angles, stroke_mm):
        import numpy as np
        from scipy.spatial.transform import Rotation

        state = self.simulated_state(angles, stroke_mm)
        links = {j.find("parent").get("link") for j in self.chain} - {
            j.find("child").get("link") for j in self.chain
        }
        if len(links) != 1:
            raise ValueError("Disconnected URDF")
        frames = {links.pop(): np.eye(4)}
        todo = self.chain.copy()
        while todo:
            prev = len(todo)
            for joint in todo.copy():
                parent = joint.find("parent").get("link")
                if parent not in frames:
                    continue
                h = np.eye(4)
                q = np.eye(4)
                o = joint.find("origin")
                h[:3, 3] = np.fromstring(o.get("xyz"), sep=" ")
                h[:3, :3] = Rotation.from_euler(
                    "xyz", np.fromstring(o.get("rpy"), sep=" ")
                ).as_matrix()
                if joint.get("type") != "fixed":
                    axis = np.fromstring(joint.find("axis").get("xyz"), sep=" ")
                    axis = axis / np.linalg.norm(axis)
                    a = state[joint.get("name")]
                    if joint.get("type") == "revolute":
                        q[:3, :3] = Rotation.from_rotvec(axis * a).as_matrix()
                    else:
                        q[:3, 3] = a * axis
                frames[joint.find("child").get("link")] = frames[parent] @ h @ q
                todo.remove(joint)
            if len(todo) == prev:
                raise ValueError("Invalid tree")
        return frames
