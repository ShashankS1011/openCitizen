"""Raised rain gardens with folded sail leaves and shore irises.

All foliage is physical. One integer chart interval per leaf drives the
existing two-sided civic foliage material. Petals and stems are solids.
"""

from __future__ import annotations

from collections import defaultdict
from math import cos, pi, sin
from random import Random

import numpy as np

from ..kharis_windworks.clay import _faces, path, point, unit
from .casting import UP, oval, sweep
from .landing import bowl


def heading(a):
    return np.array([cos(a), sin(a), 0.0])


def curled(p, items, rows, cols):
    """Transport the lamina across the tangent of a bent midrib.

    Batch by surface resolution. Independent normals at the base of each
    blade avoid shading joins between shoots in the same rosette.
    """
    roots = np.array([s[0] for s in items])[:, None, None, :]
    values = np.array([s[1:] for s in items]).T[:, :, None, None, None]
    angle, reach, rise, bow, half, side, roll, twist, age, light, broad = values
    a = point(np.cos(angle), np.sin(angle), 0.0)[..., 0, :]
    b = point(-np.sin(angle), np.cos(angle), 0.0)[..., 0, :]
    t = np.linspace(0.0, 1.0, rows)[None, :, None, None]
    u = np.linspace(-1.0, 1.0, cols)[None, None, :, None]
    sway = np.sin(pi * t)
    centre = roots + (reach * (t - 0.076 * sway)) * a + side * sway * b + (rise * t + bow * sway) * UP
    tangent = unit(np.gradient(centre, axis=1))
    rib = unit(np.cross(tangent, b))
    rim = np.cross(rib, tangent)
    hue = roll + twist * t
    cross = rim * np.cos(hue) + rib * np.sin(hue)
    normal = rib * np.cos(hue) - rim * np.sin(hue)
    shape = (0.047 + 0.953 * sway ** (0.69 - 0.20 * broad)) * (1.0 + (0.32 * broad - 0.15) * (t - 0.5))
    width = half * shape
    flutter = 0.068 * np.sin(t * pi * 7.0 + angle) * u**3
    # With short, strongly bowed blades a fully transported edge can
    # double back around the midrib. Keep the span and the midrib itself,
    # relaxing only the roll of a blade which would fold over.
    curl = u * (cross - b) + normal * (flutter - 0.257 * np.abs(u) + 0.147 * u * u)
    flat = centre + width * u * b
    relax = np.ones((len(items), 1, 1, 1))
    count = len(items)
    uv = np.concatenate(
        [
            np.broadcast_to(8.0 * broad + age + 0.114 + 0.764 * t, flat[..., :1].shape),
            light + 0.5 + 0.403 * shape * u,
        ],
        axis=-1,
    )
    k = rows * cols
    indices = (_faces(rows, cols)[None, :, ::-1] + k * np.arange(count)[:, None, None]).reshape(-1, 3)
    for _ in range(6):
        data = (flat + relax * width * curl).reshape(-1, 3)
        tri = data[indices]
        area = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        normals = np.zeros_like(data)
        for j in range(3):
            np.add.at(normals, indices[:, j], area)
        normals = unit(normals)
        agreement = np.sum(unit(area) * normals[indices].mean(1), axis=1)
        fold = agreement.reshape(count, -1).min(1) < 0.225
        if not np.any(fold):
            p._emit(data, normals, uv.reshape(-1, 2), indices, "leaf")
            return
        relax[fold] *= 0.51
    raise ValueError("Leaf edges cross a fold")


class Garden:
    def __init__(self, p, a, seed, warm):
        self.rng = Random(seed)
        self.a = a
        self.warm = warm
        rx, ry, y, soil, lip = bowl(a)
        self.rx, self.ry = rx, ry
        self.height = lip - soil
        self.p = p.place((0.0, y, soil))
        self.min_r = 0.401 * (1.0 + 0.134 * (a.count - 3))
        self.leaves = defaultdict(list)

    def ray(self, t):
        return ((cos(t) / self.rx) ** 2 + (sin(t) / self.ry) ** 2) ** -0.5

    def anchor(self, t, along=0.5):
        r = self.min_r + along * (self.ray(t) * 0.862 - self.min_r)
        return heading(t) * r - UP * 0.036

    def blade(self, root, a, length, half, rise, bow, *, broad=False, large=False, young=None):
        rng = self.rng
        r = (9, 5) if large else (6, 3) if broad else (7, 3)
        if young is None:
            young = rng.randrange(8)
        self.leaves[r].append(
            (
                root,
                a,
                length,
                rise,
                bow,
                half,
                length * rng.uniform(-0.23, 0.23),
                rng.uniform(-0.55, 0.456),
                rng.uniform(-0.86, 1.02),
                young,
                rng.choice((0, 1, 2, 2, 3)),
                int(broad),
            )
        )

    def flush(self):
        for (rows, cols), items in self.leaves.items():
            curled(self.p, items, rows, cols)

    def fringe(self):
        """Short grasses at the seat backs. Taller waves at the outer edge."""
        rng = self.rng
        for j in range({3: 16, 4: 26, 5: 32}[self.a.count]):
            t = j * 2.4 + rng.uniform(-0.183, 0.183)
            seat = self.anchor(t, rng.uniform(0.48, 0.898))
            factor = 1.0 + 0.211 * (self.a.count - 3)
            h = rng.uniform(0.29, 0.571) * factor * (1.0 + 0.38 * sin(t))
            for i in range(rng.randint(8, 14)):
                phi = i * 2.4 + rng.uniform(-0.44, 0.44)
                root = seat + heading(phi) * rng.uniform(0.012, 0.047)
                reach = rng.uniform(0.18, 0.36) * (1.0 + 0.159 * sin(t))
                rise = h * rng.uniform(0.38, 1.04)
                self.blade(
                    root,
                    phi,
                    reach,
                    reach * rng.uniform(0.065, 0.152),
                    rise,
                    rng.uniform(0.067, 0.183) * factor,
                    broad=i % 5 == 0,
                )

    def palm(self, t, factor):
        """A sheaf of broad curling blades arching towards the sun."""
        rng = self.rng
        root = self.anchor(t, 0.45)
        for i in range(rng.randint(9, 13)):
            phi = t + i * 2.399 + rng.uniform(-0.313, 0.313)
            v = heading(phi)
            shoot = root + v * rng.uniform(0.029, 0.069)
            reach = rng.uniform(0.3, 0.587) * factor
            h = rng.uniform(0.569, 1.077) * factor
            peak = (0.24 + 0.32 * max(cos(t - phi), 0.0)) * h
            joint = shoot + 0.206 * reach * v + peak * UP
            self.p.rod(shoot, joint + UP * 0.011, 0.011 * factor, "stem", n=5)
            self.blade(
                joint,
                phi,
                reach,
                0.14 * factor * rng.uniform(0.718, 1.15),
                h - peak,
                0.24 * factor,
                broad=True,
                large=True,
                young=rng.choice((0, 1, 2, 3, 5, 7)),
            )

    def spire(self, t, scale):
        """Long articulated upright carrying a staggered train of bracts."""
        rng = self.rng
        u = heading(t + rng.uniform(-0.8, 0.8))
        root = self.anchor(t, 0.33)
        h = rng.uniform(0.91, 1.367) * scale
        apex = root + h * UP + 0.144 * u
        stem = path(root, root + 0.73 * h * UP - 0.037 * u, apex, n=9)
        self.p.tube(stem, 0.0113 * scale, "stem", n=6)
        for i in range(3, 8):
            length = 0.153 * scale * rng.uniform(0.64, 1.11)
            a = t + i * 2.4
            direction = heading(a)
            seat = stem[i]
            tip = seat + direction * length + UP * 0.117 * scale
            shape = path(seat, seat + direction * 0.114 * scale - UP * 0.031 * scale, tip, n=5)
            profile = oval(
                np.array([0.024, 0.079, 0.081, 0.037, 0.005]) * scale,
                np.array([0.017, 0.053, 0.049, 0.025, 0.004]) * scale,
                n=7,
            )
            self.p.loft(sweep(shape, profile), "wine" if i < 6 else "orange")
            self.blade(seat, a + 0.751, 0.162 * scale, 0.035 * scale, 0.11 * scale, 0.043 * scale, broad=True)
        self.p.pot(apex, [(-0.083, 0.029), (0.017, 0.031), (0.076, 0.004)], "orange", n=7)

    def bell(self, t, scale):
        """Low folded irises. Each throat carries two staggered whorls."""
        rng = self.rng
        root = self.anchor(t, 0.52)
        h = rng.uniform(0.349, 0.824) * scale
        apex = root + h * UP + 0.097 * scale * heading(t + rng.uniform(-1.2, 1.2))
        p = self.p
        p.rod(root, apex, 0.009 * scale, "stem", n=5)
        v = p.place(apex)
        v.pot((0.0, 0.0, 0.0), [(-0.032, 0.007), (-0.015, 0.028), (0.026, 0.031), (0.046, 0.019)], "orange", n=7)
        for j in range(6):
            size = scale * rng.uniform(0.82, 1.09)
            leaf = v.place(yaw=j * 60.0 + 21.0 * sin(t))
            section = oval(
                np.array([0.024, 0.065, 0.096, 0.091, 0.035]) * size,
                np.array([0.026, 0.032, 0.035, 0.017, 0.007]) * size,
                n=6,
            )
            tip = np.array([0.125 if j % 2 else 0.093, 0.0, 0.041 if j % 2 else 0.123]) * size
            line = path(
                (0.0, 0.0, -0.009), (0.052 * size, 0.0, 0.023), (0.078 * size, 0.0, 0.091 * size), tip, n=5
            )
            leaf.loft(sweep(line, section), "wine" if self.warm and j % 2 else "hull" if j % 2 else "orange")

    def trailing(self, t):
        """Two rows of leaf pairs on a bent stem returning over the outboard lip."""
        rng = self.rng
        root = self.anchor(t, 0.693)
        a = heading(t)
        cross = heading(t + 0.5 * pi)
        rim = self.ray(t) * a
        outside = rim + 0.127 * a
        top = path(root, rim - 0.14 * a + UP * 0.26, outside + UP * 0.223, outside + UP * 0.041, n=8)
        tip = outside - 0.088 * a + cross * rng.uniform(-0.134, 0.131) - UP * rng.uniform(0.196, 0.329)
        down = path(top[-1], outside - UP * 0.22, tip, n=6)
        stem = np.concatenate([top, down[1:]])
        self.p.tube(stem, 0.008, "stem", n=5)
        for j in range(2, len(stem)):
            side = (-1.0) ** j
            k1 = t + side * rng.uniform(0.732, 1.356)
            s = rng.uniform(0.041, 0.078)
            self.blade(stem[j], k1, 0.089, s, 0.084 if j < 7 else -0.097, 0.025, broad=True)

    def grit(self):
        """Small rounded pieces of ceramic aggregate break the soil line."""
        rng = self.rng
        for _ in range({3: 51, 4: 92, 5: 125}[self.a.count]):
            seat = self.anchor(rng.uniform(-pi, pi), rng.uniform(0.064, 1.0))
            size = rng.uniform(0.019, 0.058)
            y = 0.65 * size
            c = rng.choice(("shadow", "timber", "steel", "shadow", "bronze"))
            s = self.p.place((seat[0], seat[1], -0.002), yaw=rng.uniform(-180.0, 180.0))
            s.pot(
                (0.0, 0.0, 0.0),
                [
                    (-size * 0.26, size * 0.69, y * 0.69),
                    (size * 0.094, size, y),
                    (size * 0.42, size * 0.626, y * 0.61),
                    (size * 0.51, size * 0.311, y * 0.38),
                ],
                c,
                n=5,
            )

    def build(self):
        rng = self.rng
        n = self.a.count
        self.fringe()
        for j in range(n - 1):
            t = 0.33 + (j + 0.44) / (n - 1) * 2.42 + rng.uniform(-0.16, 0.16)
            self.palm(t, (0.775 + 0.192 * (n - 3)) * rng.uniform(0.774, 1.1))
        for j in range(n - 1):
            t = j * 2.4 + 0.15 + rng.uniform(-0.201, 0.201)
            self.spire(t, (0.717 + 0.183 * (n - 3)) * rng.uniform(0.861, 1.08))
        for j in range(n + 2):
            self.bell(j * 2.4 + 0.673 + rng.uniform(-0.2, 0.2), rng.uniform(0.787, 1.11))
        for j in range(n - 1):
            self.trailing(0.526 + (j + 0.57) / (n - 1) * 2.004)
        self.grit()
        self.flush()
