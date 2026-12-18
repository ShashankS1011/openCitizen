"""Cloud orchard plantings. Curved, charted blades grow from tapered limbs.

Canopy material, chart allocation and normals match the city's foot gardens.
Trees are site-anchored. The collision copy follows the trunk and primary
forks, leaving the understory open.
"""

from __future__ import annotations

from collections import defaultdict
from math import cos, pi, sin
from random import Random

import numpy as np

from ..kharis_windworks.clay import path
from ..meridian_conservatory.casting import UP
from ..meridian_conservatory.nursery import curled, heading


class Graft:
    def __init__(self, p, seed, *, close=False):
        self.p = p
        self.rand = Random(seed)
        self.close = close
        self.leaves = defaultdict(list)

    def blade(self, tip, a, reach, rise, camber, half, *, broad=True):
        rng = self.rand
        size = (8, 5) if self.close and reach > 0.364 else (6, 3) if self.close else (5, 3)
        self.leaves[size].append(
            (
                tip,
                a,
                reach,
                rise,
                camber,
                half,
                rng.uniform(-0.217, 0.235) * reach,
                rng.uniform(-0.541, 0.448),
                rng.uniform(-0.753, 0.926),
                rng.randrange(8),
                rng.choice((0, 1, 1, 2, 2, 3)),
                int(broad),
            )
        )

    def cluster(self, tip, a, span, quantity, *, young=False):
        rng = self.rand
        for j in range(quantity):
            angle = a + j * 2.399963 + rng.uniform(-0.31, 0.44)
            tilt = j / quantity
            k = span * rng.uniform(0.726, 1.134)
            self.blade(
                tip,
                angle,
                k * (1.0 - 0.45 * tilt),
                k * (-0.386 + 0.972 * tilt + rng.uniform(-0.33, 0.262)),
                k * rng.uniform(0.111, 0.266),
                k * rng.uniform(0.182, 0.273),
                broad=not young,
            )

    def rosette(self, at, a, width, quantity=9):
        rng = self.rand
        for j in range(quantity):
            angle = a + 2.399963 * j
            t = j / quantity
            size = width * rng.uniform(0.77, 1.18)
            self.blade(
                at,
                angle,
                size * (1.0 - 0.62 * t),
                size * (t * 1.35 - 0.096),
                size * rng.uniform(0.117, 0.457),
                size * rng.uniform(0.093, 0.192),
                broad=j % 3 == 0,
            )

    def finish(self):
        if not self.p.collision:
            for size, items in self.leaves.items():
                curled(self.p, items, *size)
        self.leaves.clear()

    def tree(self, root, height, radius, yaw, kind=0):
        """An airy multi-leader pear or a flatter, wider shelter tree."""
        origin = np.asarray(root)
        rng = self.rand
        up = height * UP
        drift = heading(yaw) * radius
        trunk = path(
            origin - 0.073 * UP,
            origin + 0.173 * up + 0.247 * drift,
            origin + 0.411 * up - 0.373 * drift,
            origin + 0.624 * up - 0.117 * drift,
            origin + 0.873 * up + 0.077 * drift,
            n=14,
        )
        p = self.p
        close = self.close
        p.tube(trunk, np.linspace(0.053, 0.012, 14) * height, "timber", n=12 if close else 7)
        if close:
            # Root flares and a bark seam draw the trunk into the planter.
            for i in range(5):
                ray = heading(yaw + 2 * pi * i / 5.0)
                toe = origin + ray * rng.uniform(0.198, 0.322) * radius
                ends = path(toe - 0.062 * UP, toe + 0.168 * UP, trunk[2] + ray * 0.147, trunk[3], n=6)
                p.tube(ends, np.linspace(0.028, 0.043, 6) * height, "timber", 8)
        count = 9 if close else 7
        leaders = 3 if close else 2
        twig_count = 11 if close else 9
        heights = [rng.uniform(-0.064, 0.072) for _ in range(count)]
        if not p.collision:
            self.cluster(trunk[-1], yaw, 0.34 * radius, twig_count)
        for i in range(count):
            direction = yaw + i * 2.399963
            q = i / (count - 1)
            start = trunk[int(3 + q * 7)]
            breadth = radius * (0.657 if kind else 0.721) * (0.955 + 0.117 * sin(i) - 0.336 * q * q)
            ray = heading(direction) * breadth
            to = origin + (0.537 + 0.306 * q + heights[i]) * up + ray
            axis = path(start, start + ray * 0.454 + up * 0.128, to - ray * 0.294 - up * 0.133, to, n=6)
            p.tube(axis, height * np.linspace(0.027, 0.006, len(axis)), "timber", 8 if close else 5)
            # Use the same random sequence for the structural limbs in
            # both copies, including the future branches at other levels.
            if p.collision:
                continue
            self.cluster(axis[4], direction, 0.276 * radius, twig_count // 2, young=True)
            for j in range(leaders):
                r = heading(direction + (1 if j else -1) * 1.245)
                dz = (0.094 if j == 0 else 0.023) + rng.uniform(-0.045, 0.043)
                q0 = axis[j + 2]
                q1 = to + dz * up + r * rng.uniform(0.098, 0.222) * radius
                twig = path(q0, q0 + r * 0.25 * radius + up * 0.026, q1 - r * 0.044 * radius, q1, n=5)
                p.tube(twig, height * np.linspace(0.013, 0.004, len(twig)), "timber", 6 if close else 4)
                self.cluster(q1, direction + 2 * pi * j / leaders, radius * rng.uniform(0.374, 0.496), twig_count)
                if close:
                    self.cluster(twig[2], direction - 1.164 + 0.309 * j, 0.306 * radius, 6, young=True)
                    if i % 3 == j or (i < 3 and (i + 1) % 3 == j):
                        self.pod(twig[3], rng.uniform(0.147, 0.214), direction)

    def pod(self, tip, height, angle):
        a = self.p.place(tip, yaw=angle * 180 / pi)
        centre = np.array([0.067, 0.0, -0.173])
        a.tube(path((0.0, 0.0, 0.0), (0.049, 0.0, -0.041), centre, n=4), 0.009, "stem", 6)
        a.pot(
            centre,
            [
                (-height, 0.012),
                (-height * 0.744, 0.428 * height),
                (-height * 0.436, 0.488 * height),
                (-0.024, 0.367 * height),
                (0.013, 0.013),
            ],
            ["orange", "orange", "brass", "timber"],
            10,
        )


def garden(p, at, seed, *, main=True):
    """An elliptic water bed at the end of a covered, planted floor."""
    a = p.place(at)
    height = 4.046 + 0.483 * sin(seed) if main else 1.347
    r = 1.737 if main else 1.034
    a.pot(
        (0.0, 0.0, 0.0),
        [(-0.116, 0.623 * r), (0.23, 0.846 * r), (0.411, 0.956 * r), (0.691, r), (0.763, 0.947 * r)],
        "hull" if p.collision else ["cobalt", "timber", "hull", "brass"],
        18,
    )
    a.disc((0.0, 0.0, 0.742), 0.898 * r, 0.097, "shadow", 18, 0.0)
    plant = Graft(a, seed)
    if main:
        plant.tree((0.0, 0.0, 0.768), height, 2.161, seed * 0.491, kind=seed % 2)
    if p.collision:
        return
    for j in range(9):
        phi = 2 * pi * j / 9 + 0.081 * sin(seed * j)
        root = 0.769 * r * heading(phi) + UP * 0.778
        plant.rosette(root, phi, (0.579 if main else 0.39) * (0.976 + 0.19 * cos(phi + seed)), quantity=6)
        if j % 2 == 0:
            a.rod(
                (0.69 * r * cos(phi), 0.69 * r * sin(phi), 0.048),
                (r * cos(phi), r * sin(phi), 0.61),
                0.055,
                "blue",
                6,
            )
    if not main:
        for j in range(4):
            plant.rosette(
                0.203 * heading(2 * pi * j / 4.0) + UP * 0.758,
                j * 1.66,
                0.833 + 0.281 * cos(j + seed),
                quantity=12,
            )
    plant.finish()


def drape(p, seed, *, hanging=True):
    """An irrigated return trough and three or four hanging rows of vines."""
    p.tile((0.0, 0.0, 0.218), (2.683, 0.891, 0.537), "hull", 0.263, 0.0 if p.collision else 0.057, 2)
    if p.collision:
        return
    p.tile((0.0, 0.0, 0.492), (2.587, 0.828, 0.121), "timber", 0.251, 0.033, 1)
    p.tile((0.0, 0.0, 0.549), (2.391, 0.604, 0.048), "shadow", 0.183, 0.0, 1)
    p.block((0.0, -0.427, 0.169), (2.23, 0.087, 0.116), "brass")
    rng = Random(seed)
    plant = Graft(p, seed)
    for x in np.linspace(-1.047, 1.047, 6):
        base = np.array([x, 0.0, 0.556])
        plant.rosette(base, rng.random() * 2.0 * pi, rng.uniform(0.365, 0.566), quantity=7)
    for j in range(4 if hanging else 0):
        x = -0.947 + 0.635 * j
        y = rng.uniform(-0.726, -0.612)
        height = rng.uniform(-1.618, -0.464)
        branch = path(
            (x, -0.16, 0.55), (x - 0.047, -0.58, 0.739), (x + 0.036, y, 0.625), (x + 0.055, y, height), n=10
        )
        p.tube(branch, 0.031, "stem", n=5)
        for k in range(2, 10):
            turn = (-0.367 if k % 2 else 0.174 - pi) + rng.uniform(-0.334, 0.202)
            plant.blade(
                branch[k],
                turn,
                rng.uniform(0.141, 0.253),
                rng.uniform(-0.379, -0.157),
                rng.uniform(0.02, 0.091),
                rng.uniform(0.066, 0.125),
            )
    plant.finish()
