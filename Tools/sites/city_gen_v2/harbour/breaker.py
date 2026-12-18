"""Pressure ribs across the submerged slope, arranged at the changes of width."""

from __future__ import annotations

import numpy as np

from .metal import bend, GRATE


def stations(reach):
    # Set out from the crane bays and the bends. Avoid an array of
    # equidistant units aligned with the slab joints on both sides.
    if reach.tile == 14:
        return (
            -240.0,
            -232.0,
            -219.0,
            -205.0,
            -195.0,
            -184.0,
            -174.0,
            -165.0,
            -157.0,
            -148.0,
            -137.0,
            -124.0,
            -113.0,
            -103.0,
        )
    return (467.0, 476.0, 488.0, 501.0, 514.0, 525.0, 532.0, 539.0, 553.0, 564.0, 580.0, 589.0, 598.0, 614.0)


def runner(m, reach, x, no):
    from .shallows import profile, RELIEF

    y, z, out, drift = profile(reach, x)
    s0 = np.array([x, y, z]) - reach.origin
    u, h = np.array(RELIEF).T
    crest = np.array(
        (
            (0.021, 0.673, -0.158),
            (0.054, 0.912, 0.173),
            (0.157, 1.248, 0.109),
            (0.263, 1.299, -0.027),
            (0.398, 0.927, -0.128),
            (0.491, 0.843, -0.047),
            (0.624, 1.284, 0.039),
            (0.739, 1.315, -0.088),
            (0.812, 1.258, -0.384),
            (0.906, 1.338, -0.836),
            (0.968, 1.244, -1.519),
            (1.017, 0.936, -2.369),
            (1.022, 0.684, -4.456),
        )
    )
    # A higher toe at the two shoulder bearings. The sloping nose folds
    # down through the actual high-water line. The root passes into the sill.
    if no % 5 == 1:
        crest[4:10, 2] += np.array([0.03, 0.22, 0.56, 0.61, 0.506, 0.262])
    if no % 3 == 0:
        crest[3:8, 1] *= 0.771

    scale = 0.86 if out < 17.0 else 1.0

    def at(t, delta=0.0, dz=0.0):
        width, top = (np.interp(t, crest[:, 0], crest[:, j]) for j in (1, 2))
        return s0 + [t * out * drift + delta * width * scale, -t * out, top + dz]

    form = []
    for t, w, b in crest:
        centre = at(t)
        # Read the sloping sill at the foot of the web.
        depth = max(0.226, b - np.interp(t, u, h) + 0.164)
        d = w * scale * 0.5
        form.append(
            [
                centre + [a, 0, v]
                for a, v in [(-d, -depth), (d, -depth), (d, -0.126), (d - 0.121, 0), (0.121 - d, 0), (-d, -0.126)]
            ]
        )
    m.loft(form, m.graphite, True)

    # Independent armour panels wrap both sides; the cleft in the middle
    # carries the cooling grille. Match the shell stations for a flush fit.
    def plate(start, end, a, b, slot, lift):
        ts = [start, *[v for v in crest[:, 0] if start < v < end], end]
        rings = []
        for t in ts:
            tr = np.interp(t, crest[:, 0], crest[:, 1])
            rings.append(
                [
                    at(t, du, dv)
                    for du, dv in (
                        (a, -0.136),
                        (b, -0.136),
                        (b, lift - 0.047),
                        (b - 0.043 / tr, lift),
                        (a + 0.043 / tr, lift),
                        (a, lift - 0.047),
                    )
                ]
            )
        m.loft(rings, slot)

    for sign in (-1.0, 1.0):
        left, right = sorted((0.253 * sign, 0.537 * sign))
        datum = m.hull if (no + reach.tile) % 3 else m.slate
        plate(0.05, 0.331, left, right, datum, 0.091)
        plate(0.344, 0.799, left, right, m.hull, 0.081)
        plate(0.812, 0.997, left, right, m.steel, 0.096)
        sl, sr = sorted((0.196 * sign, 0.244 * sign))
        bend(m, [at(t, 0.5 * (sl + sr), 0.024) for t in crest[1:-2, 0]], 0.063, 0.093, m.bronze)
    # On alternate beams, a warm inset marks the heavy bearings at night.
    for i in range(7):
        t = 0.512 + i * 0.027
        seat = at(t)
        p = m.moved(*seat)
        p.box(0.0, 0.0, 0.043, 0.365 * scale, 0.137, 0.156, m.steel, cut=0.037)
    if no % 3 in (1, 2):
        for t in (0.111, 0.186, 0.211):
            a = at(t)
            m.box(*a, 0.334, 0.094, 0.093, m.lit, cut=0.026)
    # Open foot interrupting the long line at the edge.
    for i in range(4):
        t = 0.824 + 0.026 * i
        p = m.moved(*at(t))
        p.box(0.0, 0.0, -0.041, 0.391, 0.187, 0.241, GRATE, cut=0.052)


def ribs(m, reach):
    for i, x in enumerate(stations(reach)):
        runner(m, reach, x, i)
