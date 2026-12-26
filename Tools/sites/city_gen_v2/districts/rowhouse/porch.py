"""A stair inside the recess behind the east shop.

The lower wall ends at 11.4 m and the stone pavement continues to 13.0 m.
Keep the entire stair within that strip. It shares the existing pavement as
its first landing and joins the upper flight via the open east side.
"""

from __future__ import annotations
from ..crowns.saddle import ALLOY, BRASS, COPPER, DARK, HONEY, SLATE, SPAR
from .joinery import FLOOR, guards

SILL = 0.22
Y = 12.358
TOP = 9.578
LENGTH = 6.0
REST = 1.24
START = TOP + 2 * LENGTH + REST
NOTCH = (TOP, TOP + LENGTH + REST, 11.702)
RISE = (FLOOR - SILL) * 0.5
STEPS = 20
BOTTOM = SILL + RISE / STEPS - 0.176


def approach():
    """Measured line up two lower runs to the foot of the four upper flights."""
    bias = 0.125 * LENGTH / RISE
    return [
        (23.267, 12.326, SILL),
        (START + bias, 12.326, SILL),
        (START - LENGTH + bias, 12.326, SILL + RISE),
        (TOP + LENGTH + bias, 12.326, SILL + RISE),
        (TOP + bias, 12.326, FLOOR),
        (8.922, 12.007, FLOOR),
        (8.935, 11.281, FLOOR),
        (8.935, -3.211, FLOOR),
    ]


def entrance(p):
    for flight in range(2):
        base = SILL + flight * RISE
        start = START - flight * (LENGTH + REST)
        for i in range(STEPS):
            x = start - (i + 0.5) * LENGTH / STEPS
            h = base + (i + 1) * RISE / STEPS
            p.box(x, Y, h - 0.088, LENGTH / STEPS + 0.004, 1.222, 0.176, SLATE, True)
            if i % 2 == 0:
                p.box(x + 0.121, Y, h - 0.012, 0.043, 1.193, 0.034, BRASS)
        for side in (-1, 1):
            y = Y + side * 0.533
            for dh, w, d, mat in (
                (-0.165, 0.19, 0.296, SPAR),
                (0.637, 0.077, 0.101, ALLOY),
                (1.053, 0.088, 0.106, BRASS),
            ):
                # The toe tie begins inside the first nosing, above the
                # intact public pavement.
                toe = 0.106 if (flight == 0 and dh < 0.0) else 0.0
                p.beam(
                    (start - toe * LENGTH, y, base + dh + toe * RISE),
                    (start - LENGTH, y, base + RISE + dh),
                    w,
                    mat,
                    d,
                    True,
                )
            for i in range(5):
                z = base + RISE * i * 0.25
                foot = max(z - 0.25, SILL - 0.002)
                p.box(
                    start - LENGTH * i * 0.25,
                    y,
                    (foot + z + 1.084) * 0.5,
                    0.093,
                    0.084,
                    z + 1.084 - foot,
                    DARK,
                    True,
                )
            if side > 0:
                # A service stringer ties back into the existing structural
                # wall just underneath the dressed stone steps.
                for i in (1, 3):
                    x = start - LENGTH * i * 0.25
                    z = base + RISE * i * 0.25
                    p.box(x, Y - 0.031, z - 0.207, 0.433, 1.262, 0.243, COPPER, True)
                    p.box(x, Y + 0.581, z - 0.195, 0.303, 0.094, 0.094, HONEY)
    pivot = START - LENGTH - REST * 0.5
    z = (SILL + FLOOR) * 0.5
    p.box(pivot, Y, z - 0.148, REST + 0.034, 1.22, 0.296, SPAR, True)
    p.box(pivot, Y, z - 0.042, REST + 0.014, 1.229, 0.082, ALLOY, True)
    for sign in (-1, 1):
        guards(p.moved(pivot, Y + sign * 0.533, z), REST, rail=BRASS)
    p.box(pivot, Y - 0.034, (z + SILL) * 0.5, 0.367, 1.206, z - SILL, SPAR, True)
    # Continuous guard over the outside edge and the open well in the upper
    # slab. The top step is level with the raised ceramic gallery.
    p.box((TOP + 3.07) * 0.5, 12.661, FLOOR - 0.135, TOP - 3.069, 0.591, 0.27, SPAR, True)
    guards(p.moved((3.07 + TOP) * 0.5, 12.856, FLOOR), TOP - 3.07, rail=BRASS, skin=SPAR)
    guards(p.moved(TOP + (LENGTH + REST) * 0.5, 11.609, FLOOR), LENGTH + REST, rail=BRASS)
    guards(p.moved(TOP + LENGTH + REST + 0.014, 12.101, FLOOR, yaw=90), 1.016, rail=BRASS)
    guards(p.moved(20.163, 12.567, FLOOR), 6.704, rail=BRASS, skin=SPAR)
