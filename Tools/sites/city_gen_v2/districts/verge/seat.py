"""The curve of a rowing shell in a street bench with two planted arms."""

from __future__ import annotations

from .hardware import trough, pot, ribbon, light, cup
from .plants import rosette, bush, blossoms, fringe


def front(x):
    return 0.083 + 0.163 * (x / 1.91) ** 2


def seat(q):
    def frame(x):
        y = front(x)
        return [
            (y + 0.023, 0.319),
            (y + 0.519, 0.319),
            (y + 0.583, 0.406),
            (y + 0.517, 0.447),
            (y + 0.023, 0.427),
        ]

    ribbon(q, -2.045, 2.045, frame, q.graphite)

    def base(x):
        y = front(x)
        return [(y + 0.011, 0.274), (y + 0.609, 0.26), (y + 0.539, 0.481), (y + 0.002, 0.48)]

    ribbon(q, -2.02, 2.02, base, -1, 6, solid=True)
    # The longest three slats continue through both handrails.
    for i in range(6):

        def slat(x):
            y = front(x) + i * 0.088
            z = 0.498 - 0.016 * (1.0 - ((i - 2.4) / 2.6) ** 2)
            return [
                (y + 0.007, 0.418),
                (y + 0.078, 0.418),
                (y + 0.078, z - 0.009),
                (y + 0.068, z),
                (y + 0.012, z),
                (y + 0.007, z - 0.009),
            ]

        ribbon(q, -1.986, 1.986, slat, q.timber)
    ribbon(
        q,
        -1.981,
        1.981,
        lambda x: [
            (front(x) - 0.007, 0.381),
            (front(x) + 0.036, 0.382),
            (front(x) + 0.033, 0.411),
            (front(x) - 0.007, 0.411),
        ],
        q.brass,
    )
    # Horizontal slats climb the rear curve, canted away from the seat.
    for i in range(4):

        def back(x):
            y = front(x) + 0.557 + 0.029 * i
            z = 0.494 + i * 0.127
            return [(y, z), (y + 0.085, z - 0.017), (y + 0.11, z + 0.092), (y + 0.022, z + 0.115)]

        ribbon(q, -1.969, 1.969, back, q.timber if i != 3 else q.blue)
    ribbon(
        q,
        -1.941,
        1.941,
        lambda x: [
            (front(x) + 0.593, 0.282),
            (front(x) + 0.729, 0.262),
            (front(x) + 0.768, 0.981),
            (front(x) + 0.665, 0.981),
        ],
        -1,
        6,
        solid=True,
    )
    for idx, x in enumerate((-1.824, -0.76, 0.673, 1.836)):
        y = front(x)
        f = q.moved(x, y)
        f.beam((0.0, 0.532, 0.349), (0.0, 0.734, 1.02), 0.071, q.brass, 0.081)
        f.beam((0.0, 0.347, 0.347), (0.0, 0.865, 0.214), 0.142, q.graphite, 0.167)
        f.beam((0.0, 0.558, 0.353), (0.0, 0.834, 0.647), 0.089, q.graphite, 0.136)
        if idx in (0, 3):
            f.box(0.0, 0.307, 0.635, 0.113, 0.509, 0.06, q.brass, cut=0.029, segments=2)
            f.box(0.0, 0.284, 0.668, 0.118, 0.437, 0.034, q.blue, cut=0.038, segments=2)
            for side in (0.094, 0.491):
                f.box(0.0, side, 0.537, 0.075, 0.074, 0.218, q.graphite, cut=0.013)
    # The recessed footlight follows the bend of the skirt.
    for x in (-1.761, -0.815, 0.21, 1.341, 1.789):
        f = q.moved(x, front(x) - 0.001, 0.365, yaw=5.0 * x)
        f.box(0.0, 0.021, 0.0, 0.215, 0.066, 0.094, q.graphite, cut=0.021)
        f.box(0.0, -0.014, 0.003, 0.137, 0.027, 0.036, q.warm, cut=0.009)
    # Shoes supporting the lower beam are separate from the paving.
    for x in (-1.52, 1.52):
        f = q.moved(x, front(x) + 0.387)
        f.box(0.0, 0.0, 0.154, 0.178, 0.294, 0.383, q.graphite, cut=0.047)
        f.box(0.0, 0.0, 0.076, 0.307, 0.403, 0.103, q.brass, cut=0.069, segments=2)
        f.solid(0.0, 0.064, 0.179, 0.238, 0.38, 0.43, cut=0.067)


def standard(q):
    p = q.moved(2.148, 1.399, 0.481)
    p.drum(0.0, 0.0, 0.778, 0.063, 0.063, 1.714, q.graphite, 10)
    p.drum(0.0, 0.0, 0.794, 0.071, 0.071, 0.461, q.blue, 10)
    p.drum(0.0, 0.0, 1.462, 0.082, 0.082, 0.27, q.brass, 10)
    p.cable(
        [
            (0.0, 0.0, 1.434),
            (0.0, -0.036, 1.589),
            (0.0, -0.136, 1.694),
            (0.0, -0.507, 1.699),
            (0.0, -0.661, 1.606),
            (0.0, -0.703, 1.526),
        ],
        0.084,
        q.graphite,
        8,
    )
    p.cable([(0.0, -0.028, 1.451), (0.0, -0.254, 1.57), (0.0, -0.668, 1.548)], 0.032, q.brass, 6)
    p.drum(0.0, 0.0, 0.743, 0.065, 0.065, 1.694, -1, 7, True)
    light(p.moved(0.0, -0.693, 1.515), 0.171)


def build(q):
    bed = q.moved(0.0, 1.267)
    z = trough(bed, 5.752, 0.741, 0.654, q.hull, cut=0.316)
    seat(q)
    for j in range(9):
        x = (j - 4) * 0.574
        rosette(q, x, 1.188, z, 0.439, 0.72 + 0.174 * (j % 3), 21 + j, n=19, broad=j % 3 == 0)
        if j in (0, 2, 3, 5, 6):
            bush(q, x + 0.167, 1.157, z, 1.239 - 0.093 * (j % 3), 0.59, 55 + j, stems=3)
        if j in (1, 4, 7):
            blossoms(q, x, 1.277, z, 1.181 + j * 0.014, 12 + j, q.orange)
    for side in (-1.0, 1.0):
        p = q.moved(2.405 * side, 0.741)
        top = pot(p, 0.532, 0.714, q.hull, bottom=-0.033, solid=True, n=24)
        p.ring(0.0, 0.0, 0.284, 0.529, 0.529, 0.051, 0.062, q.blue, 24)
        p.ring(0.0, 0.0, 0.341, 0.54, 0.54, 0.061, 0.037, q.brass, 24)
        rosette(p, 0.0, 0.0, top, 0.501, 0.866, 4 + int(side), n=24, broad=True)
        for k in (-1.0, 0.0, 1.0):
            fringe(p, k * 0.148, -0.203, top, 0.357, 0.413, 11 + int(side) * 5 + int(k))
        if side < 0:
            bush(p, 0.0, 0.028, top, 1.188, 0.537, 73)
            blossoms(p, 0.0, -0.063, top, 0.926, 48, q.orange)
        else:
            blossoms(p, 0.006, 0.071, top, 0.941, 11, q.orange, n=6)
    standard(q)
    # One drink left on a narrow tray attached to the forward handrest.
    f = q.moved(-1.837, front(-1.824) + 0.128, 0.683)
    f.drum(0.0, 0.0, 0.007, 0.11, 0.11, 0.032, q.graphite, 14)
    cup(f.moved(0.0, 0.0, 0.022, 34.0), q.hull)
