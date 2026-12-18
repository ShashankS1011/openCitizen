"""Workshop for the seven existing furnished hall types.

While modelling, local x runs to the viewer's right, positive y is outward,
and z is height above the original shop floor. Mirror that frame once when
writing the GLB. The actual game transform needs only translation, yaw and
the measured uniform building scale.
"""

from __future__ import annotations

from hashlib import sha256
from math import pi

import numpy as np

from ..kharis_fringe.forms import ashlar, spring
from ..kharis_windworks.clay import Kiln, point


class Piece:
    def __init__(self, name):
        self.name = "kc01_" + name
        self.root = Kiln()
        self.hull = Kiln()
        axes = np.diag([1.0, -1.0, 1.0])
        self.art = self.root.place(axes=axes)
        self.body = self.hull.place(axes=axes)

    def export(self, directory):
        r = self.root.export(self.name, directory)
        if self.hull.groups:
            if set(self.hull.groups) != {"iron"}:
                raise ValueError("One collision section needed at " + self.name)
            s = self.hull.export(self.name + "_c", directory)
            r["collision_triangles"] = s["triangles"]
            v = (directory / (self.name + ".glb")).read_bytes()
            c = (directory / (self.name + "_c.glb")).read_bytes()
            r["signature"] = sha256(v + c).hexdigest()
        if len(r["materials"]) > 8:
            raise ValueError(f"Too many finishes on {self.name}: {r['materials']}")
        return r


def panel(p, x, y, z, w, d, h, coat, r=0.023, b=0.006, n=2):
    """Extrude towards the street. Round the corners in elevation."""
    p.front(x, y, z).tile((0.0, 0.0, 0.0), (w, h, d), coat, r, b, n)


def plank(p, x, y, z, w, d, h, coat):
    """Square section for narrow stock."""
    p.tile((x, y, z), (w, d, h), coat, 0.0, 0.0, 1)


def bay(p, levels, coats):
    """Splayed cheek walls and a straight front, projecting from the wall.

    A row holds height, half-width, front half-width, depth and the extent
    before the splay. The back is set 34 mm into the outer plaster.
    """
    rings = []
    for z, w, f, d, s in levels:
        rings.append(np.array([[w, -0.034, z], [w, s, z], [f, d, z], [-f, d, z], [-w, s, z], [-w, -0.034, z]]))
    p.loft(rings, coats, smooth=False)


def face(p, a, b, z=0.0):
    """A frame along a facet, left to right as seen from the street."""
    v = np.subtract(b, a)
    r = np.linalg.norm(v)
    n = v / r
    axes = np.array([[n[0], -n[1], 0.0], [n[1], n[0], 0.0], [0.0, 0.0, 1.0]])
    return p.place((*((np.add(a, b)) * 0.5), z), axes=axes), r


def hood(w, d, top, rise, steps=18):
    """Curve of the opening from left shoulder, across crown to right."""
    t = np.linspace(-pi * 0.5, pi * 0.5, steps + 1)
    return point(0.5 * w * np.sin(t), d, top + rise * np.cos(t))


def vent(p, w, low, top, rise, depth, reveal, coat, shape=15):
    """Shadowed, closed arch with a visible reveal on its sides and crown."""
    q = hood(w, depth, top, rise, shape)
    cut = np.concatenate(([[0.5 * w, low], [-0.5 * w, low]], q[:, (0, 2)]))
    p.front().polygon(cut, depth - reveal, depth, coat)


def rail(p, w, low, top, rise, d, thick, reach, coat, bevel=0.015):
    spine = hood(w, d, top, rise, 18)
    ends = point([-w * 0.5, w * 0.5], d, low)
    spring(p, np.vstack((ends[:1], spine, ends[1:])), thick, reach, coat, bevel=bevel)


def rosette(p, x, y, z, r, coat, n=8):
    """Raised enamel lozenge. Inner and outer shoulders catch the low sun."""
    q = p.front(x, y, z)
    q.pot(
        (0.0, 0.0, 0.0),
        [(-0.26 * r, 0.89 * r), (0.01 * r, r), (0.24 * r, 0.8 * r), (0.28 * r, 0.58 * r)],
        coat,
        n,
        smooth=False,
    )


def louvers(p, w, y, top, low, step, angle, coat):
    count = max(2, round((top - low) / step))
    pitch = (top - low) / count
    for z in np.linspace(low + pitch * 0.5, top - pitch * 0.5, count):
        plank(p.place((0.0, y, z), roll=-angle), 0.0, 0.0, 0.0, w, pitch * 1.32, pitch * 0.25, coat)


def stone(p, x, y, width, forward, entries, coats, wear=0.0035):
    """Hand-laid wall course with a straight bed against the existing plaster."""
    rings = []
    for z, w, d, r in entries:
        dep = d * forward
        rings.append((z, 0.5 * w * width, 0.5 * dep, r, x, y + 0.5 * dep))
    ashlar(p, rings, coats, hand=wear)
