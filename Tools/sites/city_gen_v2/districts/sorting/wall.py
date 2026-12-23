"""Reinforce the stock 8 m frame spacing and feed the roof equipment."""

from __future__ import annotations
from . import returns

from .craft import face, plate, span, vent, flood

FRAMES = (-21.628, -16.0, -8.0, 0.0, 8.0, 16.0, 21.628)
RETURN = (-11.848, -3.932, 3.932, 11.848)


def pier(q, p, index, end=False):
    """Two splayed knees, an outside spline and a removable lower shoe."""
    waist = 0.397 if p.variant == "chill" else 0.291
    w = 0.661 if end else 0.754
    q.box(0.0, 10.187, 0.11, w * 1.693, 13.404, 0.379, q.graphite, cut=0.188)
    for side in (-1.0, 1.0):
        a = q.moved(side=side)
        face(a, [(0.079, 3.498), (w, 3.831), (waist + 0.216, 8.013), (0.093, 10.217)], 0.172, 0.348, p.casing)
        face(
            a,
            [(0.069, 9.612), (0.412, 8.41), (w + 0.016, 11.708), (w, 16.253), (0.069, 16.84)],
            0.166,
            0.325,
            p.rib,
        )
        a.box(0.207, 8.572, 0.362, 0.144, 6.262, 0.089, p.trim)
        if not end:
            # The knees carry the upper collectors past the seam in the
            # original concrete dado. Keep the area below them unobstructed.
            span(a, (0.308, 10.518), (1.876, 15.398), 0.213, 0.227, 0.353, q.graphite)
            span(a, (0.394, 10.894), (1.763, 15.144), 0.089, 0.335, 0.391, p.trim)
    q.box(0.0, 9.207, 0.341, 0.249, 11.259, 0.131, q.graphite, cut=0.057)
    q.box(0.0, 13.238, 0.404, 0.056, 2.702, 0.037, p.light)
    plate(q, 0.0, 4.498, w * 2.08, 1.723, 0.204, 0.217, 0.421, p.rib)
    plate(q, 0.0, 5.344, w * 1.938, 0.342, 0.089, 0.321, 0.439, q.tire)
    for z in (6.18, 8.737, 10.556):
        q.box(0.0, z, 0.377, 0.759, 0.218, 0.121, p.trim, cut=0.048)
        q.box(0.0, z + 0.006, 0.426, 0.423, 0.157, 0.036, q.graphite)
    # A heavier crown identifies the head of the load path.
    q.box(0.0, 15.944, 0.293, 1.406, 1.221, 0.236, p.casing, cut=0.158)
    for i in range(3):
        q.box(0.0, 15.603 + 0.251 * i, 0.421, 1.12, 0.081, 0.059, q.graphite)
    for x in (-0.537, 0.537):
        q.drum(x, 4.272, 0.425, 0.079, 0.079, 0.071, p.trim, 7)
    if index % 2:
        q.box(0.0, 4.373, 0.437, 0.591, 0.13, 0.047, q.tire, cut=0.022)
        q.box(0.0, 4.373, 0.462, 0.402, 0.037, 0.017, p.light)


def boot(q, length, p, i):
    """Bonded sill strips are entirely within the footprint of the roof.

    The bonded plates project no more than 53 mm off their structural wall.
    The hardware matches the clearances of the original freight apron.
    """
    q.box(0.0, 1.924, -0.012, length - 0.041, 2.841, 0.034, q.graphite)
    q.box(0.0, 0.691, 0.007, length - 0.017, 0.441, 0.043, q.graphite)
    q.box(0.0, 0.946, 0.006, length - 0.019, 0.063, 0.032, p.trim)
    q.box(0.0, 3.269, 0.002, length - 0.026, 0.114, 0.047, q.graphite)
    n = 4 if length > 7 else 3
    step = length / n
    for j in range(n):
        x = (j - 0.5 * (n - 1)) * step
        f = q.moved(x)
        h = 1.904 if j else 1.691
        f.box(0.0, 1.007 + 0.5 * h, 0.0, step - 0.073, h, 0.029, p.wall, cut=0.068)
        if (j + i) % 4 == 0:
            f.box(0.041, 1.841, 0.017, step - 0.419, 1.11, 0.033, q.graphite, cut=0.1)
            for k in range(5):
                f.box(0.043, 1.512 + 0.164 * k, 0.035, step - 0.61, 0.076, 0.031, q.slate)
        else:
            if length > 4.0 and j == (i * 3 + 1) % n:
                # A bonded capped service socket lives entirely within the
                # low protective skin. No hoses cross the pedestrian edge.
                r = 0.383
                a = f.moved(x=0.012, y=2.157, z=0.021)
                a.ring(0.0, 0.0, 0.012, r, r, 0.091, 0.031, p.trim, 10)
                a.drum(0.0, 0.0, 0.001, 0.303, 0.303, 0.029, f.tire, 10)
                a.drum(0.0, 0.0, 0.021, 0.221, 0.221, 0.013, p.casing, 8)
                a.box(0.0, 0.0, 0.026, 0.318, 0.098, 0.011, q.graphite)
                a.box(0.0, 0.0, 0.031, 0.112, 0.037, 0.008, p.stripe)
            f.box(0.0, 1.256, 0.019, step - 0.247, 0.098, 0.022, p.casing)
            f.box((step * 0.5 - 0.173), 2.19, 0.027, 0.051, 0.622, 0.027, q.graphite)
    # Short kick plates protect the roots of the much deeper upper piers.
    q.box(-length * 0.5 + 0.208, 2.218, 0.021, 0.361, 2.348, 0.057, q.graphite, cut=0.063)
    for h in (1.378, 2.821):
        q.box(-length * 0.5 + 0.208, h, 0.041, 0.255, 0.103, 0.022, p.trim)


def sill(q, width, p, i):
    """Stepped cladding and a cable race over the pedestrian limit."""
    q.box(0.0, 4.47, 0.067, width - 0.019, 1.968, 0.197, p.casing, cut=0.154)
    n = 5 if width > 6.4 else 3
    for j in range(n):
        x = (j - 0.5 * (n - 1)) * (width - 0.082) / n
        f = q.moved(x, 4.336, 0.145)
        f.box(
            0.0,
            0.0,
            0.021,
            (width - 0.165) / n - 0.021,
            1.491,
            0.16,
            q.graphite if j % 3 else p.wall,
            cut=0.153,
        )
        if (i + j) % 3 == 0:
            for k in range(4):
                f.box(0.0, -0.318 + 0.145 * k, 0.106, (width - 0.152) / n - 0.533, 0.057, 0.051, q.tire)
        else:
            f.box(0.0, -0.429, 0.109, (width - 0.156) / n - 0.413, 0.122, 0.036, p.trim)
    q.box(0.0, 5.25, 0.241, width - 0.019, 0.336, 0.204, q.graphite, cut=0.058)
    q.box(0.0, 5.163, 0.347, width - 0.028, 0.071, 0.048, p.trim)
    for z, r, material in ((5.652, 0.166, q.steel), (5.914, 0.116, p.stripe)):
        q.beam((-0.5 * width - 0.113, z, 0.208), (0.5 * width + 0.106, z, 0.208), r, material, n=8)
    for u in (-0.319, 0.273):
        q.box(u * width, 5.782, 0.216, 0.164, 0.558, 0.327, q.graphite)


def riser(q, w, p):
    """The return circuit bends over the outer skin into the edge rack."""
    plate(q, 0.0, 10.283, w - 0.323, 7.587, 0.394, 0.011, 0.139, q.tire)
    vent(q.moved(y=10.696, z=0.181), w - 0.653, 5.667, p, n=11)
    for side in (-1.0, 1.0):
        f = q.moved(side=side)
        for i in range(2):
            x = 1.378 + 0.73 * i
            h = 18.843 + 0.658 * i
            f.cable(
                [
                    (x, 6.314, 0.263),
                    (x, 7.078, 0.382),
                    (x, 16.439, 0.382),
                    (x, h - 0.765, 0.382),
                    (x, h - 0.344, 0.263),
                    (x, h - 0.112, -0.07),
                    (x, h, -0.519),
                    (x, h, -1.543 + 0.794 * i),
                ],
                0.259,
                p.trim if i else p.stripe,
                n=9,
            )
            f.box(x, 6.71, 0.306, 0.58, 0.729, 0.357, p.rib, cut=0.137)
            f.box(x, 6.631, 0.453, 0.327, 0.246, 0.118, p.wall, cut=0.053)
        for y in (7.584, 11.833, 14.356, 17.316):
            f.box(1.739, y, 0.301, 1.612, 0.314, 0.458, p.casing, cut=0.082)
            f.box(1.783, y, 0.533, 0.842, 0.073, 0.01, p.wall)
    plate(q, 0.0, 10.307, 1.823, 7.694, 0.221, 0.131, 0.382, p.wall)
    plate(q, 0.0, 10.772, 1.328, 4.672, 0.317, 0.356, 0.432, p.rib)
    for i in range(4):
        q.box(0.0, 9.712 + 0.621 * i, 0.417, 0.862, 0.329, 0.089, p.casing, cut=0.114)
        q.box(0.0, 9.754 + 0.621 * i, 0.468, 0.53, 0.072, 0.057, p.light)


def cool(q, w, p, index):
    count = 4 if w > 5.21 else 3
    step = (w - 0.32) / count
    for j in range(count):
        x = (j - 0.5 * (count - 1)) * step
        f = q.moved(x)
        plate(f, 0.0, 10.17, step - 0.067, 7.088, 0.413, 0.04, 0.231, p.wall, 0.081)
        f.box(0.0, 10.806, 0.23, step * 0.487, 4.139 if index % 2 else 2.744, 0.091, p.rib, cut=0.152)
        for z in (7.819, 12.586):
            f.box(0.0, z, 0.253, step * 0.632, 0.206, 0.082, q.graphite, cut=0.062)
            f.box(0.0, z + 0.013, 0.296, step * 0.301, 0.049, 0.036, p.light)
    for y in (6.626, 13.737):
        q.box(0.0, y, 0.216, w - 0.178, 0.43, 0.214, p.casing, cut=0.152)
        q.box(0.0, y, 0.316, w - 0.582, 0.111, 0.057, p.trim)
    for j in (-1.0, 1.0):
        x = (w * 0.5 - 0.8) * j
        q.beam((x, 7.20, 0.317), (x, 8.609, 0.317), 0.222, p.trim, n=9)
        for y in (7.301, 8.457):
            q.box(x, y, 0.281, 0.371, 0.201, 0.292, p.casing, cut=0.052)


def shield(q, w, p, index):
    # Pressed panels return on bevelled cheeks and lap over a dark gasket.
    for side in (-1.0, 1.0):
        f = q.moved(side=side)
        face(
            f,
            [
                (0.044, 6.496),
                (w * 0.5 - 0.092, 6.496),
                (w * 0.5 - 0.092, 11.945),
                (w * 0.5 - 1.109, 13.473),
                (0.044, 13.473),
            ],
            0.049,
            0.152,
            p.wall,
        )
        span(f, (w * 0.5 - 0.327, 11.698), (w * 0.5 - 1.458, 13.419), 0.259, 0.126, 0.204, p.trim)
        f.box(w * 0.5 - 0.36, 9.22, 0.162, 0.356, 4.87, 0.08, p.casing, cut=0.102)
        f.box(0.183, 10.113, 0.188, 0.108, 6.323, 0.173, p.trim, cut=0.035)
        for h in (7.163, 10.957, 12.631):
            f.box(0.234, h, 0.224, 0.331, 0.147, 0.159, q.steel)
    if index % 3 == 1:
        vent(q.moved(y=9.387, z=0.245), w - 1.473, 3.667, p, n=9)
    else:
        for side in (-1.0, 1.0):
            c = (w - 0.92) * 0.25
            f = q.moved(c * side, 7.948, 0.189)
            f.box(0.0, 0.0, 0.063, 2.0 * c - 0.562, 1.19, 0.207, q.graphite, cut=0.166)
            for i in (-1, 0, 1):
                f.box(0.0, i * 0.259, 0.161, 2.0 * c - 0.899, 0.116, 0.068, p.casing)
            for j in range(4):
                f.box(0.0, 1.173 + j * 0.826, 0.016, 2.0 * c - 0.468, 0.073, 0.081, p.rib)
    span(q, (-w * 0.5 + 0.075, 6.465), (w * 0.5 - 0.075, 6.465), 0.194, 0.071, 0.224, p.rib)


def brace(q, w, p, index):
    plate(q, 0.0, 10.224, w - 0.257, 7.199, 0.389, 0.0, 0.106, p.casing)
    for j in range(9):
        q.box(0.0, 6.941 + 0.78 * j, 0.106, w - 0.651, 0.19, 0.074, q.graphite)
    if index in (0, 2, 5):
        # Alternating ventilated machinery bays carry the runway motor lines.
        vent(q.moved(y=11.133, z=0.141), w - 1.737, 4.367, p, n=7)
        q.box(0.0, 7.535, 0.181, w - 1.284, 1.61, 0.311, q.graphite, cut=0.184)
        for j in range(3):
            q.box(0.0, 7.174 + 0.357 * j, 0.339, w - 1.786, 0.138, 0.109, p.trim)
        for side in (-1.0, 1.0):
            x = side * (w * 0.5 - 0.616)
            q.box(x, 10.134, 0.203, 0.537, 6.778, 0.353, p.trim, cut=0.153)
            q.box(x, 10.124, 0.334, 0.263, 6.067, 0.139, q.graphite)
            q.box(x, 8.99, 0.392, 0.651, 0.294, 0.118, p.rib)
        return
    # Transfer chevrons flank the ventilated bays.
    s = 1 if index % 2 else -1
    for side in (-1.0, 1.0):
        a = (side * (w * 0.5 - 0.216), 10.224 - 3.481 * s)
        b = (side * 0.257, 10.224 + 3.367 * s)
        span(q, a, b, 0.446, 0.115, 0.331, p.rib, 0.072)
        span(q, a, b, 0.131, 0.29, 0.353, q.graphite)
        q.box(a[0], a[1], 0.217, 0.649, 0.671, 0.333, q.graphite, cut=0.114)
    plate(q, 0.0, 10.224 + 3.366 * s, 1.487, 0.784, 0.136, 0.098, 0.371, p.rib)
    door = q.moved(y=10.224 - 2.389 * s, z=0.141)
    vent(door, min(2.916, w * 0.567), 1.769, p, n=5)
    q.box(0.0, 10.239 + 3.365 * s, 0.369, 0.873, 0.089, 0.047, q.tire)


def side(q, p, frames, back=False, gaps=()):
    style = {"vault": shield, "gantry": brace, "chill": cool}[p.variant]
    for i, x in enumerate(frames):
        if any(a <= x+.65 and x-.65 <= b for a,b in gaps):
            continue
        pier(q.moved(x), p, i, end=i in (0, len(frames) - 1))
    for i, (a, b) in enumerate(zip(frames, frames[1:])):
        if any(lo <= b and a <= hi for lo,hi in gaps):
            continue
        x = (a + b) * 0.5
        length = b - a
        f = q.moved(x)
        if not (back and abs(x) < 1.0):
            boot(f, length, p, i)
        f.box(0.0, 10.614, 0.008, length - 0.017, 10.143, 0.112, q.graphite, cut=0.097)
        sill(f, length - 1.327, p, i)
        if not back and i in (1, 4) and p.variant == "chill":
            riser(f, length - 1.249, p)
        else:
            style(f, length - 1.249, p, i + bool(back))
        f.box(0.0, 14.839, 0.193, length - 0.724, 1.59, 0.17, q.tire, cut=0.137)
        for j in range(4):
            f.box(0.0, 14.263 + 0.33 * j, 0.272, length - 1.283, 0.158, 0.119, p.casing)
        if not back and i in (1, 4):
            flood(f.moved(y=4.261, z=0.209), p)
        # The collector meets each column under a turned-over eave.
        f.box(0.0, 16.43, 0.193, length - 1.146, 0.82, 0.293, p.rib, cut=0.104)
        f.box(0.0, 16.744, 0.337, length - 1.242, 0.189, 0.107, p.trim)


def build(m, p, *, omit_corners=(), openings=()):
    for s in (-1.0, 1.0):
        side(m.moved(s * 13.0, yaw=s * 90.0).elevation(), p, FRAMES,
             gaps=tuple((lo,hi) for d,lo,hi in openings if d == s))
    side(m.moved(y=-23.0).elevation(), p, RETURN, True)
    returns.build(m, p, omit_corners=omit_corners)
