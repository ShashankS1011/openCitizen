"""Arden iris, flowering shrubs, sword grass and trailing shore vine.

All shoots are folded physical surfaces on the existing two-sided tree leaf
material. One inset UV tile follows a whole blade from root to tip.
"""

from __future__ import annotations
from math import cos, sin, pi
from random import Random
import numpy as np

from ..chunk_mesh import _GLB
from ..canopy import LEAF, xyz
from .carving import new


SPECIES = ("iris", "bay", "rush", "cascade")


def vector(a):
    return np.array([cos(a), sin(a), 0.0])


UP = np.array([0.0, 0.0, 1.0])


class Plant:
    def __init__(self, name):
        self.seed = 27491 + 159 * SPECIES.index(name)
        self.rng = Random(self.seed)
        self.points = []
        self.charts = []
        self.support = new()
        getattr(self, name)()
        shape = np.asarray(self.points)
        faces = []
        for j in range(4):
            for i in range(2):
                a = j * 3 + i
                faces.extend(((a, a + 3, a + 4), (a, a + 4, a + 1)))
        self.index = (np.arange(len(shape))[:, None, None] * 15 + np.array(faces)).reshape(-1, 3).astype("<u4")
        self.pos = shape.reshape(-1, 3).astype("<f4")
        self.uv = np.float32(self.charts).reshape(-1, 2)
        # Average the faces belonging to a single blade. Separate plants and
        # individual petioles do not share normals across the intervening air.
        t = self.pos[self.index]
        v = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n = np.zeros_like(self.pos)
        for i in range(3):
            np.add.at(n, self.index[:, i], v)
        self.normals = n / np.linalg.norm(n, axis=1, keepdims=True)
        if not np.isfinite(self.normals).all():
            raise ValueError("Invalid leaf frame")

    def blade(self, seat, angle, length, half, rise, bow, twist, *, age=0.5, broad=False):
        along = vector(angle)
        flank = vector(angle + pi * 0.5)
        turn = self.rng.uniform(-0.157, 0.157) * length
        idx = round(min(7.0, max(0.0, age * 7.0))) + 8 * int(broad)
        outer = self.rng.choice((1, 2, 2, 3))
        tilt = self.rng.uniform(-0.56, 0.56)
        shape = []
        tex = []
        for t, width in ((0.0, 0.047), (0.211, 0.691), (0.509, 1.0), (0.786, 0.623), (1.0, 0.041)):
            arc = length * (t - 0.098 * sin(pi * t))
            up = t * rise + bow * sin(pi * t)
            theta = tilt + t * twist
            origin = seat + along * arc + flank * turn * sin(pi * t) + UP * up
            axis = flank * cos(theta) + UP * sin(theta)
            normal = UP * cos(theta) - flank * sin(theta)
            for k in (-1.0, 0.0, 1.0):
                shape.append(origin + half * width * (k * axis - 0.217 * abs(k) * normal))
                tex.append((idx + 0.114 + 0.764 * t, outer + 0.5 + 0.416 * width * k))
        self.points.append(shape)
        self.charts.append(tex)

    def tuft(self, seat, lower, upper, count, scale, height, drape=0.0):
        rng = self.rng
        for i in range(count):
            a = i * 2.4 + rng.uniform(-0.319, 0.35)
            r = rng.uniform(lower, upper)
            p = seat + vector(a) * r
            h = rng.uniform(0.56, 1.23) * height
            d = scale * rng.uniform(0.45, 0.784) * (1.0 - 0.246 * h)
            self.blade(
                p,
                a,
                d,
                d * rng.uniform(0.061, 0.143),
                h - drape,
                d * 0.419,
                rng.uniform(-0.87, 0.97),
                age=rng.random(),
            )

    def rush(self):
        rng = self.rng
        self.tuft(np.array([0.0, 0.0, -0.038]), 0.08, 0.219, 67, 1.058, 0.737)
        for i in range(35):
            a = i * 2.4
            p = vector(a) * rng.uniform(0.01, 0.216) - UP * 0.032
            self.blade(
                p,
                a,
                rng.uniform(0.461, 0.872),
                rng.uniform(0.031, 0.053),
                rng.uniform(1.17, 1.51),
                rng.uniform(0.334, 0.655),
                rng.uniform(-1.08, 1.08),
                age=rng.random(),
            )
        for i in range(11):
            a = i * 2.4 + rng.uniform(-0.3, 0.3)
            u = vector(a)
            seat = u * rng.uniform(0.0, 0.159) - UP * 0.058
            head = u * rng.uniform(0.13, 0.6) + UP * rng.uniform(1.478, 1.926)
            self.support.beam(seat, head, 0.023, self.support.sage, n=5)
            self.support.beam(
                head - UP * 0.031,
                head + UP * 0.236 + u * 0.073,
                0.061,
                self.support.orange if i % 4 else self.support.timber,
                n=6,
            )

    def iris(self):
        rng = self.rng
        q = self.support
        for k in range(4):
            root = vector(1.611 * k) * 0.372 - UP * 0.036
            self.tuft(root, 0.01, 0.116, 12, 0.562, 0.477)
            for j in range(2):
                a = k * 0.63 + j * 3.137
                end = root + UP * rng.uniform(0.491, 0.873) + vector(a) * 0.202
                q.beam(root, end, 0.024, q.sage, n=5)
                q.drum(*end, 0.029, 0.033, 0.118, q.orange, 6)
                for i in range(6):
                    angle = 360.0 * i / 6 + 22.0 * j + 41.0 * k
                    v = q.moved(*end, yaw=angle)
                    x, y, h = rng.uniform(0.077, 0.122), rng.uniform(0.023, 0.037), rng.uniform(0.059, 0.114)

                    def petal(x, w, z):
                        return [(x, -w, z), (x, 0.0, z - 0.017), (x, w, z), (x, 0.0, z + 0.019)]

                    v.loft(
                        [petal(0.003, 0.009, -0.019), petal(0.071, y, h * 0.741), petal(x, y * 0.641, h)],
                        q.wine if j else q.orange,
                    )

    def bay(self):
        rng = self.rng
        q = self.support
        self.tuft(np.array([0.0, 0.0, -0.041]), 0.0, 0.41, 31, 0.81, 0.46)
        for j in range(13):
            a = j * 2.4
            root = vector(a) * rng.uniform(0.01, 0.218) - UP * 0.043
            end = root + vector(a) * rng.uniform(0.328, 0.623) + UP * rng.uniform(0.633, 1.199)
            fork = root * 0.52 + end * 0.48 + UP * 0.094
            q.beam(root, fork, 0.048, q.timber, n=5)
            for s in (-1.0, 1.0):
                tip = end + vector(a + s * 1.21) * 0.249
                q.beam(fork, tip, 0.027, q.timber, n=4)
                for i in range(9):
                    t = (i + 0.583) / 9.0
                    p = fork + (tip - fork) * t
                    self.blade(
                        p,
                        a + 0.861 * s + 1.364 * (-1 if i % 2 else 1),
                        rng.uniform(0.128, 0.243),
                        rng.uniform(0.052, 0.09),
                        rng.uniform(-0.057, 0.168),
                        rng.uniform(0.041, 0.102),
                        rng.uniform(-0.99, 0.807),
                        age=0.68 * t + 0.32 * rng.random(),
                        broad=True,
                    )

    def cascade(self):
        rng = self.rng
        q = self.support
        for j in range(13):
            y = (j - 6.0) * 0.117
            h = rng.uniform(0.445, 1.149)
            nodes = [
                (-0.192, y, -0.224),
                (0.03, y, 0.171),
                (0.319, y + 0.127, 0.174),
                (0.492, y + 0.044, -0.254),
                (0.586, y - 0.083, -h),
            ]
            for start, stop in zip(nodes, nodes[1:]):
                a, b = np.asarray(start), np.asarray(stop)
                q.beam(a, b, 0.026, q.sage)
                for j in range(4):
                    seat = a + (b - a) * ((j + 0.5) / 4.0)
                    self.blade(
                        seat,
                        rng.uniform(0.49, 1.389) * (-1.0 if j % 2 else 1.0),
                        rng.uniform(0.164, 0.3),
                        rng.uniform(0.041, 0.084),
                        rng.uniform(-0.231, 0.051),
                        rng.uniform(0.049, 0.104),
                        rng.uniform(-0.75, 0.72),
                        age=rng.random(),
                        broad=True,
                    )

    def groups(self):
        for (slot, _), t in self.support.mesh.triangles().items():
            yield t, self.support.mesh.materials[slot]

    def geometry(self, solid=False):
        if solid:
            raise ValueError("Foliage is visual only")
        parts = [self.pos[self.index]]
        mats = [LEAF]
        for q, (mat, _) in self.groups():
            parts.append(q)
            mats.append(mat)
        return (
            np.concatenate(parts),
            np.concatenate([np.full(len(t), i, np.int32) for i, t in enumerate(parts)]),
            mats,
        )

    def export(self, pid, directory):
        chart = _GLB(pid)
        chart.doc["materials"] = [
            dict(
                name=LEAF,
                doubleSided=True,
                pbrMetallicRoughness=dict(
                    baseColorFactor=[0.21, 0.38, 0.129, 1.0], metallicFactor=0.0, roughnessFactor=0.69
                ),
            )
        ]
        attrs = {
            "POSITION": chart.add(xyz(self.pos), position=True),
            "NORMAL": chart.add(xyz(self.normals)),
            "TEXCOORD_0": chart.add(self.uv),
            "COLOR_0": chart.add(np.tile(np.uint8([38, 85, 19, 255]), (len(self.uv), 1))),
        }
        chart.doc["meshes"][0]["primitives"].append(
            dict(attributes=attrs, indices=chart.add(self.index.ravel()), material=0)
        )
        for q, material in self.groups():
            chart.primitive(q, material)
        chart.write(directory / (pid + ".glb"))
        t, _, names = self.geometry()
        return [
            dict(
                id=pid,
                materials=names,
                glass=False,
                triangles=len(t),
                bounds_min=t.min((0, 1)).astype(float).round(5).tolist(),
                bounds_max=t.max((0, 1)).astype(float).round(5).tolist(),
            )
        ]
