"""Run FastSAM on Jetson TensorRT, keeping the original Ultralytics mask decoding."""

from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import hashlib
import os
import socket
import subprocess
import time

import cv2
import numpy as np

WEIGHTS_SHA = "c9f78716a81c7aff0d608ccc73e1b82ab3aaad86005049f6a92106a0be6d0844"
ENGINE_SHA = "1771a48d1bad4de304d1a12d78401b1534a0f962fcc7ed8c8e6c7b6ff83e0955"
OUTPUTS = ((1, 37, 5040), (1, 32, 96, 160))


def receive(channel, array):
    remaining = memoryview(array).cast("B")
    while remaining:
        count = channel.recv_into(remaining)
        if not count:
            raise EOFError("FastSAM GPU worker closed the stream")
        remaining = remaining[count:]


class FastSAMGPU:
    def __init__(self, channel):
        import torch
        from ultralytics.models.fastsam import FastSAMPredictor

        torch.set_num_threads(2)
        self.channel = channel
        self.latencies = []
        self.decoder = FastSAMPredictor(
            overrides=dict(
                task="segment",
                conf=0.25,
                iou=0.85,
                retina_masks=True,
                verbose=False,
                save=False,
            )
        )
        self.decoder.model = SimpleNamespace(names={0: "object"}, end2end=False)
        self.decoder.batch = (["nose.jpg"],)

    def predict(self, image, *, imgsz, conf, iou, retina_masks, verbose):
        import torch

        if image.shape != (480, 848, 3) or imgsz != 640 or not retina_masks:
            raise ValueError("Expected the calibrated MOSS 848 x 480 camera")
        self.decoder.args.conf = conf
        self.decoder.args.iou = iou
        # Rectangular Ultralytics letterbox for the calibrated stream, stride 32.
        resized = cv2.resize(image, (640, 362), interpolation=cv2.INTER_LINEAR)
        padded = cv2.copyMakeBorder(
            resized, 11, 11, 0, 0, cv2.BORDER_CONSTANT, value=(114, 114, 114)
        )
        data = np.ascontiguousarray(
            padded[:, :, ::-1].transpose(2, 0, 1)[None], dtype=np.float32
        )
        data /= 255.0
        begin = time.monotonic()
        self.channel.sendall(memoryview(data).cast("B"))
        outputs = []
        for shape in OUTPUTS:
            arr = np.empty(shape, np.float32)
            receive(self.channel, arr)
            if not np.isfinite(arr).all():
                raise ValueError("Non-finite TensorRT output")
            outputs.append(torch.from_numpy(arr))
        self.latencies.append(round(1000 * (time.monotonic() - begin), 2))
        with torch.inference_mode():
            return self.decoder.postprocess(outputs, torch.from_numpy(data), [image])


@contextmanager
def gpu_model(root, weights):
    engine = root / "models" / "FastSAM-s-384x640-fp16.engine"
    if hashlib.sha256(weights.read_bytes()).hexdigest() != WEIGHTS_SHA:
        raise ValueError("FastSAM source weights changed")
    if os.environ.get("SILEX_SEGMENTER", "trt") not in {"torch", "trt"}:
        raise ValueError("SILEX_SEGMENTER must be torch or trt")
    if os.environ.get("SILEX_SEGMENTER", "trt") == "torch":
        from ultralytics import FastSAM

        yield FastSAM(str(weights))
        return
    if hashlib.sha256(engine.read_bytes()).hexdigest() != os.getenv(
        "SILEX_ENGINE_SHA256", ENGINE_SHA
    ):
        raise ValueError("FastSAM TensorRT engine changed")
    libs = root / "vendor/trt10/root/usr/lib"
    arm = libs / "aarch64-linux-gnu"
    env = os.environ.copy()
    env["PYTHONPATH"] = os.getenv(
        "SILEX_TRT_PACKAGES", str(libs / "python3.10/dist-packages")
    )
    env["LD_LIBRARY_PATH"] = ":".join(
        map(
            str,
            [
                arm,
                arm / "nvidia",
                "/usr/local/cuda/lib64",
                env.get("LD_LIBRARY_PATH", ""),
            ],
        )
    )
    cmd = [
        os.getenv("SILEX_TRT_PYTHON", "/usr/bin/python3"),
        "-u",
        str(Path(__file__).with_name("fastsam_worker.py")),
        str(engine),
    ]
    local, child = socket.socketpair()
    with (
        local,
        child,
        subprocess.Popen(cmd, stdin=child, stdout=child, env=env) as proc,
    ):
        child.close()
        try:
            local.settimeout(15)
            ready = bytearray(6)
            receive(local, ready)
            if ready != b"READY\n":
                raise RuntimeError("FastSAM GPU worker failed to initialize")
            local.settimeout(4)
            yield FastSAMGPU(local)
        finally:
            local.close()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
