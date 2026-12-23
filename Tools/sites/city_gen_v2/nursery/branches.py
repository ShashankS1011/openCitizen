"""Forked bay, flowering broom and quince, plus four layers of ground flora."""

from __future__ import annotations

from math import sin, tau
from random import Random

import numpy as np

from . import charts
from .marsh import X, Z, Plant, flat, norm

SLOT = "MI_MeridianFoliage"
# Keep the crown of each species inside its predecessor's clearance cylinder.
# The common soil level and the old centre of rotation are both fixed.
ENVELOPES = {
    "quince": (1.065, -0.095, 1.86),
    "bay": (1.022, -0.049, 1.286),
    "broom": (0.921, -0.064, 1.406),
    "mallow": (0.436, -0.021, 0.641),
    "maiden": (0.736, -0.017, 0.594),
    "mat": (0.378, -0.018, 0.327),
    "clover": (0.389, -0.0115, 0.138),
}


def grid(points):
    rows, cols = points.shape[:2]
    i = (np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)).reshape(-1, 1)
    return (i + [0, 1, cols, cols, 1, cols + 1]).reshape(-1, 3)


def pick(points, t):
    i = min(len(points) - 2, int(t * (len(points) - 1)))
    return points[i] + (points[i + 1] - points[i]) * (t * (len(points) - 1) - i)


class Shrub(Plant):
    def __init__(self, name, sources):
        self.name = name
        self.rng = Random(27814 + tuple(ENVELOPES).index(name) * 291794)
        self.folder = sources
        self.count = {}
        self.pieces = []
        self.family = "branch"
        radius, bottom, height = ENVELOPES[name]
        getattr(self, name)()
        points = np.vstack([p for _, p, _, _, _ in self.pieces])
        r = np.linalg.norm(points[:, :2], axis=1).max()
        # Fit all shoots together. Only the buried root may be trimmed.
        stretch = np.array([radius / r, radius / r, height / points[:, 2].max()])
        for _, p, n, _, _ in self.pieces:
            p *= stretch
            p[:, 2] = np.maximum(p[:, 2], bottom)
            n[:] = norm(n / stretch)

    def stem(self, start, end, bow, radius, tip=0.0028, segments=5, sides=5, part="wood"):
        t = np.linspace(0.0, 1.0, segments + 1)[:, None]
        line = start + (end - start) * t + bow * (4.0 * t * (1.0 - t))
        # Grow the terminal bud beyond the insertion point. The first
        # blade crosses the taper even after Nanite position rounding.
        line = np.vstack([line, line[-1] + norm(line[-1] - line[-2]) * 1.92 * tip])
        t = np.vstack([t, [1.02]])
        forward = norm(np.gradient(line, axis=0))
        base = np.eye(3)[np.argmin(np.abs(forward).max(axis=0))]
        x = norm(np.cross(base, forward))
        y = np.cross(forward, x)
        u = np.linspace(0.0, 1.0, sides + 1)[None, :, None]
        ring = np.cos(tau * u) * x[:, None] + np.sin(tau * u) * y[:, None]
        R = (radius * (1.0 - t) + tip * t)[:, None]
        R[-1] = tip * 0.31
        surface = line[:, None] + ring * R
        surface[:, -1] = surface[:, 0]
        uv = np.zeros((*surface.shape[:2], 2))
        # The woody trunk margin and the green calathea petiole both
        # run along V. The latter is a living green stalk in the scan.
        if part == "wood":
            uv[:, :, 0] = 14.0 + u[0, :, 0] * 86.0
            uv[:, :, 1] = self.rng.uniform(760.0, 1000.0) - t * 723.0
            page = 1
        else:
            uv[:, :, 0] = 917.0 + u[0, :, 0] * 21.0
            uv[:, :, 1] = self.rng.uniform(486.0, 567.0) - t * 439.0
            page = 3
        self.family = part
        self.add(None, surface, charts.uv(page, uv), grid(surface), True)
        return line[:-1]

    def blade(
        self, base, yaw, length, breadth, rise, curl, twist, scan, steps=5, roll=0.0, crest=0.20, part="leaf"
    ):
        t, w, uv = charts.profile(self.folder, scan, steps)
        w = np.sign(w) * np.maximum(np.abs(w), 0.00065 / breadth)
        dx = flat(yaw)
        dy = flat(yaw + tau * 0.25)
        centre = base + length * (t * dx + (rise * t + curl * t * (1.0 - t)) * Z)
        side = norm(np.cross(dy, dx + (rise + curl * (1.0 - 2.0 * t)) * Z))
        bend = twist * t + roll
        across = dy * np.cos(bend) + side * np.sin(bend)
        face = side * np.cos(bend) - dy * np.sin(bend)
        # A keel and matching curved halves, no back-to-back cards.
        verts = centre[:, None] + breadth * (
            w[:, :, None] * across[:, None] + (crest * np.abs(w))[:, :, None] * face[:, None]
        )
        verts = verts[:, ::-1, :]
        self.family = part
        self.add(None, verts, uv[:, ::-1, :], grid(verts))

    def tree(self, *, spread, height, count, tiers, pairs, reach, width, colours):
        rng = self.rng
        root = np.array((0.0, 0.0, ENVELOPES[self.name][1] * 0.64))
        for i in range(count):
            yaw = 2.39996 * i + rng.uniform(-0.19, 0.19)
            tide = (i + 0.27) / count
            axis = flat(yaw)
            s = root + axis * rng.uniform(0.019, 0.069)
            end = (
                s
                + spread * (0.14 + 0.67 * tide) * axis
                + Z * height * (1.0 - 0.53 * tide) * rng.uniform(0.91, 1.12)
            )
            twist = flat(yaw + rng.choice((-1.33, 1.33)))
            arc = twist * rng.uniform(0.046, 0.116) + 0.124 * Z * (1.0 + tide) - axis * 0.044
            trunk = self.stem(s, end, arc, rng.uniform(0.024, 0.039), 0.0065, 8, 7)
            for j in range(tiers):
                progress = (j + rng.uniform(0.07, 0.81)) / tiers
                at = pick(trunk, 0.19 + 0.778 * progress)
                d = yaw + 2.405 * j + 0.71 * i + rng.uniform(-0.38, 0.38)
                side = flat(d)
                reach_out = rng.uniform(0.34, 0.58) * spread * (1.0 - 0.45 * progress)
                up = rng.uniform(0.15, 0.33) * height * (1.0 - 0.46 * progress)
                tip = at + side * reach_out + Z * up
                bow = -side * rng.uniform(0.004, 0.068) + Z * rng.uniform(0.011, 0.084)
                shoot = self.stem(at, tip, bow, 0.009, 0.0024, 5, 4)
                for k in range(pairs):
                    t = (k + 0.25) / pairs
                    joint = pick(shoot, 0.086 + 0.908 * t)
                    a = d + (-1 if k % 2 else 1) * rng.uniform(0.75, 1.57)
                    size = reach * rng.uniform(0.85, 1.18) * (1.0 - 0.26 * t)
                    # Alternate sides, leave some space along the shoot
                    # and follow the slightly upturned outer tips.
                    for turn in (0.0, tau * 0.5):
                        f = a + turn + rng.uniform(-0.13, 0.13)
                        leaf = rng.choice(colours)
                        if self.name == "quince" and rng.random() < 0.037:
                            leaf = rng.choice(("a1", "a2"))
                        self.blade(
                            joint,
                            f,
                            size,
                            size * width * rng.uniform(0.82, 1.09),
                            rng.uniform(-0.68, 0.34) + 0.46 * t,
                            rng.uniform(0.53, 1.42),
                            rng.uniform(-0.53, 0.53),
                            leaf,
                            steps=5,
                            roll=rng.uniform(-0.46, 0.46),
                            crest=rng.uniform(0.12, 0.33),
                        )
                self.blade(
                    pick(shoot, 0.975),
                    d,
                    0.87 * reach,
                    0.71 * reach * width,
                    rng.uniform(0.09, 0.91),
                    0.53,
                    0.36,
                    rng.choice(colours),
                )
                if self.name == "broom" and rng.random() < 0.71:
                    self.sun(tip + flat(d) * 0.076 + Z * 0.126, tip, rng.uniform(0.047, 0.059), 15)

    def quince(self):
        self.tree(
            spread=1.14,
            height=1.51,
            count=7,
            tiers=9,
            pairs=6,
            reach=0.181,
            width=0.389,
            colours=charts.QUINCE,
        )

    def bay(self):
        self.tree(
            spread=1.19, height=1.09, count=8, tiers=7, pairs=5, reach=0.231, width=0.219, colours=charts.BAY
        )

    def broom(self):
        self.tree(
            spread=1.08, height=1.19, count=9, tiers=5, pairs=4, reach=0.173, width=0.141, colours=charts.BAY
        )

    def sun(self, at, root, radius, count):
        rng = self.rng
        self.stem(root, at, np.array((0.006, 0.0, 0.001)), 0.0022, 0.0032, 3, 5, "stalk")
        for i in range(count):
            a = i * tau / count
            length = radius * rng.uniform(0.83, 1.11)
            self.blade(
                at,
                a,
                length,
                length * 0.205,
                rng.uniform(-0.31, 0.27),
                rng.uniform(0.05, 0.54),
                rng.uniform(-0.61, 0.61),
                rng.choice(charts.GOLD),
                4,
                part="ray",
            )
        # Sample the disk florets at the centre of a real flower.
        segments = 10
        u = np.linspace(0.0, tau, segments + 1)
        wheel = np.stack([np.cos(u), np.sin(u), np.zeros_like(u)], axis=1)
        outer = wheel * radius * 0.34 + at
        crown = at + Z * radius * 0.224
        verts = np.vstack([outer, crown])
        ix = np.array([(i, i + 1, segments + 1) for i in range(segments)])
        pts = charts.uv(2, np.vstack([wheel[:, :2] * 37.0, [0.0, 0.0]]) + [171.0, 320.0])
        self.family = "disk"
        self.add(None, verts, pts, ix)

    def mallow(self):
        rng = self.rng
        for i in range(24):
            age = (i + 0.35) / 24
            a = i * 2.4 + rng.uniform(-0.62, 0.62)
            axis = flat(a)
            base = axis * (0.02 + 0.07 * age) - Z * 0.011
            end = base + axis * age * 0.13 + Z * rng.uniform(0.86, 1.09) * (0.436 - 0.273 * age)
            petiole = self.stem(base, end, 0.018 * Z - axis * 0.039, 0.009, 0.004, 5, 6, "stalk")
            self.blade(
                pick(petiole, 0.965),
                a,
                rng.uniform(0.176, 0.269),
                rng.uniform(0.082, 0.126),
                0.746 - 1.36 * age,
                rng.uniform(0.36, 1.18),
                rng.uniform(-0.39, 0.39),
                rng.choice(charts.ORB),
                10,
                roll=rng.uniform(-0.42, 0.42),
                crest=rng.uniform(0.19, 0.34),
            )

    def maiden(self):
        rng = self.rng
        for i in range(13):
            age = (i + 0.5) / 13
            a = i * 2.4 + rng.uniform(-0.29, 0.29)
            axis = flat(a)
            base = axis * 0.091 - Z * 0.01
            length = rng.uniform(0.84, 1.07)
            end = base + axis * (0.143 + 0.49 * age) * length + Z * length * (0.56 - 0.486 * age)
            shoot = self.stem(
                base, end, Z * rng.uniform(0.18, 0.306) - axis * 0.119, 0.0051, 0.0016, 9, 4, "stalk"
            )
            for k in range(9):
                t = 0.24 + 0.76 * k / 9.0
                reach = rng.uniform(0.098, 0.149) * (0.49 + 0.55 * sin(3.741 * t - 0.49))
                for sign in (-1.0, 1.0):
                    self.blade(
                        pick(shoot, t + 0.013 * sign),
                        a + sign * (1.48 - 0.63 * t),
                        reach,
                        0.237 * reach,
                        0.13 + 0.44 * (1.0 - age) - 0.46 * t,
                        0.92,
                        rng.uniform(-0.43, 0.43),
                        rng.choice(charts.BAY),
                        4,
                        roll=rng.uniform(-0.33, 0.33),
                    )

    def mat(self):
        rng = self.rng
        for i in range(22):
            a = 2.401 * i
            age = (i + 0.12) / 22
            base = flat(a) * age * 0.192 - Z * 0.011
            for j in range(6):
                self.blade(
                    base,
                    a + j * 2.4,
                    rng.uniform(0.082, 0.156),
                    rng.uniform(0.021, 0.038),
                    rng.uniform(0.286, 1.36),
                    rng.uniform(0.74, 1.86),
                    rng.uniform(-0.72, 0.72),
                    rng.choice(charts.BAY),
                    7,
                    roll=rng.uniform(-0.313, 0.313),
                )
            if i % 3 == 1:
                self.sun(base + flat(a) * 0.086 + Z * rng.uniform(0.214, 0.262), base, 0.044, 10)

    def clover(self):
        rng = self.rng
        for i in range(40):
            a = 2.4 * i
            root = flat(a) * (0.043 + 0.236 * (i / 40) ** 0.5) - Z * 0.008
            at = root + flat(a) * rng.uniform(0.0, 0.047) + Z * rng.uniform(0.046, 0.10)
            self.stem(root, at, 0.005 * X, 0.0016, 0.0013, 2, 3, "stalk")
            for j in range(3):
                self.blade(
                    at,
                    a + j * tau / 3.0,
                    rng.uniform(0.036, 0.071),
                    0.027,
                    rng.uniform(-0.37, 0.64),
                    rng.uniform(0.27, 1.31),
                    rng.uniform(-0.72, 0.72),
                    rng.choice(charts.QUINCE),
                    4,
                    part="trefoil",
                )
