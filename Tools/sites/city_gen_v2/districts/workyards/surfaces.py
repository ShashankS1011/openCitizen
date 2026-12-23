"""Slab joints, expansion gaps and the wash-down channel of each motor stand."""

from __future__ import annotations

from math import floor

from ...urban_blocks.fabrication import CONCRETE, GRATE, at, bands, inlay, mark, plate
from ...urban_blocks.plans import contour
from .. import drydock


def foundations(m, out):
    for machine in out.machines:
        rise = machine.height
        width, depth, _ = drydock.SIZES[machine.role]
        plate(m, machine.base, 0.002, rise, CONCRETE, m.graphite, m.tire, True)
        bands(
            m,
            machine.base,
            rise + 0.002,
            [
                (0.046, m.armour),
                (0.078, m.bronze),
                (0.124, m.tire),
                (0.288, GRATE),
                (0.314, m.tire),
                (0.337, m.steel),
            ],
        )
        inlay(m, contour(machine.base, -0.35), rise + 0.001, m.slate)
        body = at(m, machine.axis, rise + 0.004)
        span = width + 0.57
        for side in (-1.0, 1.0):
            y = (depth + 0.51) * 0.5 * side
            # Four brass corner marks locate the jacking points of the skid.
            for end in (-1.0, 1.0):
                seat = body.moved(end * (span * 0.5 - 0.41), y)
                mark(seat, 0.0, 0.0, 0.78, 0.094, m.bronze)
                for p in (-0.28, 0.28):
                    mark(seat.moved(p, 0.0), 0.0, 0.001, 0.054, 0.094, m.tire)
        rail = at(m, machine.axis, 0.024)
        nose = -(depth * 0.5 + 0.56)
        mark(rail, nose, 0.0, span, 0.202, m.graphite)
        mark(rail, nose, 0.002, span - 0.05, 0.153, GRATE)
        n = max(2, floor(span / 1.14))
        for i in range(n):
            bar = rail.moved(((i + 0.5) / n - 0.5) * span, nose)
            mark(bar, 0.0, 0.004, 0.084, 0.168, m.armour)
            mark(bar, -0.238, 0.001, 0.68, 0.065, m.bronze)
