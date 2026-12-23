"""External heat exchanger for MC6's four exposed cornice pilasters.

The corner rail follows the tapered, rounded loft at z=12..160 on the
surveyed crown host. Each solid has a closed back. u=0..1 and 11..12 are
straight tangents. u=1..11 is a ten-facet 90 degree bend. Positive d is
outward. The gills take their pitch from the host's tall occupied floors.
No openings, glowing windows, prop positions or street contacts are added.
"""

from __future__ import annotations

from math import cos, sin, pi, ceil, floor


def rail(u, z, d):
    f = (z - 12.0) / 148.0
    x = 24.5 - 1.7 * f
    y = 18.2 - 1.7 * f
    h = 1.7 - 0.2 * f
    radius = 4.8 - 0.4 * f + d
    if 0 <= u <= 1:
        return x + h + radius, y + (2 * u - 1) * h, z
    if 11 <= u <= 12:
        return x + (23 - 2 * u) * h, y + h + radius, z

    def knot(j):
        angle = (j if j < 0 else j - 1 if j <= 11 else j - 2) * pi / 20.0
        return (
            x + (h if j <= 11 else -h) + radius * cos(angle),
            y + (h if j >= 1 else -h) + radius * sin(angle),
        )

    a, b = floor(u), ceil(u)
    xp, yp = knot(a)
    xq, yq = knot(b)
    return xp + (xq - xp) * (u - a), yp + (yq - yp) * (u - a), z


def arc(p, side, a, b, levels, coat):
    """Closed, faceted swept profile against the actual backing."""
    sx, sy = side
    # Five facets are enough for a rolled 90-degree casing. Force the
    # tangent joins so the side rails still meet the flat portions.
    u = [a, *(i for i in (0, 1, 3, 5, 7, 9, 11, 12) if a < i < b), b]

    def face(*points):
        p.face(points if sx == sy else points[::-1], coat)

    def pt(x, z, d):
        f, g, _ = rail(x, z, d)
        return f * sx, g * sy, z

    # Order lower inside, lower outside, upper outside, upper inside.
    # A single continuous extruded casting, no seams between facets.
    rows = [[(pt(t, z, d0), pt(t, z, d1)) for t in u] for z, d0, d1 in levels]
    for r, q in zip(rows, rows[1:]):
        for j in range(len(u) - 1):
            face(r[j][1], r[j + 1][1], q[j + 1][1], q[j][1])
            face(r[j + 1][0], r[j][0], q[j][0], q[j + 1][0])
        face(r[0][0], r[0][1], q[0][1], q[0][0])
        face(r[-1][1], r[-1][0], q[-1][0], q[-1][1])
    bot, top = rows[0], rows[-1]
    for j in range(len(u) - 1):
        face(bot[j][0], bot[j + 1][0], bot[j + 1][1], bot[j][1])
        face(top[j][1], top[j + 1][1], top[j + 1][0], top[j][0])


def build(p):
    """Transfer collars, a recessed air return and twin radial reinforcing ribs."""
    for phase, side in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):

        def ledge(a, b, lo, hi, d0, d1, slot):
            arc(p, side, a, b, ((lo, d0, d1), (hi, d0, d1)), slot)

        def pair(a, b):
            return ((a, b), (12.0 - b, 12.0 - a))

        # These collars follow the adjacent office datum rather than dividing
        # the whole tube into exact equal sections. Keep the roof unobstructed.
        pitch = (141.65 - 22.933) / 29.0
        cuts = [18.1] + [
            22.933 + pitch * k for k in ((2, 8, 14, 20, 25, 29) if phase % 2 else (4, 10, 15, 21, 27, 29))
        ]
        mat, accent, edge = p.slate, p.bronze, p.steel
        # Twin shaft-edge rain channels with a recessed black joint along
        # the exposed face. The projecting fins remain over the masonry.
        for u in (0.225, 11.775):
            ledge(u - 0.164, u + 0.164, cuts[0], cuts[-1], -0.078, 0.326, p.graphite)
            ledge(u - 0.093, u + 0.093, cuts[0], cuts[-1], 0.261, 0.475, mat)
            ledge(u - 0.017, u + 0.017, cuts[0], cuts[-1], 0.451, 0.501, accent)
        for j, z in enumerate(cuts):
            heavy = (j + phase) % 3 == 1 or j in (0, len(cuts) - 1)
            length = 1.604 if heavy else 1.12
            arc(
                p,
                side,
                -0.327,
                12.327,
                ((z - 0.651, -0.112, 0.38), (z - 0.192, -0.112, length), (z + 0.14, -0.112, length)),
                mat,
            )
            ledge(0.149, 11.851, z + 0.043, z + 0.281, length - 0.383, length + 0.083, edge)
            if heavy:
                ledge(1.4, 10.6, z - 0.125, z - 0.03, length - 0.04, length + 0.031, accent)
                ledge(3.7, 8.3, z - 0.391, z - 0.092, 0.194, length - 0.312, p.graphite)
                ledge(5.2, 6.8, z - 0.299, z - 0.212, length - 0.376, length - 0.221, p.warm)
        for j, (lo, hi) in enumerate(zip(cuts, cuts[1:])):
            h = hi - lo
            tall = h > 13.0
            # A flared pair of outriggers. The tips carry the next casting;
            # the inset return has the same silhouette, but is set back.
            for a, b in pair(0.53, 0.817):
                arc(
                    p,
                    side,
                    a,
                    b,
                    (
                        (lo + 0.124, -0.077, 0.583),
                        (lo + h * 0.174, -0.077, 0.889),
                        (hi - h * 0.25, -0.077, 0.695),
                        (hi - 0.51, -0.077, 1.419),
                        (hi - 0.104, -0.077, 1.168),
                    ),
                    mat,
                )
                arc(
                    p,
                    side,
                    a + 0.02,
                    b - 0.02,
                    (
                        (lo + 0.394, 0.478, 0.714),
                        (lo + h * 0.174, 0.82, 1.04),
                        (hi - h * 0.25, 0.605, 0.847),
                        (hi - 0.51, 1.217, 1.542),
                    ),
                    edge,
                )
                arc(
                    p,
                    side,
                    a + 0.119,
                    b - 0.119,
                    ((lo + h * 0.174, 0.991, 1.098), (hi - h * 0.25, 0.812, 0.91)),
                    accent,
                )
            style = (j + phase) % 3
            # Alternating exposed exchange vanes and armoured service panels.
            # Their warm slit sits under the hood rather than on the wall.
            ledge(3.28, 8.72, lo + 0.41, hi - 0.85, -0.068, 0.111, p.graphite)
            for a, b in pair(2.91, 3.53):
                ledge(a, b, lo + 0.201, hi - 0.648, -0.059, 0.614, accent)
                ledge(a + 0.111, b - 0.111, lo + 0.411, hi - 1.037, 0.542, 0.681, mat)
            n = max(2, round(h / pitch))
            dz = (h - 1.733) / n
            for k in range(n):
                z = lo + 0.646 + dz * (k + 0.5)
                if (k + style) % 4 == 1 or not tall:
                    ledge(3.541, 8.459, z - 0.415 * dz, z + 0.415 * dz, 0.065, 0.298, mat)
                    ledge(4.077, 7.923, z - 0.206 * dz, z + 0.33 * dz, 0.257, 0.361, p.slate)
                    ledge(4.077, 5.029, z - 0.33 * dz, z - 0.267 * dz, 0.285, 0.374, accent)
                else:
                    # Three external gills per storey with a real undercut.
                    for m in (-1, 0, 1):
                        a = z + m * 0.282 * dz
                        arc(
                            p,
                            side,
                            3.405,
                            8.595,
                            ((a - 0.143, 0.219, 0.816), (a + 0.151, -0.041, 0.487)),
                            edge if m == 1 else mat,
                        )
                    if k == 1:
                        ledge(4.934, 7.066, z + 0.096 * dz, z + 0.142 * dz, 0.081, 0.148, p.warm)
