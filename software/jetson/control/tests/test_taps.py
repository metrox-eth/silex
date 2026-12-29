"""Verify Linux event batches for taps with or without the driving modifier."""

import struct
from unittest.mock import patch

from pad import LAYOUT, Controls, Reader


def read(p, seq):
    r = Reader.__new__(Reader)
    r.p = p
    r.fd = 1000
    r.diff = 0
    frame = b"".join(struct.pack("<IhBB", 1000, val, 1, key) for key, val in seq)
    with (
        patch("pad.ident", return_value=p.dev),
        patch("pad.os.read", side_effect=[frame, BlockingIOError]),
        patch("pad.time.monotonic", return_value=1.0),
    ):
        return r.poll()


for layout in LAYOUT:
    for k, name in Controls(layout).preview.items():
        for pattern in ("Kk", "RKkr", "RKry", "RrKk"):
            p = Controls(layout)
            for j in range(8):
                p.feed(0, 130, j, -32767 if j in p.triggers else 0)
            seq = [
                ({"k": k, "r": p.enable, "y": k}[c.lower()], int(c.isupper()))
                for c in pattern
            ]
            events = read(p, seq)
            assert [a for a in events if a.startswith("lookup:")] == [
                "lookup:" + name
            ], events
            assert p.demand()[0] == "idle"
        assert read(p, [(k, 1), (k, 1)]) == ["lookup:" + name]
        assert read(p, [(k, 0), (k, 1), (p.stop, 1)]) == ["B"]
    print(
        layout,
        "single taps, modifier release order, duplicate suppression and B priority passed",
    )
