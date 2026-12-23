"""Shared construction for stacked, occupied units along the foundry spine.

The modeller faces inward with the public route on the left. A right-hand
premise mirrors the whole frame, including normals and the light basis.
All units are in metres, all counters and the loading wall have real solids.
"""

from __future__ import annotations

from ..nightlane.metal import Fit, cubic, radial
from ..nightlane import shell
from .catalogue import UNITS, ROOF


# Outer stanchions, service wall, floor, working surface, trim, trade tube,
# ceiling diffuser, colour at the worktop and spill from the public mark.
THEMES = {
    "apothecary": (
        "blue",
        "enamel",
        "slip",
        "wood",
        "brass",
        "jade",
        "warm",
        (1.0, 0.823, 0.531),
        (0.106, 1.0, 0.617),
    ),
    "chart": (
        "cobalt",
        "slate",
        "deck",
        "timber",
        "bronze",
        "rose",
        "arc",
        (0.554, 0.814, 1.0),
        (1.0, 0.133, 0.455),
    ),
    "oven": (
        "red",
        "plaster",
        "stone",
        "wood",
        "bronze",
        "honey",
        "warm",
        (1.0, 0.593, 0.281),
        (1.0, 0.391, 0.095),
    ),
    "cast": (
        "graphite",
        "slate",
        "deck",
        "tire",
        "orange",
        "honey",
        "white",
        (0.915, 0.949, 1.0),
        (1.0, 0.255, 0.045),
    ),
    "dive": (
        "hull",
        "cobalt",
        "deck",
        "graphite",
        "steel",
        "arc",
        "white",
        (0.718, 0.868, 1.0),
        (0.064, 0.652, 1.0),
    ),
    "chandler": (
        "woodgrain",
        "wood",
        "slip",
        "timber",
        "brass",
        "rose",
        "honey",
        (1.0, 0.709, 0.387),
        (1.0, 0.223, 0.208),
    ),
}


def compact(q, scale):
    """Scale a piece of stock about its mount, keeping drums and rims round."""
    return Fit(q.mesh, lambda x, y, z: q.pt(x * scale, y * scale, z * scale), q.flip, q.lights)


def arc(q, start, end, r, diameter, slot, z=0.0, n=17, ry=None):
    q.cable(radial(start, end, r, n, z=z, ry=ry), diameter, slot, 7)


def line(q, points, width, slot, z=0.0, n=7):
    q.cable([(x, y, z) for x, y in points], width, slot, n)


def curve(q, a, b, c, d, width, slot, z=0.0, steps=10):
    q.cable(cubic((*a, z), (*b, z), (*c, z), (*d, z), steps), width, slot, 7)


def dish(q, rad, thick, slot, depth=0.03, n=20):
    q.ring(0.0, 0.0, 0.0, rad, rad, thick, depth, slot, n)


def strut(q, a, b, width, slot, d=None):
    q.beam(a, b, width, slot, depth=d)


def ledge(q, w, d, t, slot, trim=None, solid=False):
    """Local origin is the centre of the finished worktop."""
    q.taper(
        0.0,
        0.0,
        0.0,
        w,
        d,
        min(0.063, 0.22 * d),
        [(-t, 0.009), (-t + 0.012, 0.0), (-0.009, 0.0), (0.0, 0.009)],
        slot,
    )
    if trim is not None:
        q.box(0.0, -0.50 * d, -t * 0.514, w - 0.078, 0.013, 0.31 * t, trim)
    if solid:
        q.solid(0.0, 0.0, -0.5 * t, w - 0.012, d - 0.008, t, cut=0.038)


def lower(m, x, y, w, d, h, skin, top, trim, slats=0, *, drawers=None):
    """Panelled service shelf with kickplate, actual chassis and live top."""
    q = m.moved(x, y)
    q.box(0.0, 0.0, 0.109, w - 0.139, d - 0.114, 0.146, q.tire, cut=0.031)
    q.box(0.0, 0.0, h * 0.5 + 0.042, w - 0.057, d - 0.052, h - 0.154, skin, cut=0.048, segments=2)
    q.solid(0.0, 0.0, h * 0.5 + 0.02, w - 0.012, d - 0.012, h - 0.04, cut=0.037)
    lip = q.elevation(0.0, -0.50 * d + 0.028, h * 0.50 + 0.045)
    lip.banding(w - 0.115, h - 0.234, 0.019, 0.013, trim, 0.036)
    if slats:
        pitch = (w - 0.191) / slats
        for i in range(slats):
            lip.box(
                (i + 0.5 - slats * 0.5) * pitch,
                0.0,
                0.007,
                pitch * 0.76,
                h - 0.301,
                0.034,
                top if i % 4 else trim,
                cut=0.011,
            )
    else:
        count = drawers if drawers is not None else max(1, round(w / 0.73))
        pitch = (w - 0.17) / count
        for i in range(count):
            p = lip.moved((i + 0.5 - count * 0.5) * pitch)
            p.plate(pitch - 0.016, h - 0.294, 0.017, top, 0.021, n=1)
            p.box(0.0, 0.335 * (h - 0.294), 0.018, 0.232, 0.038, 0.029, trim, cut=0.009)
    ledge(q.moved(z=h), w, d, 0.086, top, trim)
    return q.moved(z=h)


def pins(q, w, h, r=0.021):
    q.studs(w, h, r, q.steel)


class Room:
    def __init__(self, name):
        self.name = name
        self.i = list(UNITS).index(name)
        w, d, x, width, reach = UNITS[name]
        self.w, self.d, self.x, self.width, self.reach = w, d, -abs(x), width, reach
        self.j = self.x + 0.5 * width + 0.115
        self.r = w * 0.5 - 0.183
        self.a = self.j + 0.067
        self.b = self.r - 0.105
        self.center = 0.5 * (self.a + self.b)
        self.span = self.b - self.a
        self.back = d - 0.116
        m = self.m = Fit().moved(side=1 if x < 0 else -1)
        skin, wall, floor, top, edge, hue, diffuse, *colors = THEMES[name]
        self.skin, self.wall, self.floor, self.top, self.edge, self.hue, self.diffuse = [
            getattr(m, n) for n in (skin, wall, floor, top, edge, hue, diffuse)
        ]
        self.color, self.spill = colors

    def make(self):
        m = self.m
        shell.sole(m, self.w, self.d, style=self.i)
        shell.roof(m, self.w, self.d, ROOF)
        shell.cornice(m, self.w, self.skin, self.i)
        self.lining()
        self.reveal()
        self.till()

    def lining(self):
        w, d, m = self.w, self.d, self.m
        # Back and party walls terminate inside the envelope. Shallow reveals
        # carry the supply spine around both corners of each unit.
        m.box(0.0, d - 0.058, 2.038, w - 0.081, 0.101, 4.01, self.skin, True)
        m.box(0.0, self.back + 0.006, 2.046, w - 0.246, 0.034, 3.963, self.wall)
        for side in (-1.0, 1.0):
            q = m.moved(x=side * (w * 0.5 - 0.091), side=side)
            q.box(0.0, d * 0.5, 2.04, 0.152, d - 0.055, 4.013, self.skin, True)
            q.box(-0.084, 0.5 * d, 2.045, 0.027, d - 0.163, 4.0, self.wall)
            for z, h in ((0.157, 0.226), (3.587, 0.153)):
                q.box(-0.09, 0.5 * d, z, 0.093, d - 0.265, h, m.graphite)
                q.box(-0.139, 0.5 * d, z - 0.013, 0.018, d - 0.226, 0.043, self.edge)
            # Seat clamps face out where the abutting bay is absent.
            for i in range(1, d):
                q.box(0.078, i, 2.0, 0.014, 0.079, 3.891, m.graphite)
                for z in (0.238, 1.079, 3.082, 3.814):
                    q.box(0.085, i, z, 0.009, 0.137, 0.122, self.edge)
                q.box(-0.095, i, 2.019, 0.033, 0.035, 3.821, self.skin)
            q.box(0.064, d * 0.5, 0.238, 0.042, d - 0.325, 0.205, m.graphite)
            q.box(0.064, d * 0.5, 3.934, 0.042, d - 0.325, 0.155, m.graphite)
        for z, h in ((0.152, 0.218), (3.653, 0.104)):
            m.box(0.0, self.back, z, w - 0.33, 0.088, h, self.skin)
            m.box(0.0, self.back - 0.046, z, w - 0.35, 0.024, 0.034, self.edge)
        for n in range(w):
            m.box(n + 0.5 - w * 0.5, d - 0.014, 2.427, 0.934, 0.019, 2.822, self.wall, cut=0.006)
            m.box(n + 0.5 - w * 0.5, d - 0.014, 0.491, 0.934, 0.017, 0.957, m.graphite)
        # Narrow, inset floor scores follow the usable approach. Real floor
        # support remains continuous under both the scores and threshold.
        m.box(0.0, d * 0.5, 0.0416, w - 0.379, d - 0.268, 0.005, self.floor)
        for i in range(d + 1):
            y = 0.175 + i * (d - 0.397) / d
            m.box(0.0, y, 0.044, w - 0.409, 0.012, 0.003, m.tire)
        for sign in (-1.0, 1.0):
            x = self.x + sign * (0.5 * self.width - 0.084)
            m.box(x, 0.5 * self.reach, 0.044, 0.028, self.reach - 0.013, 0.004, self.edge)
            for i in range(int(2 * self.reach)):
                m.box(x, 0.239 + i * 0.486, 0.046, 0.052, 0.084, 0.0023, m.steel)
        # A suspended service rail closes each ceiling at the slab underside.
        for i in range(d):
            y = 0.176 + (i + 0.5) * (d - 0.333) / d
            m.box(0.0, y, 3.981, w - 0.3, (d - 0.333) / d - 0.015, 0.118, self.wall, cut=0.044)
            m.box(0.0, y, 3.922, w - 0.291, 0.081, 0.163, self.skin)
        for side in (-1.0, 1.0):
            x = side * (w * 0.5 - 0.332)
            m.box(x, d * 0.5, 3.861, 0.291, d - 0.198, 0.213, m.graphite, cut=0.037)
            m.box(x, d * 0.5, 3.753, 0.134, d - 0.208, 0.023, self.edge)

    def reveal(self):
        """Both canopies seat at their original hardpoints above the main span."""
        m = self.m
        for sign in (-1.0, 1.0):
            post = m.moved(x=sign * (self.w * 0.5 - 0.174), y=0.083)
            post.box(0.0, 0.0, 2.048, 0.258, 0.28, 4.082, self.skin, True, cut=0.041)
            post.box(0.0, -0.133, 1.599, 0.111, 0.029, 2.777, m.tire)
            post.box(0.0, -0.152, 1.592, 0.031, 0.015, 2.391, self.edge)
            for z, h in ((0.214, 0.339), (3.207, 0.164), (2.813, 0.09)):
                post.box(0.0, -0.014, z, 0.285, 0.323, h, self.edge, cut=0.043, segments=2)
            post.box(0.0, -0.143, 2.447, 0.075, 0.048, 0.348, self.hue, cut=0.017)
        left = self.x - self.width * 0.5 - 0.033
        span = left + self.w * 0.5 - 0.147
        m.box(left - 0.5 * span, 0.116, 1.596, span, 0.311, 3.15, self.skin, True, cut=0.027)
        for x, s in ((left - 0.041, -1.0), (self.j, 1.0)):
            q = m.moved(x, 0.127)
            q.box(0.0, 0.0, 1.587, 0.129, 0.373, 3.146, m.graphite, True, cut=0.029)
            q.box(0.0, -0.177, 1.563, 0.109, 0.047, 2.931, self.edge, cut=0.012)
            q.box(0.049 * s, -0.192, 1.607, 0.042, 0.042, 2.702, self.skin, cut=0.011)
            q.box(-0.018 * s, -0.193, 1.686, 0.031, 0.031, 2.294, self.hue, cut=0.009)
            for z in (0.194, 1.232, 2.536):
                q.box(0.0, -0.189, z, 0.147, 0.082, 0.099, self.skin, cut=0.021)
            q.box(0.0, -0.238, 1.235, 0.073, 0.027, 0.042, m.steel)
        # An insulated bulkhead gasket, radius front and a floor guide.
        m.box(self.x, 0.117, 2.816, self.width + 0.323, 0.383, 0.412, self.skin, True, cut=0.049)
        m.box(self.x, 0.141, 2.601, self.width + 0.135, 0.281, 0.077, m.tire, cut=0.031)
        m.box(self.x, 0.124, 2.559, self.width - 0.096, 0.081, 0.026, self.diffuse, cut=0.019)
        m.box(self.x, 0.109, 0.044, self.width + 0.166, 0.227, 0.016, self.edge, cut=0.016)
        for i in range(7):
            m.box(self.x + (i - 3) * 0.109, 0.095, 0.052, 0.057, 0.148, 0.003, m.graphite)
        # Conceal the junction with the upper storey, leaving depth for the
        # individual trade crests and a different window profile in each bay.
        m.box(0.0, 0.159, 3.501, self.w - 0.296, 0.311, 1.117, self.skin, True, cut=0.021)
        m.box(0.0, 0.006, 3.694, self.w - 0.44, 0.046, 0.079, self.edge, cut=0.014)
        m.box(0.0, 0.305, 3.426, self.w - 0.361, 0.083, 0.933, self.wall, cut=0.013)
        m.box(0.0, 0.345, 3.157, self.w - 0.39, 0.038, 0.06, self.edge)
        q = m.elevation(self.x, 0.032, 3.169)
        if self.name in ("apothecary", "dive", "chart"):
            n = 30 if self.name == "dive" else 8 if self.name == "apothecary" else 6
            q.drum(0.0, 0.0, 0.049, 0.526, 0.508, 0.106, m.graphite, n)
            q.drum(0.0, 0.0, 0.102, 0.451, 0.443, 0.045, m.tire, n)
        else:
            for p in (-1.0, 1.0):
                z = q.moved(x=p * 0.17)
                z.box(0.0, 0.0, 0.058, 0.092, 0.953, 0.125, m.graphite, cut=0.022)
                z.box(0.0, 0.0, 0.109, 0.126, 0.064, 0.032, self.edge, cut=0.011)
        self.crest = q.moved(z=0.121)
        # Hidden grazing lamp under the cornice of the mark.
        self.crest.box(0.0, -0.513, -0.029, 0.706, 0.05, 0.115, m.graphite, cut=0.019)
        self.crest.box(0.0, -0.536, 0.0, 0.57, 0.033, 0.041, self.hue, cut=0.012)
        m.fixture(
            "mark", (self.x, -0.101, 2.579), (0.0, -0.325, -0.946), (0.451, 0.039), 249, 2.27, self.spill
        )

    def till(self):
        m = self.m
        w = self.width + 0.096
        d = {4: 0.264, 6: 0.302, 8: 0.421}[self.w]
        self.bar = lower(m, self.x, self.reach + d * 0.5 + 0.031, w, d, 1.013, self.skin, self.top, self.edge)
        # Cut hardware is recessed below the roll-out. Preserve the stop
        # against the whole visitor width, including the narrowest drawer.
        count = max(1, round((w - 0.17) / 0.73))
        pitch = (w - 0.17) / count
        for j in range(count):
            f = m.elevation(self.x + (j + 0.5 - count * 0.5) * pitch, self.reach + 0.043, 0.476)
            if self.name == "apothecary":
                arc(f, 0.0, 360.0, 0.151, 0.015, self.edge, 0.006, 24, 0.172)
                for s in (-1.0, 1.0):
                    q = f.moved(side=s)
                    curve(
                        q,
                        (0.0, -0.099),
                        (0.0, 0.012),
                        (0.089, 0.027),
                        (0.089, 0.099),
                        0.012,
                        self.edge,
                        0.005,
                    )
            elif self.name == "chart":
                for i in range(6):
                    q = f.moved(yaw=i * 30.0)
                    q.box(0.0, 0.0, 0.004, 0.009, 0.354 if i % 3 else 0.426, 0.018, self.edge)
                f.ring(0.0, 0.0, 0.014, 0.146, 0.146, 0.013, 0.02, m.bronze, 18)
                f.drum(0.0, 0.0, 0.017, 0.052, 0.052, 0.028, m.steel, 8)
            elif self.name == "oven":
                for s in (-1.0, 1.0):
                    q = f.moved(yaw=45.0 * s)
                    q.box(0.0, 0.0, 0.004, 0.431, 0.031, 0.019, self.edge, cut=0.011)
                    for x in (-0.13, 0.13):
                        q.drum(x, 0.0, 0.016, 0.027, 0.027, 0.017, m.brass, 7)
                f.drum(0.0, 0.0, 0.019, 0.066, 0.066, 0.024, m.red, 11)
            elif self.name == "cast":
                f.plate(0.473, 0.274, 0.011, m.graphite, 0.044)
                for i in range(6):
                    q = f.moved((i - 2.5) * 0.061, 0.0, 0.012, yaw=-17.0)
                    q.box(0.0, 0.0, 0.003, 0.046, 0.181, 0.024, m.orange if i == j else m.tire, cut=0.013)
            elif self.name == "chandler":
                for i in range(3):
                    y = -0.107 + i * 0.117
                    f.box(0.0, y, 0.008, 0.589, 0.059, 0.021, m.wood, cut=0.018)
                    for s in (-1.0, 1.0):
                        f.drum(0.232 * s, y, 0.021, 0.017, 0.017, 0.013, self.edge, 6)
            else:
                f.plate(0.568, 0.332, 0.011, m.cobalt, 0.044)
                f.banding(0.527, 0.283, 0.019, 0.022, m.steel, 0.032)
                for i in range(6):
                    f.box(
                        (i - 2.5) * 0.059,
                        0.0,
                        0.016,
                        0.041,
                        0.173,
                        0.021,
                        m.steel if i % 2 else m.tire,
                        cut=0.011,
                    )
        q = self.bar.moved(w * 0.32, 0.0, yaw=-18)
        # Rotating payment head and a flanged press-stud at the counter lip.
        q.drum(0.0, 0.0, 0.018, 0.102, 0.102, 0.043, m.graphite, 13)
        q.drum(0.0, 0.0, 0.059, 0.055, 0.055, 0.071, self.edge, 12)
        face = q.moved(z=0.113).pitched(31.0)
        face.plate(0.227, 0.172, 0.026, m.tire, 0.032)
        face.box(0.0, 0.0, 0.025, 0.177, 0.118, 0.013, m.cobalt, cut=0.019)
        for j in range(3):
            face.box(
                -0.015,
                0.025 - j * 0.023,
                0.032,
                0.11 - 0.021 * j,
                0.007,
                0.004,
                self.hue if j == 0 else m.steel,
            )
        face.box(0.048, 0.0, 0.032, 0.023, 0.068, 0.004, self.diffuse)
        self.bar.box(-w * 0.298, -0.019, 0.005, 0.267, 0.163, 0.017, m.tire, cut=0.033)
        for i in range(3):
            self.bar.drum(
                -w * 0.298 + (i - 1) * 0.069,
                -0.019,
                0.016,
                0.027,
                0.027,
                0.011,
                self.edge if i else self.hue,
                10,
            )

    def task(self, x, y, z, width, *, shade=None, lumens=None, aim=0.0, key="task", tone=None):
        """A hanging channel aimed slightly into the public or working space."""
        q = self.m.moved(x, y, z)
        q.box(0.0, 0.0, 3.936 - z, width + 0.176, 0.176, 0.161, q.graphite, cut=0.029)
        for s in (-1.0, 1.0):
            u = s * width * 0.41
            q.beam((u, 0.0, 0.0), (u, 0.0, 3.938 - z), 0.036, self.edge, n=7)
            q.drum(u, 0.0, 0.073, 0.046, 0.046, 0.077, q.steel, 9)
        a = q.pitched(aim)
        a.box(0.0, 0.0, 0.014, width + 0.145, 0.269, 0.123, shade or self.skin, cut=0.04, segments=2)
        a.box(0.0, 0.0, -0.053, width + 0.059, 0.242, 0.04, q.graphite, cut=0.036)
        a.box(0.0, 0.0, -0.074, width, 0.188, 0.037, self.diffuse, cut=0.031)
        a.fixture(
            key,
            (0.0, 0.0, -0.112),
            (0.0, 0.0, -1.0),
            (width - 0.029, 0.163),
            lumens or round(self.w * self.d * 111.0),
            3.522 + self.d * 0.267,
            tone or self.color,
        )


def halo(q, r, slot, n=24, d=0.036):
    dish(q, r, d, slot, 0.031, n)


def arch(q, w, h, rise, thick, frame, strip, n=18, trim=0.093):
    """Curved spandrel profile above a genuinely open market hatch."""
    from math import sin, cos, pi

    edge = [(-0.5 * w * cos(t * pi / n), rise * sin(t * pi / n)) for t in range(n + 1)]
    z = thick * 0.5
    for (a, b), (c, d) in zip(edge, edge[1:]):
        poly = ((a, b), (c, d), (c, h), (a, h))
        q.loft([[(x, y, v) for x, y in poly] for v in (-z, z)], frame)
    line(q, edge, trim, strip, z, n=8)
    return edge


def pair(q, r, w, slot, n=18):
    """Concentric stepped ferrule around a dial or service flange."""
    q.lathe(
        [(-0.006, r), (0.013, r), (0.022, r - 0.011), (0.026, r - w), (0.0, r - w), (-0.006, r)],
        slot,
        n,
        False,
    )


def needle(q, r, angle, shell, hand, tick, n=16):
    """Survey scale on a machined dial, face normal along +Z."""
    q.drum(0.0, 0.0, 0.004, r, r, 0.033, shell, n)
    q.drum(0.0, 0.0, 0.023, 0.861 * r, 0.861 * r, 0.018, q.enamel, n)
    q.ring(0.0, 0.0, 0.029, r, 0.99 * r, r * 0.093, 0.025, shell, n)
    for i in range(9):
        p = q.moved(yaw=127.0 - i * 31.0)
        p.box(0.0, 0.701 * r, 0.032, 0.044 * r, 0.149 * r, 0.005, tick if i < 7 else hand)
    p = q.moved(yaw=angle)
    p.box(0.0, 0.224 * r, 0.037, 0.071 * r, 0.819 * r, 0.007, hand)
    p.drum(0.0, 0.0, 0.037, 0.136 * r, 0.136 * r, 0.013, q.graphite, 9)
