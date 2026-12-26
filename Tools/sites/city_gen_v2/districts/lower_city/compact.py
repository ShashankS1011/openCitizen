"""Shallow workshops for rooms without a stock aisle.

Use the same support panels, elevation and collision as the original operator
wall. Install equipment on the room side of the plate, inside its measured
proxy. Projection in a drawing frame is positive Z. Height zero on the rail
is 1.744 m above the finished floor.
"""

from __future__ import annotations

from math import sin
from ...nightlane.metal import cubic, radial
from ...waterfront_mesh import oval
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

RAIL = 1.744


def _storage(q, v, seed):
    """Low service doors beneath the equipment. A removable toe rail runs the sill."""
    q.box(0.0, -1.455, 0.014, 2.091, 0.066, 0.041, SLATE)
    count = 2 if v.trade in (FOLIO, STORE, KITCHEN) else 3
    width = 1.997 / count
    for i in range(count):
        x = (i - (count - 1) * 0.5) * width
        t = q.moved(x, -1.158)
        t.box(0.0, 0.0, 0.012, width - 0.017, 0.472, 0.048, v.counter, cut=0.027)
        t.box(0.0, 0.121, 0.037, 0.253, 0.046, 0.022, INK)
        t.box(0.0, 0.131, 0.049, 0.196, 0.013, 0.017, v.accent)
        if i == seed % count:
            for j in (-1, 0, 1):
                t.box(0.0, -0.084 + 0.038 * j, 0.038, 0.306, 0.017, 0.012, SPAR)


def _header(q, h, v, seed):
    """Take a short equipment rack up to a tall soffit via an extraction chase."""
    stop = h - RAIL - 0.263
    height = stop - 0.674
    if height > 0.213:
        left = ((seed % 7) - 3) * 0.112
        if v.trade in (ISSUE, STORE, FOLIO):
            # Twin overhead retention lockers.
            for sign in (-1, 1):
                x = sign * 0.523
                q.box(
                    x, 0.718 + height * 0.5, 0.022, 0.937, height - 0.056, 0.053, SLATE, cut=0.026
                )
                q.box(x, 0.721 + height * 0.5, 0.049, 0.905, height - 0.108, 0.019, v.frame)
                q.box(x, 0.813, 0.059, 0.281, 0.031, 0.014, ALLOY)
        elif v.trade == REPAIR:
            for i in (-1, 0, 1):
                x = left + i * 0.253
                q.cable(
                    cubic(
                        (x, 0.722, 0.071),
                        (x, 0.69 + 0.5 * height, 0.058),
                        (x - left, 0.703 + 0.5 * height, 0.053),
                        (x - left, stop - 0.03, 0.043),
                        5,
                    ),
                    0.091 if i == 0 else 0.059,
                    ALLOY if i else PAINT,
                    n=6,
                )
            q.box(0.0, stop - 0.027, 0.036, 0.852, 0.101, 0.089, v.accent)
        else:
            q.box(left, 0.687 + height * 0.5, 0.025, 0.934, height, 0.064, v.frame, cut=0.033)
            for i in range(7):
                q.box(
                    left + (i - 3) * 0.117,
                    0.677 + height * 0.5,
                    0.054,
                    0.06,
                    height - 0.135,
                    0.025,
                    IRON,
                )
            q.box(left, stop - 0.047, 0.063, 1.031, 0.087, 0.047, v.accent)
    q.box(0.0, 0.691, 0.057, 2.156, 0.151, 0.132, v.frame, cut=0.051, segments=2)
    q.box(0.0, 0.629, 0.11, 2.119, 0.042, 0.063, v.accent)
    for i in (-1.0, 1.0):
        q.box(0.512 * i, 0.606, 0.106, 0.955, 0.026, 0.051, v.lamp)
    # Return a copper or aluminium edge into the lower work surface.
    q.box(0.0, -0.837, 0.057, 2.118, 0.099, 0.137, v.counter, cut=0.027)
    q.box(0.0, -0.808, 0.115, 2.142, 0.034, 0.054, v.accent)
    for i in (-1, 1):
        q.box(1.041 * i, -0.722, 0.044, 0.052, 1.24, 0.101, v.frame, cut=0.013)


def _workshop(q, v, seed):
    # Open-ended wrenches sit in size order over their stop, on steel pegs.
    side = q.moved(x=0.721, y=-0.085)
    side.plate(0.581, 1.214, 0.019, SLATE, 0.073, n=2)
    side.box(0.0, 0.351, 0.029, 0.543, 0.081, 0.039, IRON)
    for i in range(4):
        t = side.moved(0.126 * i - 0.187, 0.35)
        radius = 0.056 - 0.005 * i
        bottom = -0.781 + i * 0.089
        t.drum(0.0, 0.0, 0.074, 0.024, 0.024, 0.091, PAINT, 8)
        t.ring(0.0, 0.0, 0.076, radius, radius, 0.019, 0.029, ALLOY, segments=12)
        t.box(0.0, bottom * 0.5, 0.077, 0.038, -bottom - 0.046, 0.022, ALLOY)
        t.cable(
            radial(-49.0, 229.0, radius + 0.014, 7, 0.077, centre=(0.0, bottom)), 0.029, ALLOY, n=5
        )
    # Offset bearing frame, dressed stator and belt return.
    p = q.moved(x=-0.336, y=-0.071)
    p.drum(0.0, 0.0, 0.02, 0.539, 0.539, 0.069, v.frame, n=28)
    p.ring(0.0, 0.0, 0.064, 0.503, 0.503, 0.058, 0.064, ALLOY, segments=28)
    p.ring(0.0, 0.0, 0.095, 0.446, 0.446, 0.024, 0.038, BRASS, segments=28)
    for i in range(12):
        r = p.moved(yaw=i * 30.0 + seed)
        r.box(0.0, 0.301, 0.081, 0.09, 0.265, 0.073, PAINT if i % 4 == 0 else COPPER, cut=0.017)
        r.box(0.0, 0.289, 0.117, 0.062, 0.122, 0.031, SPAR)
        if i % 2 == 0:
            r.drum(0.0, 0.475, 0.102, 0.016, 0.016, 0.025, IRON, n=6)
    p.lathe([(0.041, 0.206), (0.106, 0.194), (0.128, 0.134)], SLATE, n=16)
    p.drum(0.0, 0.0, 0.132, 0.094, 0.094, 0.023, BRASS, n=12)
    p.drum(0.0, 0.0, 0.145, 0.057, 0.057, 0.019, IRON, n=8)
    for x in (-0.623, -0.084):
        q.box(x, -0.664, 0.05, 0.079, 0.286, 0.101, PAINT)
    p.box(-0.454, 0.52, 0.056, 0.424, 0.171, 0.124, SPAR, cut=0.021)
    for j in range(4):
        p.box(-0.583 + 0.077 * j, 0.523, 0.121, 0.034, 0.071, 0.017, ALLOY if j else v.lamp)
    q.cable(
        cubic(
            (-0.757, 0.452, 0.108),
            (-0.552, 0.735, 0.141),
            (0.198, 0.64, 0.13),
            (0.258, 0.369, 0.062),
            13,
        ),
        0.029,
        q.red,
        n=6,
    )
    q.box(0.264, 0.304, 0.044, 0.147, 0.289, 0.112, PAINT)
    cabinets._dial(q.moved(0.264, 0.293, 0.097), 0.068, IRON, seed - 31, HONEY)


def _tea(q, v, seed):
    # Two spun reservoirs of different proportions share a hot-water feed.
    for j, (x, width, top) in enumerate(((-0.347, 0.166, 0.424), (0.19, 0.23, 0.493))):
        b = q.moved(x, -0.062, 0.064)
        # Turn an elevation back to a conventional upright fitting.
        m = b.pitched(-90.0)
        m.loft(
            [
                oval(0.0, 0.0, z, width * u, 0.072 * u, 16)
                for z, u in (
                    (-0.301, 0.61),
                    (-0.241, 0.896),
                    (-0.133, 1.0),
                    (0.225, 1.0),
                    (top - 0.035, 0.71),
                    (top, 0.513),
                )
            ],
            PEARL if j else q.blue,
        )
        for z, u in ((-0.242, 0.911), (0.193, 1.0), (top - 0.04, 0.752)):
            m.drum(0.0, 0.0, z, width * u + 0.009, 0.075 * u, 0.043, COPPER, n=16)
        m.drum(0.0, 0.0, top, 0.072, 0.05, 0.049, BRASS, n=12)
        m.drum(0.0, 0.0, -0.314, width * 0.62, 0.062, 0.064, ALLOY, n=12)
        b.cable([(0.0, -0.284, 0.037), (0.0, -0.333, 0.078), (0.0, -0.393, 0.078)], 0.029, BRASS, 6)
        b.box(0.0, -0.277, 0.074, 0.103, 0.019, 0.021, q.wood)
        b.drum(0.0, -0.282, 0.059, 0.011, 0.011, 0.052, ALLOY, n=8)
        b.box(0.0, 0.051, 0.072, width * 0.663, 0.155, 0.018, BRASS, cut=0.023)
        b.box(0.0, 0.051, 0.082, 0.023, 0.121, 0.006, v.lamp)
        q.beam((x, top - 0.071, 0.066), (x, 0.649, 0.066), 0.052, COPPER, n=8)
    # A bank of cup shelves, next to the pressure regulator.
    for z in (-0.684, -0.318, 0.071):
        q.box(0.76, z, 0.068, 0.469, 0.038, 0.163, q.wood)
        for j in range(2):
            t = q.moved(0.657 + 0.196 * j, z + 0.018, 0.076).pitched(-90.0)
            t.lathe([(-0.004, 0.043), (0.062, 0.062), (0.139, 0.072)], q.blue if j else PEARL, n=12)
            t.drum(0.0, 0.0, 0.125, 0.076, 0.076, 0.017, COPPER, n=12)
    u = q.moved(-0.817, -0.027)
    u.plate(0.326, 1.156, 0.063, q.wood, 0.115, n=3)
    cabinets._dial(u.moved(y=0.197, z=0.061), 0.128, COPPER, -37.0 + seed, HONEY)
    for i in range(5):
        u.box(0.0, -0.136 - 0.064 * i, 0.064, 0.203, 0.027, 0.019, BRASS)
    q.box(-0.039, -0.599, 0.058, 0.927, 0.066, 0.136, COPPER)
    for x in (-0.347, 0.19):
        q.box(x, -0.54, 0.071, 0.148, 0.083, 0.116, PEARL, cut=0.026)
    q.cable(
        cubic(
            (-0.347, 0.351, 0.061),
            (-0.388, 0.615, 0.114),
            (-0.802, 0.619, 0.067),
            (-0.822, 0.388, 0.049),
        ),
        0.036,
        BRASS,
        n=6,
    )


def _kitchen(q, v, seed):
    # A hot line with a fluted extractor, nested wok, two smaller pans
    # and a hanging spatula. All four tools key to the same horizontal bar.
    q.box(-0.278, 0.37, 0.048, 1.481, 0.43, 0.117, IRON, cut=0.052)
    for k in range(11):
        q.box(-0.907 + 0.125 * k, 0.382, 0.103, 0.074, 0.283, 0.033, ALLOY if k % 3 else SLATE)
    q.box(-0.278, 0.191, 0.127, 1.524, 0.081, 0.053, COPPER)
    q.beam((-0.951, 0.14, 0.091), (0.399, 0.14, 0.091), 0.032, ALLOY, n=7)
    for x in (-0.93, 0.363):
        q.box(x, 0.178, 0.089, 0.063, 0.129, 0.056, BRASS)
    for x, y, r, c, angle in (
        (-0.739, -0.364, 0.242, COPPER, 8.0),
        (-0.253, -0.263, 0.18, ALLOY, -7.0),
        (0.219, -0.362, 0.153, q.wood, 7.0),
    ):
        b = q.moved(x, y, 0.068)
        b.lathe(
            [
                (-0.052, 0.71 * r),
                (-0.038, 0.821 * r),
                (0.033, r),
                (0.055, r),
                (0.056, 0.931 * r),
                (-0.012, 0.806 * r),
                (-0.035, 0.68 * r),
            ],
            c,
            n=20,
        )
        b.ring(0.0, 0.0, 0.046, r + 0.008, r + 0.008, 0.018, 0.029, BRASS, segments=20)
        a = b.moved(yaw=angle)
        length = 0.147 - y
        a.box(0.0, (length + 0.887 * r) * 0.5, -0.006, 0.041, length - 0.879 * r, 0.035, ALLOY)
        a.box(0.0, (length + r) * 0.5, 0.009, 0.063, length - r - 0.073, 0.047, q.wood, cut=0.019)
        a.ring(0.0, length, -0.006, 0.034, 0.034, 0.014, 0.033, ALLOY, segments=10)
        a.drum(0.0, length, 0.028, 0.014, 0.014, 0.081, ALLOY, n=8)
    q.box(0.0, -0.161, 0.082, 0.023, 0.613, 0.025, ALLOY)
    q.moved(y=-0.471, z=0.066).plate(0.114, 0.177, 0.032, ALLOY, 0.034)
    for j in (-1, 0, 1):
        q.box(j * 0.021, -0.469, 0.096, 0.009, 0.107, 0.011, IRON)
    # Three jars per shelf, with a different spice profile on each tier.
    for i, z in enumerate((-0.635, -0.241, 0.179)):
        q.box(0.751, z, 0.064, 0.493, 0.052, 0.149, q.wood)
        for j in range(3):
            t = q.moved(0.597 + j * 0.154, z + 0.024, 0.073).pitched(-90.0)
            h = 0.146 + 0.044 * ((i + j + seed) % 3)
            t.lathe(
                [(-0.003, 0.056), (h - 0.051, 0.061), (h - 0.024, 0.038), (h, 0.039)],
                (q.blue, q.wine, PEARL)[(i + j) % 3],
                n=10,
            )
            t.drum(0.0, 0.0, h, 0.046, 0.046, 0.027, BRASS, n=10)
            t.drum(0.0, 0.0, 0.049, 0.064, 0.064, 0.036, q.linen, n=10)


def _locker(q, v, seed):
    # The horizontal cargo locks are sized to different shipping containers.
    # A scanner head rides the central guide and releases the two-part latch.
    shift = 0.173 if seed % 3 else 0.021
    for side, lo, hi, rows in ((-1.0, -1.013, shift - 0.09, 3), (1.0, shift + 0.09, 1.013, 4)):
        pitch = 1.343 / rows
        for i in range(rows):
            t = q.moved((hi + lo) * 0.5, (i + 0.5) * pitch - 0.764)
            width = hi - lo
            t.plate(width, pitch - 0.016, 0.042, SLATE if i % 2 else v.counter, 0.045)
            t.moved(z=0.039).banding(width - 0.019, pitch - 0.033, 0.022, 0.029, SPAR, 0.045)
            r = t.moved(side=side, z=0.041)
            r.box(-0.5 * width + 0.192, 0.0, 0.021, 0.249, 0.164, 0.046, IRON, cut=0.022)
            r.box(
                -0.5 * width + 0.191,
                0.029,
                0.045,
                0.154,
                0.025,
                0.012,
                HONEY if (i + seed) % 3 == 0 else ALLOY,
            )
            r.box(-0.5 * width + 0.191, -0.026, 0.064, 0.124, 0.026, 0.072, BRASS)
            for y in (-1.0, 1.0):
                r.box(
                    0.5 * width - 0.091,
                    0.237 * pitch * y,
                    0.011,
                    0.047,
                    0.262 * pitch,
                    0.043,
                    ALLOY,
                )
    q.box(shift, -0.067, 0.036, 0.142, 1.408, 0.086, ALLOY)
    q.box(shift, -0.067, 0.079, 0.044, 1.351, 0.027, INK)
    sensor = q.moved(shift, 0.231 - seed % 4 * 0.203, 0.086)
    sensor.plate(0.176, 0.29, 0.037, PAINT, 0.027)
    sensor.drum(0.0, 0.029, 0.042, 0.061, 0.061, 0.031, IRON, n=14)
    sensor.drum(0.0, 0.029, 0.058, 0.039, 0.039, 0.019, ICE, n=14)
    for i in range(3):
        sensor.box(-0.031 + i * 0.031, -0.073, 0.036, 0.017, 0.031, 0.013, SPAR)


def _suits(q, v, seed):
    # Sizing harnesses on an overhead rail. Two pressure bibs have different
    # rib spacing and gasket sizes, with emergency canisters beside them.
    q.box(-0.314, 0.438, 0.033, 1.449, 0.103, 0.079, ALLOY, cut=0.019)
    for i, (x, width, colour) in enumerate(((-0.709, 0.263, PEARL), (-0.003, 0.308, BLUE))):
        f = q.moved(x, -0.103, 0.066)
        upright = f.pitched(-90.0)
        # The diagonal shoulders and converging waist grow from the belt up.
        upright.loft(
            [
                oval(0.0, 0.0, z, width * r, 0.052 * r, 16, power=0.675)
                for z, r in (
                    (-0.47, 0.721),
                    (-0.33, 0.753),
                    (-0.201, 0.701),
                    (0.022, 0.734),
                    (0.19, 1.0),
                    (0.261, 0.933),
                    (0.329, 0.561),
                )
            ],
            colour,
        )
        upright.drum(0.0, 0.0, 0.324, 0.169, 0.066, 0.053, IRON, n=14)
        upright.drum(0.0, 0.0, 0.349, 0.172, 0.068, 0.027, COPPER, n=14)
        f.box(0.0, 0.433, -0.026, 0.043, 0.211, 0.041, IRON)
        f.drum(0.0, 0.539, -0.001, 0.042, 0.042, 0.061, PAINT, n=10)
        f.moved(y=0.139, z=0.048).plate(0.324, 0.212, 0.021, DARK, 0.043)
        for j in range(3):
            f.box(-0.064 + 0.06 * j, 0.172, 0.069, 0.036, 0.017, 0.011, ICE)
        for side in (-1.0, 1.0):
            f.drum(
                side * 0.089,
                0.092,
                0.072,
                0.039,
                0.039,
                0.029,
                ALLOY if side < 0.0 else PAINT,
                n=10,
            )
        for j in range(4 + i):
            f.box(0.0, -0.053 - 0.054 * j, 0.042, 0.326 - 0.012 * j, 0.031, 0.032, SLATE, cut=0.011)
        f.box(0.0, -0.361, 0.031, width * 1.6, 0.087, 0.059, INK)
        f.box(0.0, -0.361, 0.065, 0.096, 0.065, 0.022, ALLOY)
        f.cable(
            cubic(
                (0.092, 0.095, 0.067),
                (0.389, 0.011, 0.08),
                (0.244, -0.451, 0.068),
                (0.039, -0.361, 0.066),
            ),
            0.021,
            BRASS,
            n=6,
        )
    # Fill cylinders sit in a return rack strapped to the service plate.
    q.box(0.706, 0.061, 0.023, 0.541, 0.976, 0.065, SPAR, cut=0.03)
    for i in range(3):
        w = q.moved(0.539 + i * 0.166, -0.506, 0.072).pitched(-90.0)
        w.lathe(
            [(-0.004, 0.054), (0.04, 0.066), (0.751, 0.066), (0.839, 0.036), (0.872, 0.036)],
            (PAINT, ALLOY, SLATE)[i],
            n=12,
        )
        w.drum(0.0, 0.0, 0.884, 0.043, 0.043, 0.036, DARK, n=10)
    for z in (-0.341, 0.161):
        q.box(0.701, z, 0.136, 0.483, 0.057, 0.034, IRON)
    q.box(0.7, -0.535, 0.054, 0.582, 0.061, 0.129, v.accent)


def _archive(q, v, seed):
    # A shallow reader faces the lectern. Long charts roll tightly onto
    # spindles, leaving the opposite side for worn reference volumes.
    for j in range(3):
        t = q.moved(-0.579, -0.684 + 0.416 * j)
        t.box(0.0, 0.0, 0.064, 0.84, 0.045, 0.147, q.wood)
        for i in range(7):
            r = t.moved(0.114 * (i - 3), 0.021)
            height = 0.227 + 0.021 * ((2 * i + 5 * j + seed) % 6)
            colour = (q.wine, BLUE, q.hide, q.fabric, PEARL)[(i + 3 * j) % 5]
            r.box(0.0, height * 0.5, 0.063, 0.099, height, 0.122, q.linen)
            r.box(0.0, height * 0.5, 0.113, 0.102, height + 0.007, 0.044, colour, cut=0.019)
            r.box(0.0, height * 0.71, 0.135, 0.073, 0.047, 0.007, BRASS)
            r.box(0.0, 0.046, 0.135, 0.098, 0.011, 0.011, COPPER)
    q.box(0.427, -0.068, 0.015, 1.073, 1.273, 0.039, v.counter)
    q.box(0.427, -0.068, 0.043, 0.984, 1.138, 0.023, q.linen)
    for sign in (-1.0, 1.0):
        y = -0.068 + sign * 0.527
        q.beam((-0.082, y, 0.068), (0.941, y, 0.068), 0.127, q.wood, n=12)
        for x in (-0.078, 0.939):
            q.beam((x - 0.018, y, 0.068), (x + 0.018, y, 0.068), 0.143, COPPER, n=10)
    # An engraved ephemeris. Each planet lies on a measured orbit; the
    # plotted course visits all three, continuing to an off-axis guide star.
    r = q.moved(0.422, -0.063, 0.053, yaw=-19.0)
    guide = []
    for i in range(3):
        points = radial(0.0, 360.0, 0.159 + 0.108 * i, 32, 0.002, ry=0.094 + 0.064 * i)
        r.ring(
            0.0,
            0.0,
            0.002,
            0.159 + 0.108 * i,
            0.094 + 0.064 * i,
            0.009,
            0.009,
            BRASS if i == 1 else BLUE,
            segments=32,
        )
        x, y, z = points[(7, 13, 21)[i]]
        r.drum(x, y, z, 0.022, 0.022, 0.011, q.wine, n=12)
        guide.append((x, y, 0.006))
    r.drum(0.0, 0.0, 0.004, 0.054, 0.054, 0.011, COPPER, n=16)
    for i in range(8):
        r.moved(yaw=i * 45.0).box(0.0, 0.072, 0.004, 0.008, 0.023, 0.011, BRASS)
    r.cable([*guide, (0.315, -0.189, 0.006)], 0.012, q.wine, n=5)
    r.drum(0.315, -0.189, 0.002, 0.02, 0.02, 0.011, q.wine, n=10)


def _calibrator(q, v, seed):
    # Shallow setting circle on a counterweighted swing arm. The instrument
    # shop has only 83.5 mm clear behind its original collision face.
    origin = q.moved(-0.196, 0.011)
    origin.ring(0.0, 0.0, 0.011, 0.736, 0.736, 0.069, 0.035, BRASS, segments=48)
    origin.ring(0.0, 0.0, 0.021, 0.698, 0.698, 0.043, 0.031, SPAR, segments=48)
    for j in range(36):
        p = origin.moved(yaw=j * 10.0)
        p.box(0.0, 0.68, 0.037, 0.013, 0.039 if j % 3 == 0 else 0.017, 0.008, PEARL)
    for j in range(3):
        t = origin.moved(yaw=j * 120.0 + seed)
        t.ring(0.202, 0.0, 0.008, 0.354, 0.354, 0.011, 0.017, ALLOY, segments=28)
        t.drum(0.553, 0.0, 0.011, 0.044, 0.044, 0.033, PAINT, n=12)
        t.drum(0.553, 0.0, 0.029, 0.021, 0.021, 0.011, ICE, n=8)
    v = origin.moved(yaw=seed - 24.0)
    v.box(0.0, 0.081, 0.043, 0.067, 1.437, 0.017, SLATE)
    v.drum(0.0, -0.487, 0.057, 0.096, 0.096, 0.026, COPPER, n=14)
    v.drum(0.0, 0.589, 0.051, 0.067, 0.067, 0.026, ALLOY, n=14)
    v.drum(0.0, 0.589, 0.066, 0.033, 0.033, 0.026, INK, n=14)
    origin.drum(0.0, 0.0, 0.045, 0.121, 0.121, 0.041, DARK, n=18)
    origin.drum(0.0, 0.0, 0.067, 0.084, 0.084, 0.025, ICE, n=18)
    u = q.moved(0.798, 0.0)
    u.plate(0.36, 1.526, 0.019, SLATE, 0.053)
    for j in (-1, 1):
        cabinets._dial(u.moved(y=j * 0.42, z=0.017), 0.139, COPPER, seed * j, ICE)
    for i in range(9):
        u.box(0.071, 0.166 - i * 0.041, 0.021, 0.082 + 0.039 * sin(i), 0.021, 0.015, INK)
        u.box(-0.067, 0.166 - i * 0.041, 0.026, 0.046, 0.021, 0.019, ALLOY if i != 4 else ICE)
    u.box(0.0, -0.729, 0.032, 0.268, 0.063, 0.041, BRASS)


def back(m, v, h, seed):
    side = -1 if seed % 2 else 1
    if v.trade == GAUGE:
        # The spun instrument surround has its own, shallower service datum.
        d = h * 0.516
        m.box(0.0, -0.054, d, 2.389, 0.109, h - 0.218, v.counter, cut=0.052)
        m.box(0.0, -0.113, d, 2.389 - 0.13, 0.047, h - 0.391, INK)
        m.solid(0.0, -0.103, d, 2.389, 0.234, h - 0.212)
        # A 1.915 m upright needs 10 mm under the sloping street's lowest soffit.
        crest = d + 0.5 * (h - 0.212)
        centre = min(RAIL + 0.023, crest - 0.9575 - 0.010)
        q = m.elevation(0.0, -0.135, centre).moved(side=side)
        _storage(q, v, seed)
        _calibrator(q, v, seed)
        q.box(0.0, -0.827, 0.021, 2.054, 0.071, 0.054, COPPER)
        q.box(0.0, 0.827, 0.021, 2.054, 0.073, 0.054, SLATE)
        for i in (-1.0, 1.0):
            q.box(0.699 * i, 0.828, 0.051, 0.527, 0.036, 0.019, ICE)
            q.box(1.046 * i, 0.0, 0.027, 0.037, 1.915, 0.071, v.accent)
        height = h - RAIL - 1.203
        if height > 0.117:
            for j in range(4):
                q.box(
                    0.247 * j - 0.37,
                    0.861 + 0.5 * height,
                    0.017,
                    0.143,
                    height + 0.023,
                    0.042,
                    v.frame,
                )
        return
    m.box(0.0, -0.026, h * 0.491, 2.389, 0.072, h - 0.095, v.frame, cut=0.031)
    m.box(0.0, -0.041, h * 0.51, 2.186, 0.069, h - 0.326, INK)
    m.solid(0.0, -0.127, h * 0.491, 2.368, 0.221, h - 0.117)
    q = m.elevation(0.0, -0.075, RAIL).moved(side=side)
    _storage(q, v, seed)
    _header(q, h, v, seed)
    {
        TEA: _tea,
        REPAIR: _workshop,
        STORE: _locker,
        ISSUE: _suits,
        KITCHEN: _kitchen,
        FOLIO: _archive,
    }[v.trade](q, v, seed)
