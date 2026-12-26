"""Cantilever shelter and ceramic relief for the water and tea counter."""

from __future__ import annotations

from math import asin, degrees, sin
from .recovery import eaves


def ribbon(q, points, width, coat, height):
    # Extrude a channel from the ground of the enamel up over the brass sun.
    q.loft(
        [[(x, y, 0.161), (x, y + width, 0.161), (x, y + width, height), (x, y, height)] for x, y in points],
        coat,
    )


def mural(q, w, h, warm):
    """Enamel relief of the tidal works. Real inlay channels frame the coloured waves."""
    gold = q.oxide if warm else q.bronze
    q.plate(w, h, 0.078, q.slate, cut=0.107, n=1)
    q.moved(z=0.073).plate(w - 0.138, h - 0.138, 0.093, q.darkport, cut=0.075, n=1)
    q.solid(0.0, 0.0, 0.089, w - 0.031, h - 0.032, 0.186, cut=0.071)
    q.rim(0.0, 0.0, 0.165, w - 0.155, h - 0.153, 0.047, 0.086, 0.051, gold, 1)
    # A brass sun and a shifting triplet of stained blue currents.
    r = min(0.68, 0.306 * h)
    sun = q.moved(x=-0.169 * w, y=0.073 * h)
    sun.drum(0.0, 0.0, 0.176, r, r, 0.025, q.bronze, 42)
    sun.ring(0.0, 0.0, 0.182, r * 1.158, r * 1.158, 0.022, 0.041, q.hull, 42)
    sun.ring(0.0, 0.0, 0.192, r * 0.852, r * 0.852, 0.037, 0.023, q.oxide, 32)
    for i in range(9):
        u = sun.moved(yaw=i * 18.0 + 7.0)
        u.box(1.266 * r, 0.0, 0.181, 0.139 * r, 0.025, 0.041, q.steel)
    u = q.moved(x=0.221 * w, y=0.167 * h)
    for j in range(3):
        u.drum(
            0.445 * j,
            0.129 * (j % 2),
            0.185,
            0.105 - 0.022 * j,
            0.105 - 0.022 * j,
            0.046,
            q.steel if j else q.honey,
            18,
        )
    for k, colour in enumerate((q.blue, q.hull, q.slate, gold)):
        high = [
            (
                (i / 48.0 - 0.5) * (w - 0.445),
                (-0.12 - 0.064 * k + 0.066 * sin(0.162 * i - 0.68 * k) + 0.049 * sin(0.286 * i + 0.1 * k)) * h
                + 0.114,
            )
            for i in range(49)
        ]
        ribbon(q, high, 0.051 * h, colour, 0.221 + k * 0.009)
    # The lower band is a linked breakwater rather than repeated text.
    for j in range(17):
        x = (j - 8) * (w - 0.59) / 17.0
        q.box(x, -0.353 * h, 0.191, 0.167, 0.024, 0.06, gold if j % 3 else q.steel)


def cover(p, lean):
    eaves(p, p.blue, p.warm, 1)
    mural(p.moved(y=2.557), 4.83, 2.173, False)
    # The two cantilevers are cut back at the nose, then connected by
    # a level rain gutter. All force returns to the upper pilasters.
    q = p.pitched(degrees(asin(lean * 1e-6)) - 90.0)
    for sign in (-1.0, 1.0):
        x = 2.54 * sign
        p.box(x, 1.051, 0.129, 0.304, 1.881, 0.264, p.graphite, True, cut=0.035)
        q.beam((x, -0.063, 0.85), (x, -2.052, 0.483), 0.162, p.slate, depth=0.23, solid=True)
        q.beam((x, -0.091, 1.536), (x, -1.893, 0.588), 0.095, p.bronze, n=8)
        q.box(x, -0.11, 1.503, 0.393, 0.294, 0.246, p.armour, cut=0.056)
        q.drum(x, -0.09, 1.618, 0.082, 0.082, 0.038, p.black, 10)
    q.box(0.0, -1.261, 0.536, 5.777, 2.284, 0.143, p.graphite, True, cut=0.139)
    q.box(0.0, -2.32, 0.548, 5.846, 0.186, 0.228, p.blue, True, cut=0.041)
    q.box(0.0, -2.419, 0.553, 5.632, 0.027, 0.051, p.bronze)
    q.box(0.0, -2.294, 0.414, 5.41, 0.101, 0.052, p.black)
    q.box(0.0, -2.31, 0.39, 4.661, 0.055, 0.028, p.warm)
    # Shallow, practical downlights behind the folded copper weather lip.
    for j in range(-4, 5):
        t = q.moved(x=0.571 * j)
        t.box(0.0, -1.198, 0.45, 0.119, 1.998, 0.083, p.slate, cut=0.027)
        if j % 3 == 0:
            t.drum(0.0, -1.717, 0.406, 0.138, 0.138, 0.077, p.bronze, 14)
            t.drum(0.0, -1.717, 0.364, 0.103, 0.103, 0.039, p.warm, 14)
    for j in (-1.0, 1.0):
        q.box(j * 2.86, -1.273, 0.51, 0.118, 2.067, 0.222, p.armour, True, cut=0.046)
        q.box(j * 2.857, -1.282, 0.411, 0.056, 1.956, 0.056, p.bronze)
