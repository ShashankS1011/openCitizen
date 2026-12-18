"""Edible planting. All stems and blade charts use Meridian's plant kit."""

from __future__ import annotations

from random import Random

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.graft import Graft
from ..meridian_conservatory.nursery import heading
from .joinery import bead
from .lofts import trough


def box(p, c, line, seed, *, radius=0.201):
    """Continuous trough. Stem roots sit inside the grow bed."""
    trough(p, line, c, r=radius)
    if p.collision:
        return
    a = Graft(p, seed)
    rng = Random(seed + 7)
    for j, root in enumerate(line):
        tip = root + [0.0, 0.0, 0.872 * radius]
        a.rosette(tip, rng.uniform(-0.42, 0.47), rng.uniform(0.674, 1.139) * radius, 7)
        if j % 3 == 1:
            s = point(0.038, -0.043, rng.uniform(0.267, 0.428))
            p.tube(path(tip, tip + [0.05, 0.019, 0.223], tip + s, n=4), 0.011, "stem", n=6)
            a.cluster(tip + s, rng.uniform(-0.58, 0.72), 0.824 * radius, 6)
            bead(p, tip + s, 0.073, 0.109, c.heat, n=8)
    a.finish()


def topiary(p, c, z, seed, *, r=0.513, stem=1.813, width=0.801):
    """Trained mulberry in a turned urn."""
    q = p.place((0.0, 0.0, z))
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.057, 0.647 * r),
            (0.114, 0.661 * r),
            (0.183, 0.84 * r),
            (0.473, r),
            (0.533, 0.981 * r),
            (0.608, 0.915 * r),
        ],
        c.shoe if p.collision else [c.shoe, c.pin, c.lining, c.pin, c.body],
        12 if p.collision else 18,
    )
    if p.collision:
        q.rod((0.0, 0.0, 0.441), (0.0, 0.0, 0.641 + 0.799 * stem), 0.047 * stem, "timber", 7)
        return
    q.disc((0.0, 0.0, 0.605), 0.894 * r, 0.069, "shadow", 18)
    a = Graft(q, seed)
    a.tree(np.array((0.0, 0.0, 0.63)), stem, width, 0.179, kind=1)
    for i in range(6):
        at = heading(2.4 * i) * 0.544 * r + [0.0, 0.0, 0.619]
        a.rosette(at, 2.4 * i, r * 0.353, 7)
    a.finish()


def vine(p, at, length, seed, *, width=0.124, berries=False, side=1.0):
    """A trailing vine held to a narrow strip just off the facade."""
    if p.collision:
        return
    rng = Random(seed)
    a = Graft(p, seed)
    count = max(7, int(length / 0.136))
    t = np.linspace(0.0, 1.0, count)
    j = rng.uniform(-0.691, 0.661)
    root = np.array(at) + point(
        0.067 * np.sin(5.18 * t + j) * side - 0.037 * t, 0.041 * np.sin(7.91 * t), -length * t
    )
    p.tube(root, np.linspace(0.018, 0.007, len(root)), "stem", n=6)
    for i, v in enumerate(root[1:]):
        angle = 2.4 * i + j
        reach = width * rng.uniform(0.761, 1.06)
        a.blade(v, angle, reach, -0.119 - 0.09 * reach, 0.063, 0.364 * reach)
        a.blade(v, angle + 0.941, 0.937 * reach, 0.0, 0.069, 0.309 * reach)
        if berries and i % 4 == 1:
            bead(p, v - [0.0, 0.0, 0.049], 0.079, 0.107, "orange", n=9)
    a.finish()


def tray(p, xyz, width, depth, c):
    """A loaded counter tray. Clear central space for goods."""
    a = p.place(xyz)
    a.tile((0.0, 0.0, 0.02), (width, depth, 0.047), c.shoe, 0.068, 0.011, 2)
    for s in (-1.0, 1.0):
        a.tile((0.0, s * (depth - 0.048) * 0.5, 0.079), (width, 0.049, 0.119), c.pin, 0.019, 0.006, 1)
        a.tile(
            (s * (width - 0.049) * 0.5, 0.0, 0.078),
            (0.051, depth - 0.044, 0.101),
            c.counter,
            0.018,
            0.006,
            2,
        )
    return a.place((0.0, 0.0, 0.041))


def pome(a, radius, colour, tilt=0.0):
    """The foot just enters its woven tray."""
    r = radius
    w = a.place((0.0, 0.0, 0.893 * r), roll=tilt)
    w.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.96 * r, 0.261 * r),
            (-0.749 * r, 0.672 * r),
            (-0.209 * r, 0.969 * r),
            (0.317 * r, r),
            (0.806 * r, 0.717 * r),
            (0.856 * r, 0.429 * r),
            (0.682 * r, 0.168 * r),
        ],
        colour,
        n=9,
    )
    w.rod((0.0, 0.0, r * 0.613), (0.0, 0.204 * r, 1.241 * r), 0.096 * r, "timber", n=6)
    if r > 0.083:
        q = Graft(w, 907)
        q.blade((0.0, r * 0.136, r * 1.053), 0.331, r * 0.886, 0.017, r * 0.396, r * 0.261)
        q.finish()


def cascade(p, root, length, seed, *, berries=False):
    """Turn out over the trough edge, in front of the fascia. Compact
    leaf rosettes trail down into the open air below the sill."""
    if p.collision:
        return
    start = root + [0.0, 0.0, 0.161]
    tip = np.array([start[0], -1.443, start[2] - 0.083])
    line = path(start, start + [0.034, 0.0, 0.124], tip + [0.0, 0.0, 0.207], tip, n=8)
    p.tube(line, 0.019, "stem", n=6)
    vine(
        p.place(tip, axes=np.diag([1.45, 0.525, 1.0])),
        (0.0, 0.0, 0.0),
        length,
        seed,
        width=0.147,
        berries=berries,
    )
