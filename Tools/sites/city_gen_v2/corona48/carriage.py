"""The four diagonal load paths, keeper jaws, safety valves and service lines."""

from __future__ import annotations

from ..nightlane.metal import cubic, louvres
from ..waterfront_mesh import rect
from .basin import gauge
from .forming import ANNEAL, FROST, arc, bolt, haunch, stations, valve


# z, centroid radius, radial flange depth, separation between the paired webs.
POST = (
    (1.074, 4.071, 1.37, 1.428),
    (1.55, 4.112, 1.423, 1.397),
    (2.064, 4.159, 1.148, 1.155),
    (2.931, 4.301, 0.94, 0.958),
    (4.129, 4.213, 0.97, 0.889),
    (4.849, 4.064, 1.12, 1.151),
    (5.309, 3.947, 1.176, 1.021),
    (6.249, 3.923, 1.077, 0.867),
    (7.676, 4.00, 1.016, 0.964),
    (8.337, 4.048, 1.137, 1.031),
    (9.424, 3.966, 1.201, 1.154),
    (10.547, 3.729, 1.192, 1.028),
    (11.629, 3.401, 1.138, 0.874),
    (12.327, 3.07, 1.063, 0.784),
    (12.782, 2.421, 0.833, 0.866),
)


def bearing(q):
    """Bolted foot, swept flanges and exposed outer ram."""
    q.loft(
        [
            rect(r, 0.0, z, d, w, cut, 2)
            for z, r, d, w, cut in (
                (0.638, 3.986, 1.683, 2.011, 0.192),
                (0.934, 4.016, 1.78, 2.121, 0.212),
                (1.112, 4.089, 1.667, 2.033, 0.223),
                (1.194, 4.129, 1.577, 1.872, 0.192),
                (1.672, 4.122, 1.522, 1.659, 0.173),
                (1.78, 4.143, 1.497, 1.621, 0.173),
            )
        ],
        q.graphite,
    )
    q.box(4.041, 0.0, 1.097, 1.838, 2.083, 0.156, q.bronze, cut=0.194, segments=2)
    q.box(4.077, 0.0, 1.291, 1.728, 1.904, 0.113, q.trim, cut=0.269, segments=3)
    q.solid(4.041, 0.0, 1.359, 1.856, 2.09, 1.38, cut=0.209)
    q.loft([rect(r - 0.099, 0.0, z, d - 0.117, w - 0.07, 0.131) for z, r, d, w in POST], q.graphite)
    q.loft([rect(r, 0.0, z, d + 0.065, w + 0.276, 0.082) for z, r, d, w in POST], -1, True)
    for s in (-1, 1):
        # Four distinct silhouette breaks on the lower shaft. The bright
        # flange is milled into the cast upright, never a floating overlay.
        q.loft([rect(r, s * w * 0.5, z, d, 0.229, 0.064) for z, r, d, w in POST], q.slate)
        q.loft(
            [rect(r + d * 0.5 - 0.006, s * w * 0.5, z, 0.077, 0.101, 0.024) for z, r, d, w in POST],
            q.steel,
        )
        q.loft(
            [rect(r - d * 0.5 + 0.001, s * w * 0.5, z, 0.044, 0.094, 0.014) for z, r, d, w in POST],
            q.bronze,
        )
        q.loft(
            [rect(r + 0.013, s * (w * 0.5 + 0.124), z, d * 0.279, 0.046, 0.018) for z, r, d, w in POST],
            q.trim,
        )
        q.box(4.618, s * 0.784, 1.546, 0.513, 0.291, 0.32, q.trim, cut=0.047)
        bolt(q.section(4.873, s * 0.783, 1.534), r=0.079, slot=q.brass)
    cap = q.section(4.836, 0.0, 1.519)
    cap.plate(0.944, 0.411, 0.093, q.slate, 0.069, 0.014)
    louvres(cap.moved(z=0.088), 0.842, 0.342, q.trim, count=4, depth=0.107)
    cap.moved(z=0.092).studs(0.869, 0.294, 0.046, q.brass)
    # The pressure chest clamps the outside of two opposite flanges.
    for z, r, w, d in (
        (2.004, 4.14, 1.537, 1.398),
        (4.133, 4.227, 1.334, 1.219),
        (5.307, 3.987, 1.599, 1.449),
        (7.832, 4.067, 1.477, 1.376),
        (9.117, 4.014, 1.598, 1.473),
        (11.282, 3.557, 1.329, 1.4),
    ):
        q.box(r, 0.0, z, d, w, 0.214, q.trim, cut=0.163, segments=2)
        q.box(r, 0.0, z + 0.04, d + 0.053, w + 0.053, 0.056, q.bronze, cut=0.167, segments=2)
        for side in (-1, 1):
            bolt(q.section(r + d * 0.5, side * w * 0.314, z - 0.045), r=0.043, slot=q.brass)


def piston(q, i):
    for s in (-1, 1):
        q.drum(4.69, 0.26 * s, 3.084, 0.099, 0.099, 2.086, q.brass, 12)
        q.drum(4.69, 0.26 * s, 2.426, 0.149, 0.149, 0.753, q.graphite, 12)
        for h in (2.127, 2.756, 4.06):
            q.drum(4.69, 0.26 * s, h, 0.158, 0.158, 0.107, q.steel, 12)
        q.drum(4.469, 0.248 * s, 6.568, 0.079, 0.079, 2.312, q.brass, 12)
        for h in (5.691, 7.35):
            q.drum(4.469, 0.248 * s, h, 0.115, 0.115, 0.116, q.steel, 12)
    q.drum(4.724, 0.0, 3.119, 0.107, 0.107, 2.117, q.trim, 12)
    q.drum(4.511, 0.0, 6.516, 0.172, 0.172, 2.275, q.bronze, 16)
    valve(q.moved(4.709, 0.0, 2.398), 1.11)
    valve(q.moved(4.515, 0.0, 6.467), 1.66)
    q.solid(4.761, 0.0, 6.453, 0.65, 0.666, 0.692, cut=0.074)
    # The mezzanine dial can be read from the ring through its guard.
    panel = q.section(4.556, 0.0, 7.125)
    panel.plate(0.677, 0.433, 0.196, q.graphite, 0.077, n=3)
    panel.moved(z=0.191).plate(0.647, 0.38, 0.034, q.slate, 0.057)
    gauge(panel.moved(-0.081, 0.0, 0.223), (117, 73, 55, 91)[i])
    for k in range(4):
        panel.box(
            0.181,
            0.109 - k * 0.077,
            0.23,
            0.132,
            0.036,
            0.018,
            FROST if i + k < 3 else q.amber if k == 0 else q.black,
            cut=0.006,
        )
    # Coolant above the inspection window. Four split branches join the
    # upper jacket just below its widely spread heat sink blades.
    for s in (-1, 1):
        path = cubic(
            (4.58, s * 0.214, 7.775),
            (4.842, s * 0.27, 9.778),
            (4.013, s * 1.273, 11.997),
            (3.03, s * 0.619, 12.619),
            14,
        )
        q.cable(path, 0.202, q.brass, 12)
        for j in (3, 6, 10):
            q.along(path[j], path[j + 1]).lathe(
                [(-0.081, 0.119), (-0.061, 0.148), (0.037, 0.148), (0.056, 0.128)], q.graphite, 12
            )


def yoke(q):
    """Opposed levitation shoes with a clear gap to the suspended vessel."""
    haunch(
        q,
        [
            (2.321, 0.0, 3.891, 0.861, 0.381, 0.055),
            (2.776, 0.0, 3.702, 0.894, 0.372, 0.057),
            (3.303, 0.0, 3.523, 0.77, 0.467, 0.074),
            (3.964, 0.0, 3.362, 0.617, 0.705, 0.079),
        ],
        q.slate,
    )
    q.beam((2.249, 0.0, 3.82), (4.006, 0.0, 3.304), 0.781, -1, 0.453, True)
    for s in (-1, 1):
        q.beam((2.476, s * 0.379, 3.849), (3.896, s * 0.449, 3.421), 0.141, q.graphite, 0.211)
        q.beam((2.306, s * 0.273, 3.826), (3.777, s * 0.269, 3.267), 0.098, q.brass, n=8)
    haunch(
        q,
        [
            (2.898, 0.0, 6.391, 0.927, 1.079, 0.107),
            (3.274, 0.0, 6.351, 0.973, 0.813, 0.113),
            (3.839, 0.0, 6.337, 0.849, 1.2, 0.129),
        ],
        q.graphite,
    )
    q.solid(3.244, 0.0, 6.36, 1.007, 1.143, 1.102, cut=0.098)
    arc(q, -11.4, 11.4, 2.817, 3.151, 5.793, 6.973, q.slate, 6)
    arc(q, -11.1, 11.1, 2.788, 2.927, 5.864, 6.909, q.bronze, 6)
    for j in range(6):
        arc(q, -10.062, 10.062, 2.743, 2.824, 5.933 + j * 0.153, 6.017 + j * 0.153, q.graphite, 6)
    for i in (-1, 1):
        f = q.moved(yaw=11 * i)
        f.box(2.931, 0.0, 6.346, 0.308, 0.083, 0.867, q.trim, cut=0.021)
        f.box(2.906, 0.0, 6.374, 0.053, 0.103, 0.492, ANNEAL, cut=0.018)
        f.cable(
            cubic(
                (3.078, 0.0, 6.111),
                (3.338, i * 0.151, 5.981),
                (3.678, i * 0.136, 5.541),
                (3.797, -i * 0.101, 5.282),
                6,
            ),
            0.127,
            q.brass,
            n=10,
        )


def travel(q, s, i):
    """Keeper slides, standpipe returns and the load pin on the apron side."""
    front = q.moved(4.251, s * 0.566, 2.981, yaw=180 if s > 0 else 0).elevation()
    front.plate(0.491, 1.507, 0.148, q.graphite, 0.091, 0.017)
    front.moved(z=0.139).plate(0.391, 1.399, 0.046, q.slate, 0.082, 0.008)
    front.moved(z=0.18).plate(0.227, 1.154, 0.027, q.tire, 0.071)
    front.moved(z=0.203).plate(0.132, 1.033, 0.021, q.black, 0.057)
    front.moved(z=0.184).studs(0.297, 1.292, 0.051, q.brass)
    for j in range(11):
        front.box(
            0.0,
            0.091 * j - 0.455,
            0.226,
            0.102,
            0.021,
            0.012,
            q.amber if j < 3 + i else q.trim,
            cut=0.004,
        )
    for k in (-1, 1):
        front.box(k * 0.222, 0.041, 0.138, 0.049, 0.872, 0.067, q.bronze, cut=0.011)
    # A continuous tube leaves the gland, follows the web and returns to the
    # casting at its foot. One raised saddle locks it to the observation plate.
    tube = cubic(
        (3.842, s * 0.423, 3.948),
        (3.788, s * 0.712, 3.974),
        (3.842, s * 0.844, 3.849),
        (3.842, s * 0.844, 3.617),
        6,
    )
    tube += cubic(
        tube[-1], (3.842, s * 0.892, 2.018), (3.832, s * 0.973, 2.183), (3.872, s * 0.907, 1.787), 7
    )[1:]
    tube += cubic(
        tube[-1], (3.888, s * 0.921, 1.602), (3.927, s * 0.908, 1.534), (3.959, s * 0.724, 1.536), 5
    )[1:]
    q.cable(tube, 0.116, q.brass, 10)
    for j in (5, 9, 13):
        q.along(tube[j], tube[j + 1]).lathe(
            [(-0.066, 0.078), (-0.047, 0.091), (0.063, 0.091), (0.082, 0.073)], q.graphite, 12
        )
    q.box(3.923, s * 0.748, 2.524, 0.363, 0.318, 0.099, q.slate, cut=0.041)
    pin = q.moved(4.071, s * 0.82, 1.543, yaw=180 if s > 0 else 0).elevation()
    pin.lathe([(-0.061, 0.231), (0.091, 0.241), (0.127, 0.214), (0.146, 0.186)], q.tire, 20)
    pin.ring(0.0, 0.0, 0.146, 0.188, 0.188, 0.047, 0.086, q.bronze, 20)
    pin.drum(0.0, 0.0, 0.178, 0.129, 0.129, 0.079, q.steel, 10)
    bolt(pin.moved(z=0.214), r=0.072, slot=q.black)


def manifold(q):
    """Clipped flexible lines connect the keeper valve to its upper return."""
    for s in (-1, 1):
        wire = cubic(
            (4.442, s * 0.303, 6.669),
            (4.335, s * 0.89, 6.384),
            (4.136, s * 0.741, 5.931),
            (3.913, s * 0.741, 5.889),
            8,
        )
        wire += cubic(
            wire[-1], (3.721, s * 0.741, 5.857), (3.516, s * 0.684, 6.059), (3.534, s * 0.295, 6.171), 7
        )[1:]
        q.cable(wire, 0.069, q.black, 10)
        for j in (3, 9):
            q.along(wire[j], wire[j + 1]).lathe(
                [(-0.026, 0.044), (0.012, 0.047), (0.033, 0.041)], q.bronze, 10
            )
        face = q.moved(3.993, s * 0.589, 7.125, yaw=180 if s > 0 else 0).elevation()
        face.plate(0.674, 0.788, 0.062, q.slate, 0.075, 0.012)
        louvres(face.moved(z=0.061), 0.574, 0.691, q.trim, count=8, depth=0.068)
        face.moved(z=0.061).studs(0.613, 0.724, 0.031, q.brass)


def build(q):
    for i, p in enumerate(stations(q, 90, 45)):
        bearing(p)
        piston(p, i)
        yoke(p)
        manifold(p)
        for side in (-1, 1):
            travel(p, side, i)
