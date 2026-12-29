"""Use the same official 848×480 enhanced stereo processor in the live camera observer."""

import json
from pathlib import Path
import sys
import numpy as np
import pyrealsense2 as rs

from near_depth import intrinsics, measured_metadata
from range_replay import align_depth
from vendor_depth import CloseRangeDepth


def config():
    cfg = rs.config()
    for index in (1, 2):
        cfg.enable_stream(rs.stream.infrared, index, 848, 480, rs.format.y8, 30)
    cfg.enable_stream(rs.stream.depth, 848, 480, rs.format.z16, 30)
    cfg.enable_stream(rs.stream.color, 848, 480, rs.format.bgr8, 30)
    return cfg


class LiveRange:
    def __init__(self, profile, prefix, output):
        sys.path.insert(0, str(prefix / "python"))
        from rs_depth import Calibration

        left = profile.get_stream(rs.stream.infrared, 1)
        right = profile.get_stream(rs.stream.infrared, 2)
        rgb = profile.get_stream(rs.stream.color)
        depth = profile.get_stream(rs.stream.depth)
        stereo = left.get_extrinsics_to(right)
        extr = depth.get_extrinsics_to(rgb)
        self.unit = profile.get_device().first_depth_sensor().get_depth_scale()
        self.meta = dict(
            depth=intrinsics(depth),
            color=intrinsics(rgb),
            baseline_m=abs(stereo.translation[0]),
            depth_to_color_rotation_column_major=list(extr.rotation),
            depth_to_color_translation_m=list(extr.translation),
            unit_m=self.unit,
            depth_output_unit_m=0.001,
            processor="RealSense Improved Close Range Depth 1.0.45",
        )
        self.meta.update(left=intrinsics(left), right=intrinsics(right))
        for name, pose in (
            ("depth_to_left", depth.get_extrinsics_to(left)),
            ("depth_to_right", depth.get_extrinsics_to(right)),
            ("left_to_right", stereo),
        ):
            self.meta[name + "_rotation_column_major"] = list(pose.rotation)
            self.meta[name + "_translation_m"] = list(pose.translation)
        self.capture = None
        self.post = CloseRangeDepth(
            Calibration.from_sdk(left.as_video_stream_profile().intrinsics, stereo),
            prefix,
        )
        (output / "camera.json").write_text(json.dumps(self.meta, indent=2) + "\n")

    def frame(self, bundle, keep_native=False):
        l = bundle.get_infrared_frame(1)
        r = bundle.get_infrared_frame(2)
        d = bundle.get_depth_frame()
        c = bundle.get_color_frame()
        if not all((l, r, d, c)):
            raise RuntimeError("incomplete close-range exposure")
        a = np.asanyarray(l.get_data())
        b = np.asanyarray(r.get_data())
        native = np.rint(np.asarray(d.get_data()) * (self.unit * 1000)).astype(
            np.uint16
        )
        extended = self.post.process(
            a, b, native, measured_metadata(bundle, l, d, c, a)
        )
        self.capture = None
        if keep_native:
            self.capture = {
                "left": a.copy(),
                "right": b.copy(),
                "native_mm": native.copy(),
                "enhanced_native_mm": extended.copy(),
            }
        depth, _ = align_depth(extended, self.meta)
        return depth

    def close(self):
        self.post.close()
