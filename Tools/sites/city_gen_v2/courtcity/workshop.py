"""The frontage reflects the trade behind it.

The small buildings occur close together, so a stationer's rail, a lamp
valance and a shop window should have different silhouettes in profile as
well as different colours.
"""

from __future__ import annotations

import math
from .fabric import pair, CLAY, CLOTH
from ..harbour.metal import skin


def sail(p, b):
    """A hinged copper frame, tensioned fabric rolls and a hanging hem."""
    w = b.retail_width - 0.153
    reach = 1.218 if b.depth == 6 else 1.541
    n = max(4, round(w / 0.599))
    for j in range(n):
        x0 = -w * 0.5 + j * w / n

        def strip(y, z):
            return [(x0 + (w / n) * k * 0.25, y, z - 0.04 * math.sin(k * math.pi / 4)) for k in range(5)]

        grid = [
            strip(-reach, 3.566),
            strip(-reach * 0.76, 3.638),
            strip(-reach * 0.299, 3.951),
            strip(0.027, 4.236),
        ]
        hue = p.linen if j % 3 == 1 else CLOTH
        skin(p, grid, 0.026, hue)
        q = p.elevation(x=x0 + w / n * 0.5, y=-reach + 0.027, z=3.409)
        q.box(0.0, 0.0, 0.0, w / n - 0.012, 0.289, 0.046, hue, cut=0.069)
        q.box(0.0, -0.081, 0.017, w / n - 0.093, 0.037, 0.031, p.timber)
    p.box(0.0, -0.046, 4.18, w + 0.135, 0.264, 0.199, CLAY, cut=0.051)
    p.beam((-w * 0.5, -reach, 3.539), (w * 0.5, -reach, 3.539), 0.099, p.brass, n=8)
    # The arms are bolted above head height on both sides of each opening.
    for q in pair(p, x=w * 0.5 - 0.149):
        q.beam((0.0, -reach + 0.023, 3.49), (0.0, -0.047, 3.078), 0.057, p.brass, n=6)
        q.beam((0.0, -reach + 0.023, 3.527), (0.0, -0.062, 4.189), 0.046, p.brass, n=6)
        for y, z in ((-reach, 3.529), (-0.068, 3.109)):
            q.section(0.0, y, z).drum(0.0, 0.0, 0.0, 0.088, 0.088, 0.103, p.steel, 9)
    for z in (3.38, 3.667, 4.433):
        p.box(0.0, -0.059, z, w + 0.128, 0.187, 0.089, CLAY)


def loom(p, b, slot):
    """Three lengths of cloth are fed over a rod on the stockist's rail."""
    w = b.retail_width - 0.162
    p.box(0.0, -0.255, 4.319, w, 0.611, 0.107, p.armour, cut=0.063)
    p.beam((-w * 0.5, -0.447, 4.268), (w * 0.5, -0.447, 4.268), 0.079, p.steel, n=8)
    n = max(3, int(round(w / 0.843)))
    for j in range(n):
        x = (j + 0.5 - n * 0.5) * w / n
        mat = (p.indigo, p.sage, p.wine, p.sage)[(j + slot + int(b.width == 14)) % 4]
        h = (1.11, 1.328, 0.978, 0.621, 0.764)[(j + b.ordinal) % 5]
        q = p.moved(x, -0.445, 4.241)
        dx = w / n
        # Panel returns are modelled, including a brass weight at the hem.
        strips = 6
        pts = [
            (-dx * 0.48 + dx * 0.96 * i / strips, 0.037 * math.cos(i * math.pi * 2.0 / strips))
            for i in range(strips + 1)
        ]
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
            q.face(((x0, y0, -h), (x1, y1, -h), (x1, y1, 0.051), (x0, y0, 0.051)), mat)
            q.face(((x0, y0, 0.051), (x1, y1, 0.051), (x1, y1, -h), (x0, y0, -h)), mat)
        q.box(0.0, 0.0, -h, dx - 0.049, 0.114, 0.071, p.steel)
        q.box(0.0, -0.064, -h + 0.007, dx * 0.69, 0.031, 0.027, p.brass)
        if j % 3 == 1:
            q.box(0.0, -0.038, -h + 0.137, 0.039, 0.084, 0.257, p.timber)
    for q in pair(p, x=w * 0.433):
        q.beam((0.0, 0.0, 3.604), (0.0, -0.469, 4.302), 0.043, p.steel)
        q.box(0.0, -0.069, 3.604, 0.089, 0.168, 0.209, p.timber)


def crane(p, b):
    """One double-sheave runner each side of a transversely mounted trolley.

    Both hangers pass through the ceiling beam. Nothing projects beneath
    the posted 3.06 m clearance of the freight passage.
    """
    w = b.width - 1.213
    q = p.moved(y=-b.b + 1.132, z=4.097)
    q.box(0.0, 0.0, 0.0, w, 0.104, 0.377, p.graphite)
    for z in (-0.177, 0.177):
        q.box(0.0, 0.0, z, w, 0.354, 0.092, p.armour)
    q.box(0.0, -0.051, 0.061, w - 0.133, 0.053, 0.118, p.orange)
    for j in range(1 + int(w / 4.3)):
        x = (j + 0.5 - 0.5 * (1 + int(w / 4.3))) * w / (1 + int(w / 4.3))
        q.box(x, 0.0, 0.529, 0.266, 0.243, 0.729, p.steel)
        q.box(x, 0.0, 0.311, 0.396, 0.308, 0.22, p.graphite)
    for a in pair(q, x=w * 0.5 - 0.124):
        a.box(0.0, 0.0, 0.39, 0.31, 0.455, 0.984, p.steel, cut=0.067)
        a.beam((0.0, 0.0, 0.461), (0.0, -0.734, 0.0), 0.193, p.armour)
        a.box(0.0, -0.121, 0.0, 0.217, 0.218, 0.451, p.orange)
    c = q.moved(x=b.centre * (1.18 if b.ordinal % 2 else -0.876))
    c.box(0.0, 0.0, -0.306, 1.107, 0.761, 0.213, p.orange, cut=0.084)
    for r in pair(c, x=0.349):
        r.box(0.0, 0.0, -0.088, 0.229, 0.594, 0.388, p.steel, cut=0.048)
        u = r.elevation(y=-0.284)
        u.drum(0.0, 0.012, 0.0, 0.15, 0.15, 0.158, p.graphite, 12)
        u.drum(0.0, 0.012, 0.081, 0.079, 0.079, 0.078, p.steel, 10)
    c.box(0.378, -0.381, -0.299, 0.114, 0.045, 0.078, p.cyan)
    c.beam((-0.291, 0.0, -0.476), (0.291, 0.0, -0.476), 0.241, p.armour, n=10)
    for a in pair(c, x=0.158):
        a.beam((0.0, 0.0, -0.436), (-0.078, 0.0, -0.674), 0.032, p.steel)
    c.box(0.0, 0.0, -0.708, 0.334, 0.289, 0.183, p.orange, cut=0.066)
    c.elevation(0.0, 0.0, -0.812).ring(0.0, 0.0, 0.0, 0.129, 0.129, 0.047, 0.086, p.steel, 10)


def tools(p, w):
    """A parts rail with alloy ring spanners and a pair of dividers."""
    r = min(w * 0.913, 1.443)
    p.box(0.0, 0.0, 0.0, r, 0.064, 0.716, p.graphite)
    p.box(0.0, -0.031, 0.217, r + 0.031, 0.107, 0.072, p.armour)
    for j in range(5):
        q = p.elevation((j - 2) * r * 0.163, -0.093, 0.206)
        h = 0.272 + (4 - j) * 0.051
        q.box(0.0, -0.5 * h, 0.0, 0.045, h, 0.032, p.steel)
        q.box(0.0, -0.733 * h, 0.0, 0.072, h * 0.397, 0.053, p.orange if j < 3 else p.armour)
        q.drum(0.0, 0.0, 0.0, 0.031, 0.031, 0.107, p.black, 8)
        q.ring(0.0, 0.017, 0.0, 0.063, 0.063, 0.021, 0.037, p.steel, 8)
        q.box(0.0, -h, 0.0, 0.116, 0.051, 0.05, p.steel)
    p.box(0.0, -0.033, -0.379, r + 0.038, 0.16, 0.07, p.steel)


def bolts(p, w, seed):
    """Stock rolls varying in length and finish."""
    n = 5 if w >= 2.7 else 3
    for j in range(n):
        x = (j - 0.5 * (n - 1)) * 0.304
        loom = (p.sage, p.linen, p.wine, p.indigo, p.blue)[(3 * j + seed) % 5]
        h = 0.73 + 0.116 * ((seed + j * 3) % 4)
        # The binding overlaps the cloth, with a 5 mm bevel. A fully
        # rounded 28 mm label would collapse two corners in half UVs.
        p.drum(x, 0.0, h * 0.5, 0.132, 0.132, h, loom, 12)
        p.ring(x, 0.0, h, 0.107, 0.107, 0.017, 0.015, p.linen, 12)
        p.box(x, -0.132, h * 0.313, 0.124, 0.038, 0.132, p.timber, cut=0.009)
        p.box(x, -0.152, h * 0.307, 0.089, 0.017, 0.026, p.hull)


def sidepiece(p, span, theme, seed):
    # Each piece hangs on an actual edge rail rather than a lifted card.
    if theme == "draper":
        q = p.moved(y=-0.21, z=2.639)
        q.box(0.0, 0.0, 0.0, span - 0.254, 0.21, 0.091, p.steel)
        for k in range(3):
            hue = (p.wine, p.indigo, p.sage)[(seed + k) % 3]
            x = (k - 1) * (span - 0.362) * 0.314
            q.box(x, 0.0, -0.617, (span - 0.342) * 0.29, 0.044, 1.167, hue)
            q.box(x, -0.012, -1.079, (span - 0.342) * 0.306, 0.054, 0.066, p.brass)
    elif theme == "conservatory":
        q = p.elevation(y=-0.199, z=2.208)
        # Plant training frame in front of the back painted panel.
        for j in range(4):
            x = (j - 1.5) * (span - 0.59) * 0.276
            q.box(x, 0.0, 0.0, 0.049, 0.883, 0.068, p.timber)
            q.beam((x, 0.203, 0.014), (x + 0.087 * (-1) ** j, 0.402, 0.014), 0.049, p.sage, n=6)
    elif theme in ("lounge", "tea"):
        q = p.moved(y=-0.22, z=2.173)
        q.box(0.0, 0.0, 0.0, span - 0.436, 0.239, 0.046, p.timber)
        for j in range(2):
            q.drum(
                (j - 0.5) * (span - 0.43) * 0.441,
                0.0,
                0.153,
                0.091,
                0.091,
                0.261,
                p.brass if j else p.hull,
                9,
            )
    else:
        q = p.elevation(y=-0.229, z=2.226)
        for j in range(3):
            x = (j - 1) * (span - 0.61) * 0.297
            h = 0.161 + 0.06 * ((seed + 2 * j) % 3)
            q.box(x, 0.0, 0.0, 0.051, h * 2.0, 0.074, p.steel)
            q.ring(x, h, 0.0, 0.093, 0.093, 0.027, 0.041, p.brass, 9)
