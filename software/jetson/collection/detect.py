"""Run the existing MOSS checkpoint through the dimOS image detector. Passive only."""

import os, sys, json, time
from pathlib import Path

here = Path(__file__).resolve().parent


def main():
    weights = Path(
        os.environ.get("SILEX_LITTER_WEIGHTS", "~/.local/state/moss/models/litter.pt")
    ).expanduser()
    assert weights.is_file()
    os.environ.update(
        YOLO_AUTOINSTALL="False",
        YOLO_CONFIG_DIR=str(here / "yconfig"),
        YOLO_OFFLINE="True",
        MPLCONFIGDIR=str(here / "mpl"),
        HF_HUB_OFFLINE="1",
    )
    import cv2 as cv
    from dimos.msgs.sensor_msgs.Image import Image
    from dimos.perception.detection.detectors.yolo import Yolo2DDetector
    import torch

    torch.set_num_threads(4)
    det = Yolo2DDetector(
        model_path=str(weights.parent),
        model_name=weights.name,
        device="cuda" if torch.cuda.is_available() else "cpu",
    )
    try:
        for arg in sys.argv[1:]:
            d = Path(arg)
            for name in ["front", "wrist"]:
                f = d / (name + ".jpg")
                if not f.exists():
                    continue
                im = cv.imread(str(f))
                # Each still comes from an independent capture or camera.
                for tracker in getattr(
                    getattr(det.model, "predictor", None), "trackers", ()
                ):
                    tracker.reset()
                t = time.monotonic()
                ds = det.process_image(Image.from_opencv(im)).detections
                found = [
                    dict(
                        box=[round(float(v), 2) for v in item.bbox],
                        name=str(item.name),
                        score=round(float(item.confidence), 3),
                    )
                    for item in ds
                ]
                out = dict(
                    view=str(f), sec=round(time.monotonic() - t, 3), detections=found
                )
                print(json.dumps(out), flush=True)
                f.with_suffix(".json").write_text(json.dumps(out, indent=2))
    finally:
        det.stop()


if __name__ == "__main__":
    main()
