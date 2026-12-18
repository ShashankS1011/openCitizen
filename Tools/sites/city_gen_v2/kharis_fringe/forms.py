"""Earthen footings and metalwork shared by the outlying yards."""

from __future__ import annotations

from hashlib import sha256
from math import cos, sin, pi

import numpy as np

from ..kharis_windworks.clay import Kiln, point, frame, unit
from ..kharis_street.sections import arc


class Work:
    """A drawn assembly and its independently authored physical envelope."""

    def __init__(self, name):
        self.name = "kf01_" + name
        self.draw, self.solid = Kiln(), Kiln()

    def pair(self):
        return self.draw, self.solid

    def export(self, directory):
        if len(self.draw.groups) > 8 or set(self.solid.groups) != {"iron"}:
            raise ValueError(f"{self.name} needs a complete one-slot solid and at most eight visible finishes")
        item = self.draw.export(self.name, directory)
        shell = self.solid.export(self.name + "_c", directory)
        item["collision_triangles"] = shell["triangles"]
        item["signature"] = sha256(
            (directory / (self.name + ".glb")).read_bytes() + (directory / (self.name + "_c.glb")).read_bytes()
        ).hexdigest()
        return item


def simple(p, centre, size):
    p.tile(centre, size, "iron", 0.0, 0.0)


def roundel(p, radius, z, bead, coat, n=36, sides=7):
    p.tube(arc(radius, z, n=n)[:-1], bead, coat, n=sides, loop=True)


def box_section(w, d, b):
    """Cut stone arrises. Span is measured from centre to face."""
    return np.array(
        [(w - b, d), (-w + b, d), (-w, d - b), (-w, -d + b), (-w + b, -d), (w - b, -d), (w, -d + b), (w, d - b)]
    )


def ashlar(p, q, finishes, *, hand=0.0, hard=False):
    """Age a stack of chamfered courses without changing their bearing surfaces.

    Each section is (height, half-width, half-depth, bevel [,dx,dy]).
    """
    rows = []
    for j, k in enumerate(q):
        z, w, d, b, *shift = k
        xy = box_section(w, d, b)
        if hand:
            a = np.arange(len(xy)) * 2.39996323
            xy += hand * np.stack((np.cos(a + 0.57 * j), np.sin(0.947 * a + 0.74 * j)), 1)
        rows.append(point(xy[:, 0], xy[:, 1], z) + (shift + [0.0] if shift else 0.0))
    p.loft(rows, finishes, smooth=not hard)


def fired(p, profile, materials, *, n=36, irregular=0.028, phase=0.0):
    """Hand-burnished turnings with broad tool sweeps around the shoulder."""
    a = np.arange(n) * (2 * pi / n)
    circles = []
    for z, r in profile:
        loss = irregular * (
            0.27 * np.cos(6 * a + 0.74 * z + phase)
            + 0.6 * np.sin(3 * a + 0.39 * z)
            + 0.3 * np.cos(9 * a + 0.42 * z)
        )
        edge = irregular * 0.57 * np.cos(5 * a + 0.62 * z + phase)
        circles.append(point((r + loss) * np.cos(a), (r + loss) * np.sin(a), z + edge))
    p.loft(circles, materials)


def spring(p, spine, width, depth, coat, *, bevel=0.04, forward=(0.0, 1.0, 0.0), smooth=True):
    """Bow a rectangular member round a rail in the XZ plane.

    Deck depth stays in the forward direction. The sawn arris remains
    continuous through the curve. Also used by the collision ribs.
    """
    line = np.array(spine)
    tangent = unit(np.gradient(line, axis=0))
    side = unit(np.cross(forward, tangent))
    face = np.cross(tangent, side)
    w = np.broadcast_to(width, (len(line),))
    d = np.broadcast_to(depth, (len(line),))
    sections = [
        box_section(0.5 * x, 0.5 * y, bevel) if bevel else np.array([[x, y], [-x, y], [-x, -y], [x, -y]]) * 0.5
        for x, y in zip(w, d)
    ]
    rings = np.stack([line[i] + a[:, :1] * side[i] + a[:, 1:] * face[i] for i, a in enumerate(sections)])
    p.loft(rings, coat, smooth=smooth)


def buttress(p, centre, yaw, height, w, sink, front, shoulder, body, trim):
    """A keyed clay fin set into a round vessel. Local +X points outside."""
    q = p.place(centre, yaw=yaw)
    ashlar(
        q,
        [
            (sink, 0.5 * front, w, 0.15, front * 0.34, 0.0),
            (0.33, 0.47 * front, w * 0.94, 0.16, front * 0.33, 0.0),
            (0.41, 0.44 * front, w * 0.83, 0.13, front * 0.32, 0.0),
            (0.78 * height, shoulder, w * 0.69, 0.11, shoulder * 0.43, 0.0),
            (height - 0.16, shoulder * 0.83, w * 0.63, 0.09, shoulder * 0.35, 0.0),
            (height - 0.08, shoulder * 0.89, w * 0.64, 0.11, shoulder * 0.35, 0.0),
            (height, shoulder * 0.76, w * 0.56, 0.102, shoulder * 0.32, 0.0),
        ],
        [body, body, body, body, trim, trim],
        hand=0.024,
        hard=True,
    )


def connector(p, a, b, r, core, shoulder, n=10):
    q = p.place(a, axes=frame(np.subtract(b, a)))
    h = np.linalg.norm(np.subtract(b, a))
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.01, r * 0.91),
            (h * 0.06, r * 1.3),
            (h * 0.14, r * 1.28),
            (h * 0.21, r),
            (h * 0.79, r),
            (h * 0.86, r * 1.26),
            (h * 0.92, r * 1.26),
            (h, r),
        ],
        [core, shoulder, core, core, core, shoulder, core],
        n=n,
    )


def plate(p, tube, radius, depth, coat, band, r=0.55, n=12):
    """A slotted end cap. The open spaces reveal the recess behind it."""
    x, y, z = tube
    q = p.front(x, y, z)
    q.disc((0.0, 0.0, -0.08 * depth), radius, depth * 0.62, coat, n * 2, b=0.026)
    q.disc((0.0, 0.0, 0.27 * depth), radius * 0.94, depth * 0.28, band, n * 2, b=0.023)
    q.disc((0.0, 0.0, 0.42 * depth), radius * 0.81, depth * 0.08, "iron", n * 2, b=0.01)
    for a in np.linspace(-0.63, 0.63, n):
        span = radius * (0.81 * 0.81 - a * a) ** 0.5
        q.place((0.0, radius * a, 0.48 * depth), roll=22.0).tile(
            (0.0, 0.0, 0.0), (span * 2, radius * r / n, 0.41 * depth), coat, 0.014, 0.009, 1
        )
    count = max(6, n - 2)
    for i in range(count):
        a = i * (2 * pi / count)
        q.disc(
            (cos(a) * 0.87 * radius, sin(a) * 0.87 * radius, 0.43 * depth),
            0.041 * radius,
            0.16 * depth,
            "iron",
            6,
            b=0.0,
        )
