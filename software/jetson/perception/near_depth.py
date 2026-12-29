"""Record left/right IR, raw native depth and RGB on the Jetson. Apply the official local processor if installed."""

import argparse
import json
from dataclasses import fields
from pathlib import Path
import sys
import time
from PIL import Image
import numpy as np
import pyrealsense2 as rs


def intrinsics(profile):
    k = profile.as_video_stream_profile().get_intrinsics()
    return dict(
        width=k.width,
        height=k.height,
        fx=k.fx,
        fy=k.fy,
        ppx=k.ppx,
        ppy=k.ppy,
        model=str(k.model),
        coeffs=list(k.coeffs),
    )


def frame_clock(f):
    return dict(
        number=f.get_frame_number(),
        device_ms=f.get_timestamp(),
        domain=str(f.get_frame_timestamp_domain()),
    )


def measured_metadata(bundle, left_depth, right_depth, color_frame, ir_array):
    # This Jetson uses SDK 2.56.5. Absent optional enumerators must not discard a whole stream.
    from rs_depth._metadata import FrameMetadata, StreamMetadata

    names = {
        "frame_number": "frame_counter",
        "timestamp_us": "frame_timestamp",
        "arrival_time_us": "time_of_arrival",
        "sensor_timestamp_us": "sensor_timestamp",
        "backend_timestamp_us": "backend_timestamp",
        "exposure_us": "actual_exposure",
        "gain": "gain_level",
        "auto_exposure": "auto_exposure",
        "laser_power": "frame_laser_power",
        "emitter_mode": "frame_emitter_mode",
        "white_balance": "white_balance",
        "temperature": "temperature",
        "actual_fps": "actual_fps",
        "brightness": "brightness",
        "contrast": "contrast",
        "saturation": "saturation",
    }

    def one(frame):
        result = StreamMetadata()
        for field in fields(result):
            member = getattr(rs.frame_metadata_value, names[field.name], None)
            if member is not None and frame.supports_frame_metadata(member):
                setattr(result, field.name, frame.get_frame_metadata(member))
        if not result.frame_number:
            result.frame_number = frame.get_frame_number()
        return result

    return FrameMetadata(
        ir=one(left_depth),
        depth=one(right_depth),
        color=one(color_frame),
        ir_format="y8",
        width=ir_array.shape[1],
        height=ir_array.shape[0],
    )
