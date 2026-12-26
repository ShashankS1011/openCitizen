"""Eight physical worktops for merchants under the upper street.

The point of sale, staff reach and passing space are constant. All equipment
is real geometry. Detailed goods are shared instances across the city while
each chamber is built against the exact grade of its pavement.
"""

from __future__ import annotations
from math import cos, sin, tau
from ..crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    INK,
    IRON,
    PAINT,
    PEARL,
    RED,
    SLATE,
    SPAR,
    WHITE,
)
from ..podia.portico.plan import ROSE
from ..streetgoods.hardware import eye
from .merchants import PREFIX as PREFIX, TEA, GAUGE, GROW, STORE, REPAIR, KITCHEN, ISSUE, FOLIO

DESKS = {
    TEA: (ROSE, BRASS, HONEY),
    GROW: (PEARL, COPPER, WHITE),
    GAUGE: (BLUE, ALLOY, ICE),
    STORE: (SPAR, PAINT, WHITE),
    REPAIR: (DARK, PAINT, HONEY),
    KITCHEN: (ROSE, COPPER, RED),
    ISSUE: (PEARL, ALLOY, ICE),
    FOLIO: (SLATE, BRASS, HONEY),
}


def pos(q):
    return (q.width * 0.264 if q.loft else 0.0, q.depth - 1.531)


def _base(m, coat, trim, light, op):
    m.box(0.0, 0.0, 0.092, 1.624, 0.552, 0.184, IRON, True, cut=0.079, segments=3)
    m.box(0.0, 0.0, 0.496, 1.674, 0.57, 0.788, coat, True, cut=0.085, segments=3)
    m.box(0.0, 0.0, 0.852, 1.741, 0.624, 0.107, INK, cut=0.072, segments=4)
    m.box(0.0, 0.0, 0.926, 1.783, 0.667, 0.076, trim, True, cut=0.092, segments=4)
    m.box(0.0, 0.0, 0.966, 1.729, 0.647, 0.042, DARK, cut=0.079, segments=3)
    m.box(0.0, -0.296, 0.811, 1.59, 0.055, 0.05, light, cut=0.02)
    if op in (REPAIR, STORE):
        for j in (-1.0, 1.0):
            r = m.moved(j * 0.37, -0.263, 0.48)
            r.box(0.0, -0.024, 0.0, 0.683, 0.042, 0.507, INK, cut=0.018)
            for i in range(4):
                q = r.moved(y=-0.047, z=(i - 1.5) * 0.116)
                q.box(0.0, 0.0, 0.0, 0.649, 0.031, 0.097, SPAR)
                q.box(0.061, -0.021, 0.022, 0.349, 0.035, 0.026, ALLOY)
                q.box(-0.25, -0.021, 0.003, 0.084, 0.014, 0.039, trim)
            m.box(j * 0.779, -0.233, 0.474, 0.131, 0.167, 0.817, trim, cut=0.053)
            m.box(j * 0.779, -0.308, 0.212, 0.141, 0.056, 0.222, IRON, cut=0.018)
        # Worn fall bars in front of the trays.
        for y in (-0.351, 0.348):
            m.beam((-0.781, y, 0.144), (0.781, y, 0.144), 0.063, ALLOY, n=7)
        # Tie the rear guard to the carcass. Its bar alone floats 35 mm away.
        for x in (-.706,.706):
            m.beam((x,.264,.144),(x,.348,.144),.043,SLATE,n=7)
    elif op in (TEA, KITCHEN):
        from ..streetgoods.hardware import rag

        m.box(0.0, -0.297, 0.407, 1.161, 0.036, 0.432, ROSE)
        for i in range(15):
            x = (i - 7) * 0.093
            m.box(x, -0.308, 0.433, 0.059, 0.049, 0.585, ROSE if i % 3 else trim)
        m.beam((-0.771, -0.367, 0.694), (0.771, -0.367, 0.694), 0.033, BRASS, n=8)
        for s in (-1, 1):
            m.beam(
                (s * 0.703, -0.249, 0.694), (s * 0.703, -0.391, 0.694), 0.059, trim, n=8
            )
            m.box(s * 0.736, -0.255, 0.516, 0.151, 0.127, 0.575, trim, cut=0.059)
        if op == KITCHEN:
            for i in (-1, 0, 1):
                rag(
                    m.moved(i * 0.425, -0.369, 0.701),
                    0.407,
                    0.423,
                    BLUE if i else DARK,
                    PEARL,
                )
        else:
            rag(m.moved(-0.449, -0.369, 0.701), 0.324, 0.347, SPAR, BRASS)
            m.drum(0.261, -0.311, 0.399, 0.182, 0.079, 0.123, BRASS, n=12)
    elif op in (GAUGE, ISSUE):
        m.box(0.0, -0.273, 0.491, 1.453, 0.043, 0.462, INK, cut=0.018)
        for s in (-1.0, 1.0):
            for k in range(3):
                m.beam(
                    (s * (0.227 + k * 0.056), -0.302, 0.283),
                    (s * (0.42 + k * 0.056), -0.302, 0.664),
                    0.021,
                    ALLOY if k else light,
                )
            m.box(s * 0.648, -0.302, 0.482, 0.151, 0.086, 0.724, coat, cut=0.034)
        m.beam((0.0, -0.276, 0.481), (0.0, -0.343, 0.481), 0.303, trim, n=12)
        m.beam((0.0, -0.34, 0.481), (0.0, -0.36, 0.481), 0.224, INK, n=12)
        m.beam((0.0, -0.359, 0.481), (0.0, -0.364, 0.481), 0.127, light, n=12)
        m.beam((0.0, -0.36, 0.481), (0.0, -0.368, 0.481), 0.09, coat, n=10)
    else:
        m.box(0.0, -0.273, 0.397, 1.422, 0.041, 0.439, SPAR, cut=0.016)
        m.box(0.0, -0.291, 0.427, 1.318, 0.047, 0.355, INK, cut=0.023)
        for i in range(16):
            x = (i - 7.5) * 0.079
            m.box(x, -0.308, 0.425, 0.035, 0.036, 0.354, trim if i % 7 == 0 else coat)
        for sign in (-1, 1):
            r = m.moved(0.758 * sign, -0.261)
            r.box(0.0, 0.0, 0.469, 0.095, 0.091, 0.659, trim, cut=0.031)
            r.box(0.0, -0.037, 0.51, 0.053, 0.026, 0.423, INK)
            r.box(0.0, -0.055, 0.579, 0.032, 0.013, 0.172, light)
    # Small magnetic tender tray. The display faces the customer.
    r = m.moved(-0.056, -0.189, 0.985, -6.0)
    r.box(0.0, 0.0, 0.021, 0.284, 0.198, 0.042, ALLOY, cut=0.034, segments=2)
    r.box(0.0, 0.0, 0.046, 0.246, 0.159, 0.018, INK, cut=0.023)
    r.ring(0.0, 0.0, 0.058, 0.048, 0.048, 0.008, 0.012, ICE, segments=12)
    for i in range(3):
        r.box(0.083, -0.03 + i * 0.032, 0.058, 0.045, 0.011, 0.009, WHITE)


def helmet(m, coat, tint):
    """Pressure hood, opaque sun visor, neck bearing and hose couplers."""
    m.lathe(
        [
            (0.0, 0.123),
            (0.046, 0.142),
            (0.067, 0.132),
            (0.145, 0.161),
            (0.224, 0.152),
            (0.304, 0.121),
            (0.343, 0.069),
            (0.354, 0.026),
        ],
        coat,
        14,
    )
    m.ring(0.0, 0.0, 0.036, 0.151, 0.151, 0.041, 0.036, IRON, segments=14)
    m.ring(0.0, 0.0, 0.059, 0.142, 0.142, 0.013, 0.013, ALLOY, segments=14)
    mask = m.moved(y=-0.052)
    mask.lathe([(0.108, 0.095), (0.143, 0.143), (0.241, 0.14), (0.274, 0.105)], INK, 14)
    mask.lathe([(0.11, 0.109), (0.128, 0.139), (0.146, 0.145)], DARK, 14)
    mask.box(0.0, -0.14, 0.18, 0.103, 0.011, 0.013, tint, cut=0.005)
    for sign in (-1, 1):
        q = m.moved(sign * 0.151, 0.0, 0.186, sign * 90.0)
        q.beam((0, 0, 0), (0, -0.024, 0), 0.112, IRON, n=12)
        q.beam((0, -0.019, 0), (0, -0.031, 0), 0.069, ALLOY, n=10)
        q.beam((0, -0.031, 0), (0, -0.034, 0), 0.035, tint, n=10)
        eye(q.moved(y=-0.021, z=0.015), 0.089, 0.044, ALLOY, 0.009)


def pot(m, colour, *, seed=0, display=False):
    """Terraced starter cups, with a taller flowering specimen at the counter."""
    from .cabinets import plant_cluster

    m.lathe(
        [
            (-0.002, 0.076),
            (0.026, 0.087),
            (0.105, 0.116),
            (0.121, 0.116),
            (0.133, 0.098),
        ],
        colour,
        10,
    )
    m.drum(0.0, 0.0, 0.134, 0.094, 0.094, 0.019, INK, n=10)
    flower = m.wine if display and seed % 2 else m.linen if seed % 5 == 1 else None
    plant_cluster(
        m.moved(z=0.141),
        seed,
        radius=0.113,
        height=0.247 if display else 0.223,
        leaves=12 if display else 8,
        flower=flower,
    )


def motor(m, trim):
    m.box(0.0, 0.0, 0.042, 0.419, 0.326, 0.084, INK, cut=0.047)
    for s in (-1, 1):
        m.box(s * 0.141, 0.0, 0.105, 0.063, 0.222, 0.146, ALLOY)
    for l, r, w, c in (
        (-0.208, 0.215, 0.23, IRON),
        (-0.146, 0.121, 0.264, DARK),
        (-0.228, -0.167, 0.277, trim),
        (0.174, 0.22, 0.258, ALLOY),
        (-0.262, -0.211, 0.099, SPAR),
    ):
        m.beam((l, 0.0, 0.211), (r, 0.0, 0.211), w, c, n=12)
    for i in range(8):
        x = (i - 3.5) * 0.031
        m.beam(
            (x, 0.0, 0.211),
            (x + 0.011, 0.0, 0.211),
            0.282,
            ALLOY if i % 2 else SPAR,
            n=12,
        )
    m.cable(
        [
            (-0.131, 0.084, 0.212),
            (-0.141, 0.078, 0.37),
            (-0.117, 0.049, 0.4),
            (0.133, 0.034, 0.411),
            (0.155, -0.004, 0.39),
            (0.16, 0.0, 0.277),
        ],
        0.025,
        trim,
        n=6,
    )


def case(m, coat, trim):
    m.box(0.0, 0.0, 0.142, 0.523, 0.321, 0.284, coat, cut=0.05, segments=2)
    for sign in (-1, 1):
        x = sign * 0.182
        m.box(x, 0.0, 0.144, 0.058, 0.336, 0.304, IRON, cut=0.022)
        m.box(x, -0.163, 0.115, 0.041, 0.028, 0.112, trim)
    m.box(0.0, -0.162, 0.148, 0.24, 0.024, 0.09, INK)
    m.box(0.045, -0.172, 0.152, 0.128, 0.019, 0.024, trim)
    eye(m.moved(z=0.283), 0.192, 0.077, ALLOY, 0.022)


def folios(m, seed):
    covers = (ROSE, SLATE, BLUE, BRASS, PEARL, DARK)
    for i in range(8):
        h = 0.176 + 0.021 * ((seed + 5 * i) % 7)
        r = m.moved(x=(i - 3.5) * 0.059)
        r.box(0.0, 0.0, h * 0.5, 0.055, 0.19, h, covers[(i + seed) % 6], cut=0.009)
        r.box(
            0.0, -0.095, h * 0.71, 0.036, 0.007, 0.039, HONEY if i % 4 == 1 else ALLOY
        )
        r.box(0.0, -0.096, 0.039, 0.051, 0.011, 0.013, COPPER)


def kettle(m, coat):
    m.lathe(
        [(0.0, 0.091), (0.018, 0.124), (0.168, 0.124), (0.2, 0.092), (0.219, 0.082)],
        coat,
        12,
    )
    m.drum(0.0, 0.0, 0.216, 0.104, 0.104, 0.023, DARK, n=12)
    m.drum(0.0, 0.0, 0.241, 0.032, 0.032, 0.047, BRASS, n=10)
    m.cable(
        [
            (-0.102, 0.0, 0.071),
            (-0.158, 0.0, 0.086),
            (-0.193, 0.0, 0.178),
            (-0.23, 0.0, 0.201),
        ],
        0.042,
        BRASS,
    )
    eye(m.moved(z=0.171), 0.21, 0.187, IRON, 0.024)


def cups(m, kitchen):
    for i in range(5):
        m.moved(z=0.035 * i).lathe(
            [(0.0, 0.065), (0.045, 0.094), (0.082, 0.119), (0.093, 0.12)],
            PEARL if i % 2 else BLUE,
            n=12,
        )
    m.drum(0.0, 0.0, 0.236, 0.108, 0.108, 0.008, INK, n=12)
    if kitchen:
        for k in range(2):
            m.beam(
                (-0.064, 0.025 * k, 0.243), (0.148, 0.025 * k, 0.244), 0.009, ROSE, n=6
            )
    else:
        r = m.moved(y=-0.129)
        r.lathe([(0.0, 0.042), (0.041, 0.058), (0.103, 0.064)], COPPER, 10)


def dial(m, tint):
    m.box(0.0, 0.0, 0.032, 0.302, 0.224, 0.064, DARK, cut=0.042, segments=2)
    m.box(0.0, 0.0, 0.134, 0.076, 0.067, 0.161, BRASS)
    m.beam((0.0, 0.054, 0.246), (0.0, -0.019, 0.246), 0.351, ALLOY, n=16)
    m.beam((0.0, -0.019, 0.246), (0.0, -0.037, 0.246), 0.318, INK, n=16)
    for k in range(13):
        a = tau * k / 16.0
        m.beam(
            (0.122 * sin(a), -0.04, 0.246 - 0.122 * cos(a)),
            (0.147 * sin(a), -0.04, 0.246 - 0.147 * cos(a)),
            0.011,
            tint if k % 4 == 0 else BRASS,
            n=4,
        )
    m.beam((-0.032, -0.044, 0.208), (0.086, -0.044, 0.312), 0.016, WHITE, n=6)


def draw(m, trade):
    coat, trim, lamp = DESKS[trade]
    _base(m, coat, trim, lamp, trade)
    if trade == GROW:
        pot(m.moved(-0.537, 0.03, 0.987, -9.0), BRASS, seed=19, display=True)
        pot(m.moved(0.477, 0.064, 0.987, 11.0), SPAR, seed=12, display=True)
        pot(m.moved(0.337, -0.141, 0.987), PEARL, seed=6, display=True)
    else:
        from . import samples

        samples.draw(m.moved(z=0.987), trade)
