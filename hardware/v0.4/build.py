"""SILEX V0.4. Rebuild the deck, lid and neck bridge in millimetres.
+X points towards the nose. +Y points to the left. The STL exports use
the printing orientation. The STEP exports use assembled coordinates.
Run with Python 3.12, CadQuery 2.8, trimesh, manifold3d, shapely and numpy.
"""

from pathlib import Path as P
from math import atan, degrees
from itertools import product
import cadquery as cq
import numpy as np
import trimesh as tr
import shapely as sh
import sys

out = P.cwd() / "build"


def box(x, y, z, l, w, h, r=0, axis="Z"):
    b = cq.Workplane("XY").box(l, w, h)
    if r:
        b = b.edges("|" + axis).fillet(r)
    return b.val().translate((x, y, z))


def pin(x, y, z, r, h, axis=(0, 0, 1)):
    return cq.Solid.makeCylinder(r, h, (x, y, z), axis)


def hole(x, y, z, l, w, h, a=0):
    return cq.Workplane("XY", origin=(x, y, z)).slot2D(l, w, a).extrude(h).val()


def drill_side(x, y, z, L, W, deg, depth=26):
    return (
        cq.Workplane("XZ", origin=(x, y, z))
        .slot2D(L, W, deg)
        .extrude(depth, both=True)
        .val()
    )


def surface(rows, t):
    wires = []
    for i, (x, w, z, b, r) in enumerate(rows):
        x += t * (1 if not i else -1 if i == len(rows) - 1 else 0)
        w -= t
        z -= t
        b -= 2 * t
        r -= t * 0.62
        yz = [(-w, b), (w, b), (w, z - r), (w - r, z), (-w + r, z), (-w, z - r)]
        wires.append(cq.Workplane("YZ", origin=(x, 0, 0)).polyline(yz).close().val())
    return cq.Solid.makeLoft(wires, ruled=True)


def save(a, name, kind="mounted"):
    assert a.isValid() and len(a.Solids()) == 1, (name, len(a.Solids()))
    a = a.Solids()[0]
    cq.exporters.export(a, str(out / "step" / (name + ".step")))
    b = a.BoundingBox()
    print(
        name,
        round(a.Volume(), 2),
        [round(v, 4) for v in (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)],
        flush=True,
    )
    a.exportStl(
        str(out / kind / (name + ".stl")),
        tolerance=0.016,
        angularTolerance=0.12,
        relative=False,
    )
    return a


# Lid fasteners sit on the four local wall normals. The blocks are solid.
sites = [(-117, -1), (-117, 1), (22, 1), (-78.6, -1)]
base = 79.0
mid = 5.5
width, depth, height = 14.0, 8.0, 10.2
gap = 0.32


def frame(x, side):
    if x < -89:
        slope = 0.14
        w = 76 + (x + 139) * slope
    elif x < -71:
        slope = 5 / 18
        w = 83 + (x + 89) * slope
    else:
        slope = 0.0
        w = 97
    return ((x, side * (w - 2.8), base), atan(side * slope))


def move(a, x, side):
    origin, ang = frame(x, side)
    return a.rotate((0, 0, 0), (0, 0, 1), degrees(ang)).translate(origin)


def block(side):
    return (
        cq.Workplane("XY")
        .box(width, depth, height + 0.45, centered=(True, True, False))
        .edges("|Z")
        .fillet(2.15)
        .faces(">Z")
        .edges()
        .fillet(1.35)
        .val()
        .translate((0, -side * (gap + depth / 2), -0.45))
    )


def aperture(x, side):
    return move(pin(0, side * 5, mid, 1.7, 9, (0, -side, 0)), x, side)


def body():
    # Same vent pattern and finished fan plane as the current PLA cover.
    rows = [
        (-164, 58, 129, 79, 16),
        (-157, 70, 144, 79, 15),
        (-139, 76, 144, 79, 17),
        (-89, 83, 144, 79, 20),
        (-71, 88, 144, 79, 21),
        (-51, 93, 129, 79, 12),
        (-39, 97, 127.5, 79, 12),
        (30, 97, 127.5, 79, 12),
        (54.8, 90, 125, 79, 10),
    ]
    lid = surface(rows, 0).cut(surface(rows, 2.8)).clean()
    # Continuous I/O window. A shared opening serves both front wire bundles
    # without leaving a fragile tongue between them or blocking the audio lead.
    cut = [box(-8.5, -94, 92, 115, 49, 46, 4, "Y"), box(54, 0, 94, 24, 44, 36, 4, "X")]
    cut.extend(aperture(x, side) for x, side in sites)
    for x in [-34, -25, -16, -7, 2, 11, 20]:
        cut.append(hole(x, 5, 115, 57 - abs(x + 7) * 0.57, 5.6, 30, 75))
    for s in [-1, 1]:
        for k in range(4):
            cut.append(drill_side(-131 + k * 14, s * 80, 104, 27, 5.8, -57, 25))
        for k in range(3):
            cut.append(hole(-136 + k * 23, s * 27, 137, 36, 4, 12, 60 * s))
        for k in range(4):
            cut.append(hole(-32 + k * 17, 60 * s, 115, 20, 4.6, 19, -s * 42))
    lid = lid.cut(*cut).clean()
    return save(lid, "Cover_V04")


def baseplate():
    # Four flared tabs are part of the plate. Holes match the original bin ears.
    profile = [
        (-164, 58),
        (-143, 76),
        (-89, 83),
        (-82, 84.6154),
        (-75, 111),
        (-72, 122),
        (-40, 122),
        (-37, 111),
        (-32, 97),
        (31, 97),
        (37, 111),
        (40, 122),
        (72, 122),
        (75, 111),
        (80, 85),
        (81, 48.429),
        (85, 42),
    ]
    w = (
        cq.Workplane("XY", origin=(0, 0, 73))
        .polyline(profile + [(x, -y) for x, y in profile[::-1]])
        .close()
        .val()
    )
    w = w.fillet2D(5, w.Vertices())
    a = cq.Solid.extrudeLinear(w, [], (0, 0, 6))
    a = cq.Workplane(obj=a).edges("<Z").chamfer(0.85).val()
    cut = [
        pin(x + dx, y, 71, 1.8, 10)
        for x, dx, y in product((-56, 56), (-9, 9), (-110, 110))
    ]
    for x, y in product([-85, 46], [-29, 29]):
        cut.extend([hole(x, y, 71, 6.8, 4.6, 10), hole(x, y, 75.6, 12.8, 10.8, 7)])
    for x, y in [(-39, 43), (20, 43)] + list(product([63, 77], [-29, 29])):
        cut += [pin(x, y, 72, 2.1, 9)]
    for x, y in product([-148, -84], [-45, 45]):
        cut.append(hole(x, y, 72, 14.5, 3.8, 10))
    for x, y, ang in [(-113, -57, 0), (-66, 22, 90), (-22, -81, 0)]:
        for s in [-1, 1]:
            xx = x + (s * 4.7 if ang == 90 else 0)
            yy = y + (s * 5 if ang == 0 else 0)
            cut.append(hole(xx, yy, 72, 5.8, 2.2, 9, ang))
    # Cable path through the accessory deck only. 7.2 x 14.0 throat with lead-in on either side.
    cut.append(box(-65.5, 0, 76, 7.2, 14, 10, 1.55))
    a = a.cut(*cut).clean()
    sel = cq.selectors.BoxSelector(
        (-69.5, -7.3, 72.85), (-61.5, 7.3, 73.15)
    ) + cq.selectors.BoxSelector((-69.5, -7.3, 78.85), (-61.5, 7.3, 79.15))
    a = cq.Workplane(obj=a).edges(sel).chamfer(0.50).val()
    pads = []
    for x in [-157.95, -74.05]:
        for y in [-22, 22]:
            pads.append(box(x, y, 82.6, 2.5, 18, 8, 1))
    for y in [-42.1, 42.1]:
        pads.append(box(-121.5, y, 82.6, 23, 2.8, 8, 1))
    for x in [-60.25, 46.25]:
        for y in [-18, 18]:
            pads.append(box(x, y, 81.15, 2.4, 11, 5.3, 0.9))
    for x in [-42, 24]:
        pads.append(box(x, -55.2, 81.1, 13, 2.4, 5, 0.9))
    for x in [-21, 0]:
        pads.append(box(x, 39.25, 81.5, 11, 2.6, 6, 1))
    ws = list(product([-20, 8], [49.5, 86.5]))
    for x, y in ws:
        pads.append(pin(x, y, 78.8, 2.85, 6.7))
    a = a.fuse(*pads).clean().cut(*[pin(x, y, 76, 0.85, 11) for x, y in ws]).clean()
    print("plate no blocks", a.Volume(), flush=True)
    return save(a.fuse(*[move(block(s), x, s) for x, s in sites]).clean(), "Deck_V04")


def bridge(source):
    # Original plate 05 has one 12 mm open slot. Enlarge it and mirror it.
    a = tr.load_mesh(source)
    mat = np.array(
        [[1, 0, 0, 55.299999], [0, -1, 0, 89.0], [0, 0, -1, 117.0], [0, 0, 0, 1.0]]
    )
    a.apply_transform(mat)
    cutters = []
    for y in [-15, 15]:
        slot = sh.LineString([(230, y), (256, y)]).buffer(9, quad_segs=32)
        cutters.append(
            tr.creation.extrude_polygon(slot, 18, engine="manifold").apply_translation(
                [0, 0, 105]
            )
        )
    result = tr.boolean.difference([a, *cutters], engine="manifold")
    assert result.is_volume and result.body_count == 1
    result.export(out / "mounted" / "Bridge_V04.stl")
    result.apply_transform(np.linalg.inv(mat))
    result.apply_translation(-result.bounds[0])
    result.export(out / "stl" / "Bridge_V04.stl")


def place_on_bed(name):
    m = tr.load_mesh(out / "mounted" / (name + ".stl"))
    assert m.is_volume and m.body_count == 1
    m.apply_translation(-m.bounds[0])
    m.export(out / "stl" / (name + ".stl"))


if __name__ == "__main__":
    for d in ("step", "stl", "mounted"):
        (out / d).mkdir(parents=True, exist_ok=True)
    source = P(__file__).resolve().parent.parent / "mechanical/stl/WIP-Pont_avant.stl"
    if not source.exists():
        source = P(__file__).resolve().parent / "source/WIP-Pont_avant.stl"
    if len(sys.argv) > 1:
        source = P(sys.argv[1])
    bridge(source)
    lid = body()
    deck = baseplate()
    assert lid.intersect(deck).Volume() < 0.001
    for name in ("Cover_V04", "Deck_V04"):
        place_on_bed(name)
