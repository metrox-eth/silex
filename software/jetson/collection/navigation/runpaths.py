"""Paths for an external scene or the read-only published example."""

import os
from pathlib import Path


def scene():
    key = os.environ.get("SILEX_TRIAL")
    return (
        Path(key).expanduser().resolve()
        if key
        else Path(__file__).resolve().parents[2] / "example"
    )


def require_live_scene():
    if not os.environ.get("SILEX_TRIAL") or scene().is_relative_to(
        Path(__file__).resolve().parents[2] / "example"
    ):
        raise RuntimeError(
            "Use an external scene with current measurements for physical motion."
        )
