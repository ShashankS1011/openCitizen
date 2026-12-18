"""The panel geometry is located by the same frames as the rect lights."""

from __future__ import annotations

from .forms import COOL, HONEY, TEAL, WHITE, deck, quarter, turn
from .light import AMBER, LEAF, WARM, fixtures


def pendant(p, hall, n, lamp):
    a = turn(p, lamp.x, lamp.y, lamp.z, lamp.tilt)
    tone = TEAL if lamp.colour == LEAF else HONEY if lamp.colour in (AMBER, WARM) else COOL
    w, h = lamp.width, lamp.height
    opal = WHITE if hall.aviary else p.brass
    deck(a, 0.0, 0.0, 0.036, w, h, 0.063, tone, 0.042, 0.009)
    a.rim(0.0, 0.0, 0.069, w + 0.067, h + 0.072, 0.042, 0.054, 0.072, opal, 1)
    deck(a, 0.0, 0.0, 0.116, w + 0.103, h + 0.126, 0.104, p.slate, 0.045, 0.024)
    a.box(0.0, 0.0, 0.226, w - 0.138, 0.119, 0.056, p.black, False, 0.026)
    for k in (-1.0, 1.0):
        x = k * (w * 0.5 - 0.034)
        a.box(x, 0.0, 0.194, 0.043, h + 0.132, 0.101, p.steel)
        a.drum(x, 0.0, 0.269, 0.045, 0.045, 0.087, opal, 8)
    # A tapered yoke under each central arch.
    if lamp.priority == 3:
        a.box(0.0, 0.0, 0.269, 0.494, 0.169, 0.114, p.slate, False, 0.042)
        x = lamp.x
        p.beam(
            (x, lamp.y + 0.104, lamp.z + 0.239),
            (x, 3.129 if hall.aviary else 2.906, lamp.z + 0.453),
            0.175,
            opal,
            0.136,
        )
        return
    for k in (-1.0, 1.0):
        x = lamp.x + k * (w * 0.5 - 0.034)
        y = lamp.y - 0.057
        if hall.aviary:
            from .aviary import anchor

            high = anchor(n, x, y)
        else:
            from .ferment import height

            high = height(n, x, y) - 0.068
        p.beam((x, y, lamp.z + 0.259), (x, y, high), 0.037, p.slate, n=6)
        p.drum(x, y, high - 0.113, 0.077, 0.077, 0.221, opal, 8)
        p.drum(x, y, lamp.z + 0.523, 0.038, 0.038, 0.189, p.brass, 8)


def build(p, hall):
    for i, r in enumerate(hall.rooms):
        q = quarter(p, r)
        for lamp in fixtures(hall, i):
            pendant(q, hall, i, lamp)
