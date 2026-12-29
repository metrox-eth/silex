"""Run an isolated JetPack TensorRT engine; float tensors go in and detected boxes come out."""

import argparse
import ctypes as ct
import json
from pathlib import Path
import struct
import sys

import numpy as np
import tensorrt as trt


class Runner:
    def __init__(self, engine):
        self.cuda = ct.CDLL("libcudart.so.12")
        self.cuda.cudaMalloc.argtypes = [ct.POINTER(ct.c_void_p), ct.c_size_t]
        self.cuda.cudaFree.argtypes = [ct.c_void_p]
        self.cuda.cudaStreamCreate.argtypes = [ct.POINTER(ct.c_void_p)]
        self.cuda.cudaStreamSynchronize.argtypes = [ct.c_void_p]
        self.cuda.cudaStreamDestroy.argtypes = [ct.c_void_p]
        self.cuda.cudaMemcpyAsync.argtypes = [
            ct.c_void_p,
            ct.c_void_p,
            ct.c_size_t,
            ct.c_int,
            ct.c_void_p,
        ]
        self.log = trt.Logger(trt.Logger.ERROR)
        self.runtime = trt.Runtime(self.log)
        self.engine = self.runtime.deserialize_cuda_engine(engine.read_bytes())
        if self.engine is None:
            raise RuntimeError("could not deserialize Jetson engine")
        self.ctx = self.engine.create_execution_context()
        self.stream = ct.c_void_p()
        self.check(self.cuda.cudaStreamCreate(ct.byref(self.stream)))
        self.buf = {}

    @staticmethod
    def check(ret):
        if ret:
            raise RuntimeError("CUDA status " + str(ret))

    def device(self, name, n):
        previous = self.buf.get(name)
        if not previous or previous[1] < n:
            if previous:
                self.check(self.cuda.cudaFree(previous[0]))
            p = ct.c_void_p()
            self.check(self.cuda.cudaMalloc(ct.byref(p), n))
            self.buf[name] = (p, n)
        p, _ = self.buf[name]
        self.ctx.set_tensor_address(name, p.value)
        return p

    def predict(self, arr, bitmask):
        if not self.ctx.set_input_shape("images", arr.shape):
            raise ValueError("shape not covered")
        shape = tuple(self.ctx.get_tensor_shape("guard_boxes"))
        if len(shape) != 3 or shape[:2] != (1, 84) or shape[2] < 1:
            raise ValueError("unsupported model output")
        out = np.empty(shape, np.float32)
        src = self.device("images", arr.nbytes)
        dst = self.device("guard_boxes", out.nbytes)
        self.check(
            self.cuda.cudaMemcpyAsync(src, arr.ctypes.data, arr.nbytes, 1, self.stream)
        )
        if not self.ctx.execute_async_v3(self.stream.value):
            raise RuntimeError("GPU execution rejected")
        self.check(
            self.cuda.cudaMemcpyAsync(out.ctypes.data, dst, out.nbytes, 2, self.stream)
        )
        self.check(self.cuda.cudaStreamSynchronize(self.stream))
        predictions = out[0].T
        ids = predictions[:, 4:].argmax(axis=1)
        conf = predictions[np.arange(len(predictions)), 4 + ids]
        classes = np.array([i for i in (0, 15, 16) if bitmask & (1 << i)])
        keep = np.where((conf > 0.18) & np.isin(ids, classes))[0]
        if not len(keep):
            return []
        seen = []
        for label in classes:
            idx = keep[ids[keep] == label]
            order = idx[np.argsort(-conf[idx], kind="stable")]
            while len(order):
                first = order[0]
                p = predictions[first, :4]
                box = np.r_[p[:2] - p[2:] / 2, p[:2] + p[2:] / 2]
                seen.append([int(label), float(conf[first]), box.tolist()])
                rest = order[1:]
                if not len(rest):
                    break
                v = predictions[rest, :4]
                low = v[:, :2] - v[:, 2:] / 2
                hi = v[:, :2] + v[:, 2:] / 2
                wh = np.maximum(0.0, np.minimum(hi, box[2:]) - np.maximum(low, box[:2]))
                intersection = wh[:, 0] * wh[:, 1]
                union = v[:, 2] * v[:, 3] + p[2] * p[3] - intersection
                order = rest[intersection / np.maximum(union, 1e-8) <= 0.70]
        return sorted(seen, key=lambda r: -r[1])[:300]

    def close(self):
        for p, _ in self.buf.values():
            self.cuda.cudaFree(p)
        self.cuda.cudaStreamDestroy(self.stream)
