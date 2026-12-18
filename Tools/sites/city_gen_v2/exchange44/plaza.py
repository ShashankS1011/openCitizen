"""A watertight public crossing shared by the four halls of each exchange.

The collector and the fruit market both have a public easement through
the middle. Channels for irrigation and the drains are outboard of the
wheel tracks. The fine stone, bronze and steel are flush at game scale.
"""

from __future__ import annotations

import math

from .catalogue import PAVING, ROOT
from .forms import (
    BASE,
    CLAY,
    HONEY,
    ROCK,
    TEAL,
    TILE,
    WHITE,
    loop,
    plate,
    quarter,
    radial,
    sector,
)


def compass(p, aviary):
    """Pressure iris or seed inlay directly below its overhead apparatus."""
    high = WHITE if aviary else CLAY
    mid = p.blue if aviary else p.timber
    p.drum(0.0, 0.0, 0.034, 1.605, 1.605, 0.015, p.black, 56)
    p.drum(0.0, 0.0, 0.036, 1.448, 1.448, 0.014, TILE, 56)
    for r, t, slot in (
        (1.573, 0.033, p.brass),
        (1.494, 0.068, high),
        (1.382, 0.044, p.brass),
        (0.409, 0.053, p.steel),
    ):
        loop(p, r, 0.0379, t, 0.015, slot, 56)
    count = 9 if aviary else 7
    for i in range(count):
        t = 360.0 * i / count
        q = radial(p, 0.0, 0.0, t)
        # a hand-laid tessera, with a brass pin through the broad end
        if aviary:
            for side in (-1.0, 1.0):
                s = q.moved(side=side)
                plate(
                    s,
                    [(0.014, -0.506), (0.014, -1.339), (0.219, -1.073), (0.265, -0.917)],
                    0.037,
                    0.047,
                    p.blue if side < 0.0 else ROCK,
                )
            q.drum(0.0, -0.988, 0.041, 0.054, 0.054, 0.019, p.brass, 9)
        else:
            sector(p, 0.531, 1.202, t + 1.5, t + 42.0, 0.034, 0.045, mid if i % 2 else high, 6)
            plate(
                q, [(0.089, -0.466), (0.261, -0.431), (0.768, -0.872), (0.727, -1.043)], 0.036, 0.049, p.brass
            )
            q.drum(0.229, -1.052, 0.04, 0.066, 0.066, 0.021, TILE, 9)
    p.drum(0.0, 0.0, 0.04, 0.343, 0.343, 0.013, mid, 24)
    loop(p, 0.232, 0.041, 0.044, 0.017, p.brass, 24)


def spine(p, reach, aviary):
    """One continuous avenue from the central square to an outside street."""
    a = 1.8
    n = math.ceil((reach - a) / (1.241 if aviary else 1.574))
    step = (reach - a) / n
    slot = ROCK if aviary else TILE
    for i in range(n):
        y = a + (i + 0.5) * step
        p.box(0.0, y, 0.022, 2.919, step - 0.018, 0.036, slot, False, 0.109)
        if aviary:
            p.box(0.0, y, 0.034, 0.162, step - 0.071, 0.017, p.timber, False, 0.041)
        elif i == 0 or i == n - 1:
            p.box(0.0, y, 0.034, 2.723, 0.182, 0.017, p.timber, False, 0.023)
        for s in (-1, 1):
            q = p.moved(1.628 * s, side=s)
            if aviary:
                q.box(0.0, y, 0.025, 0.307, step - 0.021, 0.031, TILE)
                q.box(0.056, y, 0.034, 0.055, step - 0.143, 0.026, p.brass)
                if i in (0, n - 1):
                    # Flush lenses in a pair of short sections of the
                    # channel. No additional dynamic lighting is needed.
                    for side in (-1.0, 1.0):
                        q.box(
                            -0.07,
                            y + side * (0.25 * step + 0.051),
                            0.034,
                            0.05,
                            0.5 * step - 0.156,
                            0.024,
                            p.blue,
                        )
                    q.box(-0.07, y, 0.034, 0.05, 0.239, 0.024, TEAL)
                else:
                    q.box(-0.07, y, 0.034, 0.05, step - 0.052, 0.024, p.blue)
            else:
                q.box(0.0, y, 0.02, 0.306, step - 0.034, 0.034, p.black)
                for j in (-1, 1):
                    q.box(0.133 * j, y, 0.029, 0.036, step - 0.022, 0.029, p.steel if j > 0 else p.brass)
                for v in range(7):
                    insert = HONEY if i in (0, n - 1) and v == 3 else p.slate
                    q.box(0.0, y + (v - 3.0) * step / 7.0, 0.03, 0.268, 0.066, 0.023, insert)
    if aviary:
        p.box(0.0, reach - 0.077, 0.034, 2.693, 0.079, 0.025, p.brass)


def room(p, b, index):
    # The strips describe the foundations of the four surrounding buildings.
    x, y = b.a - 1.812, b.b - 1.812
    cx, cy = 1.804 + x * 0.5, 1.804 + y * 0.5
    if b.aviary:
        edge = 1.792
        n = math.ceil(x / edge)
        for j in range(n):
            p.box(
                1.804 + x * (j + 0.5) / n,
                cy,
                0.024,
                x / n - 0.019,
                y,
                0.032,
                (TILE, BASE, TILE, TILE)[index],
                False,
                0.074,
            )
        p.box(cx, b.b - 0.139, 0.029, x - 0.244, 0.222, 0.024, p.timber, False, 0.048)
        p.box(b.a - 0.129, cy - 0.14, 0.031, 0.198, y - 0.433, 0.02, p.steel, False, 0.048)
        p.box(b.a - 0.16, cy - 0.14, 0.035, 0.026, y - 0.539, 0.019, p.blue)
    else:
        for j in range(4):
            p.box(
                cx,
                1.804 + y * (j + 0.5) / 4.0,
                0.023,
                x,
                y / 4.0 - 0.022,
                0.034,
                (BASE, TILE, BASE, TILE)[index],
                False,
                0.023,
            )
        for j in range(2):
            p.box(cx, b.b - 0.11 - j * 0.116, 0.036, x - 0.147, 0.058, 0.022, p.steel)
            p.box(b.a - 0.11 - j * 0.116, cy - 0.16, 0.036, 0.058, y - 0.436, 0.022, p.timber)


def build(p, h):
    p.box(0, 0, (ROOT + PAVING) * 0.5, h.width, h.depth, PAVING - ROOT, -1, True)
    p.box(0, 0, (ROOT + 0.021) * 0.5, h.width, h.depth, 0.021 - ROOT, p.black)
    p.box(0, 0, 0.022, 3.579, 3.579, 0.036, ROCK if h.aviary else TILE, False, 0.082)
    compass(p, h.aviary)
    for j in range(4):
        spine(p.moved(yaw=90 * j), h.a if j % 2 else h.b, h.aviary)
        room(quarter(p, h.rooms[j]), h, j)
        drains(quarter(p, h.rooms[j]), h, j)


def channel(p, length, width, bronze):
    """A replaceable slot drain with flush blades and four retaining lugs.

    The paving is at 40 mm. Keep every top at least three millimetres
    above the stone beneath it and the finish within 11 mm of the trace.
    """
    p.box(0.0, 0.0, 0.031, length, width, 0.026, p.black, False, 0.039)
    n = max(5, round((length - 0.35) / 0.123))
    dx = (length - 0.316) / n
    for j in range(n):
        x = (j + 0.5 - 0.5 * n) * dx
        a = 0.083 * width
        b = 0.224 * dx
        y = 0.342 * width
        plate(
            p,
            [(x - b - a, -y), (x + b - a, -y), (x + b + a, y), (x - b + a, y)],
            0.024,
            0.047,
            p.slate if j % 6 else p.steel,
        )
    for s in (-1.0, 1.0):
        p.box(0.0, 0.446 * width * s, 0.036, length - 0.061, 0.027, 0.022, p.brass if bronze else p.steel)
        x = (0.5 * length - 0.089) * s
        p.box(x, 0.0, 0.036, 0.133, 0.653 * width, 0.022, p.slate, False, 0.022)
        for y in (-1.0, 1.0):
            p.drum(x, 0.194 * width * y, 0.044, 0.021, 0.021, 0.013, p.brass, 7)


def drains(p, h, i):
    r = h.rooms[i]
    if h.aviary:
        # Drain on the low side of the growing tray, interrupted by
        # a deliberate gap between independently isolated circuits.
        x, y = (0.5 * (r.start + r.end), r.lane)
        offset = (0.543, -0.539, 0.572, 0.583)[i]
        length = (r.end - r.start) * 0.348
        for j in (-1.0, 1.0):
            q = p.moved(x + j * (length * 0.5 + 0.136), y + offset)
            channel(q, length, 0.201, i in (0, 2))
    else:
        # Under the presses and salting slab. Keep the dry fruit stalls
        # in front free of grates, and use a circular floor fitting there.
        x = 0.5 * (r.start + r.end)
        if i >= 2:
            channel(p.moved(x, r.lane + 0.547), 0.723 * (r.end - r.start), 0.217, i == 2)
        elif i == 1:
            for k in (0, 1):
                q = p.moved(x + 1.099 * k - 1.272, r.lane + 0.477)
                q.drum(0.0, 0.0, 0.03, 0.167, 0.167, 0.028, p.black, 16)
                loop(q, 0.167, 0.036, 0.034, 0.022, p.brass, 16)
                for j in range(5):
                    length = 0.263 - 0.028 * (j - 2) ** 2
                    q.box(0.0, 0.052 * (j - 2), 0.037, length, 0.033, 0.022, p.steel)
