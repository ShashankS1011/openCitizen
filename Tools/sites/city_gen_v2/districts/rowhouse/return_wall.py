"""Service return in the reveal beside the Lantern stair.

The lower wall ends at Y 11.400. The existing condenser fins on the long
return extend to 11.661, with another bank coming around the corner.
Carry the gutter above both and feed the shaded shop return between them.
"""

from __future__ import annotations

from math import cos, pi, sin

from ...windward.panes import window
from ..crowns.saddle import ALLOY, BRASS, COPPER, DARK, HONEY, INK, PAINT, PEARL, SLATE, SPAR


def _inspection(p):
    """Three narrow inspection lights at the workshop's last mullion."""
    # The interval 22.95 to 23.59 is clear of both lengths of vent panel.
    q = p.moved(23.267, 11.40, 2.032, yaw=180)
    q.box(0, -0.047, 1.388, 0.626, 0.113, 2.796, INK)
    for side in (-1, 1):
        q.box(side * 0.297, -0.108, 1.388, 0.043, 0.216, 2.798, ALLOY)
        q.box(side * 0.296, -0.212, 1.388, 0.033, 0.026, 2.737, BRASS)
    for level in range(3):
        z = 0.071 + 0.884 * level
        window(q, 0.0, -0.121, z + 0.445, 0.569, 0.83, 7, level % 2)
        q.box(0, -0.127, z, 0.621, 0.252, 0.087, SPAR)
        q.box(0, -0.253, z - 0.026, 0.601, 0.023, 0.032, COPPER)
    q.box(0, -0.113, 2.746, 0.619, 0.235, 0.136, SLATE)
    q.box(0, -0.215, 2.689, 0.471, 0.086, 0.094, HONEY)


def _weatherhead(p):
    # Keep the ventilator outlets open. This shallow rain hood sits beyond
    # their face and is supported at the ends and by two intermediate ties.
    p.box(21.943, 11.805, 4.982, 3.373, 0.197, 0.143, SPAR)
    p.box(21.943, 11.888, 4.889, 3.379, 0.071, 0.092, COPPER)
    p.box(21.867, 11.803, 4.891, 2.624, 0.038, 0.066, HONEY)
    for x in (20.366, 21.46, 22.575, 23.499):
        p.box(x, 11.625, 4.982, 0.086, 0.421, 0.116, DARK)
        p.beam((x, 11.514, 5.385), (x, 11.866, 4.991), 0.045, ALLOY, 0.061)
        p.box(x, 11.461, 5.37, 0.111, 0.151, 0.136, COPPER)


def _control(p):
    """Regulator on the supply, wheel on the return facing the first landing."""
    hand = p.elevation(21.46, 11.744, 3.078)
    hand.drum(0, 0, 0.074, 0.057, 0.057, 0.226, ALLOY, 8)
    hand.ring(0, 0, 0, 0.154, 0.154, 0.027, 0.032, PAINT, 16)
    for j in range(3):
        a = 2 * pi * j / 3 + 0.373
        hand.beam((0, 0, 0.018), (0.144 * cos(a), 0.144 * sin(a), 0), 0.024, PAINT, 0.021)
    hand.drum(0, 0, -0.046, 0.031, 0.031, 0.039, DARK, 6)

    dial = p.elevation(20.366, 11.746, 3.816)
    dial.drum(0, 0, 0.082, 0.053, 0.053, 0.242, SPAR, 8)
    dial.drum(0, 0, -0.018, 0.104, 0.104, 0.046, PEARL, 10)
    dial.ring(0, 0, -0.014, 0.122, 0.122, 0.026, 0.091, DARK, 10)
    dial.beam((-0.023, -0.031, -0.041), (0.054, 0.065, -0.041), 0.014, COPPER, 0.012)


def entrance(p):
    """Vertical feeds pick up the same brass and slate as the stair strings."""
    # Head socket, shielded overflow and the cast-iron water return.
    p.box(16.686, 11.453, 6.379, 13.489, 0.164, 0.339, SLATE, True)
    p.box(16.686, 11.598, 6.264, 13.538, 0.146, 0.166, SPAR)
    p.box(16.686, 11.676, 6.228, 13.56, 0.053, 0.063, COPPER)
    for x in (11.335, 16.675, 22.446):
        p.box(x, 11.645, 6.328, 1.292, 0.14, 0.136, DARK)
        p.box(x, 11.717, 6.308, 0.947, 0.042, 0.047, HONEY)
    x = 16.675
    p.drum(x, 11.52, 3.511, 0.107, 0.107, 5.816, COPPER, 10)
    for z in (0.747, 2.032, 4.41, 6.25):
        p.box(x, 11.445, z, 0.267, 0.133, 0.227, SPAR)
        p.drum(x, 11.52, z, 0.129, 0.129, 0.134, ALLOY, 8)
    # Walk-height conduit below the old spaced condenser blades.
    p.box(20.119, 11.471, 2.033, 6.943, 0.167, 0.084, DARK, True)
    p.box(20.119, 11.558, 2.043, 6.911, 0.042, 0.025, BRASS)
    p.box(23.484, 11.462, 1.211, 0.186, 0.157, 1.714, SPAR)
    p.box(23.484, 11.556, 1.391, 0.093, 0.062, 0.976, BRASS)
    for x, w in ((20.366, 0.132), (20.969, 0.116), (21.46, 0.176), (22.575, 0.122)):
        p.box(x, 11.442, 3.50, w, 0.118, 2.979, DARK)
        p.drum(x, 11.546, 3.50, w * 0.35, w * 0.35, 2.97, COPPER if w > 0.12 else ALLOY, 8)
        for z in (2.179, 3.078, 4.728):
            p.box(x, 11.526, z, w + 0.026, 0.176, 0.084, SPAR)
    _inspection(p)
    _weatherhead(p)
    _control(p)
