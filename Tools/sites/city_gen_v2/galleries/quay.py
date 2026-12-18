"""Water relief around the outer piles of the western market colonnade.

Positive Y looks over the tidal cut. The apron stops short of the west
bridge. No geometry rises above the existing 1.03 m stone parapet.
"""

from __future__ import annotations
from math import sin, cos, radians
from ..harbour import layout, metal

AXIS = 87.0
PIERS = (49.0, 73.0, 97.0, 121.0)


def placement():
    (west,) = [r for r in layout.geometry()[17]["markets"] if r["side"] == -1]
    x, y, z = west["origin"]
    a = west["yaw_deg"]
    c, s = cos(radians(a)), sin(radians(a))
    if (x, y, z, a) != (213.273, 214.47, 6.36, 6.16) or west["bridge_end"] != [70.42, 270.3, 3.682]:
        raise ValueError("The west canal changed. Recheck the four piers and the public bridge")
    return (round(x - AXIS * c - 56.0 * s, 5), round(y - AXIS * s + 56.0 * c, 5), z, a)


def tooth(q, j):
    # A cast strut on the masonry column carries the open beams below
    # the stone coping. Maintain the shadow joint below the 3.884 m deep
    # footings beneath the row of shops, then rise into the shallow space
    # under the rim. The lower half sits partly below mean sea level.
    metal.shell(
        q,
        [
            (0.0, -5.0, -12.723, 4.162, 4.251, 0.296),
            (0.0, -5.0, -6.578, 4.589, 4.65, 0.343),
            (0.0, -5.0, -5.827, 4.413, 4.46, 0.328),
            (0.0, -5.0, -3.927, 4.667, 4.789, 0.464),
        ],
        metal.CONCRETE,
        True,
    )
    q.box(0.0, -5.0, -5.289, 4.73, 4.72, 0.173, q.graphite, cut=0.218)
    q.box(0.0, -5.0, -5.185, 4.688, 4.681, 0.116, q.oxide, cut=0.244)
    q.box(0.0, -5.0, -4.145, 4.976, 4.96, 0.326, q.graphite, cut=0.352)
    heel = [
        (0.0, -3.081, -4.761),
        (0.0, -1.592, -4.657),
        (0.0, -0.714, -4.073),
        (0.0, -0.328, -3.249),
        (0.0, -0.274, -2.182),
    ]
    metal.bend(
        q,
        heel,
        [3.43, 3.289, 3.001, 2.814, 2.88],
        [1.423, 1.111, 0.964, 1.282, 1.217],
        q.graphite,
        cut=0.179,
        solid=True,
    )
    # Pair of outboard flashing strips with the fastening bar left in shadow.
    for side in metal.flank(q):
        metal.bend(
            side,
            [
                (1.331, -2.782, -5.423),
                (1.287, -1.331, -4.987),
                (1.139, -0.187, -4.114),
                (1.022, 0.285, -3.378),
                (1.022, 0.299, -2.178),
            ],
            0.314,
            0.344,
            q.bronze,
            cut=0.037,
        )
    face = q.moved(yaw=180.0).elevation()
    face.box(0.0, -3.084, 0.232, 2.78, 1.969, 0.348, q.cobalt, cut=0.398)
    face.box(0.0, -3.118, 0.402, 2.197, 1.717, 0.173, q.tire, cut=0.31)
    face.rim(0.0, -3.136, 0.397, 2.501, 1.824, 0.136, 0.39, 0.152, q.bronze, 3)
    face.box(0.0, -3.194, 0.481, 1.919, 1.143, 0.069, metal.GRATE, cut=0.161)
    if j % 2:
        for i in range(6):
            face.box((i - 2.5) * 0.294, -3.146, 0.512, 0.131, 1.019, 0.16, q.bronze, cut=0.023)
    else:
        for i in range(4):
            face.box(0.0, -3.173 + 0.253 * (i - 1.5), 0.512, 1.768, 0.114, 0.163, q.slate, cut=0.026)
    # Service marker is recessed above the corroded return, well below
    # the existing full-width cyan course on the underside of the slab.
    face.box(0.0, -2.413, 0.507, 1.331, 0.087, 0.069, q.lit, cut=0.023)
    face.box(0.0, -2.328, 0.533, 1.687, 0.092, 0.113, q.tire, cut=0.03)
    q.box(0.0, -0.115, -2.145, 3.281, 1.211, 0.463, q.slate, True, cut=0.231)
    q.box(0.0, 0.035, -1.978, 3.505, 0.753, 0.201, q.bronze, cut=0.091)


def yoke(q, reach):
    # The haunch turns from a deep fan over the pile to a shallow chord
    # under the rail. Keep the hollow between the two upper flanges clear.
    curve = [
        (0.733, -0.712, -3.953),
        (1.928, -0.611, -3.465),
        (0.509 * reach, -0.536, -2.889),
        (0.787 * reach, -0.542, -2.419),
        (reach, -0.615, -2.102),
    ]
    metal.bend(
        q,
        curve,
        [0.747, 0.731, 0.594, 0.594, 0.612],
        [0.787, 0.689, 0.443, 0.381, 0.411],
        metal.CONCRETE,
        along=(0.0, 1.0, 0.0),
        solid=True,
        cut=0.07,
    )
    metal.bend(
        q,
        [(x, y + 0.312, z + 0.007) for x, y, z in curve],
        0.176,
        0.303,
        q.bronze,
        along=(0.0, 1.0, 0.0),
        cut=0.049,
    )
    metal.bend(
        q, [(x, y + 0.396, z - 0.034) for x, y, z in curve], 0.048, 0.108, q.brass, along=(0.0, 1.0, 0.0)
    )
    q.box(reach - 0.167, -0.593, -2.023, 1.153, 0.88, 0.431, q.slate, True, cut=0.17)
    q.box(reach - 0.127, -0.534, -2.131, 0.914, 0.976, 0.106, q.oxide, cut=0.101)
    x, y, z = curve[1]
    q.beam((x, y, z + 0.008), (x + 0.735, -0.56, -2.011), 0.246, q.cobalt, 0.38, True)
    if reach > 6.0:
        x, y, z = curve[2]
        q.beam((x, y, z + 0.016), (x + 0.516, -0.573, -2.02), 0.171, q.graphite, 0.32, True)
    metal.bend(
        q,
        [
            (1.255, -2.903, -4.706),
            (1.983, -1.512, -4.359),
            (3.256, -0.897, -3.73),
            (reach * 0.937, -0.763, -2.173),
        ],
        0.316,
        0.449,
        q.graphite,
        along=(0.0, 1.0, 0.0),
        solid=True,
        cut=0.061,
    )
    q.beam((2.233, -1.201, -4.21), (x, y, z + 0.046), 0.186, q.bronze, 0.228)


def rail(m, x, index):
    # An expansion joint stands behind each former stone spacer. Shoulder
    # and toe caps overlap the slab, leaving the narrow passage above clear.
    p = m.moved(x=x)
    p.box(0.0, 0.258, -0.643, 1.361, 0.397, 2.332, p.graphite, True, cut=0.064)
    p.box(0.0, 0.155, 0.625, 1.391, 0.368, 0.669, p.cobalt, True, cut=0.107)
    p.box(0.0, 0.233, 0.939, 1.423, 0.338, 0.123, p.bronze, cut=0.073)
    p.box(0.0, 0.32, -0.861, 1.134, 0.428, 1.712, p.cobalt, cut=0.071)
    p.box(0.0, 0.451, -1.545, 1.013, 0.204, 0.472, p.oxide, cut=0.061)
    p.box(0.0, 0.444, -1.738, 1.059, 0.201, 0.111, p.graphite, cut=0.046)
    # Cover to the service channel has a recessed seam for each edge.
    p.box(0.0, 0.462, -0.282, 0.894, 0.227, 1.548, p.bronze, cut=0.096)
    p.box(0.0, 0.51, -0.279, 0.758, 0.15, 1.396, p.graphite, cut=0.043)
    p.box(0.0, 0.552, -0.532, 0.512, 0.087, 0.757, p.tire, cut=0.041)
    for sign in (-1.0, 1.0):
        p.box(0.252 * sign, 0.59, -0.562, 0.074, 0.076, 0.881, p.brass)
    if index in (0, 3, 7, 9):
        p.box(0.0, 0.603, -0.459, 0.22, 0.062, 0.687, p.lit, cut=0.021)
    else:
        for i in range(5):
            p.box(0.0, 0.602, -0.526 + 0.14 * (i - 2), 0.435, 0.068, 0.054, p.slate, cut=0.013)
    face = p.moved(yaw=180.0).elevation()
    metal.pin(face, 0.0, 0.122, 0.569, 0.147)


def course(m, x, j):
    p = m.moved(x=x)
    p.box(0.0, 0.04, 0.523, 8.279, 0.223, 0.873, p.graphite, True, cut=0.049)
    p.box(0.0, 0.083, 0.928, 8.227, 0.263, 0.098, p.bronze, True)
    p.box(0.0, 0.179, 0.864, 8.227, 0.122, 0.046, p.brass)
    p.box(0.0, 0.03, -0.176, 8.291, 0.367, 0.687, p.slate, True, cut=0.048)
    for i in range(4):
        u = (i - 1.5) * 2.02
        col = p.cobalt if (j * 2 + i) % 11 in (1, 2, 3) else metal.CONCRETE
        face = p.moved(u, yaw=180.0).elevation()
        face.box(0.0, 0.507, 0.117, 1.983, 0.611, 0.197, col, cut=0.078)
        # Countersunk fixings and shallow rectangular vents share the same
        # gauge as the horizontal clamps on the rail below.
        if (i + 2 * j) % 5 == 0:
            face.box(0.0, 0.503, 0.197, 1.486, 0.358, 0.088, p.graphite, cut=0.071)
            for k in range(2):
                face.box(0.0, 0.506 + (k - 0.5) * 0.146, 0.23, 1.229, 0.061, 0.054, p.bronze, cut=0.016)
        elif (i + 2 * j) % 3 == 0:
            for sign in (-1.0, 1.0):
                metal.pin(face, sign * 0.753, 0.503, 0.219, 0.069)
    # Keep the linear blue aperture of the existing thermal channel
    # visible between -.51 and -.575 throughout each eight-metre bay.
    p.box(0.0, 0.17, -0.367, 8.228, 0.282, 0.099, p.bronze)
    p.box(0.0, 0.202, -0.739, 8.237, 0.184, 0.194, p.bronze)
    p.box(0.0, 0.104, -1.386, 8.258, 0.34, 1.107, p.graphite, True, cut=0.067)
    p.box(0.0, 0.149, -1.809, 8.294, 0.497, 0.199, p.slate, True, cut=0.081)
    p.box(0.0, 0.252, -1.654, 8.173, 0.323, 0.075, p.oxide)
    p.box(0.0, 0.237, -1.219, 7.91, 0.115, 0.663, metal.GRATE)
    count = 5 if j % 3 else 4
    pitch = 7.88 / count
    for i in range(count):
        u = pitch * (i + 0.5 - 0.5 * count)
        if i == count // 2 and j % 4 == 0:
            for k in range(6):
                p.box(u + pitch * (k - 2.5) * 0.129, 0.285, -1.231, 0.068, 0.091, 0.521, p.slate)
            continue
        p.box(u, 0.272, -1.236, pitch - 0.028, 0.149, 0.563, p.cobalt if j % 4 else p.slate, cut=0.064)
        if j % 2 and i % 2 == 0:
            p.box(u, 0.346, -1.216, pitch - 0.501, 0.067, 0.221, p.graphite, cut=0.023)
            p.box(u, 0.379, -1.226, pitch - 0.644, 0.036, 0.074, p.bronze)


def build(q):
    for j, x in enumerate(PIERS):
        p = q.moved(x=AXIS - x)
        tooth(p, j)
        yoke(p, 6.209 if j == 0 else 9.426)
        yoke(p.moved(side=-1.0), 7.053 if j == 3 else 9.426)
    for j in range(10):
        u = AXIS - 43.615 - j * 9.4
        rail(q, u, j)
        if j:
            course(q, u + 4.70, j)
