"""Materials, alignments and the two public elevations of a property."""

from __future__ import annotations

import numpy as np

from ..meridian_frontage.joinery import Finish

FINISH = {
    "optician": Finish(
        "shadow", "steel", "cobalt", "brass", "cyan", "hull", "blue", "cyan", "slate", "white"
    ),
    "tea": Finish("shadow", "timber", "wine", "brass", "blue", "timber", "pale", "warm", "pave", "warm"),
    "observatory": Finish(
        "cobalt", "pale", "bronze", "brass", "blue", "timber", "hull", "white", "pale", "warm"
    ),
    "sailhouse": Finish(
        "shadow", "hull", "steel", "orange", "blue", "timber", "brass", "warm", "pave", "cyan"
    ),
}


def cut(g):
    return {"optician": 0.782, "tea": 0.638, "observatory": 1.769, "sailhouse": 1.236}[g.family]


def plan(d, r, rear):
    """The chamfer retains a single lintel across the two public elevations."""
    return np.array([[-rear, -d], [d - r, -d], [d, -d + r], [d, rear], [-rear, rear]])


def reveal(p, d):
    # The two drawings both run toward the rounded corner. A motif on
    # the first face continues onto the second in the opposite direction.
    yield p.place((0.0, -d, 0.0))
    yield p.place((d, 0.0, 0.0), yaw=90.0, mirror=True)


def diagonal(p, g):
    e = g.wall - 0.5 * cut(g)
    return p.place((e, -e, 0.0), yaw=45.0)


def public(q, g):
    """The back of the arch is held by the same two complete wall returns."""
    e = g.a - 0.112
    return q.place((0.0, e, 0.0)), q.place((-e, 0.0, 0.0), yaw=90.0)
