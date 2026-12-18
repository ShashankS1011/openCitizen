"""Clerestory, pressure seals and crown fitted to the original thirty-two bay glass."""

from math import cos, sin, pi, radians

from .carving import NIGHT, VEIN, SOLAR, arc, bind, cap
from ..waterfront_mesh import rect


def cupola(m):
    # Each seam lands on the corresponding vertex row of the original
    # skylight. Retain all sixteen primary sculpted champagne ribs.
    for j in range(16):
        q = m.moved(yaw=11.25 + 22.5 * j)
        sections = []
        for k in range(11):
            t = k * 0.1
            phi = t * pi * 0.44
            r = 23.6 * cos(phi) + 1.8 * (1.0 - t)
            z = 38.5 + 23.5 * sin(phi)
            w = 0.191 - 0.114 * t

            def pt(d, y):
                return (r + d * cos(phi), y, z + d * sin(phi))

            sections.append(
                [
                    pt(-0.28, -w),
                    pt(0.119, -w),
                    pt(0.184, -0.36 * w),
                    pt(0.184, 0.36 * w),
                    pt(0.119, w),
                    pt(-0.28, w),
                ]
            )
        bind(q, sections, (m.bronze, m.brass, m.lit if j % 4 == 1 else m.steel, m.brass, m.bronze, NIGHT))
        # Slotted feet hide the independent telescoping flanges above
        # the fixed clerestory curb. Their large surfaces catch low light.
        p = m.moved(yaw=22.5 * j)
        ribs = []
        for height, x, w, d in (
            (37.93, 27.11, 1.969, 2.2),
            (39.611, 27.688, 1.413, 2.06),
            (41.665, 27.31, 1.275, 1.447),
            (44.879, 26.492, 1.043, 0.922),
        ):
            ribs.append(rect(x, 0.0, height, w, d, 0.226))
        bind(p, ribs, (m.steel, m.bronze, m.brass, m.bronze, m.steel, NIGHT, m.steel, NIGHT), True)
        for z, r in ((39.227, 28.289), (39.687, 28.338), (40.188, 28.31)):
            p.box(r, 0.0, z, 0.123, 0.947, 0.154, m.lit if j % 3 == 1 else m.steel)
    # A pierced gold cap, smaller than the unmodified spire across the bay.
    for z, r, w, h, slot in (
        (60.81, 8.991, 3.34, 0.438, m.steel),
        (61.213, 9.15, 2.465, 0.455, VEIN),
        (61.541, 8.997, 2.957, 0.257, m.lit),
        (61.953, 8.674, 2.337, 0.615, m.brass),
        (62.483, 7.25, 1.235, 0.861, NIGHT),
        (63.344, 6.821, 1.186, 0.221, m.brass),
        (67.727, 6.351, 2.623, 0.435, m.brass),
        (68.116, 6.114, 2.461, 0.396, m.lit),
        (68.51, 6.277, 2.319, 0.447, m.bronze),
        (70.269, 2.597, 1.378, 0.334, m.steel),
    ):
        m.ring(0.0, 0.0, z, r, r, w, h, slot, 48)
    for j in range(8):
        p = m.moved(yaw=j * 45.0)
        sections = [
            rect(r, 0.0, z, t, w, 0.14)
            for z, r, t, w in (
                (61.726, 7.429, 1.113, 1.836),
                (63.56, 6.143, 1.013, 1.159),
                (66.67, 5.511, 1.112, 0.839),
                (68.617, 5.682, 0.827, 0.643),
                (69.3, 5.32, 0.558, 0.541),
                (71.77, 2.89, 0.366, 0.426),
            )
        ]
        bind(p, sections, (m.steel, m.brass, m.hull, m.brass, VEIN, NIGHT, VEIN, m.brass), True)
        p.box(5.174, 0.0, 66.79, 0.193, 0.472, 3.07, m.lit)
    cap(m, 0.0, 0.0, 70.112, 1.471, 1.003, VEIN, 24, True)
    cap(m, 0.0, 0.0, 70.878, 1.744, 0.572, m.brass, 24)
    m.drum(0.0, 0.0, 71.529, 0.665, 0.665, 1.007, m.lit, 20)
    cap(m, 0.0, 0.0, 71.974, 0.931, 0.268, m.brass, 20)
    m.loft(
        [rect(0.0, 0.0, h, d, d, 0.167, 2) for h, d in ((72.032, 1.28), (73.029, 0.686), (76.384, 0.238))],
        m.steel,
        True,
    )
    m.drum(0.0, 0.0, 76.566, 0.21, 0.21, 0.491, m.lit, 10)


def clerestory(m):
    # Staggered cladding flares at alternating bays and supports a
    # perforated elevated shade. Keep the original ribbons of blue glass.
    m.ring(0.0, 0.0, 29.293, 27.276, 27.276, 1.76, 0.987, VEIN, 64)
    m.ring(0.0, 0.0, 29.949, 27.419, 27.419, 1.636, 0.404, NIGHT, 64)
    m.ring(0.0, 0.0, 30.214, 27.117, 27.117, 1.749, 0.137, m.lit, 64)
    for j in range(24):
        p = m.moved(yaw=15.0 * j)
        p.box(26.348, 0.0, 32.935, 0.588, 1.671, 6.154, m.hull, False, 0.201)
        p.box(26.673, 0.0, 32.89, 0.191, 0.716, 5.3, m.bronze)
        p.box(26.791, 0.0, 33.177, 0.105, 0.195, 4.682, m.brass if j % 2 else m.lit)
        for side in (-1.0, 1.0):
            p.beam((26.336, 0.418 * side, 32.48), (25.967, 2.285 * side, 36.992), 0.319, m.brass, 0.392)
            p.beam(
                (26.236, 0.268 * side, 31.71),
                (28.71, 0.246 * side, 36.347 + 1.209 * cos(radians(60.0 * j))),
                0.655,
                m.steel,
                0.499,
                True,
            )
        g = m.moved(yaw=7.5 + 15.0 * j)
        for t in (-0.951, 0.951):
            g.box(24.082, t, 33.621, 0.56, 0.164, 7.438, m.steel)
        for z in (31.35, 34.859, 35.68):
            g.box(24.772, 0.0, z, 1.817, 4.818, 0.131, m.bronze if z != 34.859 else m.steel)
        if j % 4 != 0:
            g.box(24.255, 0.0, 35.207, 0.479, 1.782 if j % 3 else 4.615, 0.582, m.lit)
        g.box(25.267, 0.0, 36.382, 1.734, 4.924, 0.791, NIGHT, False, 0.218)

    # A light louvre cap lifted in four places. Trusses connect it back
    # to the load lines of the glass drum and frame the clerestory below.
    def loc(a, dx, dz):
        angle = radians(a)
        k = cos(angle * 4.0)
        r = 29.33 + 0.682 * k + dx
        return r * cos(angle), r * sin(angle), 36.534 + 1.209 * k + dz

    sections = []
    for j in range(121):
        sections.append(
            [
                loc(j * 3.0, dx, dz)
                for dx, dz in (
                    (-3.178, -0.483),
                    (-3.178, 0.292),
                    (0.373, 0.831),
                    (1.922, 0.607),
                    (2.457, 0.044),
                    (2.427, -0.151),
                    (0.219, -0.558),
                )
            ]
        )
    bind(m, sections, (m.steel, SOLAR, m.brass, m.hull, NIGHT, m.steel, m.bronze), True, False)
    for j in range(24):
        a = j * 15.0
        q = m.moved(yaw=a)
        k = cos(radians(4 * a))
        height = 36.535 + 1.209 * k
        q.beam((25.338, 0.0, 30.881), (30.294 + 0.681 * k, 0.0, height - 0.181), 1.14, m.hull, 0.707, True)
        ends = [
            [loc(a + v, dx, dz) for dx, dz in ((2.198, -0.116), (2.472, 0.049), (2.521, -0.177), (2.368, -0.259))]
            for v in (0.894, 3.0, 6.0, 9.0, 12.0, 14.349)
        ]
        bind(m, ends, (m.brass, m.lit, m.brass, m.steel))
        q.box(30.011 + 0.688 * k, 0.0, height, 0.679, 0.532, 1.217, m.bronze)
        q.box(30.321 + 0.688 * k, 0.0, height, 0.229, 0.34, 1.276, m.brass)
        arc(m, 0.0, 0.0, 37.983, 26.616, a + 0.85, a + 12.0, 0.723, 0.546, m.steel, n=4)


def build(m):
    q = m.moved(0.0, 17.0)
    cupola(q)
    clerestory(q)
