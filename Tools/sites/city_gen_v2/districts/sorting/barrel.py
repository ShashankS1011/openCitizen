"""Vaulted thermal canopy centred on the five existing roof trusses."""

from __future__ import annotations
from math import sin, cos, hypot, pi
from .craft import plate, face, fan, vent, span
from .wall import FRAMES


def at(a, y, h=0.0):
    """Elliptical section and a true normal offset, including the springing."""
    s, c = sin(a), cos(a)
    r = h / hypot(5.316 * s, 12.931 * c)
    return (12.931 * s + 5.316 * s * r, y, 16.773 + 5.316 * c + 12.931 * c * r)


def plank(q, start, end, y, w, h, d, slot, count=4):
    sections = []
    for i in range(count + 1):
        a = start + (end - start) * i / count
        sections.append(
            [
                at(a, y + dy, h + offset)
                for dy, offset in ((-w * 0.5, -d), (w * 0.5, -d), (w * 0.5, 0.0), (-w * 0.5, 0.0))
            ]
        )
    q.loft(sections, slot)


def arch(q, p, y, unit):
    n = 36
    rings = []
    for i in range(n + 1):
        a = pi * (i / n - 0.5)
        rings.append(
            [
                at(a, y + dy, h)
                for dy, h in (
                    (-0.469, -0.234),
                    (0.469, -0.234),
                    (0.469, 0.271),
                    (0.327, 0.487),
                    (0.228, 0.487),
                    (0.167, 0.418),
                    (-0.167, 0.418),
                    (-0.228, 0.487),
                    (-0.327, 0.487),
                    (-0.469, 0.271),
                )
            ]
        )
    # The rib folds back into a groove. Its end caps must be split at
    # those folds so all four quadrilaterals on each end face outwards.
    for patch in ((0, 1, 2, 9), (9, 2, 5, 6), (2, 3, 4, 5), (6, 7, 8, 9)):
        q.face([rings[0][j] for j in patch[::-1]], q.graphite)
        q.face([rings[-1][j] for j in patch], q.graphite)
    slots = (q.graphite, q.graphite, q.graphite, p.rib, p.trim, p.rib, p.casing, p.rib, p.trim, p.rib)
    for back, front in zip(rings, rings[1:]):
        for j, slot in enumerate(slots):
            q.face((back[j - 1], back[j], front[j], front[j - 1]), slot)
    # Wind tie rods leave the roof in discrete clusters to meet each bearing.
    for side in (-1.0, 1.0):
        h = q.moved(12.776 * side, y, 16.717)
        h.box(0.0, 0.0, 0.0, 1.199, 1.402, 1.032, p.wall, cut=0.178)
        h.box(0.0, 0.0, 0.148, 1.363, 1.194, 0.498, p.casing, cut=0.116)
        h.box(0.537 * side, 0.0, 0.123, 0.237, 0.761, 0.89, q.graphite, cut=0.089)
        for a in (0.526, 1.118):
            plank(q, a * side - 0.022, a * side + 0.022, y, 1.081, 0.511, 0.292, p.trim, 1)
    if unit in (0, 3, 6):
        for side in (-1.0, 1.0):
            for i in range(4):
                a = side * (0.41 + 0.271 * i)
                plank(q, a - 0.077, a + 0.077, y, 0.138, 0.451, 0.109, p.light, 4)


def skin(q, p):
    # One continuous dark weather layer can be glimpsed in all the seams.
    plank(q, -pi * 0.5, pi * 0.5, 0.0, 43.617, 0.027, 0.178, q.graphite, 42)
    for i, (a, b) in enumerate(zip(FRAMES, FRAMES[1:])):
        y = (a + b) * 0.5
        w = b - a - 0.807
        for side in (-1.0, 1.0):
            # A broad enamel upper saddle, dark intake and parallel copper rolls.
            for s, t, z, mat in (
                (0.005, 0.441, 0.138, p.wall),
                (0.445, 0.745, 0.141, p.casing),
                (0.749, 1.061, 0.098, q.tire),
                (1.069, 1.227, 0.123, p.casing),
                (1.236, 1.528, 0.117, p.wall),
            ):
                plank(q, *sorted((s * side, t * side)), y, w, z, 0.159, mat, 6)
            for k in range(5):
                t = side * (0.777 + 0.063 * k)
                plank(
                    q, t - 0.016, t + 0.016, y, w + 0.019, 0.206, 0.136, p.rib if i % 3 == 1 else q.slate, 1
                )
            for t in (0.291, 0.597, 1.318, 1.431):
                angle = t * side
                plank(q, angle - 0.012, angle + 0.012, y, w + 0.042, 0.207, 0.132, p.trim, 1)
            for dy in (-0.247, 0.247):
                plank(
                    q, *sorted((0.138 * side, 1.503 * side)), y + dy * w, 0.059, 0.179, 0.18, q.graphite, 17
                )
    for i, y in enumerate(FRAMES):
        arch(q, p, y, i)


def gable(m, p):
    for s in (-1.0, 1.0):
        f = m.moved(y=s * 21.945, yaw=180.0 if s > 0 else 0.0).elevation()
        arc = [at(pi * (j / 36.0 - 0.5), 0.0) for j in range(37)]
        profile = [(x, h) for x, _, h in arc]
        face(f, profile, -0.317, 0.173, p.casing)
        # A real exhaust at each end. The circular throat is carried on a
        # narrower returned frame, with individual adjustable pressure vanes.
        plate(f, 0.0, 19.28, 5.483, 5.064, 0.991, 0.131, 0.479, p.wall, 0.111, 3)
        fan(f.moved(0.0, 19.372, 0.549), 2.202, p)
        for side in (-1.0, 1.0):
            g = f.moved(side=side)
            face(
                g,
                [
                    (2.479, 17.04),
                    (11.911, 17.04),
                    (11.381, 18.602),
                    (8.772, 20.147),
                    (5.692, 21.031),
                    (2.613, 21.411),
                ],
                0.079,
                0.354,
                g.graphite,
            )
            vent(g.moved(6.804, 18.504, 0.386), 6.847, 2.458, p, n=6)
            span(g, (2.821, 20.938), (8.318, 19.811), 0.302, 0.179, 0.509, p.rib, 0.046)
            span(g, (2.932, 17.184), (2.932, 21.048), 0.209, 0.318, 0.552, p.trim, 0.065)
            for i in range(3):
                g.box(4.737 + i * 1.766, 17.201, 0.422, 1.42, 0.097, 0.203, p.light)
        f.box(0.0, 16.94, 0.467, 23.662, 0.341, 0.926, f.graphite, cut=0.159)
        f.box(0.0, 16.989, 0.944, 19.578, 0.137, 0.163, p.trim)


def ridge(m, p):
    # Heat extracted through a duct spanning the entire crown, so the
    # louvres and roof fans sit on a single continuous collector.
    plate(m, 0.0, 0.0, 4.876, 40.687, 0.826, 21.779, 22.694, m.graphite, 0.181, 2)
    for side in (-1.0, 1.0):
        m.beam((side * 2.612, -20.401, 22.328), (side * 2.612, 20.401, 22.328), 0.391, p.trim, n=9)
        for y in (-18.0, -12.0, -6.0, 0.0, 6.0, 12.0, 18.0):
            m.box(side * 2.53, y, 22.381, 0.821, 0.473, 0.568, p.wall, cut=0.139)
            m.box(side * 2.581, y, 22.649, 0.632, 0.29, 0.116, p.casing, cut=0.063)
    for i, y in enumerate((-14.815, -0.994, 13.527)):
        f = m.moved(y=y)
        plate(f, 0.0, 0.0, 4.667, 5.428, 0.661, 22.351, 22.926, p.rib, 0.133, 3)
        fan(f.moved(z=23.0), 2.103, p, phase=i * 0.317)
    for y in (-7.873, 6.241):
        vent(m.moved(0.0, y, 22.715), 4.126, 7.81, p, n=13)


def build(m, p):
    skin(m, p)
    gable(m, p)
    ridge(m, p)
