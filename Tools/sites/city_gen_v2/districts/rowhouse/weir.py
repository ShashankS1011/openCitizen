"""Weir court. A run of stepped maisonettes and a sheltered roof terrace.

The taller end faces the weather. Red screens shade the long lower rooms,
deep loggias alternate with double-height service piers and the stair head
is carried above a narrow return. A through court opens below the bridge.
"""

from __future__ import annotations

from ..crowns.saddle import ALLOY, BRASS, COPPER, DARK, HONEY, INK, IRON, SLATE, SPAR, _slot
from . import terraces
from .joinery import Cell, FLOOR, breather, guards, splice

Y = 1.36
WEST = -14.237
PITCH = 4.306
FACADE = _slot("MI_PBR_WarmSandstone")
VERMILION = _slot("MI_PBR_AccentRed")
TEAK = _slot("MI_PBR_TeakMarine")


def veranda(q, w, side):
    """Bevel the deep slab, cantilever on two brackets and shutter one bay."""
    q.taper(
        0,
        -1.033,
        -0.338,
        w,
        2.333,
        0.295,
        ((0, 0.163), (0.113, 0.047), (0.322, 0), (0.427, 0)),
        SPAR,
        True,
        n=2,
    )
    q.box(0, -1.091, 0.068, w - 0.061, 2.219, 0.139, FACADE, True, cut=0.254, segments=2)
    for sign in (-1, 1):
        q.beam(
            (sign * w * 0.402, 0.091, -1.802),
            (sign * w * 0.402, -1.719, -0.109),
            0.174,
            BRASS,
            0.276,
            True,
        )
        guards(
            q.moved(x=sign * (w - 0.396) * 0.5, y=-1.022, yaw=sign * 90),
            1.953,
            0.0,
            0.131,
            rail=TEAK,
        )
    guards(q, w - 0.392, -1.992, 0.131, rail=TEAK, skin=VERMILION)
    # A woven privacy screen forms one side of each private balcony.
    x = side * (w * 0.5 - 1.51)
    q.box(x, -1.034, PITCH - 0.353, 2.973, 2.077, 0.276, SPAR, True, cut=0.231)
    for sign in (-1, 1):
        q.box(x + sign * 1.115, -1.818, 2.114, 0.111, 0.171, 3.941, COPPER, True)
    for j in range(6):
        q.moved(x + (j - 2.5) * 0.419, -1.772, yaw=side * 33).box(
            0, 0, 2.538, 0.213, 0.664, 2.587, TEAK
        )
    q.box(-side * 1.238, -0.282, PITCH - 0.392, 2.367, 0.714, 0.277, FACADE, True, cut=0.138)
    q.box(-side * 1.238, -0.313, PITCH - 0.494, 1.778, 0.284, 0.116, HONEY)


def bank(p):
    # The lift bank is glazed on both long sides. Concrete cheek pieces rise
    # to continuous bearing strips beneath the high shade rack.
    body = Cell(WEST, Y, 16.892, 15.49, 1.082, 2)
    h = body.band(p, FLOOR, 6, PITCH, FACADE, COPPER, seed=271, ribs=True, service=(3,), step=3.71)
    body.edge(p, h - 0.231, 0.482, 0.772, VERMILION, True)
    body.parapet(p, h + 0.233, 0.655, 0.917, FACADE)
    for face in (-1, 1):
        q = p.moved(WEST, Y, FLOOR, yaw=(1 - face) * 90).moved(y=-7.745)
        for j in (1, 3, 5):
            veranda(
                q.moved(x=face * (0.809 if j == 3 else -0.872), z=j * PITCH),
                10.261,
                face * (-1 if j == 3 else 1),
            )
        for sign in (-1, 1):
            x = sign * 6.933
            r = q.moved(x=x)
            r.box(0, -0.29, 3 * PITCH, 1.038, 0.862, 6 * PITCH + 0.038, FACADE, True, cut=0.11)
            r.box(0, -0.704, 3 * PITCH, 0.772, 0.143, 6 * PITCH, BRASS)
            for j in range(3):
                z = (j * 2 + 1) * PITCH
                r.box(0, -0.812, z, 0.68, 0.153, 2 * PITCH - 0.231, SLATE)
                r.box(0, -0.879, z - 0.886, 0.146, 0.091, 2 * PITCH - 2.237, VERMILION)
                r.box(0, -0.927, z + 2.983, 0.152, 0.09, 0.614, HONEY)
                r.box(0, -0.669, z + PITCH - 0.121, 1.044, 0.691, 0.28, COPPER, True, cut=0.216)
    # The closed west face has two outside risers with clamped inspection
    # couplings and real shadow gaps between stages.
    q = p.moved(WEST - 8.446, Y, FLOOR, yaw=-90)
    for sign in (-1, 1):
        r = q.moved(sign * 4.802)
        r.box(0, -0.443, 3 * PITCH, 1.752, 1.238, 6 * PITCH + 0.555, SPAR, True, cut=0.271)
        for j in range(3):
            t = r.moved(z=j * 2 * PITCH)
            t.box(0, -0.791, PITCH, 2.172, 1.153, 2 * PITCH - 0.641, FACADE, True, cut=0.141)
            t.box(0, -1.338, PITCH + 0.084, 1.037, 0.171, 2 * PITCH - 0.421, DARK)
            for x in (-0.277, 0.277):
                t.drum(x, -1.493, PITCH, 0.15, 0.15, 2 * PITCH - 0.135, COPPER, 10, True)
            for z in (1.284, 7.581):
                t.box(0, -1.447, z, 1.532, 0.549, 0.323, ALLOY, True, cut=0.168)
            t.box(0, -1.021, 2 * PITCH - 0.01, 2.258, 1.652, 0.311, VERMILION, True, cut=0.24)
    return h


def bridge(p):
    # Narrow residences return along the right-hand terrace. The top one
    # reaches back over the breezeway toward the tall west bank.
    low = Cell(13.603, Y, 17.792, 15.391, 1.682, 3)
    a = low.band(p, FLOOR, 2, PITCH, SLATE, FACADE, seed=392, step=3.841)
    low.edge(p, a - 0.176, 0.387, 0.662, FACADE, True)
    low.parapet(p, a + 0.197, 0.546, 1.02, COPPER)
    upper = Cell(10.082, Y, 9.953, 13.424, 1.017, 2)
    b = upper.band(
        p, a + 0.182, 2, PITCH, FACADE, COPPER, seed=143, step=3.532, ribs=True, blind=(3,)
    )
    upper.edge(p, b - 0.242, 0.489, 0.716, FACADE, True)
    upper.parapet(p, b + 0.215, 0.627, 0.853, VERMILION)
    link = Cell(-0.293, Y, 11.873, 11.61, 0.721, 2)
    link.edge(p, a - 0.514, 0.809, 0.388, VERMILION, True)
    c = link.band(
        p, a + 0.179, 3, PITCH, TEAK, ALLOY, seed=707, step=3.334, lip=0.26, pan=True, blind=(1, 3)
    )
    link.edge(p, c - 0.413, 0.555, 0.665, FACADE, True)
    link.parapet(p, c + 0.117, 0.396, 0.997, TEAK)
    for sign in (-1, 1):
        q = p.moved(-0.293, Y, FLOOR, yaw=(1 - sign) * 90)
        # Castellated split bearings leave a completely clear central opening.
        q.box(0, -4.237, 2 * PITCH - 0.816, 11.841, 1.138, 0.866, SPAR, True, cut=0.19)
        q.box(0, -4.716, 2 * PITCH - 0.906, 10.955, 0.432, 0.187, BRASS)
        for hand in (-1, 1):
            u = q.moved(x=hand * 4.967, y=-4.231)
            u.taper(
                0,
                0,
                -0.032,
                1.141,
                1.742,
                0.161,
                ((0.0, 0.036), (0.417, 0), (5.247, 0.177), (7.683, 0.143)),
                FACADE,
                True,
                n=2,
            )
            u.beam(
                (hand * -0.043, 0, 5.604), (-hand * 2.298, 0, 7.913), 0.445, VERMILION, 0.627, True
            )
            for height in (0.744, 5.824):
                u.box(0, 0, height, 1.261, 1.811, 0.406, SPAR, True, cut=0.187)
        guards(q, 12.344, -10.933, rail=COPPER, skin=SLATE)
        q.box(0, -9.131, 0.152, 4.14, 0.917, 0.365, FACADE, True, cut=0.225)
        q.box(0, -9.131, 0.391, 4.251, 0.943, 0.167, TEAK, True, cut=0.233)
        r = q.moved(y=-5.805, z=2 * PITCH + 0.17)
        for j in range(3):
            # Projecting metal sashes support directional louvres, with an
            # unobstructed picture window alternating across the facade.
            fr = r.moved(y=-0.257, z=j * PITCH)
            fr.box(0, -0.419, 0.091, 10.293, 1.435, 0.333, BRASS, True, cut=0.292)
            fr.box(0, -0.846, 0.277, 10.317, 0.555, 0.193, FACADE, True, cut=0.165)
            for k in (0, 1, 2):
                offset = 3.392 * (k - 1)
                fr.box(offset, -0.371, PITCH - 0.42, 3.377, 1.316, 0.266, VERMILION, True)
                if k == j:
                    continue
                for tooth in range(5):
                    fr.moved(x=offset + 0.592 * (tooth - 2), y=-0.511, yaw=22 * sign).box(
                        0, 0, 2.057, 0.119, 0.734, 3.691, TEAK
                    )
        veranda(
            p.moved(13.804, Y, FLOOR + PITCH, yaw=(1 - sign) * 90).moved(y=-7.695), 10.231, -sign
        )
        veranda(
            p.moved(10.094, Y, a + 0.182 + PITCH, yaw=(1 - sign) * 90).moved(y=-6.712), 7.572, sign
        )
    return a, b, c


def pergola(p, x, width, span, rise):
    """A double rake of tilted shade fins, tied back into the stair."""
    for side in (-1, 1):
        y = side * (span * 0.5 - 0.454)
        p.box(x + 0.132, y, rise - 0.082, width + 0.526, 0.526, 0.438, BRASS, True, cut=0.113)
        p.box(x + 0.132, y, rise - 0.185, width + 0.601, 0.449, 0.157, TEAK)
        for k in (-1, 1):
            xx = x + k * (width * 0.5 - 0.472)
            p.box(xx, y, rise * 0.5, 0.31, 0.296, rise + 0.061, SPAR, True)
            p.box(xx, y, 0.227, 0.611, 0.582, 0.485, FACADE, True, cut=0.136)
            p.box(xx, y, rise - 0.191, 0.499, 0.548, 0.488, COPPER, True, cut=0.177)
            p.beam((xx, y, rise - 0.913), (xx - k * 1.122, y, rise - 0.132), 0.163, BRASS, 0.23)
    m = round(width / 0.614)
    for i in range(m):
        q = p.moved(x + (i - (m - 1) * 0.5) * width / m, 0, rise + 0.209, yaw=90)
        q.pitched(23).box(
            0, 0, 0, span + 0.317, 0.738, 0.139, VERMILION if i in (0, m - 1) else TEAK, True
        )


def roofs(p, h, a, b, c):
    # A crown roof shaded by a two-way rack and a hollow vent coaming.
    upper = Cell(-16.037, Y, 11.383, 12.528, 1.827)
    finish = upper.band(p, h + 0.242, 1, 3.667, SLATE, BRASS, seed=102, pan=True)
    upper.edge(p, finish - 0.23, 0.514, 0.429, TEAK, True)
    u = p.moved(0, Y, finish + 0.249)
    pergola(u, -15.693, 9.722, 9.417, 2.293)
    for side in (-1, 1):
        q = p.moved(-10.119, Y + 2.855 * side, h + 0.283, yaw=90)
        q.box(0, 0, 1.523, 2.512, 2.921, 3.258, FACADE, True, cut=0.372)
        breather(q.moved(0, -1.386, 1.672), 2.025, 1.849, SPAR)
        q.drum(0, 0, 3.057, 0.992, 0.992, 0.361, COPPER, 12, True)
        q.drum(0, 0, 3.618, 0.695, 0.695, 0.991, IRON, 12, True)
        q.ring(0, 0, 4.074, 0.772, 0.772, 0.219, 0.244, BRASS, 12, True)
    # Repeated construction, varied orientation and height at the next two steps.
    pergola(p.moved(10.081, Y, b + 0.217, yaw=90), 0, 8.418, 6.192, 2.556)
    pergola(p.moved(18.643, Y, a + 0.193, yaw=90), 0, 9.927, 5.22, 2.321)
    q = p.moved(-0.293, Y, c + 0.14)
    q.box(0, 0, 0.571, 7.18, 7.91, 1.171, SPAR, True, cut=0.459)
    q.box(0, 0, 1.279, 7.471, 8.116, 0.365, FACADE, True, cut=0.415)
    for side in (-1, 1):
        u = q.moved(y=side * 1.934, z=1.416)
        u.box(0, 0, 0.251, 6.83, 3.592, 0.613, IRON, True, cut=0.31)
        for col in (-1, 1):
            v = u.moved(x=col * 1.632, z=0.541)
            v.drum(0, 0, 0, 1.343, 1.343, 0.116, INK, 12)
            v.ring(0, 0, 0.062, 1.477, 1.477, 0.192, 0.202, COPPER, 16, True)
            for k in range(6):
                v.moved(x=0, z=0.051, yaw=k * 60).box(0.673, 0, 0, 1.264, 0.246, 0.163, ALLOY)


def build(p):
    splice(p, SPAR, COPPER)
    h = bank(p)
    roofs(p, h, *bridge(p))
    terraces.weir(p)
