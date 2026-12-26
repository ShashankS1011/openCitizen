"""Specialist workshop cabinets for the lower street.

One fitted machine or collection per trade. All dimensions in metres. The
door element and its neighbours reserve exactly the stock wall-rack body.
Equipment is local to the work surface, with the rear panel at y = +.235.
"""

from __future__ import annotations

from math import atan2, cos, hypot, radians, sin, tau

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
    WHITE,
)
from .merchants import TEA, GAUGE, GROW, STORE, REPAIR, KITCHEN, ISSUE, FOLIO

PREFIX = "ub49_vault_cabinet_"


def _shelf(p, x, z, width, trim, depth=0.448):
    """A cantilever keyed through the backplate with a turned-down edge."""
    p.box(x, 0.246 - 0.5 * depth, z - 0.028, width, depth, 0.056, SPAR, cut=0.024, segments=2)
    p.box(x, 0.248 - depth, z - 0.025, width - 0.016, 0.022, 0.028, trim, cut=0.01)
    for sign in (-1, 1):
        a = x + sign * (0.5 * width - 0.062)
        p.beam((a, 0.241, z - 0.142), (a, 0.283 - depth, z - 0.038), 0.025, ALLOY)


def _drawers(q, t, coat, trim, lamp):
    if t in (TEA, FOLIO):
        # Deep tea drawers and the archive's shallower index card file.
        count = 3 if t == FOLIO else 2
        pitch = 1.193 / count
        for j in range(count):
            r = q.moved((j - 0.5 * (count - 1)) * pitch)
            r.plate(pitch - 0.01, 0.248, 0.014, IRON, 0.023)
            r.moved(z=0.013).plate(pitch - 0.024, 0.224, 0.012, q.wood, 0.021)
            r.moved(y=0.026, z=0.025).plate(0.202, 0.087, 0.007, BRASS, 0.011)
            r.box(0.0, 0.026, 0.032, 0.136, 0.041, 0.005, INK)
            r.box(0.0, -0.042, 0.034, 0.161, 0.022, 0.024, COPPER, cut=0.01)
            for sign in (-1.0, 1.0):
                r.drum(sign * 0.081, 0.026, 0.034, 0.008, 0.008, 0.009, ALLOY, n=7)
        return
    if t in (STORE, ISSUE):
        # Pressure locker with recessed release wheel and two tie-down fittings.
        q.plate(1.191, 0.266, 0.016, INK, 0.046)
        q.moved(z=0.015).plate(1.144, 0.222, 0.015, coat, 0.034)
        q.drum(0.0, 0.0, 0.027, 0.089, 0.089, 0.019, SPAR, n=16)
        q.ring(0.0, 0.0, 0.036, 0.068, 0.068, 0.009, 0.018, trim, segments=16)
        q.moved(yaw=31.0 if t == STORE else -71.0).box(0.0, 0.0, 0.041, 0.14, 0.022, 0.013, ALLOY)
        for sign in (-1.0, 1.0):
            v = q.moved(x=sign * 0.438, z=0.026)
            v.plate(0.121, 0.193, 0.011, SLATE, 0.022)
            v.box(0.0, 0.047, 0.012, 0.073, 0.033, 0.012, trim)
            v.box(0.0, -0.015, 0.014, 0.044, 0.086, 0.017, IRON)
        return
    # A removable grille and hinged service hatch. Side varies by utility.
    if t in (GROW, GAUGE, KITCHEN):
        q = q.moved(side=-1)
    grille = 0.407 if t in (REPAIR, GAUGE) else 0.263
    r = q.moved(-0.611 + 0.5 * grille)
    r.plate(grille, 0.239, 0.012, INK, 0.028)
    for i in range(6):
        r.box(
            0.0,
            0.081 - 0.032 * i,
            0.011,
            grille - 0.04,
            0.013,
            0.02,
            trim if t == KITCHEN else SLATE,
        )
    width = 1.186 - grille
    q = q.moved(0.611 - width * 0.5)
    q.plate(width, 0.256, 0.016, IRON, 0.037)
    q.moved(z=0.015).plate(width - 0.019, 0.235, 0.012, coat, 0.033)
    q.moved(y=0.054, z=0.026).plate(0.363, 0.073, 0.011, INK, 0.033)
    q.box(0.0, 0.064, 0.039, 0.307, 0.024, 0.019, trim, cut=0.012)
    for j in (0, 1):
        q.drum(
            width * 0.5 - 0.092 + j * 0.039,
            -0.069,
            0.028,
            0.009,
            0.009,
            0.011,
            lamp if j else ALLOY,
            10,
        )


def _bench(m, t):
    from . import stalls

    coat, trim, lamp = stalls.DESKS[t]
    warm = t in (TEA, KITCHEN, FOLIO)
    # Scalloped toe and projecting bench preserve the stock shelf footprint.
    m.box(0.0, -0.258, 0.056, 1.349, 0.527, 0.112, IRON, cut=0.051, segments=2)
    m.taper(
        0.0,
        -0.278,
        0.071,
        1.405,
        0.516,
        0.064,
        [(0.0, 0.025), (0.035, 0.0), (0.364, 0.0), (0.398, 0.018)],
        coat,
        n=3,
    )
    m.box(0.0, -0.289, 0.458, 1.435, 0.591, 0.068, INK, cut=0.065, segments=3)
    m.box(
        0.0, -0.289, 0.492, 1.428, 0.584, 0.036, m.timber if warm else SLATE, cut=0.06, segments=3
    )
    _drawers(m.elevation(0.0, -0.535, 0.264), t, coat, trim, lamp)
    m.box(0.0, -0.04, 1.478, 1.372, 0.09, 2.103, DARK if warm else SPAR)
    for side in (-1.0, 1.0):
        u = m.moved(x=side * 0.665)
        u.box(0.0, -0.172, 1.473, 0.099, 0.336, 2.084, coat, cut=0.03, segments=2)
        u.box(0.0, -0.351, 1.45, 0.064, 0.073, 1.953, trim, cut=0.022, segments=2)
        # Recess the bent posts at working height so the stock can be handled
        # from the counter. Pin the ends through the bench and canopy.
        bow = u.section()
        bow.cable(
            [
                (-0.504, 0.473, 0.0),
                (-0.504, 0.683, 0.0),
                (-0.421, 0.861, 0.0),
                (-0.372, 1.013, 0.0),
                (-0.372, 2.051, 0.0),
                (-0.424, 2.217, 0.0),
                (-0.516, 2.34, 0.0),
                (-0.516, 2.514, 0.0),
            ],
            0.041,
            trim,
            8,
        )
        for h in (0.557, 2.435):
            u.box(0.0, -0.419, h, 0.086, 0.226, 0.066, coat, cut=0.028)
        if warm:
            for z in (1.279, 1.571, 1.863):
                u.box(0.0, -0.387, z, 0.014, 0.027, 0.197, lamp)
        else:
            u.box(0.0, -0.387, 1.467, 0.014, 0.027, 0.849, lamp)
    m.taper(
        0.0,
        -0.284,
        2.393,
        1.421,
        0.574,
        0.058,
        [(0.0, 0.031), (0.036, 0.0), (0.134, 0.0), (0.201, 0.051)],
        coat,
        n=4,
    )
    m.box(0.0, -0.289, 2.512, 1.435, 0.579, 0.022, trim, cut=0.052, segments=3)
    m.box(0.0, -0.384, 2.396, 1.166, 0.212, 0.037, ALLOY, cut=0.051, segments=3)
    m.box(0.0, -0.421, 2.381, 1.11, 0.102, 0.029, lamp, cut=0.041, segments=3)
    return m.moved(y=-0.32, z=0.51)


def _dial(p, r, case, angle, needle):
    """A recessed, ticked Bourdon face. Origin at mounting surface."""
    p.lathe([(-0.009, 0.85 * r), (0.002, r), (0.032, r), (0.04, 0.919 * r)], case, n=24)
    p.drum(0.0, 0.0, 0.04, 0.844 * r, 0.844 * r, 0.006, INK, 24)
    for i in range(13):
        v = p.moved(yaw=129.0 - i * 21.0)
        v.box(0.0, 0.707 * r, 0.043, 0.044 * r, (0.235 if i % 3 == 0 else 0.116) * r, 0.004, PEARL)
    v = p.moved(z=0.045, yaw=angle)
    v.box(0.0, 0.249 * r, 0.0, 0.058 * r, 0.81 * r, 0.005, needle)
    v.drum(0.0, 0.0, 0.003, 0.12 * r, 0.12 * r, 0.008, ALLOY, 10)


def _rotor(p):
    """Cutaway impeller with swept vanes in the forward half of the housing."""
    p.lathe(
        [
            (-0.244, 0.231),
            (-0.158, 0.329),
            (-0.092, 0.359),
            (0.066, 0.359),
            (0.081, 0.369),
            (0.108, 0.369),
            (0.119, 0.349),
        ],
        SLATE,
        n=32,
    )
    p.drum(0.0, 0.0, 0.119, 0.338, 0.338, 0.021, INK, 32)
    p.ring(0.0, 0.0, 0.147, 0.351, 0.351, 0.021, 0.056, ALLOY, segments=36)
    p.ring(0.0, 0.0, 0.155, 0.321, 0.321, 0.012, 0.058, COPPER, segments=36)
    for i in range(13):
        vane = p.moved(yaw=(i * 360 / 13) + 17)
        sections = []
        for k in range(7):
            a = k / 6.0
            r = 0.083 + 0.231 * a
            d = 0.62 * a * a
            h = 0.213 - 0.051 * a
            sections.append(
                [
                    (r * cos(d + t), r * sin(d + t), z)
                    for t, z in ((-0.017 / r, 0.126), (0.003 / r, 0.126), (0.041, h), (0.002, h))
                ]
            )
        vane.loft(sections, PEARL if i % 4 == 2 else ALLOY)
    p.lathe([(0.114, 0.092), (0.181, 0.095), (0.205, 0.076), (0.229, 0.048)], BRASS, n=20)
    p.drum(0.0, 0.0, 0.231, 0.032, 0.032, 0.016, IRON, 8)
    p.drum(0.0, 0.0, 0.24, 0.016, 0.016, 0.008, ALLOY, 6)
    for i in range(8):
        u = p.moved(yaw=i * 45.0 + 11.0)
        u.moved(y=0.361, z=0.083).plate(0.076, 0.097, 0.058, PAINT, 0.016)
        u.drum(0.0, 0.378, 0.149, 0.016, 0.016, 0.022, IRON, 6)
        u.drum(0.0, 0.378, 0.159, 0.01, 0.01, 0.009, ALLOY, 6)
        if i in (0, 1, 3, 4, 7):
            u.cable(radial(72.0, 108.0, 0.362, 9, 0.013), 0.057, DARK)


def _drive(p):
    _rotor(p.elevation(-0.181, 0.0, 1.06))
    # The stand takes the load. The top trolley lifts the left-hand cover.
    for x in (-0.397, 0.035):
        p.beam((x, -0.063, 0.391), (x, -0.063, 0.813), 0.071, PAINT)
        p.box(x, -0.063, 0.406, 0.153, 0.25, 0.042, ALLOY, cut=0.017)
    _shelf(p, -0.166, 0.401, 0.907, PAINT)
    p.box(-0.134, -0.122, 1.789, 0.937, 0.118, 0.229, SLATE, cut=0.039)
    for i in range(6):
        p.box(-0.485 + i * 0.055, -0.182, 1.806, 0.031, 0.013, 0.084, INK)
    p.box(0.073, -0.124, 1.676, 0.231, 0.132, 0.169, PAINT, cut=0.031)
    q = p.elevation(0.073, -0.188, 1.675)
    q.drum(0.0, 0.0, 0.017, 0.083, 0.083, 0.044, IRON, n=16)
    q.ring(0.0, 0.0, 0.034, 0.077, 0.077, 0.021, 0.018, ALLOY, segments=14)
    q.drum(0.0, 0.0, 0.048, 0.037, 0.037, 0.031, BRASS, n=8)
    q.box(-0.177, 0.136, -0.002, 0.247, 0.027, 0.035, INK)
    q.box(-0.181, 0.136, 0.015, 0.189, 0.009, 0.008, HONEY)
    q.box(-0.571, 0.07, -0.001, 0.072, 0.051, 0.022, DARK)
    q.box(-0.571, 0.07, 0.011, 0.038, 0.02, 0.009, p.red)
    p.cable(
        [
            (0.079, -0.109, 1.659),
            (0.079, -0.109, 1.51),
            (0.054, -0.097, 1.447),
            (-0.02, -0.065, 1.384),
        ],
        0.018,
        ALLOY,
    )
    # Spanners hung teeth downward on the right return.
    u = p.elevation(0.413, 0.0, 1.133)
    u.box(0.0, 0.0, -0.167, 0.327, 0.857, 0.167, IRON, cut=0.061, segments=3)
    for j in range(3):
        v = u.moved(-0.111 + j * 0.098, 0.139 + 0.039 * j)
        length = 0.249 + 0.063 * j
        v.drum(0.0, 0.0, -0.041, 0.017, 0.017, 0.111, PAINT, 8)
        v.ring(0.0, 0.0, 0.002, 0.039, 0.039, 0.017, 0.026, ALLOY, segments=12)
        v.box(0.0, -0.5 * length, 0.0, 0.029, length - 0.052, 0.023, ALLOY)
        v.cable(radial(310, 590, 0.041, 10, centre=(0.0, -length)), 0.022, ALLOY, n=6)
    _dial(p.elevation(0.417, -0.012, 1.647), 0.127, BRASS, 56, HONEY)
    p.drum(0.417, 0.173, 1.577, 0.038, 0.038, 0.331, IRON, n=10)
    p.box(0.421, 0.112, 1.647, 0.277, 0.251, 0.278, DARK, cut=0.035)
    p.cable(
        cubic(
            (0.07, -0.064, 1.318),
            (0.52, -0.167, 1.34),
            (0.578, -0.136, 0.128),
            (0.474, 0.033, 0.146),
            14,
        ),
        0.029,
        p.red,
    )
    p.cable(
        cubic(
            (0.172, -0.023, 1.068),
            (0.506, -0.025, 0.927),
            (0.296, -0.086, 0.515),
            (0.356, -0.052, 0.181),
        ),
        0.043,
        INK,
    )
    _shelf(p, 0.438, 0.214, 0.326, ALLOY, 0.358)
    for i in range(4):
        r = 0.042 + 0.007 * (i % 3)
        k = p.moved(-0.512 + i * 0.139, -0.047)
        k.lathe([(-0.01, r * 0.75), (0.035, r), (0.177, r), (0.19, r * 0.84)], ALLOY, n=10)
        k.ring(0.0, 0.0, 0.199, r * 0.849, r * 0.849, 0.011, 0.044, IRON, segments=10)
        k.drum(0.0, 0.0, 0.126, r + 0.003, r + 0.003, 0.027, PAINT, n=10)
    ring = p.elevation(0.107, -0.058, 0.119)
    ring.ring(0.0, 0.0, 0.0, 0.12, 0.12, 0.059, 0.161, IRON, segments=16)
    ring.ring(0.0, 0.0, 0.086, 0.102, 0.102, 0.031, 0.026, COPPER, segments=16)
    for i in range(8):
        ring.moved(yaw=45 * i).box(0.0, 0.12, 0.0, 0.041, 0.027, 0.125, SLATE)
    power = p.elevation(0.404, -0.159, 0.134)
    power.box(0.0, 0.0, -0.16, 0.281, 0.272, 0.323, IRON, cut=0.028, segments=2)
    power.plate(0.266, 0.214, 0.034, SLATE, 0.032)
    for i in range(2):
        power.drum(-0.067 + 0.134 * i, 0.026, 0.041, 0.052, 0.052, 0.023, INK, 12)
        power.drum(-0.067 + 0.134 * i, 0.026, 0.059, 0.037, 0.037, 0.029, p.red if i else ALLOY, 8)
        power.box(-0.067 + 0.134 * i, 0.026, 0.074, 0.013, 0.051, 0.012, IRON)
    power.box(0.0, -0.056, 0.034, 0.193, 0.02, 0.009, INK)
    power.box(-0.025, -0.056, 0.042, 0.133, 0.011, 0.011, HONEY)


def _china(m, col, accent, bowl=False):
    # The rim rolls back into a deep, opaque interior.
    r = 0.118 if bowl else 0.072
    h = 0.083 if bowl else 0.112
    m.lathe(
        [
            (-0.004, 0.043),
            (0.013, 0.047),
            (0.035, r * 0.77),
            (h * 0.91, r),
            (h, 0.98 * r),
            (h, 0.92 * r),
            (0.045, 0.72 * r),
            (0.033, 0.034),
        ],
        col,
        n=16,
    )
    m.ring(0.0, 0.0, h * 0.89, r + 0.003, r + 0.003, 0.007, 0.011, accent, segments=16)
    if not bowl:
        m.elevation(0.061, 0.0, 0.064).cable(radial(-114.0, 111.0, 0.041, 12), 0.014, accent, 6)


def _tea(p):
    r = p.moved(-0.26)
    # A broad drip tray, a ribbed stove door and a spigot with a porcelain pull.
    r.lathe(
        [(-0.005, 0.208), (0.054, 0.223), (0.082, 0.191), (0.347, 0.173), (0.373, 0.221)],
        BRASS,
        n=24,
    )
    r.drum(0.0, 0.0, 0.353, 0.226, 0.226, 0.035, ALLOY, n=24)
    r.box(0.0, 0.0, 0.392, 0.517, 0.459, 0.049, p.wood, cut=0.086, segments=4)
    r.rim(0.0, 0.0, 0.405, 0.499, 0.431, 0.016, 0.073, 0.031, COPPER, 3)
    q = r.elevation(0.0, -0.185, 0.217)
    q.plate(0.24, 0.162, 0.018, IRON, 0.048)
    q.moved(z=0.014).banding(0.241, 0.166, 0.015, 0.017, COPPER, 0.046)
    for i in range(5):
        q.box(0.04 * i - 0.08, 0.0, 0.02, 0.012, 0.089, 0.011, HONEY if i == 3 else ALLOY)
    _china(r.moved(0.0, -0.122, 0.415, yaw=-28.0), PEARL, BRASS)
    r.drum(0.0, 0.094, 0.527, 0.106, 0.108, 0.267, IRON)
    r.drum(0.0, 0.046, 0.625, 0.154, 0.148, 0.061, COPPER, n=24)
    r.lathe(
        [
            (0.63, 0.112),
            (0.693, 0.107),
            (0.781, 0.171),
            (0.85, 0.195),
            (0.973, 0.205),
            (1.057, 0.194),
            (1.197, 0.122),
            (1.224, 0.157),
        ],
        PEARL,
        n=32,
    )
    for z, a, h, c in (
        (0.699, 0.128, 0.047, BRASS),
        (0.832, 0.199, 0.043, p.blue),
        (0.989, 0.213, 0.077, p.blue),
        (1.024, 0.218, 0.014, COPPER),
        (1.112, 0.177, 0.021, BRASS),
        (1.221, 0.167, 0.034, COPPER),
    ):
        r.drum(0.0, 0.0, z, a, a, h, c, 32)
    r.lathe(
        [
            (1.223, 0.141),
            (1.267, 0.18),
            (1.312, 0.174),
            (1.359, 0.077),
            (1.456, 0.053),
            (1.481, 0.092),
        ],
        BRASS,
        n=24,
    )
    r.drum(0.0, 0.0, 1.475, 0.093, 0.093, 0.043, p.wood)
    r.drum(0.0, 0.0, 1.514, 0.067, 0.067, 0.053, COPPER)
    for sign in (-1.0, 1.0):
        v = r.elevation().moved(side=sign)
        v.cable(
            cubic(
                (0.137, 1.171, 0.0),
                (0.362, 1.231, 0.06),
                (0.351, 0.8, 0.031),
                (0.172, 0.871, 0.0),
                14,
            ),
            lambda a: 0.034 + 0.019 * sin(a * tau * 0.5),
            p.wood,
        )
        for x, z in ((0.138, 1.16), (0.181, 0.867)):
            v.drum(x, z, 0.0, 0.038, 0.038, 0.107, BRASS, 12)
    r.cable(
        cubic(
            (0.0, -0.108, 0.731), (0.0, -0.214, 0.773), (0.0, -0.223, 0.671), (0.0, -0.206, 0.623)
        ),
        0.034,
        COPPER,
    )
    r.drum(0.0, -0.205, 0.629, 0.026, 0.026, 0.044, BRASS, n=12)
    r.drum(0.0, -0.189, 0.768, 0.012, 0.012, 0.087, IRON, n=8)
    r.beam((-0.057, -0.186, 0.808), (0.056, -0.186, 0.81), 0.027, p.red, n=8)
    # Feed turns through a water jacket and returns to the tea caddy.
    feed = cubic(
        (0.0, 0.0, 1.524), (0.0, 0.034, 1.898), (0.61, 0.087, 1.809), (0.61, 0.031, 1.438), 16
    )
    r.cable(feed, 0.042, COPPER)
    r.along(feed[3], feed[5]).drum(0.0, 0.0, 0.063, 0.034, 0.034, 0.068, BRASS, 12)
    r.cable(
        cubic((-0.082, 0.098, 1.276), (-0.378, 0.154, 1.431), (-0.293, 0.154, 1.717), feed[4], 14),
        0.025,
        BRASS,
    )
    for z in (0.294, 0.693, 1.081):
        _shelf(p, 0.348, z, 0.512, p.timber, 0.454)
    u = p.moved(0.346, 0.003)
    u.lathe(
        [
            (1.078, 0.176),
            (1.139, 0.189),
            (1.156, 0.155),
            (1.439, 0.155),
            (1.458, 0.166),
            (1.5, 0.118),
        ],
        p.wood,
        n=16,
    )
    for z in (1.16, 1.382, 1.45):
        u.drum(0.0, 0.0, z, 0.163, 0.163, 0.031, COPPER)
    _dial(u.elevation(0.0, -0.146, 1.271), 0.075, COPPER, -39.0, HONEY)
    for x, y, c, h in ((-0.117, 0.044, p.wine, 0.294), (0.102, -0.031, BLUE, 0.218)):
        t = u.moved(x, y, 0.692)
        t.lathe(
            [
                (-0.002, 0.081),
                (0.03, 0.092),
                (h - 0.099, 0.097),
                (h - 0.06, 0.074),
                (h - 0.031, 0.071),
                (h, 0.081),
            ],
            c,
        )
        t.drum(0.0, 0.0, h, 0.082, 0.082, 0.039, COPPER)
        t.drum(0.0, 0.0, h + 0.022, 0.037, 0.037, 0.051, ALLOY)
    for x, y, z, a in (
        (-0.121, 0.012, 0.293, 34.0),
        (0.106, 0.029, 0.293, -12.0),
        (-0.031, -0.117, 0.293, -61.0),
        (-0.122, -0.039, 0.0, 3.0),
        (0.117, 0.078, 0.0, -171.0),
    ):
        _china(u.moved(x, y, z, a), PEARL if z else BLUE, COPPER)


def _lens(q):
    # Field projector, bronze focusing sleeve and a stepped iris behind the lip.
    q.lathe(
        [
            (-0.207, 0.076),
            (-0.161, 0.091),
            (-0.095, 0.092),
            (-0.062, 0.13),
            (0.047, 0.135),
            (0.071, 0.152),
            (0.101, 0.152),
            (0.14, 0.146),
        ],
        PEARL,
        n=24,
    )
    q.ring(0.0, 0.0, 0.152, 0.146, 0.146, 0.013, 0.038, SPAR)
    q.lathe([(0.131, 0.131), (0.148, 0.112), (0.157, 0.066), (0.161, 0.031)], BLUE, 24)
    q.drum(0.0, 0.0, 0.162, 0.031, 0.031, 0.005, ICE, n=12)
    q.drum(0.0, 0.0, 0.079, 0.154, 0.154, 0.026, COPPER, n=24)
    for j in range(16):
        q.moved(yaw=j * 22.5).box(0.0, 0.154, 0.08, 0.012, 0.014, 0.038, IRON)
    q.drum(0.0, 0.0, -0.055, 0.141, 0.141, 0.057, IRON, n=16)
    q.drum(0.0, 0.0, -0.192, 0.091, 0.091, 0.043, ALLOY, n=16)


def _optics(p):
    # Azimuth bearing and folding tripod. Its rear leg sits behind the head.
    o = p.moved(0.103)
    _shelf(p, 0.067, 0.334, 1.064, ALLOY, 0.47)
    for x, y in ((-0.297, -0.156), (0.294, -0.159), (0.012, 0.187)):
        o.drum(x, y, 0.35, 0.047, 0.047, 0.051, IRON, 10)
        a = (x, y, 0.356)
        b = (x * 0.1, y * 0.1, 0.782)
        leg = o.along(a, b)
        leg.drum(0.0, 0.0, 0.105, 0.019, 0.019, 0.241, ALLOY, n=8)
        leg.drum(0.0, 0.0, 0.36, 0.029, 0.029, 0.3, BLUE, n=8)
        leg.drum(0.0, 0.0, 0.238, 0.033, 0.033, 0.041, PAINT, n=8)
    o.lathe([(0.72, 0.046), (0.744, 0.112), (0.816, 0.116), (0.847, 0.061)], SLATE, 20)
    o.drum(0.0, 0.0, 0.779, 0.121, 0.121, 0.024, ALLOY)
    g = o.elevation(0.0, 0.0, 1.259)
    g.ring(0.0, 0.0, 0.0, 0.44, 0.44, 0.044, 0.089, BLUE, segments=48)
    g.ring(0.0, 0.0, 0.047, 0.431, 0.431, 0.014, 0.017, ALLOY, segments=48)
    for j in range(28):
        v = g.moved(yaw=56.0 + j * 7.0)
        v.box(0.0, 0.409, 0.047, 0.007, 0.021 if not j % 3 else 0.011, 0.011, PEARL)
    # The declination axis passes through the two end-bearing blocks.
    e = g.moved(yaw=-37.0)
    for sign in (1.0, -1.0):
        e.box(0.376 * sign, 0.0, 0.0, 0.142, 0.109, 0.123, BRASS, cut=0.023)
        e.drum(0.405 * sign, 0.0, 0.072, 0.037, 0.037, 0.036, SLATE, n=8)
        e.drum(0.405 * sign, 0.0, 0.091, 0.018, 0.018, 0.019, ICE, n=8)
    u = e.pitched(32.0)
    u.ring(0.0, 0.0, 0.0, 0.345, 0.345, 0.027, 0.056, PEARL, segments=40)
    u.ring(0.0, 0.0, 0.027, 0.337, 0.337, 0.008, 0.017, COPPER, segments=40)
    u.beam((0.0, -0.333, 0.0), (0.0, 0.333, 0.0), 0.042, BRASS, n=10)
    lens = u.moved(yaw=90.0).pitched(-18.0)
    _lens(lens)
    for y in (-0.217, 0.217):
        u.drum(0.0, y, 0.001, 0.032, 0.032, 0.078, ALLOY, 12)
    # A travelling micrometer on a ground rail, with nonius and thumb wheels.
    a = p.elevation(-0.487, 0.106, 1.169)
    a.box(0.0, 0.0, -0.061, 0.221, 1.196, 0.157, DARK, cut=0.028, segments=2)
    a.box(-0.016, 0.011, 0.022, 0.156, 1.144, 0.029, ALLOY)
    for i in range(35):
        a.box(
            -0.054 if i % 5 == 0 else -0.067,
            -0.515 + 0.031 * i,
            0.037,
            0.071 if i % 5 == 0 else 0.047,
            0.006,
            0.006,
            IRON,
        )
    a.beam((0.054, -0.551, 0.069), (0.054, 0.56, 0.069), 0.025, COPPER, n=8)
    for y in (-0.523, 0.019, 0.528):
        a.box(0.053, y, 0.053, 0.061, 0.037, 0.079, SLATE)
    v = a.moved(0.0, 0.111, 0.047)
    v.plate(0.203, 0.119, 0.093, PEARL, 0.016)
    v.drum(0.029, 0.0, 0.124, 0.051, 0.051, 0.083, IRON, n=12)
    v.drum(0.029, 0.0, 0.166, 0.035, 0.035, 0.022, ALLOY, n=10)
    v.box(-0.057, 0.0, 0.095, 0.047, 0.009, 0.011, p.red)
    a.cable(
        cubic(
            (-0.043, 0.13, 0.082),
            (-0.131, -0.274, 0.347),
            (0.227, -0.947, 0.305),
            (0.59, -0.391, 0.222),
            15,
        ),
        0.018,
        INK,
        n=6,
    )
    # Prism cases and an exposed linear meter below the optical head.
    for j in range(2):
        x = 0.201 + 0.249 * j
        p.box(x, 0.013, 0.143, 0.216, 0.378, 0.293, DARK, cut=0.029, segments=2)
        p.box(x, -0.177, 0.211, 0.139, 0.027, 0.067, BLUE)
        p.box(x, -0.193, 0.217, 0.086, 0.015, 0.023, ICE if j else SLATE)
        p.box(x, -0.187, 0.071, 0.18, 0.034, 0.027, ALLOY)
    v = p.elevation(-0.244, -0.165, 0.133)
    v.box(0.0, 0.0, -0.198, 0.631, 0.266, 0.412, BLUE, cut=0.037)
    v.plate(0.608, 0.237, 0.026, IRON, 0.031)
    v.moved(x=-0.126, z=0.025).plate(0.313, 0.149, 0.008, p.indigo, 0.029)
    for j in range(14):
        z = 0.023 + 0.057 * (1.0 + sin(j * 2.18)) * 0.5
        v.box(-0.249 + 0.018 * j, -0.044 + z * 0.5, 0.034, 0.009, z, 0.006, ICE)
    for i in range(2):
        u = v.moved(0.097 + i * 0.124, 0.0, 0.022)
        u.drum(0.0, 0.0, 0.028, 0.05, 0.05, 0.068, ALLOY, n=12)
        u.moved(yaw=-46.0 + 67 * i).box(0.0, 0.026, 0.063, 0.014, 0.044, 0.009, INK)


def _blade(p, run, rise, arch, width, twist, col, n=8):
    """Bent, folded leaf with its thickest section on the midrib.

    Keep each section normal to the growing direction even at the drooping
    tip. A twist rolls the outer margins to catch the light differently.
    """
    sections = []
    for i in range(n + 1):
        a = i / n
        curve = 4 * a * (1.0 - a)
        x = run * a * (0.57 + 0.43 * a)
        z = rise * a + arch * curve
        dx = run * (0.57 + 0.86 * a)
        dz = rise + 4.0 * arch * (1.0 - 2.0 * a)
        scale = (dx * dx + dz * dz) ** -0.5
        w = width * (0.025 + curve**0.78 * (0.735 + 0.48 * a))
        roll = twist * (2.0 * a - 0.76)
        t = min(0.0045, 0.23 * width) * (0.36 + 0.64 * curve)
        row = []
        for spread, fold in ((-w, 0.24 * w), (0.0, -t), (w, 0.24 * w), (0.0, t)):
            y = spread * cos(roll) - fold * sin(roll)
            d = fold * cos(roll) + spread * sin(roll)
            row.append((x - dz * d * scale, y, z + dx * d * scale))
        sections.append(row)
    p.loft(sections, col)


def plant_cluster(p, seed, *, radius=0.113, depth=None, height=0.231, leaves=9, flower=None):
    """A rosette rooted at the seal of a pot. Radius and depth are half-spans.

    Thin wall trays stretch the footprint along X. The short outside leaves
    turn back to the rim and the central spears grow upright. A flowering
    stem is optional. All parts attach to the corm, with no plant collision.
    """
    d = radius if depth is None else depth
    phase = (int(seed) % 7919) * 2.39996
    p.drum(0.0, 0.0, 0.006, 0.014, 0.014, 0.023, p.fabric, n=7)
    habit = (seed // 3) % 3
    stem = None
    if habit == 1:
        # Alternate pinnae up a bowed rachis instead of a common rosette.
        stem = cubic(
            (0.0, 0.0, 0.0),
            (-0.16 * radius, 0.0, height * 0.29),
            (0.17 * radius, 0.13 * d, height * 0.67),
            (0.157 * radius * sin(phase), 0.0, height * 0.869),
            leaves + 3,
        )
        p.cable(stem, 0.009, p.fabric, n=5)
    for i in range(leaves):
        t = (i + 0.5) / leaves
        a = phase + 2.39996 * i + 0.143 * sin(phase * 3.73 + i * 1.21)
        w = min(0.042, radius * 0.313, d * 0.479) * (0.912 + 0.084 * sin(i * 1.142))
        col = (p.leaf, p.fabric, p.sage, p.leaf)[(seed + i) % 4]
        origin = p
        if stem:
            origin = p.moved(*stem[i + 1])
            a = i * tau * 0.5 + 0.641 * sin(phase + 2.017 * i)
            run = 0.823 - 0.416 * t
            up = height * (0.036 + 0.118 * t + 0.052 * sin(phase + i))
            arch = height * (0.114 - 0.05 * t)
            w *= 0.781
        elif habit == 2:
            run = 0.932 - 0.38 * t
            up = height * (0.143 + 0.391 * t + 0.057 * cos(a))
            arch = height * (0.168 + 0.104 * t)
            col = (p.sage, p.fabric, p.leaf)[i % 3]
        else:
            run = 0.902 - 0.171 * t
            up = height * (0.037 + 0.794 * t + 0.091 * sin(a * 1.34))
            arch = height * (0.266 - 0.16 * t)
        x, y = radius * cos(a), d * sin(a)
        run *= hypot(x, y) * (0.912 + 0.087 * sin(3.456 * i + phase))
        _blade(origin.moved(yaw=atan2(y, x) * 360.0 / tau), run, up, arch, w, 0.57 * cos(a), col, 6)
    if flower is not None:
        tip = (radius * 0.35 * cos(phase), 0.12 * d * sin(phase), height * 0.841)
        p.cable(
            cubic(
                (0.0, 0.0, 0.0),
                (-0.022, 0.011, 0.33 * height),
                (0.014, 0.008, 0.785 * height),
                tip,
                6,
            ),
            0.008,
            p.fabric,
            6,
        )
        bud = p.moved(*tip, yaw=33.0 * sin(phase)).pitched(35.0)
        for j in range(5):
            _blade(
                bud.moved(yaw=72.0 * j), min(0.031, d * 0.46), 0.012, 0.009, 0.014, 0.117, flower, 4
            )
        bud.drum(0.0, 0.0, 0.009, 0.007, 0.007, 0.034, PAINT, n=7)


def _rosette(q, seed, scale, hang=False):
    q.drum(0.0, 0.0, 0.008, 0.029, 0.029, 0.047, q.fabric, n=9)
    for i in range(15):
        a = i * 137.5 + seed
        angle = radians(a)
        spread = (0.19 + 0.138 * cos(angle) ** 2) * scale
        reach = spread * (0.794 + 0.184 * cos(i * 2.451))
        height = (0.194 + 0.156 * sin(3.71 * i)) if not hang else (-0.205 + 0.196 * sin(4.3 * i))
        r = q.moved(yaw=a)
        _blade(
            r,
            reach,
            height * scale,
            (0.127 + 0.039 * cos(i * 2.9)) * scale,
            (0.056 + 0.017 * sin(2.641 * i)) * scale,
            0.51 * cos(i * 8.3),
            (q.sage, q.leaf, q.fabric, q.leaf)[i % 4],
        )


def _spray(p, side):
    path = cubic(
        (0.0, 0.0, 0.0), (-0.068, 0.014, 0.593), (0.037, 0.111, 0.86), (0.201, 0.002, 1.018), 16
    )
    p.cable(path, 0.013, p.fabric, n=6)
    for j in range(4):
        x, y, z = path[6 + j * 2]
        _blade(p.moved(x, y, z, 158.0 + 137.5 * j), 0.149, 0.137, 0.067, 0.04, 0.22, p.leaf)
    for j in range(3):
        a = path[13 + j]
        x, y, z = a
        v = side * (-1 if j == 0 else 1.0)
        b = (x + 0.091 * v, y - 0.046 * j, z + 0.057)
        p.beam(a, b, 0.009, p.sage, n=6)
        f = p.moved(*b, yaw=-14.0 + j * 73.0).pitched(61.0 - j * 13.0)
        for i in range(5):
            _blade(
                f.moved(yaw=72.0 * i),
                0.069,
                0.022 + 0.02 * cos(i * 3.21),
                0.023,
                0.026,
                0.088,
                p.wine if not j else p.linen,
                5,
            )
        f.lathe([(-0.01, 0.019), (0.024, 0.016), (0.045, 0.009)], PAINT, n=8)


def _greenhouse(p):
    # Irrigation cassette, service return and branched vertical nursery.
    a = p.moved(-0.237)
    a.taper(
        0.0,
        0.0,
        -0.004,
        0.638,
        0.424,
        0.104,
        [(0.0, 0.044), (0.181, 0.016), (0.21, 0.0), (0.235, 0.0)],
        PEARL,
        n=4,
    )
    a.box(0.0, 0.0, 0.234, 0.593, 0.391, 0.043, INK, cut=0.099, segments=4)
    a.rim(0.0, 0.0, 0.216, 0.654, 0.437, 0.027, 0.106, 0.044, BRASS, segs=4)
    a.drum(0.0, 0.0, 0.31, 0.144, 0.144, 0.125, p.wood)
    a.lathe([(0.297, 0.148), (0.365, 0.194), (0.427, 0.193), (0.45, 0.168)], p.blue, n=24)
    a.drum(0.0, 0.0, 0.452, 0.164, 0.164, 0.022, IRON)
    a.drum(0.0, 0.0, 0.43, 0.192, 0.192, 0.019, COPPER, n=24)
    _rosette(a.moved(z=0.452), 21.0, 1.06)
    _spray(a.moved(x=-0.076, z=0.452), 1.0)
    # A short flowering shoot crossing the backplate, with shade leaves at the foot.
    branch = cubic(
        (0.045, 0.0, 0.448), (0.099, -0.041, 0.882), (0.059, 0.043, 1.206), (0.27, 0.018, 1.272)
    )
    a.cable(branch, 0.012, p.leaf, n=6)
    for i in range(5):
        _blade(
            a.moved(*branch[2 + i], yaw=37.0 + i * 137.5), 0.171, 0.114, 0.066, 0.051, 0.35, p.sage
        )
    for i in range(3):
        x, y, z = branch[8 + i]
        w = a.moved(x, y, z, yaw=i * 70.0 - 73.0).pitched(52.0)
        for j in range(5):
            _blade(w.moved(yaw=72.0 * j), 0.059, 0.031, 0.014, 0.034, 0.073, p.wine, 6)
        w.drum(0.0, 0.0, 0.03, 0.014, 0.014, 0.071, COPPER, n=8)
    # The upper basket sits in a circular cradle on three tension wires.
    u = p.moved(0.343, 0.0, 1.063)
    u.lathe([(0.008, 0.085), (0.075, 0.144), (0.162, 0.162), (0.188, 0.142)], PEARL, n=24)
    u.ring(0.0, 0.0, 0.103, 0.161, 0.161, 0.02, 0.028, BRASS)
    u.drum(0.0, 0.0, 0.188, 0.14, 0.14, 0.02, p.wood)
    for i in range(3):
        q = u.moved(yaw=120 * i + 43.0)
        q.beam((0.157, 0.0, 0.097), (0.199, 0.0, 0.872), 0.008, ALLOY, n=6)
        q.drum(0.157, 0.0, 0.102, 0.015, 0.015, 0.052, BRASS, n=8)
        q.drum(0.199, 0.0, 0.819, 0.024, 0.024, 0.076, BRASS, n=8)
    _rosette(u.moved(z=0.19), 65.0, 0.87, True)
    _rosette(u.moved(z=0.19), 23.0, 0.66)
    # A cuttings tray over the supply bottle.
    _shelf(p, 0.351, 0.449, 0.48, COPPER, 0.391)
    for x, y, angle in ((0.235, 0.087, 13.0), (0.436, -0.042, 71.0)):
        r = p.moved(x, y, 0.449)
        r.lathe([(-0.004, 0.061), (0.138, 0.087), (0.167, 0.088)], p.wood, n=12)
        r.drum(0.0, 0.0, 0.147, 0.094, 0.094, 0.031, PEARL, 12)
        _rosette(r.moved(z=0.165), angle, 0.49)
    c = p.moved(0.405, 0.026)
    c.lathe(
        [(-0.002, 0.122), (0.027, 0.144), (0.246, 0.144), (0.304, 0.072), (0.375, 0.055)],
        BLUE,
        n=20,
    )
    for z in (0.068, 0.223):
        c.drum(0.0, 0.0, z, 0.148, 0.148, 0.032, ALLOY, 20)
    c.drum(0.0, 0.0, 0.371, 0.073, 0.073, 0.059, PAINT, n=10)
    c.cable(
        cubic(
            (0.0, 0.0, 0.368),
            (-0.375, -0.124, 0.396),
            (-0.121, -0.202, 0.061),
            (-0.396, -0.154, 0.138),
            11,
        ),
        0.033,
        IRON,
    )
    a.cable(
        cubic(
            (-0.192, 0.058, 0.231),
            (-0.389, 0.185, 0.681),
            (-0.314, 0.156, 1.583),
            (-0.19, 0.172, 1.931),
            14,
        ),
        0.023,
        COPPER,
    )
    a.box(-0.062, -0.184, 0.109, 0.224, 0.047, 0.101, SPAR, cut=0.018, segments=2)
    for i in range(4):
        a.box(-0.12 + 0.039 * i, -0.205, 0.105, 0.026, 0.024, 0.056, ICE if i < 3 else DARK)
    _dial(a.elevation(0.142, -0.166, 0.111), 0.071, BRASS, -22, HONEY)


def _handle(q, w, metal):
    """Bowed handle and two swivelling anchors in an elevation."""
    for side in (-1.0, 1.0):
        q.moved(side * w * 0.5).plate(0.075, 0.096, 0.027, metal, 0.018)
    q.cable(
        [
            (-0.5 * w, 0.0, 0.018),
            (-0.5 * w, 0.0, 0.037),
            (-0.43 * w, 0.0, 0.049),
            (0.43 * w, 0.0, 0.049),
            (0.5 * w, 0.0, 0.037),
            (0.5 * w, 0.0, 0.018),
        ],
        0.017,
        ALLOY,
        n=8,
    )
    q.beam((-0.33 * w, 0.0, 0.049), (0.33 * w, 0.0, 0.049), 0.027, IRON, n=8)


def _freight(p, w, d, h, case, trim):
    p.taper(
        0.0,
        0.0,
        -0.003,
        w,
        d,
        0.042,
        [(0.0, 0.016), (0.031, 0.0), (h - 0.027, 0.0), (h, 0.017)],
        case,
        n=3,
    )
    p.box(0.0, 0.0, h * 0.673, w + 0.007, d + 0.01, 0.033, IRON, cut=0.047, segments=3)
    q = p.elevation(0.0, -d * 0.5, h * 0.51)
    for side in (-1.0, 1.0):
        r = q.moved(x=side * (w * 0.5 - 0.092))
        r.plate(0.077, h * 0.903, 0.028, trim, 0.024)
        r.moved(z=0.026).plate(0.062, 0.09, 0.016, INK, 0.017)
        r.box(0.0, 0.014, 0.043, 0.034, 0.036, 0.015, ALLOY)
    _handle(q, 0.32 * w, IRON)


def _skimmer(p):
    # A folded inspection drone locked into the lid on four duct clips.
    o = p.moved(yaw=11.0)
    for i in (-1, 1):
        for j in (-1, 1):
            x = i * (0.217 + 0.021 * j)
            y = j * 0.119
            o.beam((0.0, y * 0.43, 0.062), (x * 0.74, y, 0.087), 0.052, SLATE, depth=0.027)
            t = o.moved(x, y, 0.076)
            t.ring(0.0, 0.0, 0.0, 0.091, 0.091, 0.011, 0.061, PEARL, segments=20)
            t.ring(0.0, 0.0, 0.03, 0.097, 0.097, 0.008, 0.017, PAINT, segments=20)
            t.drum(0.0, 0.0, 0.0, 0.023, 0.023, 0.059, ALLOY, n=12)
            for k in range(3):
                v = t.moved(yaw=k * 120.0 + 30.0 * i)
                v.beam((0.011, 0.0, 0.0), (0.064, 0.033, -0.013), 0.019, IRON)
            for side in (-1, 1):
                t.beam((0.0, 0.087 * side, 0.0), (0.0, 0.016 * side, -0.016), 0.01, ALLOY)
            t.box(0.089 * i, 0.0, -0.038, 0.027, 0.054, 0.113, p.red, cut=0.007)
    o.box(0.0, 0.0, 0.043, 0.135, 0.217, 0.114, DARK, cut=0.04, segments=3)
    o.moved(z=0.078).taper(
        0.0,
        0.0,
        0.0,
        0.152,
        0.29,
        0.065,
        [(0.0, 0.012), (0.031, 0.0), (0.073, 0.02), (0.086, 0.038)],
        PEARL,
        n=4,
    )
    o.box(0.0, 0.027, 0.167, 0.031, 0.119, 0.01, PAINT)
    s = o.moved(0.0, -0.122, 0.091).pitched(36.0)
    s.drum(0.0, 0.0, 0.032, 0.051, 0.051, 0.075, IRON, 16)
    s.drum(0.0, 0.0, 0.073, 0.041, 0.041, 0.022, BLUE, 16)
    s.drum(0.0, 0.0, 0.085, 0.02, 0.02, 0.005, ICE, 12)


def _outfit(p):
    # Lid hinge at y = .105. The return leans into a foam-lined pressure case.
    a = p.elevation(-0.036, 0.108, 0.922).pitched(-8.0)
    a.moved(z=-0.056).plate(1.044, 0.746, 0.075, PAINT, 0.089)
    a.moved(z=0.016).banding(1.016, 0.703, 0.032, 0.063, DARK, 0.074, 4)
    a.moved(z=0.013).plate(0.958, 0.641, 0.039, IRON, 0.065)
    for j in range(10):
        a.box(-0.393 + j * 0.087, 0.0, 0.051, 0.026, 0.579, 0.014, SPAR)
    _skimmer(a.moved(z=0.049))
    for sign in (-1.0, 1.0):
        v = a.moved(sign * 0.426, 0.0, 0.06)
        v.box(0.0, 0.0, 0.014, 0.068, 0.461, 0.062, BLUE, cut=0.025)
        for j in (-1.0, 1.0):
            v.box(0.0, 0.127 * j, 0.034, 0.079, 0.041, 0.086, ALLOY, cut=0.013)
            v.box(0.0, 0.127 * j, 0.081, 0.048, 0.022, 0.016, INK)
        p.beam(
            (sign * 0.463 - 0.036, 0.169, 0.529),
            (sign * 0.463 - 0.036, -0.079, 0.597),
            0.032,
            ALLOY,
        )
    _shelf(p, -0.025, 0.397, 1.155, ALLOY, 0.47)
    b = p.moved(-0.036, -0.003, 0.397)
    b.box(0.0, 0.0, 0.066, 1.062, 0.431, 0.142, PAINT, cut=0.056, segments=3)
    b.rim(0.0, 0.0, 0.129, 1.063, 0.43, 0.036, 0.053, 0.056, DARK, 3)
    b.box(0.0, 0.0, 0.139, 0.989, 0.357, 0.026, IRON, cut=0.038)
    for i in range(4):
        r = b.moved(-0.322 + i * 0.216, -0.073, 0.173)
        r.box(0.0, 0.0, 0.009, 0.182, 0.167, 0.081, SLATE, cut=0.033, segments=2)
        r.box(0.0, -0.009, 0.051, 0.13, 0.087, 0.009, ALLOY if i != 3 else p.red)
        r.box(0.0, -0.081, 0.051, 0.071, 0.021, 0.012, INK)
    q = b.elevation(0.0, -0.198, 0.078)
    _handle(q, 0.281, SPAR)
    for s in (-1.0, 1.0):
        q.box(s * 0.402, 0.031, 0.0, 0.068, 0.162, 0.061, ALLOY)
        q.box(s * 0.402, 0.023, 0.029, 0.051, 0.073, 0.025, IRON)
    _shelf(p, 0.012, 1.379, 1.19, PAINT, 0.421)
    _freight(p.moved(-0.316, 0.043, 1.379), 0.478, 0.311, 0.299, BLUE, ALLOY)
    _freight(p.moved(0.243, 0.057, 1.379), 0.537, 0.291, 0.362, IRON, COPPER)
    _freight(p.moved(-0.202, 0.004), 0.743, 0.347, 0.289, SPAR, PAINT)
    # Coil and the small release clips on the near landing.
    r = p.elevation(0.389, -0.047, 0.149)
    for z in (-0.116, -0.068, -0.023, 0.02):
        r.ring(0.0, 0.0, z, 0.15, 0.15, 0.036, 0.037, ALLOY, segments=20)
    for j in range(3):
        v = r.moved(yaw=j * 120.0 + 21.0)
        v.box(0.131, 0.0, -0.043, 0.061, 0.031, 0.194, PAINT)


def _pan(p, x, z, r, angle, mat):
    q = p.elevation(x, 0.047, z).moved(yaw=angle)
    q.lathe(
        [
            (-0.071, 0.65 * r),
            (-0.065, 0.84 * r),
            (0.018, r),
            (0.038, r),
            (0.039, 0.931 * r),
            (-0.044, 0.78 * r),
            (-0.052, 0.626 * r),
        ],
        mat,
        n=24,
    )
    q.ring(0.0, 0.0, 0.029, r + 0.004, r + 0.004, 0.013, 0.027, ALLOY)
    length = 1.606 - z
    # Hook follows the handle up to the hanging bar.
    h = length / cos(radians(angle))
    q.box(0.0, (h + 0.84 * r) * 0.5, -0.036, 0.042, h - 0.84 * r, 0.023, ALLOY)
    q.box(0.0, (h + r) * 0.5, -0.036, 0.061, h - r - 0.079, 0.042, p.wood, cut=0.022, segments=2)
    q.ring(0.0, h, -0.036, 0.031, 0.031, 0.017, 0.03, BRASS, segments=12)
    q.drum(0.0, h, -0.014, 0.011, 0.011, 0.119, ALLOY, n=8)


def _kitchen(p):
    # Folded canopy on an exhaust trunk. A row of filters and a hanging rail
    # leave the lids accessible and the rear of the range open for cleaning.
    p.taper(
        -0.17,
        0.018,
        1.648,
        0.907,
        0.416,
        0.063,
        [(0.0, 0.0), (0.049, 0.0), (0.176, 0.096), (0.271, 0.096)],
        COPPER,
        n=4,
    )
    q = p.elevation(-0.174, -0.192, 1.672)
    q.plate(0.757, 0.061, 0.013, INK, 0.009)
    for i in range(17):
        q.box(-0.345 + i * 0.043, 0.0, 0.016, 0.024, 0.043, 0.015, SLATE)
    p.beam((-0.594, 0.123, 1.606), (0.246, 0.123, 1.606), 0.034, ALLOY, n=10)
    for x in (-0.571, 0.2):
        p.box(x, 0.12, 1.643, 0.041, 0.057, 0.107, BRASS)
    _pan(p, -0.403, 1.228, 0.184, 9.0, BRASS)
    _pan(p, -0.047, 1.339, 0.137, -15.0, IRON)
    for i in range(2):
        v = p.elevation(0.064 - 0.267 * i, -0.048, 1.592).moved(yaw=-1.0 - 5.0 * i)
        v.drum(0.0, 0.0, -0.097, 0.019, 0.019, 0.181, ALLOY, n=8)
        v.beam((0.0, 0.005, -0.02), (0.0, -0.458, 0.067), 0.021, ALLOY, n=8)
        v.box(0.0, -0.125, -0.016, 0.035, 0.213, 0.052, p.wood, cut=0.016)
        if i:
            v.drum(0.0, -0.501, 0.069, 0.042, 0.071, 0.018, COPPER, n=16)
        else:
            v.moved(y=-0.469, z=0.063).plate(0.091, 0.149, 0.018, ALLOY, 0.038)
            for j in (-1, 0, 1):
                v.box(j * 0.021, -0.47, 0.082, 0.008, 0.096, 0.006, IRON)
    # A pair of stacked steaming baskets on a ceramic induction stove.
    s = p.moved(-0.268)
    s.box(0.0, 0.0, 0.137, 0.596, 0.436, 0.281, p.wine, cut=0.068, segments=4)
    s.box(0.0, 0.0, 0.284, 0.623, 0.469, 0.049, IRON, cut=0.077, segments=4)
    a = s.elevation(0.0, -0.214, 0.144)
    a.plate(0.454, 0.165, 0.024, DARK, 0.046)
    a.drum(-0.137, 0.0, 0.028, 0.061, 0.061, 0.032, ALLOY, n=16)
    a.moved(-0.137, 0.0, 0.044, -31.0).box(0.0, 0.029, 0.001, 0.011, 0.051, 0.008, INK)
    for i in range(7):
        a.box(-0.012 + 0.032 * i, 0.0, 0.027, 0.02, 0.05, 0.011, HONEY if i < 3 else COPPER)
    s.ring(0.0, 0.0, 0.311, 0.231, 0.231, 0.031, 0.023, p.amber)
    s.drum(0.0, 0.0, 0.355, 0.201, 0.201, 0.101, ALLOY, n=24)
    for i in range(2):
        tray = s.moved(z=0.399 + 0.164 * i)
        tray.lathe([(-0.01, 0.181), (0.022, 0.219), (0.146, 0.219), (0.166, 0.193)], p.timber, 28)
        for z in (0.032, 0.132):
            tray.drum(0.0, 0.0, z, 0.223, 0.223, 0.017, BRASS, n=28)
        for j in range(13):
            tray.moved(yaw=j * 360.0 / 13).box(0.0, 0.218, 0.078, 0.009, 0.007, 0.081, COPPER)
        for side in (-1, 1):
            tray.moved(side=side).cable(
                radial(-73.0, 73.0, 0.072, 10, 0.083, centre=(0.177, 0.0)), 0.022, IRON
            )
    s.lathe([(0.721, 0.209), (0.751, 0.212), (0.814, 0.142), (0.844, 0.044)], COPPER, 28)
    s.elevation(0.0, 0.0, 0.823).cable(radial(-3.0, 183.0, 0.079, 12, ry=0.074), 0.029, p.wood)
    for z in (0.367, 0.859, 1.344):
        _shelf(p, 0.378, z, 0.453, BRASS, 0.413)
    for x, y, z, col in (
        (0.344, -0.035, 0.0, BLUE),
        (0.258, 0.098, 0.367, PEARL),
        (0.487, -0.058, 0.367, p.blue),
    ):
        for j in range(3):
            a = p.moved(x, y, z + j * 0.031)
            _china(a, col, BRASS, True)
    for x, y, h, c in (
        (0.268, 0.074, 0.366, p.wood),
        (0.456, 0.067, 0.307, p.wine),
        (0.338, -0.097, 0.251, BLUE),
    ):
        b = p.moved(x, y, 0.859)
        b.lathe(
            [(-0.004, 0.059), (0.021, 0.074), (h - 0.153, 0.072), (h - 0.081, 0.033), (h, 0.029)],
            c,
            n=14,
        )
        b.drum(0.0, 0.0, h * 0.261, 0.077, 0.077, 0.053, p.linen, 14)
        b.drum(0.0, 0.0, h, 0.033, 0.033, 0.041, BRASS, n=10)
    for i in range(2):
        r = p.moved(0.315 + 0.168 * i, 0.053, 1.344)
        r.lathe([(-0.004, 0.063), (0.065, 0.066), (0.198, 0.071), (0.24, 0.065)], PEARL, n=14)
        for j in range(6):
            t = r.moved(yaw=60.0 * j)
            t.beam((0.011, 0.0, 0.21), (0.079, 0.0, 0.414 - 0.047 * (j % 2)), 0.011, p.wood, n=6)


def _magazine(u, r, phase, finish):
    """Open-spoked archive reel with a tape pack on a hub between the flanges."""
    u.drum(0.0, 0.0, -0.027, r, r, 0.03, IRON, n=28)
    u.drum(0.0, 0.0, 0.027, r * 0.865, r * 0.865, 0.107, u.wine, n=28)
    u.ring(0.0, 0.0, 0.087, r, r, r * 0.101, 0.026, finish, segments=28)
    for j in range(5):
        v = u.moved(yaw=phase + 72 * j)
        v.box(0.0, r * 0.58, 0.088, r * 0.254, r * 0.746, 0.018, finish, cut=r * 0.055)
    u.drum(0.0, 0.0, 0.081, 0.052, 0.052, 0.054, finish, n=14)
    u.drum(0.0, 0.0, 0.111, 0.034, 0.034, 0.019, IRON, n=12)
    u.drum(0.0, 0.0, 0.126, 0.017, 0.017, 0.029, ALLOY, n=6)


def _page(p, side):
    # Each signature bows on its transverse axis. Both halves originate in
    # the gutter and share the bookstand's incline.
    t = p.moved(side=side)
    for dz, col, thick in ((0.0, p.wine, 0.022), (0.016, p.linen, 0.049), (0.061, PEARL, 0.006)):
        rings = []
        for i in range(11):
            a = i / 10.0
            z = dz + 0.029 * sin(a * 3.14) + 0.012 * a
            x = 0.271 * a
            rings.append(
                [
                    (x, y, z + h)
                    for y, h in ((-0.142, 0.0), (0.142, 0.0), (0.142, thick), (-0.142, thick))
                ]
            )
        t.loft(rings, col)
    for i in (-1.0, 1.0):
        t.box(0.247, i * 0.129, 0.017, 0.051, 0.042, 0.031, COPPER)

    def chart(x, y):
        a = x / 0.271
        return x, y, 0.067 + 0.029 * sin(a * 3.14) + 0.012 * a

    # A hand-ruled polar chart follows the curvature of the paper.
    for j in range(3):
        trace = radial(
            11.0 + j * 51.0,
            337.0 + j * 19.0,
            0.045 + 0.022 * j,
            21,
            centre=(0.128, side * 0.008),
            ry=0.087 - 0.009 * j,
        )
        t.cable([chart(x, y) for x, y, _ in trace], 0.0037, BRASS if j == 0 else p.indigo, n=4)
    for x, y in ((0.057, 0.04), (0.094, -0.057), (0.181, -0.037), (0.213, 0.026)):
        t.drum(*chart(x, y), 0.008, 0.008, 0.004, p.wine, n=6)


def _archive(p):
    # Exposed film path runs from the record spool through two ceramic guides
    # and the reading head. Spindles are carried by a cast rear plate.
    a = p.elevation(-0.189, 0.018, 1.395)
    a.box(0.0, 0.046, -0.129, 0.826, 0.782, 0.257, p.wood, cut=0.067, segments=4)
    a.plate(0.769, 0.681, 0.021, IRON, 0.068)
    for x, z, r, phase, c in (
        (-0.191, 0.111, 0.185, 27.0, COPPER),
        (0.185, 0.161, 0.145, 2.0, ALLOY),
    ):
        _magazine(a.moved(x, z, 0.032), r, phase, c)
    a.cable(
        [
            (-0.345, 0.12, 0.077),
            (-0.16, -0.229, 0.077),
            (-0.129, -0.249, 0.077),
            (0.174, -0.249, 0.077),
            (0.199, -0.217, 0.077),
            (0.312, 0.157, 0.077),
        ],
        0.014,
        p.wine,
        n=6,
    )
    for x in (-0.129, 0.166):
        a.drum(x, -0.198, 0.058, 0.047, 0.047, 0.091, ALLOY, n=14)
        a.drum(x, -0.198, 0.104, 0.022, 0.022, 0.026, BRASS, n=10)
    a.box(0.016, -0.216, 0.071, 0.124, 0.123, 0.137, DARK, cut=0.017)
    a.box(0.016, -0.213, 0.142, 0.087, 0.014, 0.013, HONEY)
    # Opaque viewing hood with a circular map and two marking wheels.
    v = p.elevation(-0.196, 0.073, 0.802).pitched(-11.0)
    v.box(0.0, 0.0, -0.039, 0.781, 0.52, 0.317, p.wood, cut=0.048, segments=3)
    v.moved(z=0.117).plate(0.743, 0.446, 0.023, BRASS, 0.053)
    v.moved(-0.074, 0.0, 0.139).plate(0.517, 0.351, 0.015, DARK, 0.047)
    lens = v.moved(-0.091, 0.0, 0.151)
    for r in (0.068, 0.127):
        lens.ring(0.0, 0.0, 0.006, r, r, 0.006, 0.009, COPPER, segments=24)
    for i in range(13):
        q = lens.moved(yaw=27 * i + 21.0)
        q.drum(0.097 + 0.044 * sin(i * 3.371), 0.0, 0.006, 0.007, 0.007, 0.009, HONEY, n=8)
    lens.cable(
        [
            (-0.164, -0.088, 0.011),
            (-0.067, -0.038, 0.011),
            (0.037, 0.092, 0.011),
            (0.129, 0.052, 0.011),
        ],
        0.008,
        HONEY,
        n=6,
    )
    for j in (-1.0, 1.0):
        q = v.moved(0.271, 0.091 * j, 0.128)
        q.drum(0.0, 0.0, 0.042, 0.058, 0.058, 0.076, SPAR, n=16)
        q.drum(0.0, 0.0, 0.071, 0.042, 0.042, 0.036, COPPER, n=16)
        q.moved(yaw=34.0 * j).box(0.0, 0.021, 0.092, 0.009, 0.036, 0.009, INK)
    p.box(-0.196, 0.046, 0.133, 0.746, 0.376, 0.274, DARK, cut=0.058, segments=3)
    p.box(-0.196, -0.153, 0.133, 0.568, 0.034, 0.104, p.wood)
    p.box(-0.196, -0.172, 0.133, 0.476, 0.019, 0.017, INK)
    lectern = p.moved(-0.19, -0.034, 0.292).pitched(19.0)
    lectern.box(0.0, 0.0, -0.037, 0.668, 0.335, 0.074, BRASS, cut=0.036, segments=3)
    for side in (-1, 1):
        _page(lectern, side)
        lectern.box(side * 0.185, -0.157, 0.021, 0.117, 0.037, 0.082, p.wood, cut=0.012)
    lectern.cable(
        [
            (0.0, 0.136, 0.069),
            (0.0, -0.117, 0.069),
            (0.0, -0.163, 0.058),
            (0.0, -0.193, -0.035),
            (0.006, -0.231, -0.112),
        ],
        0.011,
        p.red,
        n=6,
    )
    # Oblong document carriers in narrow bays, each with a leather back and
    # twin foil bands. The top journals lean against one end stop.
    for j, z in enumerate((0.0, 0.468, 0.954, 1.446)):
        if j:
            _shelf(p, 0.419, z, 0.388, p.timber, 0.361)
        for k in range(4):
            height = 0.282 + 0.055 * sin(j * 7 + k * 9)
            b = p.elevation(0.273 + 0.083 * k, -0.073, z).moved(yaw=-4.0 if j == 3 else 0.0)
            colour = (p.wine, BLUE, p.hide, p.fabric, p.wood)[(k + 2 * j) % 5]
            b.box(0.0, height * 0.5, -0.123, 0.074, height, 0.257, p.linen)
            b.box(
                0.0,
                height * 0.5,
                0.007,
                0.078,
                height + 0.011,
                0.036,
                colour,
                cut=0.022,
                segments=2,
            )
            for f in (0.073, 0.839, 0.914):
                b.box(0.0, height * f, 0.022, 0.076, 0.011, 0.012, COPPER)
    p.box(0.596, 0.113, 1.612, 0.026, 0.291, 0.355, COPPER)


def _shell(p, sections, col, power=0.81, n=16):
    p.loft([oval(0.0, y, z, w, d, n, power=power) for z, y, w, d in sections], col)


def _visor(h):
    _shell(
        h,
        [
            (-0.015, 0.0, 0.105, 0.122),
            (0.039, 0.0, 0.145, 0.151),
            (0.149, 0.0, 0.164, 0.171),
            (0.228, 0.0, 0.151, 0.156),
            (0.272, 0.0, 0.119, 0.133),
            (0.309, 0.0, 0.071, 0.079),
            (0.317, 0.0, 0.033, 0.041),
        ],
        PEARL,
        0.93,
        24,
    )
    f = h.elevation(0.0, 0.0, 0.153)
    _shell(
        f,
        [(0.022, 0.0, 0.153, 0.109), (0.108, 0.006, 0.153, 0.12), (0.163, 0.004, 0.139, 0.098)],
        INK,
        0.733,
        24,
    )
    _shell(f, [(0.146, 0.006, 0.142, 0.106), (0.178, 0.004, 0.12, 0.089)], COPPER, 0.75, 24)
    _shell(
        f,
        [(0.153, 0.005, 0.14, 0.097), (0.194, 0.008, 0.103, 0.076), (0.21, 0.012, 0.064, 0.057)],
        BLUE,
        0.737,
        24,
    )
    h.drum(0.0, 0.0, 0.019, 0.134, 0.143, 0.033, SLATE, 20)
    for sign in (-1, 1):
        u = h.moved(side=sign)
        e = u.section(0.148, 0.0, 0.126)
        e.drum(0.0, 0.0, 0.002, 0.063, 0.063, 0.043, INK, 16)
        e.drum(0.0, 0.0, 0.029, 0.048, 0.048, 0.024, ALLOY, 12)
        u.beam((0.109, -0.084, 0.024), (0.109, -0.144, 0.083), 0.053, PEARL, n=8)
        u.drum(0.066, -0.117, 0.037, 0.018, 0.018, 0.063, IRON, n=8)
    h.box(-0.113, 0.002, 0.27, 0.058, 0.151, 0.041, PAINT, cut=0.016)
    h.box(-0.113, -0.074, 0.27, 0.031, 0.014, 0.014, WHITE)


def _sleeve(s, accent, bend):
    # Shoulder yoke, flexible elbow gaiter and quick-release wrist seals.
    a = (0.237, 0.011, 1.191)
    b = (0.304, 0.035, 0.87)
    c = (0.341, bend, 0.602)
    u = s.along(a, b)
    u.lathe(
        [
            (-0.07, 0.067),
            (-0.022, 0.103),
            (0.069, 0.103),
            (0.123, 0.087),
            (0.202, 0.081),
            (0.311, 0.071),
            (0.359, 0.061),
        ],
        BLUE,
        n=16,
    )
    u.lathe(
        [(-0.084, 0.069), (-0.065, 0.093), (-0.018, 0.115), (0.076, 0.11), (0.087, 0.103)], PEARL
    )
    u.drum(0.0, 0.0, 0.096, 0.104, 0.104, 0.038, accent)
    for j in range(4):
        u.drum(0.0, 0.0, 0.174 + j * 0.033, 0.089 - 0.002 * j, 0.089 - 0.002 * j, 0.02, DARK, 12)
    v = s.along(b, c)
    v.lathe(
        [
            (-0.04, 0.061),
            (0.019, 0.082),
            (0.056, 0.084),
            (0.193, 0.066),
            (0.258, 0.061),
            (0.285, 0.057),
        ],
        PEARL,
    )
    v.drum(0.0, 0.0, 0.262, 0.067, 0.067, 0.061, SLATE)
    v.drum(0.0, 0.0, 0.296, 0.065, 0.065, 0.014, accent)
    v.drum(0.0, 0.0, 0.308, 0.056, 0.056, 0.021, IRON)
    v.ring(0.0, 0.0, 0.32, 0.067, 0.067, 0.017, 0.029, ALLOY, segments=16)


def _pressure(p):
    # The jacket hangs on a filling rig. A pair of primary ports seats against
    # the service rail and the pressure hose returns to the tank on the right.
    t = p.moved(-0.16, 0.022)
    t.box(0.0, 0.174, 1.073, 0.342, 0.161, 1.133, SLATE, cut=0.035, segments=3)
    t.box(0.0, 0.151, 1.232, 0.558, 0.198, 0.134, DARK, cut=0.039, segments=3)
    _shell(
        t,
        [
            (0.599, 0.012, 0.174, 0.102),
            (0.681, 0.009, 0.198, 0.141),
            (0.806, 0.0, 0.177, 0.129),
            (1.0, -0.006, 0.203, 0.134),
            (1.183, 0.0, 0.236, 0.145),
            (1.269, 0.009, 0.196, 0.13),
            (1.31, 0.0, 0.116, 0.103),
        ],
        BLUE,
    )
    for sign, accent, bend in ((-1, PAINT, -0.027), (1, p.red, -0.142)):
        _sleeve(t.moved(side=sign), accent, bend)
    for j in range(4):
        t.drum(
            0.0, 0.0, 0.774 + 0.053 * j, 0.198 + 0.003 * j, 0.141 + j * 0.005, 0.037, SLATE, n=16
        )
    # Flared chest carapace with two pressure unions and a charge indicator.
    _shell(
        t,
        [
            (0.931, -0.006, 0.174, 0.141),
            (0.994, -0.019, 0.202, 0.153),
            (1.151, -0.017, 0.222, 0.153),
            (1.223, -0.009, 0.207, 0.146),
            (1.289, 0.0, 0.137, 0.123),
        ],
        PEARL,
    )
    c = t.elevation(0.0, -0.161, 1.098)
    c.plate(0.251, 0.187, 0.024, SPAR, 0.051)
    c.moved(z=0.022).plate(0.221, 0.163, 0.02, ALLOY, 0.041)
    for i in (-1, 1):
        c.drum(0.069 * i, -0.017, 0.052, 0.042, 0.042, 0.039, IRON, n=10)
        c.drum(0.069 * i, -0.017, 0.076, 0.029, 0.029, 0.024, PAINT if i > 0 else BLUE, n=10)
    c.box(0.0, 0.045, 0.044, 0.122, 0.024, 0.011, INK)
    for i in range(4):
        c.box(-0.041 + i * 0.022, 0.045, 0.05, 0.014, 0.01, 0.006, ICE)
    t.drum(0.0, 0.0, 1.291, 0.149, 0.143, 0.042, IRON, n=24)
    t.drum(0.0, 0.0, 1.317, 0.149, 0.142, 0.03, COPPER, n=24)
    _visor(t.moved(z=1.341, yaw=-21.0))
    # Secondary cylinder and stop valves at right, above the filter case.
    bottle = p.moved(0.414, 0.054)
    _shelf(p, 0.414, 0.558, 0.335, ALLOY, 0.362)
    bottle.lathe(
        [
            (0.552, 0.097),
            (0.616, 0.12),
            (1.236, 0.12),
            (1.317, 0.094),
            (1.35, 0.044),
            (1.401, 0.044),
        ],
        PAINT,
        n=20,
    )
    for z in (0.687, 1.15):
        bottle.drum(0.0, 0.0, z, 0.13, 0.13, 0.068, SLATE, n=20)
        bottle.box(0.0, 0.116, z, 0.183, 0.167, 0.063, IRON)
    bottle.drum(0.0, 0.0, 1.403, 0.069, 0.069, 0.093, IRON, n=12)
    bottle.drum(0.0, 0.0, 1.473, 0.047, 0.047, 0.083, ALLOY, n=8)
    _dial(bottle.elevation(0.0, -0.024, 1.521), 0.089, ALLOY, -55, ICE)
    p.cable(
        cubic(
            (0.412, 0.043, 1.398),
            (0.668, 0.027, 1.408),
            (0.526, -0.036, 1.709),
            (0.344, -0.079, 1.716),
            11,
        )
        + cubic(
            (0.344, -0.079, 1.716),
            (0.187, -0.119, 1.722),
            (0.094, -0.117, 1.526),
            (0.089, -0.05, 1.219),
            10,
        )[1:],
        0.038,
        DARK,
        n=8,
    )
    bottle.drum(0.0, 0.0, 0.909, 0.124, 0.124, 0.069, ALLOY, n=20)
    tap = bottle.elevation(0.0, -0.109, 0.909)
    tap.drum(0.0, 0.0, 0.021, 0.053, 0.053, 0.049, DARK, n=12)
    tap.drum(0.0, 0.0, 0.06, 0.037, 0.037, 0.063, ALLOY, n=8)
    t.cable(
        cubic(
            (0.069, -0.232, 1.08),
            (0.112, -0.261, 0.617),
            (0.437, -0.274, 0.703),
            (0.574, -0.16, 0.909),
            16,
        ),
        0.028,
        BRASS,
        n=8,
    )
    t.drum(0.0, 0.0, 0.688, 0.209, 0.158, 0.093, DARK, n=20)
    t.box(0.0, -0.156, 0.687, 0.149, 0.036, 0.079, ALLOY, cut=0.009)
    t.box(0.0, -0.179, 0.687, 0.1, 0.014, 0.049, IRON, cut=0.005)
    for sign in (-1, 1):
        r = t.moved(side=sign)
        r.cable(
            cubic(
                (0.139, -0.076, 0.714),
                (0.182, -0.11, 0.905),
                (0.195, -0.115, 1.2),
                (0.155, -0.061, 1.26),
            ),
            0.037,
            SPAR,
        )
        b = r.elevation(0.134, -0.113, 0.694)
        b.plate(0.102, 0.15, 0.069, DARK, 0.023)
        b.moved(z=0.068).plate(0.086, 0.119, 0.017, SLATE, 0.016)
        b.box(0.0, 0.034, 0.085, 0.042, 0.021, 0.009, PAINT)
        u = r.elevation(0.243, -0.092, 1.171)
        u.plate(0.09, 0.066, 0.017, SPAR, 0.015)
        u.drum(0.0, 0.0, 0.023, 0.019, 0.019, 0.027, ALLOY, n=8)
    x = t.elevation(-0.324, -0.058, 0.733).moved(yaw=-8.0)
    x.plate(0.132, 0.146, 0.03, SLATE, 0.022)
    x.moved(z=0.027).plate(0.114, 0.119, 0.021, IRON, 0.027)
    for i in (0, 1, 2):
        x.box(
            0.0, -0.029 + i * 0.029, 0.048, 0.059 + i * 0.009, 0.013, 0.008, ICE if i == 2 else BLUE
        )
    # Neither boot is joined to a leg. They stand on the charging tray.
    for i in (-1, 1):
        q = t.moved(0.153 * i, -0.04, 0.0, yaw=13.0 + i * 11.0)
        q.box(0.0, 0.0, 0.034, 0.218, 0.381, 0.077, DARK, cut=0.061, segments=4)
        _shell(
            q,
            [
                (0.058, 0.0, 0.108, 0.182),
                (0.125, 0.0, 0.103, 0.18),
                (0.176, 0.028, 0.092, 0.137),
                (0.211, 0.066, 0.088, 0.098),
                (0.331, 0.066, 0.091, 0.091),
                (0.397, 0.066, 0.084, 0.089),
            ],
            PEARL,
        )
        q.box(0.0, -0.124, 0.091, 0.21, 0.131, 0.068, SLATE, cut=0.055, segments=3)
        q.box(0.0, -0.171, 0.093, 0.106, 0.041, 0.023, PAINT, cut=0.016)
        q.drum(0.0, 0.066, 0.355, 0.102, 0.107, 0.035, BLUE)
        q.drum(0.0, 0.066, 0.393, 0.103, 0.101, 0.04, DARK)
        q.ring(0.0, 0.066, 0.413, 0.099, 0.099, 0.019, 0.036, ALLOY, segments=16)
        for j in range(3):
            q.box(0.0, -0.031, 0.216 + 0.041 * j, 0.139, 0.053, 0.021, SLATE, cut=0.016)
    _freight(p.moved(0.418, 0.024), 0.351, 0.327, 0.388, BLUE, ALLOY)


_STATIONS = {
    ISSUE: _pressure,
    FOLIO: _archive,
    KITCHEN: _kitchen,
    STORE: _outfit,
    GROW: _greenhouse,
    GAUGE: _optics,
    TEA: _tea,
    REPAIR: _drive,
}


def casework(m, t):
    p = _bench(m, t)
    _STATIONS[t](p)
    m.solid(0.0, -0.283, 1.298, 1.436, 0.604, 2.596)
