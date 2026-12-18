"""The two wing galleries. Heliostat ribs follow the axis of the Senate's old bays."""

from math import radians, sin, cos, pi
from .carving import NIGHT, VEIN, TILE, SOLAR, arc, bind
from ..waterfront_mesh import rect


def sail(m):
    def at(a, r, h):
        b = radians(a)
        return (r * cos(b), r * sin(b), h)

    # Cantilevered arc. The steam-bent lower fairing extends over the
    # carved facade. A slimmer second rail supports the far ends of the blades.
    for r0, depth, z, h in ((28.439, 2.11, 31.5, 1.912), (47.27, 3.417, 31.36, 1.616)):
        sections = []
        for j in range(32):
            a = 9.24 + 2.164 * j
            frac = j / 31.0
            dz = 4.241 * (1.0 - frac) ** 3 + 0.947 * (frac**3)
            sections.append(
                [
                    at(a, r0 + x * depth, z + k * h + dz)
                    for x, k in (
                        (-0.71, -0.33),
                        (-0.71, 0.282),
                        (-0.25, 0.731),
                        (0.55, 0.41),
                        (0.648, -0.104),
                        (-0.211, -0.801),
                    )
                ]
            )
        bind(m, sections, (m.hull, m.brass, NIGHT, m.steel, m.hull, m.bronze), True)

    # Windward edges gather into one sloping prow over the wing-end pavilion.
    # Midspan turns to face the sun, then returns towards the old lantern.
    def sailpoint(t, v, u, w):
        k = sin(pi * t)
        angle = 8.61 + t * 69.4 + v + (3.527 - 1.93 * k) * u + (1.0 - cos(pi * u)) * w * 0.016
        r = 26.043 + (24.162 + 1.847 * k) * u
        edge = 5.771 * (1.0 - t) ** 3 + 1.071 * t**3
        z = 32.92 + edge + (2.136 + 6.279 * k) * sin(pi * u) + w
        return at(angle, r, z)

    for j in range(17):
        t = (j + 0.5) / 17.0

        def p(v, u, w, at=t):
            return sailpoint(at, v, u, w)

        # A solid leading edge carries the collector between narrow
        # open slots. There are no disembodied plates above the roof.
        curve = []
        for k in range(15):
            u = k / 14.0
            curve.append(
                [
                    p(v, u, w)
                    for v, w in (
                        (-1.756, -0.507),
                        (0.81, -0.514),
                        (1.71, -0.287),
                        (1.572, 0.076),
                        (0.613, 0.197),
                        (-1.484, 0.365),
                        (-1.756, 0.271),
                    )
                ]
            )
        bind(m, curve, (m.timber, VEIN, m.steel, m.brass, SOLAR, m.hull, m.brass), True)
        for u in (0.13, 0.37, 0.63, 0.87):
            flange = []
            for w, z in ((-1.142, 0.482), (0.731, 0.302)):
                flange.append(
                    [p(w, u - 0.009, -0.104), p(w, u - 0.009, z), p(w, u + 0.009, z), p(w, u + 0.009, -0.104)]
                )
            bind(m, flange, (m.steel,))
        for u in (0.13, 0.83):
            x, y, z = p(0.0, u, -0.124)
            seat = (31.7, 10.84 + j, 31.619) if u < 0.3 and j < 2 else (x, y, 28.886)
            m.loft([rect(*seat, 0.996, 1.0), rect(x, y, z, 0.539, 0.69)], m.steel, True)
    for t in (1.0 / 34.0, 0.5, 33.0 / 34.0):
        # Forward spars thicken on the three windward cut lines.
        bands = []
        for j in range(19):
            u = j / 18.0
            bands.append(
                [
                    sailpoint(t, v, u, w)
                    for v, w in (
                        (-1.984, -1.334),
                        (-1.093, -1.272),
                        (-0.63, 0.201),
                        (-1.299, 0.632),
                        (-1.937, 0.331),
                    )
                ]
            )
        bind(m, bands, (m.lit, m.steel, m.hull, m.brass, m.steel))
    # Feet bear on the old cap or pavilion roof. Add a setback pressure
    # joint around the flat end and orient it through the wing's real yaw.
    u = m.moved(yaw=18.0).moved(39.0)
    for k in range(3):
        x = 7.1 * (k - 1)
        u.box(x, -0.981, 32.733, 1.827, 6.171, 1.741, NIGHT, True, 0.391, 2)
        u.box(x, -3.959, 32.918, 1.92, 0.601, 0.671, VEIN, False, 0.174)
        u.box(x, -4.267, 32.836, 1.623, 0.127, 0.056, m.lit)
    u.rim(0.0, 0.0, 31.741, 19.712, 10.388, 0.456, 0.574, 0.584, m.brass)


def bays(m, west):
    # The wing is centered at ±22,-28 and curves through 64 degrees.
    # The near glass itself starts 1.5 degrees inboard of the end-wall.
    for j in range(13):
        angle = 19.5 + j * (61.0 / 12.0)
        q = m.moved(yaw=angle)
        w = 0.65 if j % 3 == 0 else 0.264
        for z in (11.97, 17.99, 23.46):
            q.box(31.477, 0.0, z, 1.944, w, 5.219, m.brass if j % 3 else m.hull, False, min(w * 0.24, 0.122))
            if j % 3 == 0:
                q.box(30.612, 0.0, z, 0.43, 0.151, 4.989, m.bronze)
                q.box(30.409, 0.0, z, 0.217, 0.093, 3.267, m.lit)
        if j < 12:
            for k, (z, h) in enumerate(((13.41, 1.009), (19.057, 0.611), (24.696, 0.861))):
                # Real light catches along the heads of occupied bays. Leave
                # others with an unbroken dark transom.
                if (j + k * 3 + int(west) * 5) % 7 in (0, 2, 3):
                    arc(m, 0.0, 0.0, z, 31.841, angle + 0.762, angle + 4.216, 0.497, h, m.lit, n=2)
            for z in (12.94, 18.312, 23.97):
                arc(m, 0.0, 0.0, z, 31.768, angle + 0.177, angle + 4.926, 0.654, 0.14, TILE, n=2)
            if j in (4, 10):
                # The external shade and its bent stay reflect the crest.
                for side in (-1.0, 1.0):
                    u = m.moved(yaw=angle + 2.54)
                    u.beam((30.412, 4.055 * side, 10.132), (29.661, 0.0, 15.367), 0.44, m.steel, 0.294)
                    u.beam((29.792, 0.0, 15.18), (30.46, 3.852 * side, 20.984), 0.382, m.brass, 0.371)
                    u.beam((30.449, 3.847 * side, 20.433), (30.012, 0.0, 25.724), 0.379, m.steel, 0.383)
    for z in (9.52, 14.55, 20.0, 25.18):
        arc(m, 0.0, 0.0, z, 29.927, 18.94, 81.372, 1.732, 0.544, NIGHT, True, n=24)
        arc(m, 0.0, 0.0, z + 0.18, 29.645, 19.11, 81.25, 1.511, 0.091, m.brass, n=24)
        arc(m, 0.0, 0.0, z - 0.161, 29.162, 19.142, 81.251, 0.343, 0.107, m.lit, n=24)
    arc(m, 0.0, 0.0, 27.234, 29.126, 17.16, 82.84, 0.891, 0.651, VEIN, n=24)
    arc(m, 0.0, 0.0, 27.947, 29.339, 17.0, 83.0, 1.171, 0.817, NIGHT, n=24)
    arc(m, 0.0, 0.0, 28.512, 29.068, 17.34, 82.66, 0.881, 0.424, m.brass, n=24)
    for j in range(15):
        # Cast bronze grilles sit in the plinth below the windows and
        # flank the angled relief at the end of each Senate wing.
        q = m.moved(yaw=20.0 + j * 4.273)
        q.box(29.943, 0.0, 7.51, 0.377, 1.962, 3.636, TILE, False, 0.137)
        q.box(29.717, -0.916, 7.381, 0.413, 0.157, 3.89, m.brass)
        q.box(29.663, 0.048, 7.143, 0.349, 1.41, 0.936, m.steel)
        for i in range(4):
            q.box(29.417, 0.049, 6.833 + 0.209 * i, 0.154, 1.33, 0.082, NIGHT)
    # Front of the two upper belts. Segment reveals preserve the old curve.
    for j in range(10):
        arc(m, 0.0, 0.0, 26.069, 28.717, 19 + j * 6.2, 24.98 + j * 6.2, 0.91, 0.461, m.steel, n=3)
        arc(m, 0.0, 0.0, 25.91, 28.358, 19.126 + j * 6.2, 24.939 + j * 6.2, 0.324, 0.163, m.lit, n=3)


def build(m):
    for side in (-1.0, 1.0):
        p = m.moved(side * 22.0, -28.0, side=side)
        bays(p, side < 0.0)
        sail(p)
