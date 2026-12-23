"""Three load paths above the river, plus a low span under the rail transfer."""

from __future__ import annotations

from math import cos, pi, sin, tau

from ...waterfront_mesh import rect
from .quay import splice


def bearing(p, x, y, w):
    p.box(x, y, -1.42, w, 2 * y + 0.30, 1.98, p.slate, True, cut=0.47)
    p.box(x, y, -2.45, w + 0.48, 2 * y + 0.48, 0.337, p.steel, True, cut=0.57)
    p.box(x, y, -2.78, w - 0.48, 2 * y, 0.47, p.tire, True, cut=0.34)
    p.box(x, y, -0.31, w - 0.19, 2 * y, 0.52, p.graphite, True, cut=0.36)
    for sign in (-1.0, 1.0):
        p.box(x + sign * (w * 0.5 - 0.45), 2 * y + 0.103, -1.18, 0.474, 0.28, 1.62, p.armour, cut=0.098)
        p.box(x + sign * (w * 0.5 - 0.45), 2 * y + 0.254, -1.157, 0.091, 0.053, 1.21, p.honey)


def wire(p, a, b, w, ink, slack=0.0):
    if slack:
        points = []
        for i in range(13):
            t = i / 12.0
            x, y, z = [k + (l - k) * t for k, l in zip(a, b)]
            points.append((x, y, z - slack * 4.0 * t * (1.0 - t)))
        p.cable(points, w, ink)
    else:
        p.beam(a, b, w, ink, n=8)
    for start, end in ((a, b), (b, a)):
        splice(p, start, end, 3.24 * w, p.bronze)


def split_mast(q, base, step):
    """Paired tapered blades, cut back to expose the inner tension member."""
    bearing(q, base, 1.82, 6.32)
    for sign in (-1.0, 1.0):
        course = [
            (0.0, 1.98, 1.38),
            (0.08, 2.57, 1.37),
            (0.32, 2.235, 1.164),
            (0.64, 1.79, 1.133),
            (0.925, 1.227, 0.91),
            (0.98, 0.926, 0.72),
            (1.0, 0.567, 0.561),
        ]

        def peak(t):
            bow = 2.02 * sin(pi * t) ** 1.25
            return (
                base + step * t**1.17 + sign * (1.29 - 0.81 * t + bow),
                2.071 - 0.573 * t,
                -0.137 + 56.0 * t,
            )

        shell, groove, strip = [], [], []
        for t, w, d in course:
            x, y, z = peak(t)
            shell.append(rect(x, y, z, w, 2 * d, d * 0.372, 2))
            groove.append(rect(x + sign * w * 0.136, y - d, z, w * 0.389, 0.167, 0.073))
            strip.append(rect(x + sign * w * 0.136, y - d - 0.083, z, 0.082, 0.074, 0.019))
        q.loft(shell, q.hull, True)
        q.loft(groove, q.cobalt)
        q.loft(strip, q.white)
        for (t, w, d), (u, b, r) in zip(course, course[1:]):
            a0, y0, z0 = peak(t)
            a1, y1, z1 = peak(u)
            q.beam((a0, y0 + d, z0), (a1, y1 + r, z1), 0.307, q.trim)
        q.box(*peak(0.047), 2.625, 2.881, 0.646, q.slate, True, cut=0.32)
        q.drum(*peak(1.0), 0.29, 0.29, 0.718, q.tire)
        x, y, z = peak(1.0)
        q.drum(x, y, z + 0.465, 0.228, 0.228, 0.196, q.beacon)
        n = 9 if sign < 0 else 13
        for i in range(n):
            t = 0.615 + 0.345 * i / (n - 1)
            a = peak(t)
            b = (base + sign * (19.0 + (i / (n - 1)) * (step * (4.08 if sign < 0 else 7.69))), 1.468, 0.634)
            q.box(b[0], 0.793, -0.288, 1.689, 1.916, 1.48, q.cobalt, True, cut=0.198)
            q.box(b[0], 1.241, 0.438, 1.292, 1.423, 0.337, q.armour, True, cut=0.112)
            q.drum(*b, 0.393, 0.393, 0.556, q.graphite, 12)
            wire(q, a, b, 0.147, q.steel, 0.09 + 0.32 * i / n)
    for t in (0.16, 0.245, 0.349, 0.487, 0.625, 0.764):
        x = base + step * t**1.17
        z = -0.137 + 56 * t
        y = 2.071 - 0.573 * t
        radius = 1.435 + 2.0 * sin(pi * t) ** 1.25 - 0.726 * t
        q.box(x, y, z, 2.0 * radius, 0.644, 0.387, q.graphite, True, cut=0.18)
        q.box(x, y - 0.336, z, 1.61 * radius, 0.071, 0.119, q.arc)
    # Below the deck a steel collector ties the shoes into the original caisson.
    for side in (-1.0, 1.0):
        q.beam(
            (base + 2.3 * side, 3.02, -1.21), (base + 7.61 * side, 0.22, -2.739), 0.601, q.steel, solid=True
        )


def portal(river, p, e, arms):
    """Land each end of an upper tie on the actual bank elevation."""
    a, b = arms
    x = e
    m = river.length * 0.5
    y0, y1 = river.right.extent(x), river.left.extent(x)
    for z, w, material in a:
        c = (x - m, -y0 - b, river.right.height(x) + z)
        d = (x - m, y1 + b, river.left.height(x) + z)
        p.beam(c, d, w, material, depth=w * 0.66, solid=w > 0.4)


def fan(river, model, left, right):
    x, y = river.common
    reach = y - x
    base, step = x + reach * 0.373, reach * 0.064
    for q in (left, right):
        split_mast(q, base, step)
    for t in (0.245, 0.349):
        deck = -0.137 + 56 * t
        portal(
            river,
            model,
            base + step * t**1.17,
            ([(deck, 1.11, model.slate), (deck - 0.399, 0.11, model.white)], 2.071 - 0.573 * t),
        )
    for hand in (-1.0, 1.0):
        side = hand > 0

        def shoe(t):
            x = base + step * t**1.17
            s = river.left if side else river.right
            return (
                x - river.length * 0.5,
                hand * (s.extent(x) + 2.071 - 0.573 * t),
                s.height(x) - 0.137 + 56 * t,
            )

        a, b = shoe(0.245), shoe(0.349)
        centre = ((a[0] + b[0]) * 0.5, 0.0, (a[2] + b[2]) * 0.5)
        model.beam(a, centre, 0.405, model.steel, solid=True)
        model.beam(b, centre, 0.405, model.steel, solid=True)


def bow(x0, x1, t):
    sweep = sin(pi * t)
    return (x0 + t * (x1 - x0), 1.217 + 0.846 * sweep, 0.518 + 26.75 * sweep**0.84)


def arch(river, model, left, right):
    x0, x1 = river.common
    x0 += 2.6
    x1 -= 2.6
    for p in (left, right):
        for x in (x0, x1):
            bearing(p, x, 1.297, 4.615)
            p.box(x, 1.387, 0.186, 3.11, 2.317, 1.466, p.steel, True, cut=0.43)
            p.box(x, 1.471, 0.72, 2.712, 2.114, 0.47, p.cobalt, True, cut=0.35)
        # The springs thicken at the ends. Rectangular sections stay
        # vertical on the two faces so the inlaid caps follow each bend.
        for y, z, w, h, k, hit in (
            (0.0, 0.0, 1.03, 1.185, p.cobalt, True),
            (0.0, -0.746, 1.206, 0.299, p.steel, True),
            (0.0, 0.678, 1.281, 0.282, p.hull, True),
            (-0.543, 0.026, 0.123, 0.136, p.honey, False),
            (0.544, 0.312, 0.143, 0.128, p.white, False),
        ):
            sections = []
            for i in range(49):
                t = i / 48.0
                u, v, c = bow(x0, x1, t)
                thick = 1.0 + 1.03 * abs(2.0 * t - 1.0) ** 3
                sections.append([(u, v + j, c + b * thick) for j, b, _ in rect(y, z, 0.0, w, h, 0.056)])
            p.loft(sections, k, hit)
        for i in range(1, 20):
            x, y, z = bow(x0, x1, i / 20.0)
            p.box(x, 0.733, -0.209, 1.021, 1.671, 1.253, p.steel, True, cut=0.159)
            p.box(x, 1.078, 0.372, 0.76, 0.886, 0.173, p.graphite, True, cut=0.087)
            for k in (-1, 1):
                t = (i + 0.78 * k) / 20.0
                a = bow(x0, x1, t)
                b = (x, 1.031 + 0.168 * k, 0.405)
                wire(p, (a[0], a[1] + 0.168 * k, a[2]), b, 0.112, p.graphite)
    for t in (0.258, 0.35, 0.50, 0.65, 0.742):
        x, y, z = bow(x0, x1, t)
        portal(river, model, x, ([(z, 0.433, model.steel), (z + 0.333, 0.169, model.cobalt)], y))
        side = 1.0 if t < 0.5 else -1.0
        for sign, s in ((1.0, river.left), (-1.0, river.right)):
            z0 = z + s.height(x)
            joint = (x - river.length * 0.5, sign * (s.extent(x) + y), z0)
            model.beam(
                joint, (x - river.length * 0.5, sign * 7.0, z0 + 0.27), 0.698, model.hull, solid=True
            )
            if t != 0.50:
                x2, y2, z2 = bow(x0, x1, t + side * 0.061)
                model.beam(
                    joint,
                    (x2 - river.length * 0.5, sign * (s.extent(x2) + y2), s.height(x2) + z2),
                    0.512,
                    model.graphite,
                    solid=True,
                )


def trellis(q, lo, hi, high):
    """Folded lattice outside the deck. Low version clears the elevated line."""
    bays = max(3, round((hi - lo) / 8.0))
    dz = 3.216 if high else 1.546
    for i in range(bays + 1):
        x = lo + (hi - lo) * i / bays
        z = dz * (0.68 + 0.32 * sin(pi * i / bays))
        q.box(x, 0.408, -1.283, 1.125, 1.128, 1.726, q.graphite, True, cut=0.195)
        q.box(x, 0.802, -0.596, 0.858, 0.812, 0.519, q.steel, True, cut=0.086)
        if i:
            k = q.orange if not high else q.hull
            last, top = previous
            q.beam((last, 0.856, -0.53), (x, 0.856, z), 0.302, q.cobalt, solid=True)
            q.beam((last, 0.788, top), (x, 0.788, -0.53), 0.414, k, solid=True)
            q.beam((last, 0.788, top), (x, 0.788, z), 0.331, q.steel, solid=True)
            q.beam((last, 0.572, top), (x, 0.572, z), 0.056, q.arc if high else q.honey)
        previous = x, z
        q.box(x, 0.79, z, 0.475, 0.532, 0.363, q.slate, True, cut=0.069)
        q.box(x, 0.506, z, 0.247, 0.093, 0.162, q.warm)
        q.beam((x, 0.79, -1.045), (x, 0.79, z), 0.214, q.trim, solid=True)
