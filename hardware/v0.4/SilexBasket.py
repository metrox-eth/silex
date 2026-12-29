"""Faceted SILEX version of the MOSS blue bin. Dimensions in millimetres.
Adapted from the original Fusion build_bin.py sections. The two handle
centres keep their 1 mm X offset and sit 22 mm below the rim.
Run with CadQuery 2.8 and Python 3.12.
"""

from pathlib import Path
import cadquery as cq

HEIGHT = 151.0 - 30.0
TOP = (184, 212)
BASE = (120, 142)
FLOOR = 3.2
EAR_X = 1.0


def poly(w, d, corner, x=0, y=0):
    a, b = w / 2, d / 2
    return [
        (x + u, y + v)
        for u, v in [
            (-a + corner, -b),
            (a - corner, -b),
            (a, -b + corner),
            (a, b - corner),
            (a - corner, b),
            (-a + corner, b),
            (-a, b - corner),
            (-a, -b + corner),
        ]
    ]


def section(z, w, d, c, x=0, y=0):
    return (
        cq.Workplane("XY", origin=(0, 0, z)).polyline(poly(w, d, c, x, y)).close().val()
    )


def loft(rows):
    return cq.Solid.makeLoft([section(*r) for r in rows], ruled=True)


def handle(s, h):
    z = h - 27
    # A flat top, mitred corners and two inclined supports for the rail.
    body = loft(
        [
            (z, 50, 16, 4, EAR_X, s * 107),
            (z + 1, 52, 17, 5, EAR_X, s * 107.5),
            (z + 9, 52, 17, 5, EAR_X, s * 107.5),
            (z + 10, 50, 16, 4, EAR_X, s * 107),
        ]
    )
    # Start the side webs on the sloping shell and grow them out to the rail.
    for k in (-1, 1):
        x = EAR_X + 21 * k
        web = loft(
            [
                (z - 17, 7, 4, 1, x, s * 99),
                (z - 5, 8, 16, 2, x, s * 105),
                (z, 8, 18, 2, x, s * 106),
                (z + 3, 8, 18, 2, x, s * 106),
            ]
        )
        body = body.fuse(web)
    slot = loft(
        [
            (z - 10, 36, 8, 2.5, EAR_X, s * 109),
            (z + 9.3, 36, 8, 2.5, EAR_X, s * 109),
            (z + 10.1, 37.4, 9.4, 3.0, EAR_X, s * 109),
        ]
    )
    return body.cut(slot)


def build(h=HEIGHT):
    # Keep the 47 and 95 mm stations. Remove 30 mm from the tall upper band.
    outer = loft(
        [
            (0, *BASE, 11),
            (47, 162, 190, 18),
            (95, 178, 206, 23),
            (h - 6, 178, 206, 23),
            (h - 2.5, *TOP, 25),
            (h - 0.8, *TOP, 25),
            (h, 182.4, 210.4, 24.5),
        ]
    )
    inner = loft(
        [
            (FLOOR, 116, 138, 10),
            (47, 155.6, 183.6, 16.2),
            (95, 171.6, 199.6, 21.2),
            (h - 0.8, 171.6, 199.6, 21.2),
            (h + 0.2, 173.6, 201.6, 21.8),
        ]
    )
    solid = outer.fuse(handle(1, h), handle(-1, h)).cut(inner).clean()
    assert solid.isValid() and len(solid.Solids()) == 1
    return solid.Solids()[0]


if __name__ == "__main__":
    dst = Path("SILEX_Top_Basket_121")
    part = build()
    bb = part.BoundingBox()
    print([bb.xlen, bb.ylen, bb.zlen], part.Volume())
    cq.exporters.export(part, str(dst.with_suffix(".step")))
    part.translate((92, 116, 0)).exportStl(
        str(dst.with_suffix(".stl")),
        tolerance=0.01,
        angularTolerance=0.10,
        relative=False,
    )
