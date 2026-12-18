"""Street sections for the smaller craftsmen's lanes.

One face of a shaft points at the wind. Only the upper knee reaches out over
the pedestrian route. The shoe and post are separately collidable so a walker
can round the corner closely without walking through the plinth.
"""

from __future__ import annotations
from .fabric import bend, pair


def shoe(p, base=0.654):
    p.box(0.0, 0.0, 0.317, base, base, 0.591, p.graphite, True, 0.106)
    p.box(0.0, 0.0, 0.124, base + 0.063, base + 0.073, 0.169, p.armour, False, 0.126)
    p.box(0.0, 0.0, 2.766, 0.452, 0.409, 4.377, -1, True, 0.059)
    p.box(0.0, 0.0, 4.812, 0.682, 0.679, 0.389, p.steel, False, 0.144)


def anvil(p, outer):
    """Exposed jaws and twin columns of the industrial work court."""
    shoe(p)
    p.box(0.0, 0.0, 2.506, 0.448, 0.46, 4.397, p.armour, cut=0.085)
    for q in pair(p):
        q.box(0.193, 0.0, 2.283, 0.089, 0.57, 3.841, p.steel)
        q.box(0.259, 0.0, 2.871, 0.103, 0.229, 3.253, p.graphite, cut=0.033)
        q.box(0.115, -0.231, 1.91, 0.091, 0.094, 2.513, p.orange)
    for z in (0.537, 0.708, 3.27, 3.47, 4.444):
        p.box(0.0, 0.0, z, 0.68, 0.698, 0.146, p.armour, cut=0.081)
        p.box(0.0, -0.276, z + 0.061, 0.393, 0.128, 0.121, p.steel)
    p.box(0.0, -0.23, 2.914, 0.127, 0.121, 0.5, p.black)
    p.box(0.0, -0.291, 2.914, 0.055, 0.036, 0.39, p.cyan)
    p.beam((0.0, 0.163, 3.457), (1.238, 0.229, 4.89), 0.343, p.graphite, 0.42)
    p.beam((0.046, -0.047, 3.479), (1.301, -0.007, 4.917), 0.118, p.steel, 0.122)
    p.beam((0.0, 0.037, 3.199), (0.113, 1.561, 4.811), 0.179, p.armour)
    p.box(1.224, 0.146, 4.79, 0.678, 0.651, 0.283, p.armour, cut=0.069)
    if outer:
        p.box(0.274, -0.169, 1.479, 0.121, 0.234, 0.618, p.orange)
        p.box(0.282, -0.277, 1.567, 0.087, 0.099, 0.13, p.brass)


def maritime(p):
    """Split brass stirrup and rolled gutters of a quay-side house."""
    shoe(p, 0.616)
    p.taper(
        0.0,
        0.0,
        0.473,
        0.646,
        0.662,
        0.228,
        [(0.0, 0.039), (0.312, 0.071), (0.581, 0.099), (2.241, 0.12), (3.131, 0.084), (4.327, 0.013)],
        p.stone,
        n=2,
    )
    p.box(0.0, 0.0, 0.525, 0.647, 0.677, 0.133, p.brass, cut=0.19)
    p.box(0.0, 0.0, 1.13, 0.492, 0.536, 0.221, p.timber, cut=0.141)
    for q in pair(p):
        q.beam((0.116, -0.132, 0.817), (0.116, -0.145, 3.988), 0.077, p.brass, n=8)
    p.box(0.0, 0.0, 3.656, 0.623, 0.626, 0.259, p.timber, cut=0.201)
    p.box(0.0, 0.0, 3.777, 0.647, 0.66, 0.091, p.brass, cut=0.206)
    for q in (p, p.moved(y=0.398)):
        # Parallel weathered hangers hold the rolled lip at both ends.
        bend(
            q,
            [
                (0.0, -0.16, 3.71),
                (0.433, -0.16, 3.943),
                (0.786, -0.16, 4.269),
                (1.019, -0.16, 4.629),
                (1.057, -0.16, 4.962),
            ],
            0.107,
            0.134,
            p.brass,
            along=(0.0, 1.0, 0.0),
        )
    p.beam((0.0, 0.057, 3.804), (1.112, 0.045, 4.937), 0.237, p.timber, 0.193)
    p.beam((0.043, 0.121, 3.721), (0.106, 1.727, 4.952), 0.104, p.timber)
    p.box(0.0, -0.279, 3.637, 0.131, 0.101, 0.087, p.lit)


def loom(p, outer):
    """A nested maintenance mast. Only one outboard row carries indicators."""
    shoe(p)
    p.box(0.0, 0.0, 2.64, 0.347, 0.441, 4.269, p.graphite)
    for q in pair(p):
        q.beam((0.207, -0.194, 0.256), (0.207, -0.194, 4.683), 0.126, p.steel, n=6)
        q.box(0.199, 0.068, 2.424, 0.204, 0.283, 4.344, p.blue, cut=0.035)
        q.box(0.169, -0.106, 2.391, 0.18, 0.126, 4.284, p.steel)
    for z in (0.677, 0.834, 1.616, 3.13, 3.356, 4.386):
        p.box(0.0, 0.0, z, 0.699, 0.678, 0.097, p.armour, cut=0.093)
    p.box(0.0, -0.23, 2.253, 0.171, 0.123, 1.201, p.black)
    for j in range(5 if outer else 2):
        p.box(0.0, -0.294, 1.916 + 0.171 * j, 0.13, 0.029, 0.098, p.cyan if j == 1 else p.hull)
    p.box(0.0, -0.183, 4.104, 0.746, 0.27, 1.096, p.steel, cut=0.085)
    p.box(0.0, -0.261, 4.04, 0.516, 0.206, 0.668, p.blue, cut=0.059)
    p.box(0.0, -0.363, 4.212, 0.32, 0.044, 0.041, p.cyan)
    for z, d in ((3.287, 0.428), (3.811, 0.059)):
        p.beam((0.0, 0.0, z), (0.037, 1.298 - d, 4.937), 0.179, p.steel)
    p.beam((0.16, 0.074, 4.045), (0.741, 0.193, 4.874), 0.222, p.armour)


def shuttle(p):
    """A pearl ceramic rib sweeps back to the inner soffit."""
    shoe(p, 0.569)
    p.taper(
        0.0,
        -0.036,
        0.417,
        0.567,
        0.573,
        0.089,
        [(0.0, 0.0), (0.67, 0.075), (2.52, 0.077), (2.946, 0.037), (4.317, 0.023)],
        p.graphite,
        n=1,
    )
    for q in pair(p):
        bend(
            q,
            [
                (0.146, 0.082, 0.124),
                (0.181, 0.041, 0.892),
                (0.149, 0.062, 1.248),
                (0.147, 0.082, 2.909),
                (0.184, 0.185, 3.421),
                (0.183, 0.571, 4.252),
                (0.181, 1.432, 4.952),
            ],
            0.111,
            0.254,
            p.hull,
            along=(1.0, 0.0, 0.0),
        )
    p.box(0.0, -0.213, 2.297, 0.236, 0.174, 2.63, p.blue, cut=0.049)
    p.box(0.0, -0.304, 2.469, 0.032, 0.038, 2.137, p.white)
    p.beam((0.0, 0.0, 3.087), (1.22, 0.027, 4.935), 0.229, p.brass, 0.233)
    p.beam((0.023, 0.084, 3.363), (1.45, 0.091, 4.968), 0.144, p.hull, 0.126)
    p.box(0.0, 0.0, 3.383, 0.552, 0.63, 0.164, p.brass, cut=0.093)
    p.box(0.0, 0.0, 4.504, 0.626, 0.633, 0.39, p.hull, cut=0.108)


def passage(p, b):
    """The frame is structural and low in the ceiling, never a sign panel."""
    span = b.cross
    q = p.moved(y=-b.b + 0.519, z=4.205)
    if b.design == "cove":
        for s in (-1.0, 1.0):
            c = q.moved(x=s * (span * 0.5 + 0.076), side=-s)
            bend(
                c,
                [
                    (0.0, 0.0, -0.642),
                    (0.22, 0.0, -0.109),
                    (0.648, 0.0, 0.244),
                    (1.189, 0.0, 0.467),
                    (span * 0.5 + 0.086, 0.0, 0.603),
                ],
                0.361,
                0.211,
                p.timber,
                along=(0.0, 1.0, 0.0),
            )
            c.beam((0.062, 0.0, -0.534), (0.071, 0.0, 0.727), 0.106, p.brass)
            c.box(0.387, 0.0, 0.319, 0.102, 0.226, 0.866, p.brass)
    elif b.design == "forge":
        q.box(0.0, 0.0, 0.471, span - 0.04, 0.376, 0.499, p.armour, cut=0.062)
        q.box(0.0, -0.162, 0.312, span - 0.323, 0.116, 0.099, p.steel)
        for c in pair(q, x=span * 0.354):
            c.box(0.0, -0.171, 0.441, 0.279, 0.167, 0.568, p.orange)
            c.box(0.0, -0.264, 0.392, 0.151, 0.047, 0.093, p.cyan)
            c.beam((-0.141, 0.047, 0.434), (0.71, 0.086, -0.319), 0.217, p.steel)
    else:
        q.box(0.0, 0.0, 0.614, span - 0.037, 0.29, 0.261, p.hull)
        for s in (-1.0, 1.0):
            c = q.moved(x=s * (span * 0.5 + 0.133), side=-s)
            c.beam((0.0, 0.178, -0.606), (1.072, 0.174, 0.593), 0.182, p.brass)
            c.beam((0.0, -0.017, -0.444), (1.327, -0.017, 0.553), 0.116, p.hull)
        q.box(0.0, -0.141, 0.554, span * 0.491, 0.074, 0.04, p.cyan)


def awning(p, b):
    """Rain hoods are behind the piers. Their return drains into the facade."""
    u = b.width - 0.305
    n = round(u / 2.61)
    for j in range(n):
        q = p.moved(x=((j + 0.5) / n - 0.5) * u, y=b.wall_y - 0.941, z=4.387)
        q.beam((0.0, -0.072, -0.403), (0.0, 1.062, 0.396), 0.135, p.steel, 0.446)
        q.box(0.0, -0.017, -0.34, u / n, 0.284, 0.196, p.hull)
        q.box(0.0, -0.164, -0.317, u / n - 0.19, 0.083, 0.066, p.brass)
        q.box(0.0, 0.622, 0.177, 0.108, 0.139, 0.964, p.armour)


def hanger(p, extent, corner):
    """Split ceramic knee above a cantilevered retail bay.

    With no pier at the street edge, weight transfers back to the side wall.
    Taller façades let the inclined heel continue into the lateral valance.
    """
    wide = 0.562 if corner else 0.327
    p.box(0.0, 0.0, 3.537, wide, 0.36, 2.668, p.armour, cut=0.108)
    p.box(0.0, -0.152, 3.943, wide - 0.026, 0.326, 1.432, p.hull, cut=0.063)
    p.beam((0.0, -0.133, 2.715), (0.0, -extent + 0.073, 4.632), wide * 0.406, p.steel, 0.251)
    p.beam((0.0, -0.216, 3.734), (0.0, -extent + 0.08, 4.518), wide * 0.421, p.blue, 0.119)
    p.box(0.0, -extent + 0.037, 4.633, wide + 0.113, 0.386, 0.619, p.steel, cut=0.117)
    p.box(0.0, -extent - 0.086, 4.533, wide + 0.064, 0.319, 0.184, p.blue, cut=0.088)
    p.box(0.0, -extent - 0.228, 4.511, wide * 0.573, 0.053, 0.074, p.cyan)


def dryer_front(p, b):
    # The textile houses have no line of posts. The hangers are visible
    # between the awning ends. A reinforced girder spans the open stall.
    reach = b.porch - 0.482
    for q in pair(p, x=b.a - 0.473, y=b.wall_y):
        hanger(q, reach, True)
    if b.through:
        for q in pair(p, x=b.cross * 0.5 + 0.211, y=b.wall_y):
            hanger(q, reach, False)
    else:
        hanger(p.moved(y=b.wall_y), reach, False)
    u = b.width - 0.213
    y = -b.b + 0.482
    p.box(0.0, y, 4.812, u, 0.489, 0.403, p.graphite, cut=0.123)
    p.box(0.0, y - 0.169, 4.619, u - 0.182, 0.276, 0.194, p.blue, cut=0.09)
    for j in range(round(u / 1.322)):
        x = ((j + 0.5) / round(u / 1.322) - 0.5) * u
        p.box(x, y - 0.201, 4.782, 0.266, 0.17, 0.361, p.steel, cut=0.059)
        p.box(x, y - 0.309, 4.653, 0.117, 0.037, 0.111, p.blue)


def yoke(p, span):
    """Forked shoe. One piece carries load, the other carries the water riser."""
    distal = min(2.676, max(1.459, span * 0.713))
    q = p
    q.taper(
        0.0,
        0.0,
        0.019,
        0.783,
        0.704,
        0.207,
        [(0.0, 0.0), (0.18, 0.0), (0.348, 0.076), (0.89, 0.106)],
        p.armour,
        True,
        3,
    )
    q.box(0.0, 0.0, 0.289, 0.722, 0.678, 0.116, p.steel, cut=0.174)
    q.taper(
        0.0, 0.0, 0.719, 0.471, 0.431, 0.133, [(0.0, 0.0), (0.616, 0.071), (1.311, 0.091)], p.steel, True, 2
    )
    for a in pair(q):
        pts = [
            (0.146, 0.0, 0.462),
            (0.142, 0.0, 0.883),
            (0.318, 0.0, 1.757),
            (0.596, 0.0, 2.51),
            (0.981, 0.0, 3.287),
            (distal * 0.743, 0.0, 4.126),
            (distal, 0.0, 4.827),
        ]
        bend(
            a,
            pts,
            0.387,
            [0.316, 0.316, 0.237, 0.227, 0.219, 0.196, 0.379],
            p.hull,
            along=(0.0, 1.0, 0.0),
            solid=True,
        )
        for y, slot in ((-0.203, p.armour), (0.202, p.steel)):
            bend(a, [(x, y, z) for x, _, z in pts], 0.085, 0.097, slot, along=(0.0, 1.0, 0.0))
        a.box(distal, 0.0, 4.833, 0.717, 0.573, 0.314, p.armour, cut=0.151)
        a.box(distal, -0.151, 4.632, 0.344, 0.105, 0.246, p.hull, cut=0.04)
        a.beam((0.496, 0.137, 2.323), (0.352, 0.91, 3.619), 0.077, p.brass)
        a.beam((0.352, 0.91, 3.619), (0.384, 2.008, 4.96), 0.077, p.brass)
    q.drum(0.0, 0.0, 1.824, 0.178, 0.178, 0.311, p.armour, 12)
    q.elevation(y=-0.156, z=1.848).drum(0.0, 0.0, 0.0, 0.08, 0.08, 0.107, p.cyan, 12)


def split_front(p, b):
    # Let the crown of the fork sit well inside the cadastral boundary.
    y = -b.b + 0.441
    if b.through:
        for q in pair(p, x=b.cross * 0.5 + 0.811, y=y):
            yoke(q, 1.64)
        for q in pair(p, x=b.a - 0.666, y=b.wall_y):
            hanger(q, b.porch - 0.42, True)
    else:
        yoke(p.moved(y=y), b.a * 0.827)
        for q in pair(p, x=b.a - 0.666, y=b.wall_y):
            hanger(q, b.porch - 0.42, True)
    u = b.width - 0.183
    p.box(0.0, y, 4.857, u, 0.619, 0.288, p.armour, cut=0.113)
    p.box(0.0, y - 0.223, 4.744, u - 0.166, 0.237, 0.16, p.hull, cut=0.082)
    for q in pair(p, x=b.a * 0.71, y=y - 0.317):
        q.box(0.0, 0.0, 4.833, b.a * 0.436, 0.121, 0.047, p.cyan)
