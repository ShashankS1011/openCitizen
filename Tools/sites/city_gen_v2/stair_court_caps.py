"""Surveyed roof sections. All heights are relative to a solid terrace."""

from __future__ import annotations

import math
from math import sin, cos, radians, sqrt

from .courtcity.fabric import pair, deck, panel, bend, rack, turn
from .harbour.metal import plate
from .stair_court_rig import IRON, GRATE, TILE, STONE, duct, ferrule, cooler
from .waterfront_mesh import oval
from .windward.panes import window


def platework(q, w, d, bath):
    """Riveted curb and a few full-length maintenance treads."""
    skin = TILE if bath else IRON
    trim = q.brass if bath else q.steel
    for a in pair(q):
        a.box(0.0, d * 0.5, 0.008, w, 0.166, 0.132, skin, True)
        a.box(0.0, d * 0.5, 0.069, w - 0.017, 0.139, 0.057, trim)
        a.box(w * 0.5, 0.0, 0.029, 0.143, d + 0.204, 0.171, skin, True)
    n = round(w / 1.726)
    for i in range(n):
        a = q.moved(x=(w - 0.238) * (i + 0.5 - 0.5 * n) / n)
        a.box(
            0.0, 0.0, 0.004, (w - 0.238) / n - 0.041, d - 0.267, 0.031, q.blue if bath else GRATE, cut=0.101
        )


def hot_stack(q, h, r, skin):
    """A weathered precipitator, neck collar and deep fluted chimney cap."""
    profile = [
        (-0.031, 0.817),
        (0.186, 0.906),
        (0.357, 0.981),
        (0.46, 0.996),
        (h - 0.719, 1.0),
        (h - 0.439, 0.784),
        (h - 0.161, 0.766),
    ]
    q.loft([oval(0.0, 0.0, z, u * r, u * r, 16) for z, u in profile], skin)
    q.drum(0.0, 0.0, h * 0.5 - 0.119, r * 0.988, r * 0.988, h - 0.176, -1, 12, True)
    for z in (0.244, h - 0.844):
        q.drum(0.0, 0.0, z, r + 0.033, r + 0.033, 0.182, q.graphite, 16)
        q.ring(0.0, 0.0, z + 0.013, r + 0.061, r + 0.061, 0.077, 0.071, q.steel, 16)
    q.drum(0.0, 0.0, h - 0.208, 0.917 * r, 0.917 * r, 0.218, q.armour, 16, True)
    q.drum(0.0, 0.0, h - 0.084, 0.714 * r, 0.714 * r, 0.069, q.black, 15)
    q.ring(0.0, 0.0, h - 0.08, 0.808 * r, 0.808 * r, 0.099, 0.16, q.steel, 16, True)
    for i in range(7):
        u = (i - 3) * 0.182 * r
        q.box(u, 0.0, h - 0.047, 0.069, 2.0 * sqrt((r * 0.742) ** 2 - u * u), 0.051, q.graphite)
    for i in range(8):
        a = q.moved(x=0.0, yaw=i * 45.0)
        a.box(r - 0.021, 0.0, h * 0.5 - 0.191, 0.1, 0.083, h - 0.91, q.armour)
        if i % 4 == 1:
            a.box(r - 0.013, 0.0, h * 0.402, 0.193, 0.311, 0.87, q.graphite, cut=0.049)
            a.box(r + 0.062, 0.0, h * 0.419, 0.071, 0.206, 0.677, q.oxide)
            a.box(r + 0.106, 0.0, h * 0.419, 0.027, 0.126, 0.239, q.lit)


def feed(q, span, h):
    """Two bends link adjacent pressure columns at shoulder height."""
    for j in (0, 1):
        a = q.moved(y=0.173 * j)
        pts = (
            (-span, -0.131, 0.363),
            (-span, -0.131, h - 0.217),
            (-span + 0.221, -0.131, h),
            (span - 0.221, -0.131, h),
            (span, -0.131, h - 0.217),
            (span, -0.131, 0.364),
        )
        duct(a, pts, 0.076 if j else 0.096, q.oxide if j else q.steel)
        for k in range(3):
            a.box((k - 1) * 0.472 * span, -0.131, h, 0.114, 0.219, 0.213, q.graphite, cut=0.027)


def slatted(q, w, h):
    """An asymmetric monitor on the control room roof.

    The stepped glass opens high on the west elevation and drops toward
    the fan yard. The projecting steel crest fixes the published apex.
    """
    g = q.section(x=-w * 0.5)
    outline = [
        (-0.912, -0.03),
        (0.849, -0.03),
        (0.849, 0.381),
        (-0.119, h - 0.422),
        (-0.779, h - 0.329),
        (-0.912, h - 0.559),
    ]
    plate(g, outline, 0.0, w, q.graphite, True)
    a = q.moved(y=-0.916)
    for j in range(3):
        x = (j - 1) * w * 0.314
        b = a.moved(x=x)
        panel(b, 0.0, 0.0, 0.5 * h - 0.271, w * 0.308, h - 0.703, 0.102, q.armour, 0.111)
        window(b, 0.0, -0.067, 0.5 * h - 0.235, w * 0.289 - 0.179, h - 1.038, (7 + j * 3) % 16, 2)
        b.box(0.0, -0.083, 0.577 * h, w * 0.289, 0.117, 0.069, q.steel)
        b.box(0.0, -0.074, 0.283, w * 0.303, 0.19, 0.126, q.weathered)
    for i in range(6):
        x = (i - 2.5) * (w - 0.076) * 0.2
        b = q.moved(x=x)
        b.beam((0.0, 0.867, 0.36), (0.0, -0.147, h - 0.381), 0.137, q.steel, 0.192)
        b.beam((0.0, -0.12, h - 0.358), (0.0, -0.832, h - 0.269), 0.146, q.oxide, 0.141)
    for i in range(6):
        t = (i + 0.5) / 6
        q.box(0.0, 0.899 - 0.978 * t, 0.393 + (h - 0.803) * t, w, 0.183, 0.113, q.oxide)
    deck(q, 0.0, -0.491, h - 0.39, w + 0.14, 1.156, 0.209, q.armour, 0.121, 0.047, solid=True)
    q.box(0.0, -0.911, h - 0.257, w - 0.297, 0.276, 0.178, q.steel)
    q.box(0.0, -0.891, h - 0.112, w - 0.641, 0.286, 0.224, q.graphite, True, cut=0.064)
    q.box(0.0, -1.023, h - 0.106, w - 0.961, 0.057, 0.063, q.lit)


def northlight(q, w, seed):
    """Saw-tooth clerestories with actual folded backs, not slanted decals."""
    pitch = w / 3.0
    for j in range(3):
        h = 1.083 + (0.35 if j == (seed % 3) else 0.0)
        a = q.moved(x=pitch * (j - 1))
        x = pitch * 0.47
        profile = [(-x, -0.01), (x, -0.01), (x, 0.303), (-x + 0.223, h), (-x, h)]
        plate(a.elevation(), profile, -0.913, 0.913, a.armour, True)
        # Glazed end and a pair of braces over the sloping back.
        for s in (-1.0, 1.0):
            front = a.moved(y=s * 0.909)
            front.beam((-x, 0.0, 0.163), (0.0, 0.0, 0.441), 0.086, q.steel)
        side = a.moved(x=-x, yaw=-90.0)
        window(side, 0.0, -0.021, 0.516, 1.502, 0.761, (j + seed) % 16, 1)
        for k in (-1, 1):
            b = a.moved(y=0.762 * k)
            b.beam((-x + 0.107, 0.0, h - 0.051), (x, 0.0, 0.292), 0.101, q.oxide, 0.122)
            b.box(-x, 0.0, 0.486, 0.141, 0.099, 0.986, q.graphite)
        a.box(-x + 0.071, 0.0, h - 0.051, 0.426, 2.037, 0.193, q.graphite)
        a.box(-x + 0.06, 0.0, h + 0.046, 0.442, 2.074, 0.049, q.steel)
        for i in range(4):
            t = (i + 0.5) * 0.25
            a.box(-x + 0.217 + (2 * x - 0.217) * t, 0.0, h - (h - 0.311) * t, 0.19, 1.478, 0.131, q.steel)


def radiator(q, w):
    a = q.moved(y=0.04)
    deck(a, 0.0, 0.0, -0.017, w, 1.771, 0.181, q.armour, 0.143, 0.032, solid=True)
    a.box(0.0, 0.0, 0.907, w - 0.248, 1.401, 1.593, IRON, True, cut=0.192)
    deck(a, 0.0, 0.0, 1.546, w - 0.091, 1.669, 0.168, q.steel, 0.117, 0.031, solid=True)
    for j in range(3):
        t = a.moved(x=(j - 1) * w * 0.294)
        cooler(t.moved(y=-0.737, z=0.907), 0.618, q.steel)
        rack(t.moved(y=0.731, z=0.907, yaw=180.0), w * 0.259, 1.137, 7, depth=0.141)
        t.box(0.0, 0.0, 1.704, w * 0.237, 1.251, 0.081, GRATE, cut=0.061)
        for k in range(5):
            t.box(0.0, (k - 2) * 0.221, 1.737, w * 0.218, 0.117, 0.059, q.armour)
    for a in pair(q, x=0.45 * w):
        a.box(0.0, 0.0, 0.95, 0.208, 1.691, 1.859, q.oxide, True, cut=0.047)
        a.box(0.0, 0.0, 1.911, 0.247, 1.716, 0.133, q.graphite)
        a.box(0.0, -0.151, 1.979, 0.122, 1.238, 0.054, q.white)


def drumline(q, w):
    """Horizontal recovery tank on two substantial saddles."""
    h = 1.29
    r = 0.832
    for a in pair(q, x=0.326 * w):
        a.box(0.0, 0.0, 0.393, 0.594, 1.497, 0.821, q.graphite, True, cut=0.084)
        a.box(0.0, 0.0, 0.169, 0.741, 1.782, 0.277, q.steel, cut=0.071)
        for j in (-1, 1):
            a.box(0.0, 0.723 * j, 0.501, 0.32, 0.166, 0.414, q.oxide)
    a = q.section(z=h)
    a.drum(0.0, 0.0, 0.0, r, r, w, q.oxide, 18)
    a.drum(0.0, 0.0, 0.0, r, r, w + 0.131, -1, 12, True)
    for b in pair(q, x=0.5 * w, z=h):
        s = b.section()
        s.drum(0.0, 0.0, 0.0, r + 0.041, r + 0.041, 0.117, q.armour, 18)
        s.drum(0.0, 0.0, 0.091, r - 0.082, r - 0.082, 0.089, q.steel, 18)
        ferrule(s.moved(z=0.109), 0.361, q.graphite)
    for x in (-0.362 * w, -0.261 * w, 0.267 * w, 0.353 * w):
        a.ring(0.0, 0.0, x, r + 0.091, r + 0.091, 0.111, 0.113, q.graphite, 18)
        a.ring(0.0, 0.0, x, r + 0.108, r + 0.108, 0.068, 0.062, q.steel, 18)
    feed(q.moved(z=1.573), w * 0.337, 0.87)
    for j in range(3):
        q.box(0.0, -r - 0.043, h + (j - 1) * 0.173, w - 0.297, 0.227, 0.082, q.steel if j != 1 else q.orange)


def works(q, c, b, side):
    if b.form == "fan":
        if side > 0:
            hot_stack(q.moved(x=-0.97), 4.121, 0.813, q.oxide)
            hot_stack(q.moved(x=1.024), 3.012, 0.727, q.weathered)
            feed(q, 0.637, 2.669)
        else:
            hot_stack(q.moved(x=-0.783), 1.651, 0.739, q.weathered)
            q.box(0.91, 0.0, 0.439, 1.35, 1.517, 0.936, q.oxide, True, cut=0.111)
            rack(turn(q, 0.91, 0.0, 0.886, -90.0), 1.208, 1.143, 7, depth=0.117)
    elif b.form == "slant":
        if side > 0:
            slatted(q, b.width - 0.273, c.height - b.roof)
        else:
            drumline(q, b.width - 0.928)
    elif side > 0:
        northlight(q, b.width - 0.176, b.salt)
    else:
        radiator(q, b.width - 0.284)


def build(p, c, b, side):
    q = p.moved(b.x, (b.street + 4.247) * 0.5, b.roof)
    platework(q, b.width - 0.138, 4.247 - b.street, c.bath)
    if c.bath:
        thermal(q, c, b, side)
    else:
        works(q, c, b, side)


def dome(q, r, h, bath=True):
    """A ribbed collar, glazed belt and a folded finial."""

    def section(t, s):
        return oval(0.0, 0.0, t * h, r * s, r * s, 20)

    shape = (
        (-0.012, 0.97),
        (0.167, 0.94),
        (0.236, 0.927),
        (0.287, 0.966),
        (0.467, 0.953),
        (0.616, 0.871),
        (0.758, 0.711),
        (0.833, 0.517),
        (0.887, 0.271),
    )
    q.loft([section(*row) for row in shape], q.blue if bath else TILE, True)
    q.ring(0.0, 0.0, 0.227 * h, r + 0.017, r + 0.017, 0.146, 0.109, q.timber, 20)
    q.ring(0.0, 0.0, 0.27 * h, r - 0.013, r - 0.013, 0.114, 0.046, q.brass, 20)
    for k in range(10):
        a = q.moved(yaw=k * 36.0)
        pts = [(r * s, 0.0, h * t) for t, s in shape[2:]]
        bend(a, pts, 0.06, 0.07, q.brass, along=(0.0, 1.0, 0.0))
        a.box(0.934 * r, 0.0, 0.123 * h, 0.043, 0.33 * r, 0.094 * h, q.lit if k % 2 else q.brass)
    q.drum(0.0, 0.0, 0.844 * h, r * 0.372, r * 0.372, 0.132 * h, q.brass, 12)
    q.drum(0.0, 0.0, 0.925 * h, r * 0.161, r * 0.161, 0.15 * h, q.timber, 12, True)
    q.ring(0.0, 0.0, 0.944 * h, r * 0.193, r * 0.193, 0.041, 0.034, q.brass, 12)


def clerestory(q, w, seed):
    """Vault in eight panels between two dry ridges."""
    a = q.moved(y=-0.039)
    r = 0.984
    h = 1.174
    n = 8
    arc = [(r * cos(radians(180.0 * j / n)), 0.243 + h * sin(radians(180.0 * j / n))) for j in range(n + 1)]
    path = [(-r, -0.017), (r, -0.017), *arc]
    plate(a.section(), path, -0.5 * w, 0.5 * w, TILE, True)
    for i in range(5):
        x = -0.5 * w + (i + 0.5) * w * 0.2
        for j in range(8):
            low, high = arc[j], arc[j + 1]
            y = (low[0] + high[0]) * 0.5
            z = (low[1] + high[1]) * 0.5
            angle = math.degrees(math.atan2(high[1] - low[1], high[0] - low[0]))
            b = turn(a, x, y, z, angle)
            b.box(
                0.0,
                0.0,
                -0.021,
                w * 0.2 - 0.053,
                math.dist(low, high) - 0.012,
                0.063,
                q.blue if (i + j + seed) % 5 else q.timber,
                cut=0.024,
            )
    for j in range(6):
        b = a.moved(x=(j - 2.5) * w * 0.2)
        bend(b, [(0.0, y, z) for y, z in arc], 0.067, 0.114, q.brass, along=(1.0, 0.0, 0.0))
        for sign in (-1, 1):
            b.box(0.0, sign * 0.988, 0.171, 0.109, 0.161, 0.374, q.timber)
    for sign in (-1, 1):
        b = a.moved(x=sign * 0.5 * w, yaw=90.0 * sign)
        fan = b.elevation(z=0.59)
        fan.drum(0.0, 0.0, 0.0, 0.467, 0.469, 0.13, q.timber, 15)
        fan.ring(0.0, 0.0, 0.06, 0.421, 0.418, 0.048, 0.096, q.brass, 15)
        for j in range(6):
            t = fan.moved(yaw=j * 60.0)
            t.drum(0.0, 0.213, 0.068, 0.057, 0.142, 0.072, q.blue if j % 2 else STONE, 8)
        fan.drum(0.0, 0.0, 0.094, 0.094, 0.094, 0.061, q.brass, 9)
    a.box(0.0, 0.0, 1.428, w + 0.231, 0.171, 0.169, q.timber)
    a.box(0.0, 0.0, 1.519, w + 0.341, 0.133, 0.068, q.brass)


def fanlight(q, w, h, mat):
    """Raised cap with folded eaves and brass fascia over a row of windows."""
    d = 1.573
    q.box(0.0, 0.0, h * 0.339, w - 0.291, d, 0.697 * h, q.timber, True, cut=0.147)
    for sign in (-1, 1):
        a = q.moved(y=d * 0.5 * sign, yaw=180.0 if sign > 0 else 0.0)
        stride = (w - 0.481) / 3.0
        for k in range(3):
            b = a.moved(x=(k - 1) * stride)
            window(b, 0.0, -0.032, 0.349 * h, stride - 0.143, h * 0.407, 9 + k, 3)
            b.box(0.0, -0.048, h * 0.116, stride + 0.041, 0.171, 0.134, q.brass)
            for c in pair(b, x=0.461 * stride):
                c.box(0.0, -0.039, h * 0.336, 0.062, 0.081, h * 0.513, q.brass)
    endspan = 1.053
    hh = h * 0.568
    section = [
        (-endspan, hh - 0.076),
        (endspan, hh - 0.076),
        (0.937, hh + 0.146),
        (0.064, h - 0.118),
        (-0.064, h - 0.118),
        (-0.937, hh + 0.146),
    ]
    plate(q.section(), section, -0.5 * w, 0.5 * w, mat, True)
    for j in range(7):
        x = w * (j - 3) * 0.166
        bend(
            q, [(x, y, z) for y, z in section[1:] + section[:1]], 0.066, 0.067, q.brass, along=(1.0, 0.0, 0.0)
        )
    for sign in (-1, 1):
        q.box(0.0, sign * endspan, hh - 0.108, w + 0.183, 0.137, 0.15, q.timber)
        q.box(0.0, sign * endspan, hh - 0.071, w + 0.241, 0.146, 0.048, q.brass)
    q.box(0.0, 0.0, h - 0.081, w + 0.118, 0.226, 0.162, q.timber, True, cut=0.049)
    q.box(0.0, 0.0, h - 0.066, w + 0.239, 0.257, 0.047, q.brass)


def thermal(q, c, b, side):
    if b.form == "bay":
        if side > 0:
            fanlight(q, b.width - 0.421, c.height - b.roof, q.blue)
        else:
            dome(q.moved(x=0.971), 0.917, c.height - b.roof)
            dome(q.moved(x=-1.176), 0.737, 1.328, False)
    elif b.form == "gallery":
        clerestory(q, b.width - 0.231, b.salt)
    else:
        # Ceramics shelter a low bank of service pipes. A fluted end
        # cap and two maintenance covers show the hot and cold paths.
        a = q.moved(x=0.411 * side)
        w = b.width - 1.322
        deck(a, 0.0, 0.0, -0.016, w, 1.619, 0.226, q.timber, 0.121, 0.033, solid=True)
        for k in range(3):
            x = (k - 1) * w * 0.301
            q0 = a.moved(x=x)
            q0.box(0.0, 0.0, 0.312, w * 0.281, 1.303, 0.228, STONE, True, cut=0.167)
            q0.drum(0.0, 0.0, 0.481, 0.41, 0.41, 0.128, q.brass, 14, True)
            q0.drum(0.0, 0.0, 0.538, 0.368, 0.368, 0.057, TILE, 14)
            for j in range(4):
                q0.box(0.0, (j - 1.5) * 0.138, 0.555, 0.628, 0.081, 0.081, q.timber)
        hot_stack(q.moved(x=(-0.5 * b.width + 0.566) * side), 1.779, 0.343, q.blue)
        for s in (-1, 1):
            a.box(0.0, s * 0.798, 0.29, w + 0.067, 0.126, 0.237, q.brass)
