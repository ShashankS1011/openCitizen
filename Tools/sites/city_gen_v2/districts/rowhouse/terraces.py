"""Windbreaks and sheltered seating built on the two open transfer floors."""

from __future__ import annotations

from ..crowns.saddle import ALLOY, BLUE, BRASS, COPPER, DARK, HONEY, ICE, PEARL, SLATE, SPAR, _slot
from .joinery import FLOOR, guards


def parapets(p, *, span, outside, edge, west_services=False):
    """Return the existing court rail to the building corners. Keep sleeves
    for the two projecting returns of the western service wall."""
    c = 23.948
    length = c - span * 0.5
    for side in (-1, 1):
        q = p.moved(0, 1.36, FLOOR, yaw=(1 - side) * 90)
        for sign in (-1, 1):
            end = q.moved(sign * (c - length * 0.5), -outside)
            guards(end, length, rail=edge, skin=SLATE, pitch=2.671)
            end.box(0, 0, 0.811, length - 0.216, 0.113, 0.063, ALLOY)
            for k in (-1, 1):
                end.box(k * length * 0.302, -0.046, 0.387, 2.121, 0.079, 0.09, edge)
        r = q.moved(c, 0, yaw=90)
        if not west_services or side == 1:
            guards(r, outside * 2.0, rail=edge, pitch=2.667)
        else:
            guards(r, 7.405, rail=edge)
            for end in (-1, 1):
                reach = outside - 5.893
                guards(r.moved(x=end * (outside - reach * 0.5)), reach, rail=edge)


def waiting(p, width, finish):
    """A curved-end four-place settle anchored on continuous plinth rails.

    The two benches share the same bearing centres and the brass arm returns
    also support a pair of small tables. People face local minus Y.
    """
    p.box(0, 0, 0.117, width - 0.117, 0.899, 0.261, SPAR, True, cut=0.29, segments=3)
    p.box(0, 0, 0.287, width - 0.383, 0.773, 0.139, DARK, True, cut=0.187)
    p.box(0, -0.097, 0.371, width, 0.817, 0.146, finish, True, cut=0.241, segments=3)
    p.box(
        0,
        -0.132,
        0.441,
        width - 0.082,
        0.67,
        0.076,
        _slot("MI_PBR_TeakMarine"),
        True,
        cut=0.21,
        segments=2,
    )
    p.moved(0, 0.271, 0.663).pitched(-8).box(
        0, 0, 0, width - 0.097, 0.223, 0.631, SLATE, True, cut=0.057
    )
    p.box(0, 0.31, 0.972, width, 0.343, 0.146, finish, True, cut=0.113, segments=3)
    pitch = (width - 0.382) * 0.25
    for k in (-1.5, -0.5, 0.5, 1.5):
        q = p.moved(x=k * pitch)
        q.moved(0, 0.139, 0.716).pitched(-8).box(
            0, 0, 0, pitch - 0.033, 0.121, 0.393, finish, cut=0.036
        )
        q.box(0, -0.436, 0.163, pitch * 0.704, 0.052, 0.057, BRASS)
    for sign in (-1, 1):
        x = sign * (width * 0.5 - 0.099)
        p.box(x, -0.069, 0.473, 0.171, 0.781, 0.475, SPAR, True, cut=0.044)
        p.box(x, -0.061, 0.689, 0.193, 0.774, 0.079, BRASS, True, cut=0.049)
        r = p.moved(sign * width * 0.28, -1.43)
        r.drum(0, 0, 0.067, 0.319, 0.319, 0.162, SLATE, 12, True)
        r.drum(0, 0, 0.353, 0.102, 0.102, 0.641, ALLOY, 10, True)
        r.drum(0, 0, 0.684, 0.418, 0.418, 0.111, finish, 14, True)
        r.ring(0, 0, 0.739, 0.426, 0.426, 0.047, 0.044, BRASS, 14)


def raked_canopy(p, width, tint):
    """Slot the shade between supported outriggers and the curved valance."""
    z = 2.947
    for end in (-1, 1):
        u = p.moved(x=end * (width * 0.5 - 0.39))
        u.box(0, 0.564, 1.424, 0.256, 0.272, 2.918, SLATE, True, cut=0.057)
        u.box(0, 0.553, 0.414, 0.411, 0.415, 0.887, tint, True, cut=0.066)
        u.beam((0, 0.538, z - 0.929), (0, -1.173, z - 0.232), 0.158, ALLOY, 0.239, True)
        u.box(0, -0.781, z - 0.153, 0.211, 3.033, 0.227, SPAR, True, cut=0.087)
        u.box(0, -1.314, z - 0.269, 0.136, 1.427, 0.065, HONEY)
    p.taper(
        0,
        -0.811,
        z - 0.11,
        width,
        3.443,
        0.719,
        ((0, 0.211), (0.103, 0.058), (0.182, 0), (0.274, 0.108)),
        tint,
        True,
        n=3,
    )
    p.box(0, -0.811, z + 0.055, width + 0.021, 3.471, 0.061, BRASS, cut=0.728, segments=3)
    p.box(0, -0.811, z + 0.177, width - 0.761, 2.65, 0.082, SLATE, cut=0.422, segments=3)
    for j in range(-3, 4):
        p.box(j * (width - 0.9) * 0.127, -0.812, z + 0.232, 0.097, 2.259, 0.078, ALLOY)


def strand(p):
    """Two social bays facing across a clear lane. Each has a view outside."""
    parapets(p, span=21.296, outside=10.977, edge=BRASS)
    for side in (-1, 1):
        q = p.moved(side * 6.326, 1.36, FLOOR, yaw=-side * 90)
        q.box(0, -0.83, 0.007, 11.824, 4.142, 0.039, BLUE, True, cut=0.814, segments=3)
        q.box(0, -2.62, 0.024, 9.378, 0.113, 0.034, BRASS)
        for end in (-1, 1):
            r = q.moved(end * 2.487, 0, 0.019)
            waiting(r, 4.303, PEARL)
            raked_canopy(r, 4.818, BLUE)
        # Tie the projecting canopy back into the hollow pier.
        for j in (-1, 0, 1):
            q.box(j * 3.649, 1.457, 2.837, 0.22, 2.239, 0.203, BRASS, True)
            q.box(j * 3.649, 0.275, 2.801, 0.207, 0.133, 0.082, ICE)
        for end in (-1, 1):
            q.box(end * 5.244, -0.777, 0.172, 0.526, 3.124, 0.337, SPAR, True, cut=0.148)
            q.box(end * 5.244, -0.788, 0.361, 0.597, 3.196, 0.133, BRASS, True, cut=0.163)
    # Narrow drainage slots on the sheltered side of the pilot house.
    for x in (-2.283, 2.283):
        p.box(x, 1.36, FLOOR + 0.006, 0.233, 16.58, 0.025, SPAR, True)
        for j in range(-13, 14):
            p.box(x, 1.36 + j * 0.602, FLOOR + 0.022, 0.248, 0.074, 0.038, BRASS)


def weir(p):
    """Quiet galleries share a low timber bench and projecting shade."""
    parapets(p, span=12.344, outside=10.933, edge=COPPER, west_services=True)
    for side in (-1, 1):
        q = p.moved(-0.279 + side * 3.314, 1.36, FLOOR, yaw=-side * 90)
        waiting(q, 4.183, _slot("MI_PBR_TeakMarine"))
        raked_canopy(q, 5.276, SLATE)
        q.box(0, 1.384, 2.937, 4.668, 1.349, 0.271, COPPER, True, cut=0.274)
        for end in (-1, 1):
            q.box(end * 2.423, 0.417, 1.287, 0.352, 0.709, 2.605, SPAR, True, cut=0.078)
            q.box(end * 2.423, 0.015, 1.621, 0.23, 0.303, 1.535, COPPER, True, cut=0.041)
            q.box(end * 2.423, -0.149, 1.826, 0.144, 0.095, 0.867, HONEY)
        # A reinstated sett at either edge of the covered passage.
        q.box(0, -2.134, 0.008, 12.701, 0.452, 0.037, SPAR, True)
        for j in range(-7, 8):
            q.box(j * 0.814, -2.134, 0.024, 0.69, 0.277, 0.034, COPPER)
