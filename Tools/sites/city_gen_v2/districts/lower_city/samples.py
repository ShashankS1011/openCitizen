"""Merchant demonstrations and samples attached to the two free counter wings.

Countertop origin, metre units. Keep a clear central strip over the payment
tray. These are opaque tabletop details supported inside the existing desk
collision. Do not register another worktop or alter the hand target.
"""

from __future__ import annotations

from math import cos, sin, tau

from ...nightlane.metal import cubic, radial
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
    SLATE,
    SPAR,
)
from . import cabinets
from .merchants import TEA, GAUGE, STORE, REPAIR, KITCHEN, ISSUE, FOLIO


def _tray(p, w, d, trim, base):
    p.taper(0.0, 0.0, -0.003, w, d, 0.047, [(0.0, 0.008), (0.014, 0.0), (0.031, 0.0)], base, n=3)
    p.rim(0.0, 0.0, 0.023, w + 0.005, d + 0.006, 0.011, 0.046, 0.022, trim, segs=3)
    return p.moved(z=0.028)


def _tea(left, right):
    """Tea for two. Bent cane grip, returned lip, steeping tins and shell scoop."""
    q = left.moved(y=0.017, yaw=16.0)
    q.lathe(
        [
            (-0.003, 0.114),
            (0.024, 0.136),
            (0.037, 0.14),
            (0.085, 0.163),
            (0.146, 0.154),
            (0.206, 0.122),
            (0.219, 0.108),
        ],
        PEARL,
        28,
    )
    for z, r, h, c in (
        (0.028, 0.139, 0.028, BRASS),
        (0.098, 0.164, 0.031, q.blue),
        (0.109, 0.165, 0.008, COPPER),
        (0.219, 0.108, 0.021, BRASS),
    ):
        q.drum(0.0, 0.0, z, r, r, h, c, n=28)
    q.lathe([(0.224, 0.119), (0.244, 0.091), (0.257, 0.033), (0.296, 0.023)], q.wood, 24)
    q.drum(0.0, 0.0, 0.29, 0.043, 0.043, 0.021, COPPER, 16)
    q.cable(
        cubic(
            (-0.116, 0.0, 0.091),
            (-0.217, 0.0, 0.109),
            (-0.186, 0.0, 0.221),
            (-0.252, 0.0, 0.238),
            13,
        ),
        lambda a: 0.102 - 0.064 * a,
        PEARL,
        n=14,
    )
    lip = q.along((-0.235, 0.0, 0.233), (-0.262, 0.0, 0.241))
    lip.drum(0.0, 0.0, 0.016, 0.025, 0.025, 0.022, BRASS, 16)
    lip.drum(0.0, 0.0, 0.027, 0.014, 0.014, 0.005, INK, 16)
    # The curved bail hangs from ears on the front and rear of the pot.
    q.cable(
        cubic(
            (0.0, -0.121, 0.165),
            (0.045, -0.251, 0.482),
            (0.045, 0.245, 0.482),
            (0.0, 0.126, 0.165),
            20,
        ),
        0.022,
        BRASS,
    )
    for sign in (1, -1):
        q.beam((0.0, 0.123 * sign, 0.173), (0.0, 0.168 * sign, 0.173), 0.061, COPPER, n=12)
    q.cable(
        cubic(
            (0.019, -0.117, 0.363),
            (0.036, -0.061, 0.421),
            (0.036, 0.054, 0.421),
            (0.019, 0.115, 0.363),
            10,
        ),
        0.033,
        q.wood,
    )
    for x, y, h, c in ((-0.133, 0.116, 0.217, BLUE), (0.053, 0.104, 0.173, right.wine)):
        b = right.moved(x, y)
        b.lathe([(-0.002, 0.064), (0.023, 0.072), (h - 0.022, 0.072), (h, 0.064)], c, n=18)
        b.drum(0.0, 0.0, h, 0.077, 0.077, 0.036, COPPER, n=18)
        b.drum(0.0, 0.0, h + 0.021, 0.022, 0.022, 0.028, BRASS, n=12)
        b.drum(0.0, 0.0, 0.068, 0.073, 0.073, 0.021, b.linen, n=18)
    for x, y, yaw in ((-0.122, -0.113, 16.0), (0.098, -0.092, 12.0)):
        b = right.moved(x, y, yaw=yaw)
        b.lathe(
            [(-0.003, 0.059), (0.011, 0.088), (0.022, 0.099), (0.024, 0.087), (0.015, 0.064)],
            q.blue,
            n=20,
        )
        cabinets._china(b.moved(z=0.014), PEARL, COPPER)
        b.drum(0.0, 0.0, 0.104, 0.065, 0.065, 0.007, b.timber, n=20)
    # A side spoon on a slim rest. The rest shares the cup stand.
    right.box(0.2, 0.091, 0.018, 0.083, 0.042, 0.04, BRASS, cut=0.017)
    right.beam((0.17, 0.172, 0.043), (0.23, 0.021, 0.027), 0.017, ALLOY, n=8)
    right.drum(0.168, 0.172, 0.043, 0.03, 0.04, 0.008, ALLOY, n=12)


def _meal(left, right):
    """Hot broth on a fired bowl, with a bamboo steamer on the other side."""
    r = left.moved(y=0.038)
    r.lathe(
        [
            (-0.003, 0.073),
            (0.019, 0.081),
            (0.056, 0.139),
            (0.113, 0.172),
            (0.146, 0.178),
            (0.156, 0.177),
            (0.157, 0.167),
            (0.125, 0.151),
            (0.059, 0.119),
            (0.026, 0.073),
        ],
        BLUE,
        28,
    )
    r.ring(0.0, 0.0, 0.151, 0.18, 0.18, 0.012, 0.012, PEARL, segments=28)
    r.drum(0.0, 0.0, 0.129, 0.157, 0.157, 0.015, r.wood, n=28)
    for i in range(8):
        q = r.moved(yaw=47 * i)
        q.cable(
            cubic(
                (-0.134, 0.0, 0.13),
                (-0.057, 0.172, 0.149),
                (0.071, -0.159, 0.156),
                (0.143, 0.044, 0.131),
                13,
            ),
            0.009,
            q.linen,
            n=5,
        )
    e = r.moved(0.037, 0.058, 0.145, yaw=37.0)
    e.drum(0.0, 0.0, 0.0, 0.047, 0.068, 0.025, PEARL, n=18)
    e.lathe([(0.007, 0.032), (0.022, 0.028), (0.028, 0.014)], PAINT, n=16)
    for i in range(5):
        x = -0.092 + i * 0.028
        e = r.moved(x, -0.066 + i * 0.017, 0.134, yaw=-99 + i * 57.0)
        cabinets._blade(e, 0.052, 0.029, 0.022, 0.027, 0.18, e.leaf, n=5)
    for i in range(8):
        x = 0.09 + 0.016 * cos(i * 2.13)
        y = -0.005 - 0.009 * i
        r.ring(x, y, 0.143, 0.011, 0.011, 0.004, 0.018, r.sage, segments=8)
    r.box(0.113, -0.246, 0.018, 0.073, 0.102, 0.041, r.timber, cut=0.014)
    for i in range(2):
        y = -0.249 + 0.022 * i
        r.beam((-0.169, y, 0.003), (0.173, y, 0.052), 0.011, BRASS, n=7)
    v = right.moved(-0.075, 0.036)
    v.drum(0.0, 0.0, 0.056, 0.176, 0.176, 0.117, v.timber, n=24)
    v.ring(0.0, 0.0, 0.146, 0.181, 0.181, 0.019, 0.072, v.timber, segments=24)
    for z in (0.034, 0.139, 0.166):
        v.ring(0.0, 0.0, z, 0.183, 0.183, 0.012, 0.012, BRASS, segments=24)
    # Pleated buns sit in the open bamboo basket.
    for i in range(3):
        b = v.moved(yaw=i * 120.0 + 9.0).moved(x=0.084, z=0.114)
        sections = []
        for z, rad, fold in (
            (-0.003, 0.049, 0.0),
            (0.023, 0.07, 0.0),
            (0.056, 0.066, 0.06),
            (0.086, 0.046, 0.16),
            (0.092, 0.011, 0.26),
        ):
            sections.append(
                [
                    (
                        cos(t + fold) * rad * (1.0 - 0.111 * (k % 2)),
                        sin(t + fold) * rad * (1.0 - 0.111 * (k % 2)),
                        z,
                    )
                    for k in range(24)
                    for t in (k * tau / 24,)
                ]
            )
        b.loft(sections, b.linen)
    b = right.moved(0.181, 0.041)
    b.lathe(
        [(-0.004, 0.057), (0.028, 0.067), (0.147, 0.066), (0.18, 0.035), (0.225, 0.029)], b.wine
    )
    b.drum(0.0, 0.0, 0.219, 0.041, 0.041, 0.036, BRASS, n=12)
    b.drum(0.0, 0.0, 0.068, 0.068, 0.068, 0.047, PEARL)
    b = right.moved(0.152, -0.142)
    b.lathe([(-0.002, 0.042), (0.052, 0.087), (0.054, 0.078), (0.014, 0.039)], DARK)
    b.drum(0.0, 0.0, 0.034, 0.067, 0.067, 0.008, b.red)


def _instruments(left, right):
    # On the left, a sextant with a bowed scale and split index arm.
    left.taper(
        0.0, 0.0, -0.003, 0.442, 0.293, 0.049, [(0.0, 0.0), (0.031, 0.0), (0.071, 0.029)], DARK, n=3
    )
    a = left.elevation(0.006, 0.012, 0.438)
    for x in (-0.105, 0.105):
        a.beam((x, -0.386, -0.013), (x * 0.52, -0.2, 0.0), 0.037, COPPER)
    a.cable(radial(230.0, 310.0, 0.337, 28), 0.037, BRASS, n=10)
    a.cable(radial(230.0, 310.0, 0.293, 24), 0.021, ALLOY, n=8)
    for i in range(23):
        t = a.moved(yaw=-39.6 + 3.6 * i)
        t.box(0.0, -0.336, 0.018, 0.006, 0.022 if i % 4 == 0 else 0.011, 0.005, PEARL)
    for angle in (-39.0, -17.0, 39.0):
        r = a.moved(yaw=angle)
        r.beam((0.0, 0.026, 0.0), (0.0, -0.344, 0.0), 0.028, COPPER)
    r = a.moved(yaw=-15.0)
    r.taper(
        0.0,
        -0.157,
        0.006,
        0.043,
        0.417,
        0.02,
        [(0.0, 0.0), (0.022, 0.0), (0.031, 0.006)],
        BLUE,
        n=2,
    )
    r.drum(0.0, -0.337, 0.043, 0.032, 0.032, 0.04, SLATE, n=12)
    r.drum(0.0, -0.337, 0.066, 0.013, 0.013, 0.021, ICE, n=8)
    a.lathe([(-0.043, 0.037), (0.033, 0.047), (0.052, 0.032), (0.091, 0.019)], BRASS, n=18)
    a.drum(0.0, 0.0, 0.095, 0.021, 0.021, 0.017, IRON, n=10)
    a.beam((-0.067, -0.121, 0.0), (0.089, -0.121, 0.0), 0.022, ALLOY)
    a.drum(0.087, -0.119, 0.01, 0.043, 0.043, 0.143, SPAR, n=16)
    a.drum(0.087, -0.119, 0.083, 0.041, 0.041, 0.024, COPPER, n=16)
    a.drum(0.087, -0.119, 0.096, 0.03, 0.03, 0.011, BLUE, n=16)
    # A portable survey optic tilts above three adjustable feet.
    c = right.moved(0.0, 0.0, 0.258)
    for i in range(3):
        q = c.moved(yaw=120.0 * i + 15.0)
        q.beam((0.173, 0.0, -0.242), (0.023, 0.0, 0.0), 0.023, SLATE, n=8)
        q.drum(0.17, 0.0, -0.245, 0.033, 0.033, 0.033, IRON, n=8)
    c.drum(0.0, 0.0, -0.022, 0.071, 0.071, 0.047, ALLOY, n=14)
    c.drum(0.0, 0.0, 0.016, 0.046, 0.046, 0.065, COPPER, n=14)
    r = c.moved(z=0.104, yaw=-44.0).elevation().pitched(-12.0)
    r.lathe(
        [
            (-0.213, 0.057),
            (-0.183, 0.064),
            (-0.162, 0.048),
            (-0.112, 0.048),
            (-0.103, 0.094),
            (0.102, 0.094),
            (0.151, 0.115),
            (0.195, 0.115),
        ],
        PEARL,
        22,
    )
    for z, rad, c in (
        (-0.184, 0.069, IRON),
        (-0.085, 0.098, SLATE),
        (0.042, 0.099, BLUE),
        (0.17, 0.117, BRASS),
    ):
        r.drum(0.0, 0.0, z, rad, rad, 0.042, c, n=22)
    r.ring(0.0, 0.0, 0.21, 0.116, 0.116, 0.013, 0.039, IRON, segments=22)
    r.drum(0.0, 0.0, 0.2, 0.107, 0.107, 0.021, BLUE, n=22)
    r.drum(0.0, 0.0, 0.21, 0.056, 0.056, 0.012, DARK, n=18)
    r.drum(0.0, 0.0, 0.217, 0.031, 0.031, 0.007, ICE, n=12)
    r.box(0.091, 0.008, -0.029, 0.059, 0.044, 0.047, SLATE, cut=0.008)


def _reading(left, right):
    # A cloth-bound open chart with a hinged loupe. The two wings follow
    # the stand inclination and share a stitched spine.
    left.box(0.0, 0.017, 0.043, 0.455, 0.26, 0.094, left.wood, cut=0.03)
    stand = left.moved(z=0.107).pitched(21.0)
    stand.box(0.0, 0.0, -0.017, 0.566, 0.336, 0.038, BRASS, cut=0.024)
    for sign in (-1, 1):
        cabinets._page(stand, sign)
        stand.box(sign * 0.177, -0.144, 0.031, 0.082, 0.041, 0.066, left.wood, cut=0.006)
    left.cable(
        [(0.225, 0.097, 0.049), (0.225, 0.13, 0.37), (0.202, 0.11, 0.394), (0.077, 0.013, 0.338)],
        0.017,
        BRASS,
    )
    r = left.moved(0.074, 0.018, 0.336).pitched(21.0)
    r.ring(0.0, 0.0, 0.0, 0.096, 0.096, 0.013, 0.032, COPPER, segments=24)
    r.drum(0.0, 0.0, 0.0, 0.023, 0.023, 0.029, ALLOY, n=10)
    r.beam((0.091, 0.0, 0.0), (0.014, 0.0, 0.0), 0.009, BRASS, n=6)
    # An orrery weighing down a stack of stitched reference volumes.
    b = right.moved(y=0.015)
    for i in range(3):
        r = b.moved(z=i * 0.054, yaw=i * 3.0 - 9.0)
        r.box(0.0, 0.0, 0.025, 0.416, 0.331, 0.055, r.linen, cut=0.011)
        for h in (0.001, 0.054):
            r.box(0.0, 0.0, h, 0.429, 0.35, 0.009, (BLUE, r.wine, DARK)[i], cut=0.016)
        r.box(-0.202, 0.0, 0.028, 0.032, 0.339, 0.059, (BLUE, r.wine, DARK)[i], cut=0.011)
    b.lathe([(0.157, 0.114), (0.183, 0.121), (0.198, 0.067), (0.229, 0.038)], BRASS, n=20)
    r = b.moved(z=0.386)
    r.drum(0.0, 0.0, -0.044, 0.009, 0.009, 0.355, ALLOY, n=8)
    for i in range(3):
        v = r.moved(yaw=72.0 * i).pitched(64.0 - 43.0 * i)
        radius = 0.181 - 0.036 * i
        v.ring(0.0, 0.0, 0.0, radius, radius, 0.009, 0.013, COPPER, segments=32)
        v.beam((0.0, 0.0, 0.0), (radius, 0.0, 0.0), 0.006, ALLOY, n=5)
        v.moved(x=radius).lathe(
            [(-0.024, 0.011), (-0.008, 0.022), (0.01, 0.021), (0.022, 0.009)],
            (PEARL, BLUE, HONEY)[i],
            n=10,
        )
    r.lathe(
        [(-0.057, 0.021), (-0.039, 0.045), (0.0, 0.056), (0.039, 0.045), (0.057, 0.021)],
        PAINT,
        n=16,
    )


def _repair(left, right):
    # A stator exposed on a swivelling test cradle. Long axis points towards
    # the visitor. The raised coils can be traced through to the terminals.
    q = left.moved(yaw=-19.0)
    q.box(0.0, 0.0, 0.027, 0.397, 0.322, 0.059, SLATE, cut=0.037, segments=3)
    for sign in (-1.0, 1.0):
        q.box(sign * 0.121, 0.0, 0.11, 0.066, 0.218, 0.154, PAINT, cut=0.024)
    r = q.elevation(0.0, 0.006, 0.237)
    r.lathe(
        [(-0.192, 0.066), (-0.161, 0.117), (-0.116, 0.14), (0.113, 0.143), (0.134, 0.137)], IRON, 24
    )
    for i in range(13):
        u = r.moved(yaw=360 * i / 13.0)
        u.box(0.0, 0.143, 0.009, 0.052, 0.047, 0.207, COPPER, cut=0.017, segments=3)
        u.box(0.0, 0.174, 0.016, 0.038, 0.025, 0.124, SLATE)
        for z in (-0.071, -0.035, 0.001, 0.037, 0.073):
            u.box(0.0, 0.171, z, 0.061, 0.011, 0.014, BRASS)
    for z in (-0.115, 0.111):
        r.ring(0.0, 0.0, z, 0.179, 0.179, 0.042, 0.037, ALLOY)
    for i in range(8):
        t = r.moved(yaw=45.0 * i + 5.0)
        t.drum(0.0, 0.162, 0.13, 0.014, 0.014, 0.028, INK, n=6)
        t.box(0.0, 0.097, 0.143, 0.019, 0.092, 0.016, ALLOY)
    r.lathe([(0.117, 0.071), (0.154, 0.071), (0.174, 0.042), (0.233, 0.034)], ALLOY, n=16)
    r.drum(0.0, 0.0, 0.232, 0.017, 0.017, 0.009, INK, n=8)
    q.box(0.061, 0.014, 0.421, 0.156, 0.158, 0.066, DARK, cut=0.017)
    for i, col in enumerate((q.red, PAINT)):
        q.drum(0.013 + 0.079 * i, 0.039, 0.465, 0.023, 0.023, 0.047, col, n=8)
        q.cable(
            cubic(
                (0.013 + 0.079 * i, 0.041, 0.469),
                (0.066, 0.198, 0.574),
                (0.219, 0.233, 0.292),
                (0.109, 0.047, 0.329),
                11,
            ),
            0.017,
            col,
            n=6,
        )
    # Meter stand, crimping pliers and driver sockets on a cut tool pad.
    v = _tray(right, 0.562, 0.432, ALLOY, IRON)
    h = v.moved(-0.087, 0.087)
    h.box(0.0, 0.0, 0.133, 0.304, 0.154, 0.27, PAINT, cut=0.03, segments=2)
    cabinets._dial(h.elevation(0.0, -0.076, 0.147), 0.111, SLATE, -41.0, HONEY)
    for i in range(5):
        x = -0.193 + i * 0.075
        k = v.moved(x, -0.109)
        radius = 0.023 + i * 0.002
        k.drum(0.0, 0.0, 0.063, radius, radius, 0.131, ALLOY, n=8)
        k.ring(0.0, 0.0, 0.134, radius + 0.002, radius + 0.002, 0.009, 0.041, SLATE, segments=8)
        k.drum(0.0, 0.0, 0.079, radius + 0.002, radius + 0.002, 0.021, BLUE, n=8)
    u = v.moved(0.169, 0.004, 0.018, yaw=10.0)
    for sign in (-1.0, 1.0):
        t = u.moved(z=sign * 0.007, side=sign)
        t.cable(
            [
                (0.031, 0.163, 0.0),
                (0.044, 0.09, 0.0),
                (0.0, 0.053, 0.0),
                (-0.037, -0.037, 0.0),
                (-0.048, -0.187, 0.0),
            ],
            0.027,
            ALLOY,
            n=7,
        )
        t.beam((-0.037, -0.026, 0.0), (-0.048, -0.184, 0.0), 0.042, t.red, n=7)
    u.drum(0.0, 0.053, 0.0, 0.027, 0.027, 0.043, BRASS, n=10)


def _shipping(left, right):
    # Forwarding shop, unpacked survey drone on the charging stand.
    a = left.moved(yaw=-9.0)
    a.taper(0.0, 0.0, -0.004, 0.374, 0.29, 0.046, [(0.0, 0.0), (0.037, 0.0), (0.064, 0.023)], SLATE)
    a.drum(0.0, 0.0, 0.058, 0.084, 0.084, 0.049, PAINT)
    a.lathe([(0.064, 0.067), (0.094, 0.063), (0.138, 0.089)], DARK, 16)
    a.box(0.0, 0.0, 0.153, 0.176, 0.267, 0.081, PEARL, cut=0.052, segments=4)
    a.box(0.0, 0.016, 0.198, 0.09, 0.156, 0.021, PAINT, cut=0.041, segments=3)
    a.beam((0.0, -0.083, 0.163), (0.0, -0.171, 0.127), 0.103, IRON, n=14)
    a.beam((0.0, -0.164, 0.13), (0.0, -0.193, 0.118), 0.077, BLUE, n=14)
    a.beam((0.0, -0.19, 0.119), (0.0, -0.201, 0.114), 0.041, ICE, n=10)
    for i in (-1.0, 1.0):
        for j in (-1.0, 1.0):
            x, y = i * 0.164, j * 0.124
            a.beam((0.0, 0.067 * j, 0.166), (x, y, 0.209), 0.032, SPAR)
            r = a.moved(x, y, 0.199, yaw=i * 34.0 + j * 21.0)
            r.drum(0.0, 0.0, 0.0, 0.026, 0.026, 0.078, ALLOY, n=10)
            r.drum(0.0, 0.0, 0.036, 0.016, 0.016, 0.033, IRON, n=8)
            r.ring(
                0.0, 0.0, 0.028, 0.101, 0.101, 0.009, 0.045, PAINT if j > 0 else BLUE, segments=20
            )
            for s in (-1.0, 1.0):
                v = r.moved(side=s)
                v.beam((0.0, 0.0, 0.0), (0.099, 0.0, 0.011), 0.009, SPAR, n=5)
                v.box(0.049, 0.0, 0.037, 0.079, 0.022, 0.01, IRON, cut=0.01)
    # Open logistics terminal and its pair of docked field cells.
    q = right
    q.box(0.0, 0.0, 0.055, 0.542, 0.394, 0.117, DARK, cut=0.039, segments=3)
    q.rim(0.0, 0.0, 0.102, 0.548, 0.399, 0.014, 0.039, 0.036, ALLOY, 3)
    for i in (-1, 1):
        q.beam((i * 0.123, 0.156, 0.121), (i * 0.223, 0.156, 0.121), 0.045, BRASS, n=8)
        q.box(i * 0.181, -0.201, 0.077, 0.039, 0.026, 0.097, PAINT)
    p = q.elevation(0.0, 0.149, 0.127).pitched(-12.0)
    z = p.moved(y=0.177)
    z.plate(0.539, 0.361, 0.047, DARK, 0.036, n=3)
    z.moved(z=0.043).plate(0.487, 0.303, 0.013, SLATE, 0.029, n=3)
    z.moved(x=-0.063, z=0.054).plate(0.323, 0.24, 0.011, INK, 0.019)
    course = (
        (-0.195, -0.072, 0.068),
        (-0.13, 0.051, 0.068),
        (-0.077, 0.016, 0.068),
        (-0.021, 0.06, 0.068),
        (0.057, -0.049, 0.068),
    )
    z.cable(course, 0.006, ICE, n=5)
    for j, (x, y, _) in enumerate(course):
        z.drum(x, y, 0.066, 0.013, 0.013, 0.011, HONEY if j in (0, 4) else PEARL, n=8)
    for i in range(3):
        z.box(0.159, 0.069 - i * 0.065, 0.058, 0.071, 0.024, 0.012, BLUE if i else ICE)
    for i in range(2):
        b = q.moved(0.094, 0.057 - i * 0.132, 0.111)
        b.box(0.0, 0.0, 0.035, 0.227, 0.098, 0.079, ALLOY, cut=0.019)
        b.box(0.065, 0.0, 0.074, 0.051, 0.068, 0.017, INK)
        b.box(-0.059, 0.0, 0.075, 0.034, 0.061, 0.016, PAINT)
    for j in range(4):
        for i in range(3):
            q.box(
                -0.198 + i * 0.059,
                -0.095 + j * 0.052,
                0.126,
                0.047,
                0.043,
                0.027,
                ICE if (i, j) == (0, 2) else SLATE,
                cut=0.007,
            )


def _suit(left, right):
    # The hood is released from its collar ring, and the glove is off the suit.
    left.lathe([(-0.006, 0.165), (0.021, 0.181), (0.038, 0.178), (0.057, 0.134)], IRON, n=24)
    left.ring(0.0, 0.0, 0.048, 0.161, 0.161, 0.011, 0.019, ICE)
    cabinets._visor(left.moved(z=0.067, yaw=21.0))
    a = _tray(right, 0.532, 0.429, ALLOY, SPAR)
    q = a.moved(-0.106, 0.0, 0.016, yaw=-21.0)
    # A pressure gauntlet, palm and individually bent fingers.
    q.box(0.0, 0.032, 0.036, 0.139, 0.151, 0.1, PEARL, cut=0.034, segments=3)
    q.beam((0.0, 0.075, 0.047), (0.0, 0.159, 0.047), 0.127, SLATE, n=12)
    q.beam((0.0, 0.125, 0.047), (0.0, 0.146, 0.047), 0.137, PAINT, n=12)
    for i in range(4):
        x = 0.032 * i - 0.048
        y = -0.139 - 0.018 * sin(tau * i / 6.0)
        q.cable(
            [
                (x, -0.019, 0.054),
                (x, -0.073, 0.064),
                (x + 0.005, y + 0.019, 0.043),
                (x + 0.009, y, 0.018),
            ],
            lambda t: 0.034 - 0.008 * t,
            ALLOY,
            n=7,
        )
        q.box(x, -0.049, 0.066, 0.03, 0.043, 0.035, PEARL, cut=0.009)
        q.drum(x + 0.009, y, 0.021, 0.016, 0.016, 0.049, IRON, n=8)
    q.cable([(-0.054, 0.046, 0.052), (-0.106, 0.009, 0.031), (-0.102, -0.06, 0.018)], 0.043, ALLOY)
    # Reserve oxygen package with a pressure dial and its hose wound nearby.
    p = a.moved(0.111, 0.078)
    p.lathe([(-0.004, 0.078), (0.033, 0.092), (0.197, 0.092), (0.23, 0.032), (0.271, 0.031)], PAINT)
    p.drum(0.0, 0.0, 0.267, 0.05, 0.05, 0.054, ALLOY, 12)
    cabinets._dial(p.elevation(0.0, -0.081, 0.118), 0.067, INK, 29.0, ICE)
    p.cable(
        cubic(
            (0.0, 0.0, 0.261), (0.164, 0.041, 0.352), (0.082, -0.181, 0.042), (0.062, -0.21, 0.034)
        ),
        0.018,
        DARK,
        n=7,
    )
    for j in range(2):
        p.ring(-0.019, -0.201, 0.008 + 0.023 * j, 0.087, 0.063, 0.019, 0.027, DARK, segments=16)


def draw(m, trade):
    left = m.moved(-0.527)
    right = m.moved(0.527)
    {
        TEA: _tea,
        KITCHEN: _meal,
        REPAIR: _repair,
        GAUGE: _instruments,
        STORE: _shipping,
        FOLIO: _reading,
        ISSUE: _suit,
    }[trade](left, right)
