"""Rain gear, tide gauges and domestic equipment in the two doorway alcoves."""

from math import sin
from .plan import FLOOR, PITCH, MID
from .craft import hand, button, drawer, wheel
from .textiles import hanging
from .laundry import jersey


def boots(p, j):
    for i in (-1.0, 1.0):
        f = p.moved(i * 0.126, 0.031 * sin(j + i), yaw=i * 13.0 + j * 7.0)
        f.box(0.0, -0.043, 0.036, 0.192, 0.349, 0.079, p.tire, cut=0.067, segments=2)
        f.taper(
            0.0, -0.039, 0.051, 0.202, 0.333, 0.077, [(0.0, 0.0), (0.064, 0.01), (0.111, 0.066)], p.hide, n=2
        )
        f.box(0.0, 0.036, 0.179, 0.146, 0.156, 0.241, p.wood, cut=0.046)
        f.rim(0.0, 0.036, 0.265, 0.187, 0.179, 0.044, 0.059, 0.046, p.bronze)
        f.drum(0.0, 0.037, 0.298, 0.063, 0.061, 0.029, p.tire, 7)
        for h in (0.146, 0.211):
            f.box(0.0, -0.047, h, 0.184, 0.057, 0.044, p.timber, cut=0.016)


def bag(p, skin):
    """A zippered half-open pack slung from a hook."""
    p.cable(
        [
            (-0.143, 0.0, -0.117),
            (-0.086, 0.0, 0.071),
            (0.0, 0.0, 0.081),
            (0.11, 0.0, 0.057),
            (0.133, 0.0, -0.127),
        ],
        0.031,
        p.wood,
        6,
    )
    p.taper(
        0.0,
        0.0,
        -0.627,
        0.451,
        0.284,
        0.089,
        [(0.0, 0.034), (0.071, 0.0), (0.481, 0.021), (0.597, 0.063)],
        skin,
        n=3,
    )
    g = p.elevation(0.0, -0.117, -0.431)
    g.plate(0.377, 0.284, 0.116, p.hide, 0.067)
    g.box(0.0, 0.046, 0.117, 0.317, 0.033, 0.019, p.bronze)
    g.box(0.087, 0.033, 0.129, 0.019, 0.078, 0.013, p.tire)
    for sign in (-1.0, 1.0):
        f = p.moved(sign * 0.171)
        f.box(0.0, -0.094, -0.203, 0.041, 0.116, 0.244, p.timber)
        f.box(0.0, -0.162, -0.172, 0.059, 0.037, 0.071, p.brass)


def cupboard(p, night, high):
    panel, wood, tint, wick = hand(p, night)
    p.box(0.0, -0.147, 0.343, 1.504, 0.491, 0.661, wood, cut=0.044)
    p.box(0.0, -0.173, 0.668, 1.566, 0.551, 0.117, p.bronze, cut=0.043)
    p.box(0.0, 0.067, 2.079, 1.551, 0.209, 3.689, p.graphite, cut=0.041)
    p.solid(0.0, -0.173, 1.581, 1.536, 0.593, 3.149)
    for sign in (-1.0, 1.0):
        drawer(p.elevation(sign * 0.367, -0.378, 0.357), 0.684, 0.407, panel, 0.193)
        p.box(sign * 0.729, -0.051, 1.837, 0.139, 0.316, 2.626, wood, cut=0.041)
    # Boots at the foot and the return strap above. One irregular item
    # gives the two entrances their own silhouette.
    boots(p.moved(x=-0.313 if not high else 0.289, y=-0.199, z=0.726), int(high))
    p.beam((-0.779, -0.169, 2.471), (0.774, -0.169, 2.471), 0.067, p.bronze, n=8)
    for i in range(4):
        g = p.moved((i - 1.5) * 0.329, -0.149, 2.473)
        g.beam((0.0, 0.0, 0.0), (0.0, -0.194, -0.084), 0.051, p.steel, n=6)
        g.box(0.0, -0.173, -0.019, 0.063, 0.064, 0.141, p.bronze, cut=0.021)
    f = p.moved(side=-1.0 if high else 1.0)
    bag(f.moved(0.491, -0.346, 2.327, yaw=-7.0), f.cobalt if night else f.wine)
    if not high:
        jersey(f.moved(-0.21, -0.221, 2.441, yaw=-14.0), p.hide if night else p.cobalt, p.linen, 2)
    else:
        hanging(
            f.moved(-0.237, -0.149, 2.466), 0.537, 0.941, p.fabric, p.timber, 0.42, 0.056, 4, 11, 0.061, True
        )
    p.box(0.0, -0.137, 2.963, 1.581, 0.493, 0.446, panel, cut=0.067)
    p.box(0.0, -0.371, 3.014, 1.304, 0.093, 0.263, p.slate, cut=0.036)
    for j in range(3):
        f = p.moved((j - 1) * 0.373, -0.416, 3.013)
        f.box(0.0, 0.0, 0.0, 0.317, 0.071, 0.086, p.tire)
        f.box(0.0, -0.033, 0.0, 0.217, 0.039, 0.039, wick if j == high else p.bronze)
    p.box(0.0, -0.161, 2.748, 1.197, 0.269, 0.073, p.warm)
    p.box(0.0, -0.071, 3.423, 1.454, 0.399, 0.486, wood, cut=0.043)


def clock(p, night, high):
    panel, wood, tint, wick = hand(p, night)
    f = p.elevation(y=0.073, z=2.024)
    f.plate(1.508, 2.63, 0.1, wood, 0.117, n=2)
    f.moved(z=0.081).plate(1.281, 2.336, 0.079, p.slate, 0.179, n=2)
    f.banding(1.402, 2.527, 0.049, 0.14, p.bronze, 0.186)
    for j in range(6):
        g = f.moved(x=(j - 2.5) * 0.18, y=-0.613, z=0.147)
        g.box(0.0, 0.0, 0.0, 0.089, 0.621, 0.123, p.tire, cut=0.029)
        g.box(
            0.0,
            0.007,
            0.051,
            0.038,
            0.194 + 0.221 * (0.5 + 0.5 * sin(j * 0.811)),
            0.094,
            tint if j % 3 else p.warm,
        )
    a = f.moved(y=0.421, z=0.133)
    a.drum(0.0, 0.0, 0.047, 0.622, 0.622, 0.153, p.tire, 26)
    a.ring(0.0, 0.0, 0.139, 0.577, 0.577, 0.062, 0.119, p.brass, 24)
    a.drum(0.0, 0.0, 0.163, 0.529, 0.529, 0.061, p.indigo if night else p.enamel, 24)
    for i in range(16):
        g = a.moved(yaw=i * 22.5)
        g.box(
            0.441, 0.0, 0.193, 0.114 if i % 4 == 0 else 0.061, 0.037, 0.031, tint if i % 4 == 0 else p.bronze
        )
    for angle, r, slot in ((31.0 + high * 60.0, 0.394, p.bronze), (-69.0 + night * 141.0, 0.323, tint)):
        a.moved(yaw=angle).box(0.416 * r, 0.0, 0.227, r, 0.061, 0.076, slot, cut=0.029)
    button(a.moved(z=0.26), 0.083, p.steel)
    p.box(0.0, -0.041, 3.66, 1.44, 0.362, 0.274, panel, cut=0.066)
    p.box(0.0, -0.211, 3.603, 0.853, 0.121, 0.077, p.warm)


def sides(m, night):
    panel, wood, tint, wick = hand(m, night)
    # Corner boots are kept to the sides of the rear through-passage.
    for sign in (-1.0, 1.0):
        for high in (False, True):
            q = m.moved(x=5.674 * sign, y=8.947, z=PITCH if high else FLOOR, yaw=-90.0 * sign)
            q.box(0.0, 0.0, 2.274, 1.262, 0.195, 4.431, wood, cut=0.064)
            q.box(0.0, -0.127, 2.247, 1.016, 0.14, 3.827, panel, cut=0.049)
            for i in (-1.0, 1.0):
                g = q.moved(x=i * 0.308, y=-0.224)
                g.drum(0.0, 0.0, 2.224, 0.066, 0.066, 3.261, q.bronze, 8)
                g.box(0.0, 0.0, 2.253, 0.24, 0.26, 0.61, q.slate, cut=0.041)
                g.box(0.0, -0.128, 2.247, 0.091, 0.066, 0.41, wick if i < 0 else q.steel)
            for h in (0.679, 3.627):
                q.box(0.0, -0.187, h, 1.183, 0.241, 0.314, q.tire, cut=0.052)
                q.box(0.0, -0.296, h, 0.916, 0.127, 0.073, tint)
    for high in (False, True):
        f = m.moved(side=-1.0 if high else 1.0, z=PITCH if high else FLOOR)
        cupboard(f.moved(-5.66, 2.049, yaw=90.0), night, high)
        clock(f.moved(5.679, 2.069, yaw=-90.0), night, high)


def returns(m, night):
    panel, wood, tint, wick = hand(m, night)
    # Uninterrupted headroom below the stair. The pressure returns pocket
    # into the back of each stringer and carry a continuous warm guide.
    for i in range(4):
        f = m.moved((i - 1.5) * 0.893, 7.999, 1.236, yaw=180.0)
        f.box(0.0, 0.0, 0.0, 0.849, 0.119, 2.23, m.slate, cut=0.023)
        f.box(0.0, -0.047, 0.0, 0.714, 0.093, 2.103, panel, cut=0.036)
        a = f.elevation(y=-0.081)
        a.plate(0.596, 1.861, 0.057, m.graphite, 0.099, n=1)
        for j in range(6):
            a.box(0.0, -0.571 + j * 0.217, 0.054, 0.444, 0.104, 0.061, wood, cut=0.043)
        a.box(0.0, 0.689, 0.049, 0.38, 0.086, 0.047, m.warm if i % 2 else m.steel)
    # Between the two ascending rails, a cover with a real attachment
    # to the pump cabinet. The low landing forms a shelf above it.
    f = m.moved(0.198, 5.639, 1.214, yaw=90.0)
    f.box(0.0, 0.0, 0.0, 4.341, 0.173, 2.367, wood, cut=0.039)
    for j in range(7):
        g = f.moved((j - 3) * 0.588, 0.083)
        g.box(0.0, 0.0, 0.0, 0.473, 0.113, 2.051, panel, cut=0.041)
        g.box(0.0, 0.036, 0.614, 0.29, 0.094, 0.26, m.graphite)
    # The low stair skirts are closed. The wheel and the twin tubes leave
    # the upper portions of the enclosure in place.
    f = m.moved(1.08, 3.559, 3.694)
    f.box(0.0, -0.034, 0.0, 1.614, 0.111, 0.889, wood, cut=0.054)
    for j in range(7):
        f.box((j - 3) * 0.191, -0.071, 0.0, 0.113, 0.083, 0.76, m.slate, cut=0.027)
    for i in (-1.0, 1.0):
        p = f.elevation(0.344 * i, -0.113, 0.0)
        p.ring(0.0, 0.0, 0.031, 0.256, 0.256, 0.063, 0.081, m.bronze, 11)
        p.drum(0.0, 0.0, 0.018, 0.211, 0.211, 0.098, m.tire, 12)
        wheel(p.moved(z=0.061), 0.156)
    q = m.moved(-0.018, 8.161, z=MID - 0.116, yaw=180.0)
    q.box(0.0, 0.0, 0.0, 4.167, 0.311, 0.191, m.bronze, cut=0.067)


def build(m, night):
    sides(m, night)
    returns(m, night)
