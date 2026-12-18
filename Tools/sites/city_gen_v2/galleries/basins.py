"""Raised court gardens, just inside the two west threshold walks.

These castings frame the route from the foot of the stairs to the crossing.
Both sides of the sweeping cap and each overhanging seat have a matching
simple walking solid. The shrubs, grout, reeds and drainage remain visual.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, pi, tau, hypot, radians
from random import Random

from ..harbour import metal
from .ripples import cell, lamp
from .shapes import SOIL, CEDAR, SCREE


def band(r1, r2, h1, h2):
    # Clockwise in the radial section. The sweep follows the rim CCW.
    return ((r1, h1), (r1, h2), (r2, h2), (r2, h1))


@dataclass(frozen=True)
class Basin:
    a: float
    b: float
    at: tuple
    trees: tuple
    lamps: tuple
    seed: int

    @property
    def long(self):
        return self.a > 4.0

    def coord(self, t, offset=0.0):
        # Instead of scaling radii, move along the surface normal at the seam.
        # This keeps rail / seat depths the same across the tighter turns.
        c, s = cos(t), sin(t)
        w = self.b * (1.0 + 0.114 * c)
        u, v = w * c - 0.114 * self.b * s * s, self.a * s
        k = offset / hypot(u, v)
        return self.a * c + k * u, w * s + k * v

    def lip(self, x, y):
        return 0.764 + 0.179 * (x / self.a) ** 2 - 0.042 * y / self.b

    def soil(self, x, y):
        return self.lip(x, y) - 0.062 + 0.015 * cos(4.61 * x - 3.7 * y) + 0.021 * sin(2.03 * x + 3.59 * y)

    def sweep(self, q, shape, slot, a=0.0, b=tau, n=96, *, relative=False, solid=False):
        sections = []
        for j in range(n + 1):
            t = a + (b - a) * j / n
            dz = self.lip(*self.coord(t)) if relative else 0.0
            sections.append([(*self.coord(t, r), z + dz) for r, z in shape])
        q.loft(sections, slot, solid, caps=(b - a < tau - 0.0001))

    def ring(self, r, z, n=96):
        out = []
        for k in range(n):
            x, y = self.coord(tau * k / n, r)
            out.append((x, y, z(x, y) if callable(z) else z))
        return out

    def inside(self, x, y, d):
        u = x / (self.a - d)
        v = y / (self.b * (1.0 + 0.114 * x / self.a) - d)
        return u * u + v * v < 1.0

    def _sill(self, q):
        # Ventilated plinth. The night band is recessed behind its top drip.
        q.loft(
            (
                self.ring(-0.014, -0.027),
                self.ring(-0.014, 0.052),
                self.ring(-0.056, 0.094),
                self.ring(-0.056, 0.227),
            ),
            q.graphite,
        )
        self.sweep(q, band(-0.04, 0.005, 0.022, 0.061), q.bronze)
        self.sweep(q, band(-0.061, -0.047, 0.094, 0.123), q.lit)
        self.sweep(
            q,
            ((-0.083, 0.114), (-0.083, 0.236), (0.015, 0.236), (0.015, 0.201), (-0.011, 0.156)),
            metal.STONE,
        )
        self.sweep(q, band(-0.11, 0.018, 0.196, 0.219), q.brass)
        q.loft(
            [self.ring(-0.074, 0.205), self.ring(-0.074, lambda x, y: self.lip(x, y) - 0.061)],
            q.graphite,
            caps=False,
        )
        # Courses of carved stone stop short of one another, exposing the joint.
        panels = 30 if self.long else 24
        step = tau / panels
        for j in range(panels):
            a, b = step * j, step * (j + 1)
            sections = []
            for t in (a + 0.0035, a + step * 0.25, a + step * 0.5, a + step * 0.75, b - 0.0035):
                h = self.lip(*self.coord(t))
                sections.append(
                    [
                        (*self.coord(t, r), z)
                        for r, z in (
                            (-0.091, 0.233),
                            (-0.091, h - 0.062),
                            (-0.009, h - 0.062),
                            (0.013, h - 0.089),
                            (0.013, 0.294),
                            (-0.019, 0.233),
                        )
                    ]
                )
            end = min(j, panels - j - 1, abs(j - panels // 2), abs(j - panels // 2 + 1))
            q.loft(sections, metal.STONE if end > 1 else q.cobalt)
            if end > 1:
                continue
            self.sweep(q, band(0.008, 0.029, 0.348, 0.389), q.bronze, a + 0.004, b - 0.004, 5)
            self.sweep(q, band(0.011, 0.026, 0.414, 0.433), q.brass, a + 0.005, b - 0.005, 5)
            for k in range(3):
                t = a + step * (k + 1) / 4.0
                self.sweep(
                    q, band(0.007, 0.031, -0.281, -0.136), q.brass, t - 0.011, t + 0.011, 2, relative=True
                )
        self.sweep(
            q, ((-0.144, -0.098), (-0.144, -0.035), (0.053, -0.035), (0.037, -0.099)), q.bronze, relative=True
        )
        self.sweep(
            q,
            (
                (-0.151, -0.099),
                (-0.151, -0.012),
                (-0.132, 0.0),
                (0.031, 0.0),
                (0.058, -0.021),
                (0.058, -0.053),
                (0.002, -0.077),
            ),
            q.brass,
            relative=True,
        )
        self.sweep(q, band(-0.109, 0.009, -0.012, 0.002), q.timber, relative=True)

    def _seat(self, q, side):
        # Slats follow the bend in plan. Each brass cleat straddles a seam.
        s = pi * 0.5 if side == 1 else pi * 1.5
        tilt = 0.14 if self.long else -0.081
        span = 0.643 if (side > 0) != self.long else 0.536
        a = s - span + tilt
        b = s + span + tilt
        bo = 22 if self.long else 17
        self.sweep(q, band(0.006, 0.52, 0.338, 0.394), q.graphite, a, b, 2 * bo)
        self.sweep(q, band(0.502, 0.526, 0.344, 0.372), q.brass, a, b, 2 * bo)
        self.sweep(q, band(0.471, 0.505, 0.322, 0.341), q.lit, a, b, 2 * bo)
        for start, end in ((a, a + 0.029), (b - 0.029, b)):
            self.sweep(q, band(0.027, 0.544, 0.341, 0.458), q.bronze, start, end, 2)
            self.sweep(q, band(0.054, 0.531, 0.448, 0.466), q.brass, start + 0.005, end - 0.005, 2)
        step = (b - a - 0.064) / bo
        for k in range(bo):
            t = a + 0.032 + k * step
            self.sweep(
                q,
                (
                    (0.025, 0.382),
                    (0.025, 0.45),
                    (0.044, 0.464),
                    (0.517, 0.464),
                    (0.535, 0.446),
                    (0.535, 0.387),
                ),
                q.timber,
                t + 0.00125,
                t + step - 0.00125,
                2,
            )
        divisions = 6 if self.long else 5
        for i in range(divisions):
            t = a + 0.012 + (b - a - 0.024) * i / (divisions - 1)
            self.sweep(
                q,
                ((-0.066, 0.08), (-0.066, 0.352), (0.517, 0.352), (0.517, 0.312), (0.174, 0.08)),
                q.bronze,
                t - 0.011,
                t + 0.011,
                2,
            )
            self.sweep(
                q,
                ((0.152, 0.091), (0.456, 0.299), (0.47, 0.279), (0.165, 0.07)),
                q.brass,
                t - 0.007,
                t + 0.007,
                2,
            )
        # Players can land on the slats. Follow the projecting surface rather
        # than using one enlarged body bound and trapping a foot in thin air.
        self.sweep(q, band(-0.021, 0.528, 0.316, 0.462), -1, a, b, bo, solid=True)

    def _soil(self, q):
        outer = self.ring(-0.11, self.soil)
        tiers = []
        for i in range(14, 0, -1):
            k = i / 14.0
            tiers.append([(x * k, y * k, self.soil(x * k, y * k)) for x, y, _ in outer])
        tiers.append([(0.0, 0.0, self.soil(0.0, 0.0))] * len(outer))
        q.loft(tiers[:-1], SOIL, caps=False)
        for i in range(len(outer)):
            q.face((tiers[-2][i - 1], tiers[-2][i], tiers[-1][i]), SOIL)

        # A single closed volume joins the same raised lip with the walking
        # surface. Match the radial crown of the soil, never the flower tips.
        # The rolled cap overhangs the seat by 58 mm. Keep its exact
        # projected edge so a boot on the overhang lands on the brass,
        # not the much lower seat slats.
        def lip(r, dz):
            return [
                (*self.coord(t, r), self.lip(*self.coord(t)) + dz)
                for t in (tau * k / 96.0 for k in range(96))
            ]

        rings = [
            self.ring(-0.017, -0.022),
            self.ring(0.009, 0.301),
            lip(0.058, -0.044),
            lip(0.058, -0.021),
            lip(0.031, 0.0),
            lip(-0.132, 0.0),
            lip(-0.151, -0.012),
            self.ring(-0.151, self.soil),
        ]
        # Avoid doubling back under the lip. The middle rings follow
        # the original soil contours at every other radial tier.
        rings.extend(tiers[1:-1:2])
        q.loft(rings, -1, True, caps=False)
        q.face(list(reversed(rings[0])), -1, True)
        for i in range(len(rings[-1])):
            q.face([rings[-1][i - 1], rings[-1][i], tiers[-1][0]], -1, True)

    def protected(self, x, y, margin):
        return any(hypot(px - x, py - y) < margin + 0.226 for px, py in self.lamps) or any(
            hypot(px - x, py - y) < margin + 0.183 * k for px, py, _, k in self.trees
        )

    def _stones(self, q):
        rng = Random(self.seed)
        u = rng.uniform
        for i in range(386):
            x = u(-self.a, self.a)
            y = u(-self.b, self.b)
            if not self.inside(x, y, 0.31) or self.protected(x, y, 0.052):
                continue
            r = u(0.028, 0.068)
            key = CEDAR if i % 3 else (SCREE if i % 21 == 0 else metal.GRIT)
            cell(
                q,
                x,
                y,
                self.soil(x, y) - 0.006,
                r,
                r * u(0.327, 0.763),
                r * u(0.417, 0.789),
                key,
                rng,
                5,
                yaw=u(-177.0, 179.0),
            )
        # Occasional rough stone outcrops beneath the larger shrubs
        for x, y, _, _ in self.trees:
            a = u(0.1, tau)
            for j in range(11):
                t = a + 0.46 * j
                r = u(0.191, 0.377) if j % 5 == 0 else u(0.069, 0.181)
                u0 = x + (0.237 + r) * cos(t)
                v0 = y + (0.237 + r) * sin(t)
                if self.inside(u0, v0, 0.199 + r) and not self.protected(u0, v0, r):
                    cell(
                        q,
                        u0,
                        v0,
                        self.soil(u0, v0) - 0.016,
                        r,
                        r * u(0.584, 0.812),
                        r * u(0.47, 1.12),
                        metal.GRIT if j % 4 else SCREE,
                        rng,
                        9 if j % 5 == 0 else 6,
                        yaw=u(-40.0, 131.0),
                    )
        for x, y in self.lamps:
            lamp(q, x, y, self.soil(x, y) - 0.06, 0.177, u(-79.0, 89.0))

    def build(self, q):
        self._sill(q)
        for k in (-1, 1):
            self._seat(q, k)
        self._soil(q)
        self._stones(q)

    def plants(self):
        for j, (x, y, a, k) in enumerate(self.trees):
            yield ("quince" if (j % 2 == 1) != self.long else "broom"), x, y, self.soil(x, y) - 0.059, a, k
        rng = Random(self.seed + 73)
        u = rng.uniform
        taken = []
        for j in range(900):
            x = u(-self.a, self.a)
            y = u(-self.b, self.b)
            if not self.inside(x, y, 0.476) or self.protected(x, y, 0.21):
                continue
            if any(hypot(a - x, b - y) < 0.414 for a, b in taken):
                continue
            family = (
                ("mallow", "maiden", "clover")
                if sin(x + 1.47 * y) > 0.12
                else ("mat", "maiden", "clover", "mat", "maiden")
            )
            species = family[j % len(family)]
            k = u(0.789, 1.281)
            if species == "maiden" and abs(y) > 0.75:
                k *= 0.87
            taken.append((x, y))
            # Curling reeds are rooted 18 mm below their pivot. Leave the
            # deeper allowance on the wider, less flexible spreading plants.
            depth = 0.019 if species == "mat" else 0.032
            yield species, x, y, self.soil(x, y) - depth, u(-177.0, 175.0), k
            if len(taken) >= (48 if self.long else 41):
                return


SUN = Basin(
    3.893,
    1.682,
    (-54.443, 301.109, 3.64, 7.06),
    ((-1.743, 0.313, -67.0, 1.054), (0.579, -0.21, 97.0, 1.308), (2.24, 0.257, -179.0, 0.728)),
    ((-2.656, -0.583), (1.861, 0.873)),
    11637,
)
LEE = Basin(
    4.746,
    1.584,
    (-54.417, 322.417, 3.64, -26.28),
    (
        (-2.119, -0.267, 174.0, 1.14),
        (-0.296, 0.165, 71.0, 0.86),
        (1.395, -0.057, -40.0, 1.041),
        (2.943, 0.129, 17.0, 0.691),
    ),
    ((-0.584, -0.961), (3.017, 0.709)),
    172801,
)
BASINS = (("sun", SUN), ("lee", LEE))


def positions():
    for name, bed in BASINS:
        yield name, bed.at, 1.0
        x, y, z, yaw = bed.at
        c, s = cos(radians(yaw)), sin(radians(yaw))
        for plant, u, v, h, a, k in bed.plants():
            yield plant, (x + u * c - v * s, y + v * c + u * s, z + h, a + yaw), k
