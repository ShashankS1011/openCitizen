"""Manned worktops, ceiling pickups and wall supports for the corner shops."""

from __future__ import annotations

import numpy as np

from ..meridian_frontage.benches import counter
from ..meridian_frontage.joinery import fit


def worktop(p, g, c):
    xx, yy = g.stop
    depth = 0.714 if g.small else 1.036
    width = 1.166 if g.small else 2.543
    h = {"optician": 0.894, "tea": 0.933, "observatory": 1.011, "sailhouse": 0.873}[g.family]
    q = p.place((xx, yy + 0.617 + depth * 0.5, 0.0))
    counter(q, width, depth, h, c, folded=g.family in ("tea", "observatory"))
    return q.place((0.0, 0.0, h))


def joinery(p, g, c):
    # Lower storage below the full-width stock wall. Limits of the
    # small shop leave both the door and counter approach open.
    depth = 0.421 if g.small else 0.769
    width = 2.693 if g.small else 4.829
    h = 0.817 if g.small else 0.983
    anchor = p.place((-g.a + 0.291 + width * 0.5, g.a - 0.201 - depth * 0.5, 0.0))
    anchor.tile((0.0, 0.0, h * 0.5), (width, depth, h), c.counter, 0.094, 0.0 if p.collision else 0.029, 1)
    if not p.collision:
        a = anchor.place((0.0, -depth * 0.5, 0.0))
        a.block((0.0, 0.0, 0.221), (width - 0.093, 0.069, 0.067), c.pin)
        count = 5 if g.small else 8
        for i, x in enumerate(np.linspace(-width * 0.412, width * 0.412, count)):
            b = a.place((x, -0.035, 0.521 * h))
            b.front().tile(
                (0.0, 0.0, 0.0), (width / count - 0.034, h * 0.717, 0.061), c.lining, 0.047, 0.014
            )
            b.block((0.0, -0.037, 0.143), (width / count - 0.112, 0.041, 0.047), c.pin)
            fit(b, (0.0, -0.021, 0.0), 0.037, c.body, edge=c.heat)
        anchor.tile((0.0, 0.0, h - 0.032), (width + 0.043, depth + 0.096, 0.081), c.shoe, 0.057, 0.021)
    return anchor.place((0.0, 0.0, h))


def against_back(p, g):
    """Local Y = 0 at the interior of the main party wall, facing -Y."""
    return p.place((0.0, g.a - 0.246, 0.0))


def against_side(p, g):
    """Local Y = 0 at the interior face of the left wall, looking +X."""
    return p.place((-g.a + 0.246, 0.0, 0.0), yaw=90.0)


def sign(p, g):
    """Attachment frame on the bevelled return, facing both streets."""
    from .corner import diagonal

    return diagonal(p, g).place((0.0, -0.14, 1.563), roll=90.0)
