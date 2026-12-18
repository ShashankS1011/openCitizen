"""Recessed street portals. The Canopy and the metalwork stay inside the lot."""

from math import sin, pi
from ..nightlane.metal import cubic, radial
from .plan import PITCH
from .metal import button, course, pad, spot, PINK, ICE


def mouth(p, w, z, r, d, slot):
    # Rolled open horseshoe. The middle is empty to full walking clearance.
    points = [(-w, 0.0, 0.118), (-w, 0.0, z - r)]
    points += [(x, 0.0, h) for x, h, _ in radial(180.0, 90.0, r, 7, centre=(-w + r, z - r))[1:]]
    points += [(x, 0.0, h) for x, h, _ in radial(90.0, 0.0, r, 7, centre=(w - r, z - r))]
    points.append((w, 0.0, 0.117))
    p.cable(points, d, slot, 10)


def gateway(p, w, d, tint, secondary):
    # w is the distance from the centreline to the precast opening.
    # Both edges of the seal return through the reveal into the venue.
    for i in (-1.0, 1.0):
        f = p.moved((w - 0.014) * i, d * 0.5)
        f.box(0.0, 0.0, 1.937, 0.254, d, 3.871, p.cobalt, cut=0.046)
        f.box(-0.064 * i, 0.0, 0.469, 0.241, d + 0.012, 0.935, p.graphite, cut=0.051)
        f.solid(-0.057 * i, 0.0, 1.876, 0.236, d, 3.751)
        for z in (0.41, 2.411, 3.34):
            f.box(-0.102 * i, 0.0, z, 0.138, d + 0.036, 0.196, p.bronze, cut=0.037)
        f.box(-0.139 * i, 0.0, 1.678, 0.041, 0.187, 1.264, p.tire)
        f.box(-0.151 * i, 0.0, 1.39, 0.027, 0.138, 0.601, tint)
        f.box(-0.186 * i, -d * 0.252, 1.111, 0.116, 0.204, 0.377, p.graphite, cut=0.041)
        f.box(-0.23 * i, -d * 0.269, 1.181, 0.062, 0.149, 0.096, p.jade)
    p.box(0.0, d * 0.5, 3.768, w * 2.0 + 0.131, d, 0.477, p.tire, True, cut=0.061)
    p.box(0.0, d * 0.5, 3.563, w * 2.0 - 0.214, d + 0.034, 0.139, p.slate, cut=0.046)
    for a in (0.117, d - 0.106):
        mouth(p.moved(y=a), w - 0.12, 3.516, 0.429, 0.154, p.graphite)
        mouth(p.moved(y=a * 0.981), w - 0.194, 3.44, 0.397, 0.051, tint)
    p.box(0.0, d * 0.5, 3.487, 1.361, 0.316, 0.17, p.bronze, cut=0.044)
    p.box(0.0, d * 0.5, 3.391, 1.127, 0.214, 0.047, secondary, cut=0.049)
    spot(p, "gate", (0.0, d * 0.5, 3.312), (0.957, 0.163), 1602, 5.3, PINK if tint == p.rose else ICE)


def jamb(p, w, tint):
    """A heavy flared socket and lamp either side of a public room."""
    for sign in (-1.0, 1.0):
        f = p.moved(w * sign)
        f.box(0.0, 0.0, 2.216, 0.723, 0.434, 4.422, p.slate, cut=0.094, segments=2)
        f.box(0.0, 0.0, 0.455, 0.873, 0.633, 0.894, p.graphite, cut=0.119)
        f.box(0.0, 0.0, 3.968, 0.966, 0.611, 0.926, p.graphite, cut=0.116)
        f.box(0.0, -0.191, 2.217, 0.483, 0.211, 2.849, p.tire, cut=0.081)
        f.box(0.131 * sign, -0.278, 2.252, 0.057, 0.076, 2.824, p.brass)
        f.box(-0.113 * sign, -0.281, 2.223, 0.139, 0.109, 2.733, tint, cut=0.039)
        f.box(0.0, -0.049, 1.297, 0.728, 0.576, 0.537, p.cobalt, cut=0.083)
        a = f.elevation(0.0, -0.328, 1.314)
        a.drum(0.0, 0.0, 0.017, 0.16, 0.16, 0.057, p.steel, 12)
        a.drum(0.0, 0.0, 0.044, 0.121, 0.121, 0.041, p.tire, 13)
        a.ring(0.0, 0.0, 0.066, 0.091, 0.091, 0.029, 0.026, p.jade, 12)
        for z in (0.367, 3.93):
            f.box(0.0, -0.307, z, 0.381, 0.071, 0.061, p.bronze)
        f.solid(0.0, 0.0, 2.221, 0.677, 0.494, 4.442)


def front(m):
    gateway(m.moved(y=0.277), 2.233, 1.112, m.rose, m.honey)
    jamb(m.moved(y=0.484), 2.636, m.rose)
    # The split-shell deck curves around the top of the door. The outside
    # nose turns back before it reaches the adjacent pedestrian lane.
    for i, (h, w, d, slot) in enumerate(
        (
            (3.917, 6.536, 0.821, m.graphite),
            (4.125, 7.374, 0.678, m.bronze),
            (4.293, 7.489, 0.686, m.cobalt),
            (4.512, 5.276, 0.51, m.graphite),
        )
    ):
        p = m.moved(0.0, 0.842 - d * 0.5, h)
        pad(p, w, d, 0.229, slot, 0.223, 0.048)
        if i < 3:
            p.box(0.0, -0.472 * d, 0.117, w - 0.573, 0.061, 0.055, m.rose if i == 0 else m.brass, cut=0.027)
    for sign in (-1.0, 1.0):
        for j in range(7):
            x = sign * (3.287 + j * 0.537)
            p = m.moved(x, 0.537, 3.911)
            p.box(0.0, 0.0, 0.0, 0.153, 0.557, 0.62 + 0.397 * j, p.graphite, cut=0.028)
            p.box(0.0, -0.263, 0.0, 0.069, 0.091, 0.346 + 0.351 * j, m.brass)
            p.box(0.0, -0.31, 0.036, 0.042, 0.048, 0.281 + 0.293 * j, m.arc)
        # Diagonal actuators collect at one heavily riveted shoe.
        m.beam((sign * 3.159, 0.217, 4.278), (sign * 5.512, 0.552, 6.951), 0.129, m.steel, n=9)
        m.beam((sign * 2.533, 0.353, 4.216), (sign * 4.18, 0.704, 6.241), 0.081, m.bronze, n=8)
    # Sound shutters and a continuous low sill. Behind each moving-looking
    # edge the inner acoustic skin is a solid party wall.
    for sign in (-1.0, 1.0):
        p = m.moved(x=sign * 7.318)
        p.box(0.0, 0.66, 0.468, 8.889, 0.516, 0.936, m.slate, cut=0.063)
        p.box(0.0, 0.469, 0.297, 8.937, 0.389, 0.323, m.graphite, cut=0.047)
        p.box(0.0, 0.437, 1.252, 8.634, 0.261, 0.571, m.graphite, cut=0.057)
        p.box(0.0, 0.307, 1.388, 8.592, 0.097, 0.076, m.bronze, cut=0.028)
        p.box(0.0, 0.44, 9.564, 8.921, 0.749, 0.821, m.graphite, cut=0.083)
        p.box(0.0, 0.135, 9.473, 8.737, 0.156, 0.227, m.bronze, cut=0.06)
        p.solid(0.0, 0.611, 0.671, 8.712, 0.437, 1.332)
        for j in range(7):
            q = m.moved(x=sign * (3.988 + j * 1.10), y=0.662)
            q.box(0.0, 0.0, 5.246, 1.047, 0.311, 7.838, m.cobalt if j < 4 else m.graphite, cut=0.074)
            q.box(0.0, -0.149, 5.379, 0.787, 0.121, 7.211, m.tire, cut=0.051)
            for i in (-1.0, 1.0):
                x = i * 0.456
                q.box(x, -0.141, 5.309, 0.067, 0.128, 7.571, m.bronze, cut=0.028)
            for z in (1.994, 8.617):
                q.box(0.0, -0.247, z, 0.762, 0.207, 0.447, m.slate, cut=0.043)
                for i in (-1.0, 1.0):
                    button(q.elevation(i * 0.239, -0.354, z), 0.079, m.steel)
            # Blades vary in length with the acoustic shell above them.
            h = 2.977 + 0.414 * j + 0.291 * sin(j * 0.911 + sign)
            for k in range(3):
                a = q.moved(x=0.209 * (k - 1), y=-0.224)
                a.box(0.0, 0.0, 2.156 + h * 0.46, 0.157, 0.191, h - 0.148 * k, m.slate, cut=0.039)
                a.box(
                    0.0,
                    -0.083,
                    2.14 + h * 0.47,
                    0.062,
                    0.074,
                    h - 0.369 - 0.121 * k,
                    m.rose if k == 0 and j > 2 else m.bronze,
                )
        a = m.moved(x=sign * 11.258, y=0.477)
        a.box(0.0, 0.0, 5.008, 0.863, 0.754, 10.016, m.graphite, cut=0.073)
        for z in (0.73, 4.652, 8.725):
            a.box(0.0, 0.0, z, 0.937, 0.846, 0.649, m.bronze, cut=0.103)
            a.box(0.0, -0.413, z, 0.604, 0.056, 0.089, m.honey)
        a.solid(0.0, 0.0, 5.0, 0.821, 0.592, 10.0)
    # A raised metal ribbon splits into a large interrupted ellipse and
    # curls across the shutters. It is seen edge-on at the stair lips.
    orb = m.elevation(-0.47, 0.768, 6.816)
    orb.drum(0.0, 0.0, 0.021, 2.673, 2.673, 0.219, m.graphite, 40)
    orb.drum(0.0, 0.0, 0.162, 2.296, 2.296, 0.203, m.cobalt, 42)
    for r, start, end, d, w, mat in (
        (2.534, -35.0, 187.0, 0.116, 0.144, m.bronze),
        (2.477, 148.0, 309.0, 0.304, 0.078, m.rose),
        (2.203, 59.0, 359.0, 0.181, 0.18, m.tire),
        (2.211, -69.0, 178.0, 0.36, 0.061, m.arc),
        (1.862, 11.0, 359.0, 0.273, 0.142, m.bronze),
        (1.949, 24.0, 201.0, 0.371, 0.079, m.honey),
        (1.489, 57.0, 349.0, 0.336, 0.064, m.brass),
    ):
        course(orb, r, r + w, d, 0.124, start, end, 40, mat, 0.017)
    for k in range(3):
        q = orb.moved(yaw=120.0 * k + 19.0)
        path = cubic(
            (0.0, 0.0, 0.528), (0.796, 0.013, 0.551), (2.354, 1.131, 0.486), (-0.53, 1.603, 0.21), 17
        )
        q.cable(path, lambda t: 0.122 + 0.277 * sin(t * pi), m.cobalt, 10)
        q.cable(
            [(x, y, z + 0.064 + 0.14 * sin(pi * i / 17.0)) for i, (x, y, z) in enumerate(path)],
            0.059,
            m.rose if k else m.arc,
            8,
        )
        q.drum(1.236, 0.0, 0.281, 0.147, 0.147, 0.294, m.bronze, 10)
    orb.drum(0.0, 0.0, 0.362, 0.471, 0.471, 0.469, m.graphite, 20)
    orb.drum(0.0, 0.0, 0.551, 0.317, 0.317, 0.197, m.brass, 19)
    orb.drum(0.0, 0.0, 0.647, 0.241, 0.241, 0.069, m.honey, 18)
    for side in (-1.0, 1.0):
        f = m.moved(side=side)
        for i in range(4):
            path = cubic(
                (1.29, 0.254, 8.611 - 0.158 * i),
                (4.187, 0.087, 10.726 - 0.658 * i),
                (6.174, 0.219, 4.65 + 0.247 * i),
                (10.955, 0.201, 6.843 + 0.409 * i + 0.404 * side),
                22,
            )
            f.cable(path, 0.12 if not i else 0.088, m.bronze if i % 2 else m.tire, 8)
            f.cable([(x, y - 0.043, z - 0.016) for x, y, z in path], 0.047, m.rose if i % 2 else m.arc, 6)
            p = f.moved(10.864, 0.421, path[-1][2])
            p.box(0.0, 0.0, 0.0, 0.316, 0.587, 0.197, m.steel, cut=0.043)


def outside(p, w, upper):
    """Fins in the side door recess and the shallow rear acoustic reveal."""
    slot = p.rose if upper else p.arc
    for sign in (-1.0, 1.0):
        q = p.moved(x=sign * (w + 0.689), side=sign)
        q.box(0.0, 0.142, 2.04, 1.296, 0.159, 4.056, p.graphite, cut=0.039)
        q.box(0.0, 0.097, 2.08, 1.179, 0.111, 3.903, p.cobalt, cut=0.038)
        for i in range(5):
            x = (i - 2) * 0.19
            h = 3.21 - 0.113 * i
            q.box(x, 0.073, 0.459 + h * 0.5, 0.149, 0.107, h, p.graphite, cut=0.036)
            lamp = slot if i in (0, 3) else p.bronze
            if i < 4:
                q.box(x, 0.029, 0.90, 0.064, 0.039, 0.317, lamp)
                q.box(x, 0.029, 2.006 + (h - 1.61) * 0.5, 0.064, 0.039, h - 1.61, lamp)
            else:
                q.box(x, 0.029, 0.623 + h * 0.5, 0.064, 0.039, h - 0.347, lamp)
        for z in (0.336, 3.798):
            q.box(0.0, 0.079, z, 1.231, 0.122, 0.241, p.slate, cut=0.033)
            for x in (-0.468, 0.469):
                q.box(x, 0.026, z, 0.109, 0.033, 0.148, p.brass, cut=0.011)
        f = q.elevation(-0.197, 0.066, 1.538)
        f.drum(0.0, 0.0, 0.0, 0.403, 0.403, 0.07, p.tire, 14)
        f.ring(0.0, 0.0, 0.032, 0.361, 0.361, 0.064, 0.027, p.bronze, 16)
        f.ring(0.0, 0.0, 0.038, 0.211, 0.211, 0.035, 0.036, slot, 14)
        f.drum(0.0, 0.0, 0.034, 0.118, 0.118, 0.034, p.steel, 10)
    if not upper:
        for i in range(7):
            q = p.moved(x=(i - 3) * 0.379)
            q.box(0.0, 0.129, 4.468, 0.183, 0.161, 0.429 + 0.23 * (3 - abs(i - 3)), p.graphite, cut=0.046)
            q.box(0.0, 0.048, 4.482, 0.062, 0.059, 0.34 + 0.199 * (3 - abs(i - 3)), p.rose)


def returns(m):
    # Shallow doors on the service elevation and the raised lane.
    p = m.moved(-8.0, 22.0, yaw=180.0)
    gateway(p.moved(y=0.039), 1.743, 0.599, m.arc, m.honey)
    jamb(p.moved(y=0.484, yaw=180.0), 2.136, m.arc)
    outside(p, 1.743, False)
    p.box(0.0, 0.167, 4.118, 5.225, 0.279, 0.421, p.slate, cut=0.071)
    p.box(0.0, 0.043, 4.07, 4.859, 0.041, 0.093, p.arc)
    # Upper entrance. Keep all of the visible edge metal inside X=12.
    q = m.moved(12.0, 10.0, PITCH, yaw=90.0)
    gateway(q.moved(y=0.048), 1.92, 0.672, m.arc, m.honey)
    jamb(q.moved(y=0.693, yaw=180.0), 2.337, m.rose)
    outside(q, 1.92, True)
    q.box(0.0, 0.374, 3.838, 4.881, 0.673, 0.371, m.cobalt, cut=0.107)
    q.box(0.0, 0.042, 3.776, 3.559, 0.047, 0.124, m.rose)
    # Internal lining around the front opening.
    f = m.moved(0.0, 1.136, yaw=180.0)
    for i in (-1.0, 1.0):
        f.box(2.346 * i, -0.094, 2.219, 0.617, 0.314, 4.382, m.tire, cut=0.084)
        f.box(2.331 * i, -0.264, 2.372, 0.244, 0.091, 3.881, m.bronze, cut=0.038)
        f.box(2.33 * i, -0.316, 2.138, 0.054, 0.038, 2.852, m.rose)
    f.box(0.0, -0.046, 4.194, 6.433, 0.391, 0.521, m.slate, cut=0.098)
    f.box(0.0, -0.241, 4.132, 6.092, 0.116, 0.073, m.bronze)


def build(m):
    front(m)
    returns(m)
