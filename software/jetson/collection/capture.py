"""Capture a synchronized RGB-D stack and the current wrist view, no robot outputs."""

from pathlib import Path
import cv2, numpy as np, pyrealsense2 as rs
import time, json, sys, os

cv2.setNumThreads(1)


def capture(out, depth_size=(480, 270), height=800):
    out = Path(out)
    out.mkdir(mode=0o700, exist_ok=False)
    camera = rs.pipeline()
    cfg = rs.config()
    cfg.enable_stream(rs.stream.color, 1280, height, rs.format.bgr8, 30)
    cfg.enable_stream(rs.stream.depth, *depth_size, rs.format.z16, 30)
    align = rs.align(rs.stream.color)
    profile = camera.start(cfg)
    depths = []
    try:
        dev = profile.get_device()
        k = (
            profile.get_stream(rs.stream.color)
            .as_video_stream_profile()
            .get_intrinsics()
        )
        meta = dict(
            depth_size=depth_size,
            model=dev.get_info(rs.camera_info.name),
            fx=k.fx,
            fy=k.fy,
            cx=k.ppx,
            cy=k.ppy,
            width=k.width,
            height=k.height,
            distortion=str(k.model),
            coeffs=k.coeffs,
            scale=dev.first_depth_sensor().get_depth_scale(),
        )
        for i in range(34):
            f = camera.wait_for_frames(3500)
            if i < 21:
                continue
            a = align.process(f)
            depths.append(np.asanyarray(a.get_depth_frame().get_data()).copy())
            if i == 27:
                im = np.asanyarray(a.get_color_frame().get_data()).copy()
                meta.update(
                    clock=time.strftime("%FT%T%z"),
                    frame=a.get_color_frame().get_frame_number(),
                )
    finally:
        camera.stop()
    # Use the SDK distortion model to sample a unit-depth ray field.
    us = np.linspace(0, k.width - 1, 81)
    vs = np.linspace(0, k.height - 1, 51)
    rays = np.array(
        [
            [rs.rs2_deproject_pixel_to_point(k, [float(u), float(v)], 1.0) for u in us]
            for v in vs
        ],
        dtype=np.float32,
    )
    np.save(out / "rays.npy", rays)
    cv2.imwrite(str(out / "front.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 96])
    np.savez_compressed(out / "depth.npz", raw=np.stack(depths))
    meta.update(frames=len(depths), valid_fraction=float((depths[-1] > 0).mean()))
    (out / "intrinsics.json").write_text(json.dumps(meta, indent=2))
    print(meta, flush=True)
    wrist(out)


def wrist(out):
    w = next(Path("/dev/v4l/by-id").glob(os.getenv("SILEX_WRIST_ID", "*Sonix*index0")))
    v = cv2.VideoCapture(str(w), cv2.CAP_V4L2)
    try:
        v.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        v.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        v.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        for _ in range(18):
            ok, wr = v.read()
        if not ok:
            raise RuntimeError("No wrist frame")
        cv2.imwrite(str(out / "wrist.jpg"), wr, [cv2.IMWRITE_JPEG_QUALITY, 94])
    finally:
        v.release()


if __name__ == "__main__":
    os.umask(0o077)
    modes = {"wide": (848, 480), "near": (424, 240), "mid": (480, 270)}
    capture(sys.argv[1], modes[sys.argv[2] if len(sys.argv) > 2 else "mid"])
