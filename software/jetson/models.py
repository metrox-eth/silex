"""Fetch the two reference checkpoints explicitly. No deserialization or device access."""

import argparse
from pathlib import Path
import hashlib
import os
import tempfile
from urllib.request import urlopen

LAB = Path(os.environ.get("MOSS_DEPTH_LAB", "~/moss-phase2-lab/20261129")).expanduser()
MODELS = [
    (
        LAB / "models/FastSAM-s.pt",
        "https://github.com/ultralytics/assets/releases/download/v8.3.0/FastSAM-s.pt",
        "c9f78716a81c7aff0d608ccc73e1b82ab3aaad86005049f6a92106a0be6d0844",
    ),
    (
        Path(
            os.environ.get(
                "SILEX_LITTER_WEIGHTS", "~/.local/state/moss/models/litter.pt"
            )
        ).expanduser(),
        "https://raw.githubusercontent.com/gianlucasposito/YOLO-Waste-Detection/main/best_model.pt",
        "c830e2fc59446c907dccf3dda1f33dc9e20e191e181e54eb7df8c874b629772d",
    ),
]


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def prepare(path, url, expected, fetch):
    if not path.exists() and fetch:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as d:
            tmp = Path(d) / "download"
            with urlopen(url, timeout=60) as src, tmp.open("xb") as f:
                while chunk := src.read(1024 * 1024):
                    f.write(chunk)
            if digest(tmp) != expected:
                raise ValueError(f"Unexpected content for {path.name}")
            os.link(tmp, path)
    if not path.is_file() or digest(path) != expected:
        raise SystemExit(
            f"Missing or different weights: {path}. Existing files are left alone."
        )
    print(path.name, "verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="download missing files from their publishers",
    )
    args = parser.parse_args()
    for item in MODELS:
        prepare(*item, args.fetch)
