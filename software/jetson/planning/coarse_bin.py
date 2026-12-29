"""Offline reach bound and basket fit. Body frame in mm, +x ahead, +y left."""

import json, sys, numpy as np
from pathlib import Path
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from envelope import chain, R, arm_origin, bounds


def points(a):
    n = len(a)
    t = np.repeat(R[None], n, axis=0)
    p = np.tile(arm_origin, (n, 1))
    d = []
    for j, (T, u) in enumerate(chain):
        p = p + t @ T[:3, 3]
        d.append(p)
        t = t @ T[:3, :3] @ Rotation.from_rotvec(a[:, j, None] * u).as_matrix()
    d.append(p + 104 * t[:, :, 1])
    return np.array(d), t


def fit():
    # right side view from above. End caps and visible features on D455f, cover, paper and wrapper, limb outer faces.
    obs = np.array(
        [
            [359, -61, 70, 666, 404, 6],
            [359, 61, 70, 731, 349, 6],
            [594, 0, -90, 855, 592, 11],
            [711, -88, -86, 950, 720, 20],
            [194, -142, 0, 521, 454, 16],
            [-194, -142, 0, 256, 304, 16],
            [258, 0, 104, 646, 354, 16],
            [-141, -70, 138, 309, 233, 14],
            [35, -80, 138, 431, 299, 12],
            [235, 0, 260, 575, 146, 24],
        ]
    )
    # corner order. Back right, front right, front left, back left.
    corners = np.array([[298, 139], [417, 179], [546, 107], [429, 76]])

    def project(P, q):
        c = q[:3]
        rot = Rotation.from_rotvec(q[3:6]).as_matrix()
        s = (P - c) @ rot.T
        return s[:, :2] / s[:, 2:3] * q[6] + [640, 480]

    def rim(q):
        xy = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * q[10:12]
        return (
            np.c_[xy, np.zeros(4)] @ Rotation.from_euler("z", q[12]).as_matrix().T
        ) + q[7:10]

    def func(q):
        return np.r_[
            ((project(obs[:, :3], q) - obs[:, 3:5]) / obs[:, 5:]).ravel(),
            ((project(rim(q), q) - corners) / 4).ravel(),
            (q[6] - 975) / 95,
            (q[7] + 52) / 36,
            q[8] / 20,
            (q[9] - 290) / 30,
            q[12] / 0.11,
        ]

    z = np.array([-0.56, 0.68, -0.48])
    z /= np.linalg.norm(z)
    x = np.cross(z, [0, 0, 1])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    q0 = np.r_[
        800,
        -850,
        650,
        Rotation.from_matrix(np.array([x, y, z])).as_rotvec(),
        950,
        -40,
        0,
        282,
        86,
        104,
        0.0,
    ]
    res = least_squares(func, q0)
    q = res.x
    print(
        "Camera and bin",
        q,
        "rim",
        rim(q).round(1),
        "fit",
        project(obs[:, :3], q).round(1),
        "residual",
        np.round(func(q), 2),
    )
    print("estimates", np.sqrt(np.diag(np.linalg.pinv(res.jac.T @ res.jac))))
    return q
