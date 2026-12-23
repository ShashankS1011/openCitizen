"""Four occupied roof pitches. Nothing is installed on the steep clear north lights."""

from __future__ import annotations
from math import atan2, degrees, hypot

from .metal import panel, grille, slot, tab, extrusion, spar, flat


def rail(m, points, w, t, material, d=0.0):
    """A glazing bar following each facet of the raised collector."""
    for (a, b), (c, f) in zip(points, points[1:]):
        length = hypot(c - a, f - b)
        s = m.moved(0, (a + c) * 0.5, (b + f) * 0.5).pitched(degrees(atan2(f - b, c - a)))
        s.box(0, 0, d, w, length + 0.024, t, material)


def lantern(m, x, width, p, skin):
    q = m.moved(x)
    # End plates and a shadowed continuous shoe. The top is a curved opaque
    # curtain-wall material, following the facets rather than a horizontal slab.
    q.box(0, 4.52, 0.285, width, 7.57, 0.17, q.graphite)
    for i in (-1, 1):
        s = q.section(x=i * width * 0.5)
        extrusion(s, [(0.85, 0.35), (8.10, 0.35), *p[::-1]], -0.088, 0.088, skin)
    for j, ((a, b), (c, f)) in enumerate(zip(p, p[1:])):
        length = hypot(c - a, f - b)
        r = q.moved(0, (a + c) / 2, (b + f) / 2).pitched(degrees(atan2(f - b, c - a)))
        r.box(0, 0, -0.023, width, length + 0.018, 0.046, q.pane if j else q.bronze)
        if j:
            r.box(0, length * 0.5, 0.014, width + 0.14, 0.089, 0.08, q.graphite)
    for x in (-width * 0.5, width * 0.5):
        rail(q.moved(x), p, 0.318, 0.192, skin, 0.019)
        rail(q.moved(x), p, 0.113, 0.071, q.steel, 0.115)
    count = max(2, round(width / 1.65))
    for j in range(1, count):
        rail(q.moved(width * (j / count - 0.5)), p, 0.066, 0.054, q.graphite, 0.006)


def prism(m, s, k):
    # A different pitch of the central collector on the two interior bays.
    peak = 1.38 if k in (1, 2) else 1.04
    p = ((0.85, 0.368), (1.4, 0.66), (3.19, peak - 0.073), (5.84, peak), (7.57, 0.89), (8.10, 0.38))
    for x, w in ((-8.57, 5.94), (0, 10.12), (8.57, 5.94)):
        lantern(m, x, w, p, s.skin)
        slot(m, x, 0.606, w - 1.37, 0.075, 0.33, s.signal)
        for a in (-1.0, 1.0):
            tab(m, x + a * (w * 0.5 - 0.27), 0.594, 0.354, 0.29, m.steel)
    for x in (-5.33, 5.33):
        m.box(x, 4.5, 0.419, 0.34, 7.99, 0.34, s.lip)
        rail(m.moved(x), p, 0.19, 0.24, m.graphite, 0.0)
    for x in (-9.394, 9.394) if k in (0, 3) else (-5.301, 5.301):
        # Swept cooling cowls turn the collector up into a short ridge fin.
        q = m.section(x=x)
        fin = [(5.85, 0.63), (8.51, 0.314), (9.11, 0.48), (9.21, 2.32), (8.55, 2.79), (7.13, 2.314)]
        extrusion(q, fin, -0.728, 0.728, s.skin)
        for i in (-1, 1):
            a = q.moved(z=i * 0.727)
            extrusion(
                a,
                [(6.946, 1.23), (8.57, 0.691), (8.797, 0.851), (8.835, 2.127), (8.42, 2.348), (7.27, 2.0)],
                -0.021,
                0.021,
                m.graphite,
            )
            spar(a, (7.467, 1.793), (8.36, 2.062), 0.106, -0.051, 0.105, s.lip)
        a = m.moved(x, 6.49, 1.475).pitched(52.77)
        grille(a, 0, 0, 1.154, 1.637, 0.009, m.graphite, 10)
        slot(a, 0, 0.912, 0.866, 0.074, 0.012, s.signal)


def impeller(m, s, direction):
    # The mouth is built up in four courses around the impeller. Each
    # twisted blade has swept leading and trailing edges, and a closed heel.
    m.drum(0, 0, 0.104, 2.25, 2.25, 0.221, m.black, 32)
    m.ring(0, 0, 0.23, 2.339, 2.339, 0.275, 0.44, m.graphite, 32)
    m.ring(0, 0, 0.464, 2.307, 2.307, 0.147, 0.068, s.cheek, 32)
    m.ring(0, 0, 0.433, 2.129, 2.129, 0.052, 0.119, s.lip, 32)
    for i in range(11):
        q = m.moved(yaw=360.0 * i / 11.0, side=direction)
        a = [
            (0.364, -0.066, 0.276),
            (0.727, -0.351, 0.249),
            (1.973, -0.37, 0.246),
            (2.002, -0.035, 0.37),
            (1.32, 0.138, 0.395),
            (0.502, 0.132, 0.352),
        ]
        for j in range(1, len(a) - 1):
            q.face([a[0], a[j], a[j + 1]], m.slate)
        q.beam(a[2], a[1], 0.049, m.steel, depth=0.049)
    m.lathe(((0.18, 0.46), (0.49, 0.46), (0.58, 0.339), (0.618, 0.144)), s.cheek, 16)
    m.drum(0, 0, 0.627, 0.132, 0.132, 0.057, m.graphite, 12)
    for i in range(3):
        q = m.moved(yaw=120.0 * i)
        q.box(1.358, 0, 0.516, 1.835, 0.11, 0.154, m.graphite)
        q.box(2.229, 0, 0.522, 0.436, 0.283, 0.123, s.cheek)
        flat(q, 2.229, 0, 0.245, 0.068, 0.587, s.lamp)


def quench(m, s, k):
    for side in (-1, 1):
        x = 7.45 * side
        panel(m, x, 4.29, 8.59, 7.17, 0.234, 0.22, s.skin, 0.52, 0.054)
        panel(m, x, 4.33, 5.21, 5.32, 0.438, 0.198, m.graphite, 0.77, 0.06)
        if (k, side) in ((1, 1), (2, -1)):
            for j in range(4):
                y = 2.6 + 1.151 * j
                panel(m, x, y, 4.388, 1.11, 0.61, 0.311, s.cheek, 0.17, 0.061)
                grille(m, x, y, 3.81, 0.666, 0.925, m.slate, 4)
        else:
            impeller(m.moved(x, 4.33, 0.626), s, side)
        for j in (-1, 1):
            u = x + 3.347 * j
            grille(m, u, 4.18, 1.31, 5.49, 0.458, s.cheek, 21)
            for v in (1.254, 7.345):
                m.box(u, v, 0.541, 1.299, 0.199, 0.213, s.lip)
        for j in range(5):
            tab(m, x + (j - 2) * 1.039, 1.029, 0.479, 0.45, m.steel)
    panel(m, 0, 4.28, 5.923, 7.188, 0.247, 0.313, m.graphite, 0.378, 0.063)
    for j in range(-3, 4):
        m.box(0, 4.26 + j * 0.93, 0.681, 5.734, 0.811, 0.376, s.cheek, cut=0.12)
        m.box(0.1, 4.185 + j * 0.93, 0.874, 4.912, 0.252, 0.049, m.graphite)
        if j % 2 == 0:
            slot(m, 0.1, 4.19 + j * 0.93, 3.82, 0.045, 0.898, s.signal)
    for j in (-1, 1):
        m.box(j * 2.34, 4.437, 0.988, 0.21, 6.978, 0.229, s.skin)


def flues(m, s, k, x):
    for u in (-1, 1):
        if (k, u) in ((0, -1), (3, 1)):
            continue
        y = (3.18 if k in (1, 2) else 2.59) * u
        q = m.moved(x - 1.165, y, 18.272)
        h = 3.959 if (k + u // 2) % 2 else 2.748
        q.lathe(
            (
                (-0.5, 0.416),
                (0.902, 0.48),
                (1.152, 0.418),
                (h - 0.36, 0.418),
                (h - 0.26, 0.536),
                (h, 0.536),
            ),
            m.slate,
            12,
        )
        for z in (1.237, h - 0.486):
            q.drum(0, 0, z, 0.467, 0.467, 0.126, s.lip, 12)
        q.drum(0, 0, h + 0.014, 0.481, 0.481, 0.054, m.black, 12)
        q.ring(0, 0, h + 0.094, 0.535, 0.535, 0.066, 0.211, s.cheek, 12)
        for i in (0.0, 90.0, 180.0, 270.0):
            a = q.moved(yaw=i)
            a.box(0.424, 0, h * 0.51, 0.081, 0.118, h - 0.545, m.graphite)


def tidal(m, s, k):
    # Smooth, horizontal-duct intakes with translucent-looking, solid
    # weather-sealed faces. Gold-coloured heat rails bind both casings.
    phase = -1 if k % 2 else 1
    for x in (-5.945, 5.945):
        q = m.moved(x, side=phase)
        panel(q, 0, 4.182, 11.62, 6.67, 0.242, 0.235, s.skin, 0.61, 0.086)
        for j in range(3):
            u = (j - 1) * 3.465
            panel(q, u, 4.084, 3.386, 5.821, 0.462, 0.306, s.cheek, 0.67, 0.065, 1)
            panel(q, u, 4.084, 3.049, 5.52, 0.75, 0.077, m.pane, 0.59, notch=1)
            for v in (-1.6, -0.91, -0.22, 0.47, 1.16, 1.85):
                spar(q, (u - 1.553, 4.0 + v), (u + 1.555, 4.315 + v), 0.118, 0.805, 0.16, s.skin)
            slot(q, u, 1.602, 1.448, 0.049, 0.825, s.signal)
        for y in (1.044, 7.197):
            q.box(0, y, 0.578, 9.87, 0.123, 0.348, s.lip)
        for u in (-5.45, 5.45):
            q.box(u, 4.162, 0.728, 0.246, 5.574, 0.604, s.skin)
    # Real slotted aluminium foils tied to a longitudinal spine. Give
    # every second ridge the opposing rake, as on a reversible ferry.
    q = m.moved(side=phase)
    q.box(0, 8.013, 0.49, 23.38, 0.649, 0.531, m.graphite)
    for i, (t, w) in enumerate(((-8.427, 6.0), (0.19, 10.657), (8.671, 5.538))):
        height = (1.17, 2.47, 1.611)[i] + 0.15 * k
        a = q.elevation(x=t, y=8.229, z=0.65)
        half = w * 0.5
        extrusion(
            a,
            [
                (-half, -0.12),
                (half, -0.12),
                (half, height - 0.57),
                (half - 0.453, height),
                (-half + 0.67, height - 0.587),
            ],
            -0.116,
            0.116,
            s.skin,
        )
        for side in (-1, 1):
            spar(
                a,
                (-half + 0.66, height - 0.608),
                (half - 0.436, height - 0.028),
                0.23,
                0.056 * side - 0.124,
                0.248,
                s.cheek,
            )
            spar(
                a,
                (-half + 0.19, 0.025),
                (-half + 0.706, height - 0.658),
                0.178,
                0.116 * side - 0.14,
                0.28,
                s.lip,
            )
        grille(a, 0.382, 0.368, w - 1.947, 0.479, 0.12, m.steel, 13 if i == 1 else 7, True)
        for j in range(1, 5):
            u = w * (j / 5.0 - 0.5)
            a.box(u, height * 0.4, -0.167, 0.15, height * 0.953, 0.274, s.lip)
            a.beam((u, height * 0.734, -0.196), (u, -0.217, -0.571), 0.179, m.graphite)


def ridge(m, s, x):
    # A shadow gap and drip flashing straddle the original rusted cap.
    # Keep all of the glass below z=19.61 visible.
    q = m.moved(x, 0, 0, yaw=90.0)
    q.box(0, 0, 19.792, 24.743, 0.638, 0.338, m.graphite)
    for j in range(4):
        u = (j - 1.5) * 6.121
        q.box(u, 0, 19.996, 6.073, 0.728, 0.216, s.cheek, cut=0.139)
        q.box(u, -0.312, 20.119, 5.875, 0.109, 0.089, s.lip)
        q.box(u, 0.083, 20.113, 4.846, 0.232, 0.055, m.graphite)
    for u in (-9.0, -4.5, 0.0, 4.5, 9.0):
        q.box(u, 0, 19.995, 0.339, 0.789, 0.453, s.skin, cut=0.062)
        q.box(u, 0, 20.209, 0.194, 0.523, 0.094, m.steel)


def pitches(m, s, *, bays=range(4)):
    for k in bays:
        x = -16.0 + 8 * k
        # U is minus site Y. V climbs the 45 degree steel deck.
        # The old deck's upper face lies at local depth .170.
        q = m.moved(x, 0, 13.2, -90).pitched(45)
        # The neighbouring pane leans into the valley. Trim the undertray
        # back from its final 29 cm to leave the complete aperture clear.
        q.box(0, 4.57, 0.204, 23.77, 8.55, 0.103, m.graphite)
        for u in (-11.746, 11.746):
            q.box(u, 4.61, 0.332, 0.245, 8.418, 0.214, s.cheek)
        q.box(0, 0.47, 0.274, 23.977, 0.377, 0.209, s.skin)
        q.box(0, 8.513, 0.361, 23.954, 0.512, 0.269, s.cheek)
        ridge(m, s, x + 6.4)
        if s.type == "prism":
            prism(q, s, k)
        elif s.type == "quench":
            quench(q, s, k)
            flues(m, s, k, x + 6.4)
        else:
            tidal(q, s, k)
