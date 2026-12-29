"""Compare raw vs Perception Studio Min-Z in the same stationary exposure."""

from pathlib import Path
import sys, time, json, os
import numpy as np, cv2, pyrealsense2 as rs

lab = Path(os.environ.get("MOSS_DEPTH_LAB", "~/moss-phase2-lab/20261129")).expanduser()
prefix = Path(
    os.environ.get(
        "MOSS_DEPTH_PREFIX",
        str(lab / "vendor/extracted/opt/librealsense2-enhanced-depth"),
    )
)

from live_range import LiveRange, config
from range_replay import align_depth


def capture(out):
    out = Path(out)
    out.mkdir(mode=0o700, exist_ok=False)
    if not (prefix / "lib/librs_depth_range.so").is_file():
        raise RuntimeError(
            "MOSS RealSense Min-Z library unavailable. No substitute selected."
        )
    pipe = rs.pipeline()
    cfg = config()
    profile = pipe.start(cfg)
    post = None
    raw = []
    extended = []
    frames = []
    stereo = []
    try:
        post = LiveRange(profile, prefix, out)
        dev = profile.get_device()
        k = profile.get_stream(rs.stream.color).as_video_stream_profile().intrinsics
        print(
            post.meta["processor"],
            dev.get_info(rs.camera_info.name),
            "threshold",
            post.post.min_z_threshold_mm,
            "shift",
            rs.rs400_advanced_mode(dev).get_depth_table().disparityShift,
            flush=True,
        )
        for i in range(18):
            pipe.wait_for_frames(3000)
        for i in range(9):
            bundle = pipe.wait_for_frames(3000)
            rgb = bundle.get_color_frame()
            d = bundle.get_depth_frame()
            left = bundle.get_infrared_frame(1)
            right = bundle.get_infrared_frame(2)
            assert (
                all((rgb, d, left, right))
                and abs(d.get_timestamp() - rgb.get_timestamp()) < 101
            )
            start = time.monotonic()
            enhanced = post.frame(bundle, keep_native=True)
            ms = (time.monotonic() - start) * 1000
            native = align_depth(post.capture["native_mm"], post.meta)[0]
            raw.append(native)
            extended.append(enhanced)
            if i % 2 == 0:
                stereo.append(
                    (
                        np.asarray(rgb.get_data()).copy(),
                        post.capture["left"],
                        post.capture["right"],
                        post.capture["native_mm"],
                        post.capture["enhanced_native_mm"],
                        enhanced.copy(),
                    )
                )
            if i == 4:
                frame = np.asarray(rgb.get_data()).copy()
            frames.append(
                dict(
                    seq=i // 2,
                    depth=d.get_frame_number(),
                    left=left.get_frame_number(),
                    right=right.get_frame_number(),
                    rgb=rgb.get_frame_number(),
                    rgb_ts=rgb.get_timestamp() / 1000,
                    depth_ts=d.get_timestamp() / 1000,
                    skew_ms=rgb.get_timestamp() - d.get_timestamp(),
                    enhance_and_align_ms=round(ms, 2),
                )
            )
    finally:
        pipe.stop()
        if post:
            post.close()
    assert len(set(f["depth"] for f in frames)) == len(frames)
    (out / "pairs.json").write_text(json.dumps(frames, indent=2))
    # MOSS five-view recordings. Keep each RGB exposure with its own stereo data.
    pairs = out / "pairs"
    pairs.mkdir()
    (pairs / "camera.json").write_bytes((out / "camera.json").read_bytes())
    (pairs / "samples.json").write_text(json.dumps(frames[::2], indent=2))
    for idx, (nose, li, ri, raw_mm, enhanced_mm, z) in enumerate(stereo):
        for name, arr in (
            ("nose.jpg", nose),
            ("left.png", li),
            ("right.png", ri),
            ("range_mm.png", z),
            ("native_mm.png", raw_mm),
            ("enhanced_native_mm.png", enhanced_mm),
        ):
            if not cv2.imwrite(
                str(pairs / f"f{idx:02d}_{name}"),
                arr,
                [cv2.IMWRITE_JPEG_QUALITY, 96] if name.endswith("jpg") else [],
            ):
                raise OSError(name)
    grid = np.array(
        [
            [
                rs.rs2_deproject_pixel_to_point(k, [float(u), float(v)], 1.0)
                for u in np.linspace(0, k.width - 1, 81)
            ]
            for v in np.linspace(0, k.height - 1, 51)
        ],
        dtype="f",
    )
    for source, x in [("native", raw), ("minz", extended)]:
        p = out / source
        p.mkdir()
        cv2.imwrite(str(p / "front.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 96])
        np.savez_compressed(p / "depth.npz", raw=np.stack(x))
        np.save(p / "rays.npy", grid)
        (p / "intrinsics.json").write_text(
            json.dumps(
                dict(
                    fx=k.fx,
                    fy=k.fy,
                    cx=k.ppx,
                    cy=k.ppy,
                    scale=0.001,
                    width=k.width,
                    height=k.height,
                )
            )
        )
        print(source, len(x), "frames", flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    capture(sys.argv[1])
    from capture import wrist

    wrist(Path(sys.argv[1]) / "minz")
