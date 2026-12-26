"""Strand ferry club. A streamlined dining saloon straddles two older piers.

The raised body clears a full-width breezeway over the working arcade. It
sits in paired bronze saddles at the transfer floor. The roofline continues
into a swept weather shield and a small, inset air plant.
"""

from __future__ import annotations

from ...waterfront_mesh import rect
from ..crowns.saddle import ALLOY, BLUE, BRASS, DARK, HONEY, ICE, INK, IRON, PEARL, SLATE, SPAR
from . import terraces
from .joinery import Cell, FLOOR, breather, guards, splice

Y = 1.36
PIER = 14.318
THROAT = FLOOR + 8.70


def supports(p):
    for side in (-1, 1):
        x = PIER * side
        shell = Cell(x, Y, 11.228, 15.382, 2.239)
        shell.band(p, FLOOR, 2, 4.35, SLATE, BRASS, seed=461 + side * 27, ribs=True, service=(0, 2))
        shell.edge(p, FLOOR - 0.013, 0.367, 0.383, PEARL, True)
        for face in (-1, 1):
            q = p.moved(x, Y, FLOOR, yaw=90 * (1 - face)).moved(y=-7.382)
            for hand in (-1, 1):
                # Paired fairings continue the base uprights into the cabin.
                shape = []
                strap = []
                for z, shift, w, d in (
                    (-0.035, 0.04, 1.534, 1.532),
                    (0.462, 0.0, 1.617, 1.65),
                    (1.28, 0.06, 1.351, 1.187),
                    (5.13, 0.75, 1.171, 1.063),
                    (6.5, 1.15, 1.434, 1.364),
                    (7.49, 1.7, 1.914, 1.85),
                    (8.478, 2.62, 2.641, 1.784),
                    (8.81, 2.92, 2.743, 1.628),
                ):
                    c = hand * (2.846 + shift)
                    shape.append(rect(c, -0.218, z, w, d, 0.239, 3))
                    strap.append(rect(c, -0.213 - d * 0.5, z, 0.368, 0.14, 0.043, 1))
                q.loft(shape, PEARL, True)
                q.loft(strap, BRASS)
                q.box(hand * 2.844, -0.601, 0.523, 1.747, 1.094, 0.183, SLATE, True, cut=0.123)
            # The sill drains turn against the lower pilot house on both piers.
            q.box(0, -0.608, 1.023, 6.403, 0.946, 0.416, BLUE, True, cut=0.138)
            q.box(0, -1.053, 1.136, 5.527, 0.142, 0.094, BRASS)
            for z in (1.218, 5.493):
                q.box(0, -0.485, z, 3.826, 0.428, 0.217, DARK)
                q.box(0, -0.699, z, 2.26, 0.069, 0.098, HONEY)
        outer = p.moved(x, Y, FLOOR, yaw=side * 90).moved(y=-5.614)
        outer.taper(
            0,
            -0.865,
            -0.021,
            11.735,
            2.761,
            0.612,
            ((0, 0.01), (0.389, 0), (0.691, 0.244)),
            IRON,
            True,
            n=3,
        )
        for j in (-1, 1):
            q = outer.moved(x=j * 3.054, z=0.57)
            q.box(0, -0.442, 2.567, 1.253, 1.73, 5.161, SLATE, True, cut=0.25)
            q.box(0, -1.36, 2.594, 0.901, 0.221, 4.357, BRASS, True)
            q.beam((0, -0.592, 3.997), (0, -1.867, 7.647), 0.671, ALLOY, 0.878, True)
            for k in range(5):
                q.box(0, -1.479, k * 0.638 + 1.238, 0.798, 0.209, 0.286, SPAR, True)
        breather(outer.moved(y=-0.267, z=2.832), 3.561, 2.962, BRASS, 7)

    # A walking-width passage remains between the tactile sill and drains.
    for sign in (-1, 1):
        q = p.moved(0, Y, FLOOR, yaw=(1 - sign) * 90)
        guards(q, 21.296, -10.977, rail=BRASS)
        q.box(0, -9.828, 0.012, 16.981, 2.223, 0.06, SPAR, True, cut=0.501)
        q.box(0, -9.059, 0.042, 15.971, 0.10, 0.031, BRASS)
        for end in (-1, 1):
            r = q.moved(x=end * 7.38, y=-9.917)
            r.box(0, 0, 0.277, 2.304, 0.902, 0.551, BLUE, True, cut=0.212, segments=2)
            r.box(0, 0, 0.576, 2.381, 0.923, 0.144, ALLOY, True, cut=0.219, segments=2)
        q.box(0, -6.32, 7.743, 19.364, 1.632, 1.01, BLUE, True, cut=0.204)
        q.box(0, -6.973, 7.607, 18.493, 0.524, 0.741, SLATE, True, cut=0.19)
        for end in (-1, 1):
            q.beam(
                (end * 9.131, -6.258, 3.063),
                (end * 5.751, -6.288, 7.833),
                0.871,
                PEARL,
                1.033,
                True,
            )
            q.beam((end * 9.214, -6.733, 3.431), (end * 5.984, -6.78, 7.548), 0.18, BRASS, 0.274)
            q.box(end * 6.914, -7.068, 7.365, 1.541, 0.627, 0.437, PEARL, True, cut=0.192)
            q.elevation(end * 6.914, -7.404, 7.38).drum(0, 0, 0, 0.128, 0.128, 0.184, HONEY, 10)
        q.box(0, -6.415, 7.196, 9.334, 0.843, 0.219, SPAR, True)
        for x in (-3.0, 0, 3.0):
            q.box(x, -6.384, 7.086, 2.107, 0.423, 0.131, HONEY)
    for j in range(7):
        p.box((j - 3) * 2.417, Y, THROAT - 0.81, 0.419, 12.743, 0.561, ALLOY, True, cut=0.083)
        p.box((j - 3) * 2.417, Y, THROAT - 1.093, 0.296, 11.831, 0.082, IRON)


def saloon(p):
    # The curved section is built of rational window lengths. A continuous
    # plinth and deep eyebrow run right around the glazed dining floors.
    deck = Cell(0, Y, 44.857, 17.654, 7.368, 6)
    p.loft(
        [
            rect(0, Y, THROAT + h, 44.857 + 2 * s, 17.654 + 2 * s, 7.368 + s, 6)
            for h, s in (
                (-0.902, -1.162),
                (-0.747, -0.321),
                (-0.533, 0.571),
                (-0.142, 1.022),
                (0.087, 1.165),
                (0.419, 1.044),
            )
        ],
        PEARL,
        True,
    )
    deck.slab(p, THROAT - 0.036, 0.106, 1.181, BRASS, False)
    z = deck.band(
        p, THROAT + 0.372, 2, 3.648, SLATE, ALLOY, seed=605, step=4.44, lip=0.417, pan=True
    )
    deck.edge(p, THROAT + 3.704, 0.303, 0.782, PEARL, True)
    deck.edge(p, z - 0.294, 0.494, 0.97, BRASS, True)
    deck.edge(p, z + 0.113, 0.533, 1.141, PEARL, True)
    deck.edge(p, z + 0.53, 0.277, 0.918, DARK, True)
    deck.parapet(p, z + 0.779, 0.695, 0.798, PEARL)
    # Slim cantilevered sunshades, held off the glass. Their returns merge
    # into the curved hull where the curtain wall gives way to the prow.
    for sign in (-1, 1):
        q = p.moved(0, Y, THROAT, yaw=(1 - sign) * 90).moved(y=-8.827)
        for level in (0, 1):
            a = q.moved(z=level * 3.648 + 0.408)
            a.box(0, -0.211, 0.362, 28.677, 0.483, 0.213, BRASS, cut=0.064)
            for k in range(-7, 8):
                b = a.moved(x=k * 2.031)
                b.box(0, -0.466, 1.152, 0.114, 0.372, 1.568, SLATE)
                b.box(0, -0.112, 1.704, 0.091, 0.854, 0.137, SPAR)
            for rail in (0.874, 1.458, 1.781):
                a.box(0, -0.651, rail, 28.649, 0.091, 0.136, PEARL)
            for x in (-9.71, 9.71):
                a.box(x, -0.449, 3.11, 8.024, 1.071, 0.124, SLATE, cut=0.314, segments=3)
        q.box(0, -0.971, -0.127, 17.404, 0.195, 0.291, DARK, cut=0.073)
        q.box(0, -1.087, -0.082, 13.173, 0.116, 0.117, ICE)
    return z + 0.797


def shield(p, z):
    # Slipped upper deck with an observation bridge and a swept mast.
    top = Cell(-6.212, Y, 25.413, 12.36, 5.355, 5)
    roof = top.band(p, z, 1, 3.372, ALLOY, BRASS, seed=343, pan=True, step=3.268, lip=0.312)
    top.edge(p, roof - 0.163, 0.474, 0.638, PEARL, True)
    top.edge(p, roof + 0.183, 0.286, 0.339, SLATE, True)
    for sign in (-1, 1):
        # At the prow, the rib runs from the saloon to the weather deck.
        q = p.moved(-6.212, Y, z, yaw=(1 - sign) * 90).moved(y=-6.01)
        spine = []
        insert = []
        for x, off, h, width in (
            (-8.221, 0.0, -0.047, 2.226),
            (-8.039, -0.191, 0.291, 2.347),
            (-6.373, -0.465, 1.455, 2.639),
            (-3.866, -0.391, 2.588, 3.254),
            (-0.79, -0.194, 3.311, 4.182),
            (3.216, 0.31, 3.807, 5.649),
            (5.44, 0.56, 4.014, 3.932),
        ):
            c = x * sign
            spine.append(rect(c, off, h, width, 0.868, 0.133, 2))
            insert.append(rect(c - 0.171 * sign, off - 0.422, h, width * 0.357, 0.153, 0.069, 1))
        q.loft(spine, PEARL, True)
        q.loft(insert, BRASS)
        q.box(-6.712 * sign, -0.113, 0.061, 5.435, 1.213, 0.212, BLUE, True, cut=0.274)
    bridge = p.moved(-3.653, Y, roof + 0.414)
    bridge.box(0, 0, 0.347, 8.26, 6.471, 0.769, PEARL, True, cut=1.31, segments=3)
    bridge.box(0, 0, 0.879, 7.272, 5.399, 0.359, SLATE, True, cut=1.267, segments=3)
    for j in (-1, 0, 1):
        for k in range(-3, 4):
            bridge.box(2.093 * j, k * 0.518, 1.08, 1.883, 0.333, 0.239, ALLOY, cut=0.078)
    mast = p.moved(-12.271, Y, roof + 0.331)
    mast.drum(0, 0, 0.339, 1.426, 1.426, 0.859, BLUE, 16, True)
    mast.ring(0, 0, 0.766, 1.587, 1.587, 0.433, 0.256, BRASS, 20, True)
    mast.drum(0, 0, 1.136, 0.903, 0.903, 1.023, SPAR, 16, True)
    mast.drum(0, 0, 1.627, 0.972, 0.972, 0.184, ALLOY, 16)
    for side in (-1, 1):
        q = mast.moved(side * 0.587, 0, 1.59)
        q.drum(0, 0, 0.902, 0.086, 0.086, 1.878, SLATE, 10)
        q.box(0, 0, 1.873, 0.224, 0.164, 0.212, HONEY)
    # Machinery is in a roof well, screened on either side by stepped vents.
    plant = p.moved(13.619, Y, z)
    plant.box(0, 0, 0.402, 10.214, 11.125, 0.879, SPAR, True, cut=2.73, segments=4)
    for sign in (-1, 1):
        q = plant.moved(y=sign * 2.274, z=0.864)
        q.box(0, 0, 0.342, 8.116, 4.148, 0.815, SLATE, True, cut=0.577, segments=2)
        q.box(0, 0, 0.758, 7.174, 3.645, 0.108, INK, cut=0.509)
        for k in range(-5, 6):
            q.moved(x=k * 0.583, z=0.901, yaw=90).pitched(26).box(
                0, 0, 0, 3.231, 0.683, 0.174, PEARL
            )
        q.box(0, 1.638, 1.009, 7.251, 0.249, 0.667, ALLOY, True)
        q.box(0, -1.638, 1.009, 7.251, 0.249, 0.667, ALLOY, True)


def build(p):
    splice(p, SLATE, PEARL)
    supports(p)
    shield(p, saloon(p))
    terraces.strand(p)
