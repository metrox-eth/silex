"""Python 3.12 bridge to the official RealSense 1.0.45 C interface (JetPack 6)."""

import ctypes as C
from pathlib import Path
import numpy as np


class StreamInfo(C.Structure):
    _fields_ = [
        ("frame_number", C.c_int64),
        ("timestamp_us", C.c_double),
        ("arrival_time_us", C.c_double),
        ("sensor_timestamp_us", C.c_double),
        ("backend_timestamp_us", C.c_double),
        ("exposure_us", C.c_int32),
        ("gain", C.c_int32),
        ("auto_exposure", C.c_int32),
        ("laser_power", C.c_int32),
        ("emitter_mode", C.c_int32),
        ("white_balance", C.c_int32),
        ("temperature", C.c_float),
        ("actual_fps", C.c_float),
        ("brightness", C.c_int32),
        ("contrast", C.c_int32),
        ("saturation", C.c_int32),
    ]


class FrameInfo(C.Structure):
    _fields_ = [
        ("ir", StreamInfo),
        ("depth", StreamInfo),
        ("color", StreamInfo),
        ("ir_format", C.c_char * 8),
        ("width", C.c_int32),
        ("height", C.c_int32),
    ]


class CloseRangeDepth:
    def __init__(self, cal, prefix):
        self.lib = C.CDLL(str(Path(prefix) / "lib/librs_depth_range.so"))
        self.lib.rs_depth_range_create.argtypes = [
            C.c_float,
            C.c_float,
            C.c_int,
            C.c_float,
        ] + [C.c_int] * 4
        self.lib.rs_depth_range_create.restype = C.c_void_p
        self.lib.rs_depth_range_last_error.argtypes = [C.c_void_p]
        self.lib.rs_depth_range_last_error.restype = C.c_char_p
        u8 = np.ctypeslib.ndpointer(dtype=np.uint8, ndim=2, flags=("C_CONTIGUOUS",))
        u16 = np.ctypeslib.ndpointer(dtype=np.uint16, ndim=2, flags=("C_CONTIGUOUS",))
        self.lib.rs_depth_range_process.argtypes = [
            C.c_void_p,
            u8,
            u8,
            u16,
            u16,
            C.POINTER(FrameInfo),
        ]
        self.lib.rs_depth_range_process.restype = C.c_int
        self.lib.rs_depth_range_destroy.argtypes = [C.c_void_p]
        self.lib.rs_depth_range_destroy.restype = None
        self.min_z_threshold_mm = cal.min_z_threshold_mm
        self.handle = self.lib.rs_depth_range_create(
            cal.focal_length_px,
            cal.baseline_m,
            self.min_z_threshold_mm,
            0.35,
            -1,
            -1,
            -1,
            -1,
        )
        if not self.handle:
            raise RuntimeError(self.lib.rs_depth_range_last_error(None).decode())

    def process(self, left, right, depth, metadata):
        h, w = depth.shape
        if (
            (metadata.width, metadata.height) != (w, h)
            or left.shape != depth.shape
            or right.shape != depth.shape
        ):
            raise ValueError("IR, depth and metadata dimensions differ")
        if not self.handle:
            raise RuntimeError("depth processor is closed")
        d = metadata.to_dict()
        groups = [StreamInfo(**d[k]) for k in ("ir", "depth", "color")]
        meta = FrameInfo(*groups, d["ir_format"].encode("ascii"), w, h)
        out = np.empty_like(depth)
        code = self.lib.rs_depth_range_process(
            self.handle,
            np.ascontiguousarray(left),
            np.ascontiguousarray(right),
            np.ascontiguousarray(depth),
            out,
            C.byref(meta),
        )
        if code:
            raise RuntimeError(self.lib.rs_depth_range_last_error(self.handle).decode())
        return out

    def close(self):
        if self.handle:
            self.lib.rs_depth_range_destroy(self.handle)
            self.handle = None
