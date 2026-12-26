"""Rooted court furniture in metres. Visitors approach from local negative Y.

SEATS contains cushion surface points before adding the seated hip offset.
APPROACHES and AISLE are horizontal design points. Resolve actual ground
height from the supporting pavement before publishing any visit.
"""

from __future__ import annotations

PREFIX = "ub49_courtgarden_"
FACING = (0.0, -1.0, 0.0)
STYLES = ("wake", "delta", "mist", "dew")
SEATS = tuple((x, -1.735, 0.490) for x in (-3.80, -2.66, 2.66, 3.80))
APPROACHES = tuple((x, -2.555) for x, _, _ in SEATS)
AISLE = ((-5.74, -3.25), (5.74, -3.25))


def build(m, style):
    """Emit the whole unit. Each front bench offers two outward-facing pads."""
    from . import seats, vessels
    from ..gardens import WATER, SOIL

    if style not in STYLES:
        raise ValueError(f"Unknown garden {style!r}")
    civic = style in ("wake", "delta")
    for item in ((WATER,) if civic else (WATER, SOIL)):
        if item not in m.mesh.materials:
            m.mesh.materials = (*m.mesh.materials, item)
    wet = m.mesh.materials.index(WATER)
    seats.pairs(m, style)
    if civic:
        from . import foils

        vessels.mirror(m, wet, style)
        foils.build(m, style)
    else:
        from . import condensers

        condensers.build(m, style, wet, m.mesh.materials.index(SOIL))
