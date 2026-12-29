"""Record the wrist view during base motion. The stance runner supplies out and start."""

import os
import time
from pathlib import Path
import cv2

clock = time.monotonic
out = None
start = None


def video(end):
    cam = cv2.VideoCapture(
        str(
            next(
                Path("/dev/v4l/by-id").glob(
                    os.getenv("SILEX_WRIST_ID", "*Sonix*index0")
                )
            )
        ),
        cv2.CAP_V4L2,
    )
    try:
        cam.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cam.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        last = -1
        while not end.is_set():
            ok, im = cam.read()
            if not ok:
                break
            now = clock()
            if now - last > 0.09:
                cv2.imwrite(
                    str(out / f"wrist-{now - start:07.3f}.jpg"),
                    im,
                    [cv2.IMWRITE_JPEG_QUALITY, 87],
                )
                last = now
    finally:
        cam.release()
