"""The public street edge, service retaining walls and return bays."""

from .carving import AGED, GLAZE, NIGHT, STONE, TILE, VEIN, plate, slab
from .assembly import bay


def panel(m, x, y, yaw, length, z, course=0):
    # Run a bronze gutter beneath the drip edge. A staggered shadow course
    # separates the old plinth from the more frequently replaced ashlar.
    p = m.moved(x, y, z, yaw=yaw)
    n = max(2, round(length / 2.941))
    width = length / n
    for i in range(n):
        q = p.moved(x=(i - 0.5 * n + 0.5) * width)
        q.box(
            0.0, 0.011, -1.092, width - 0.048, 0.158, 1.465, AGED if (i + course) % 4 == 0 else STONE, False, 0.059
        )
        q.box(
            0.0, -0.091, -0.893, width * 0.934, 0.107, 0.872, VEIN if (i + course) % 7 == 1 else STONE, False, 0.042
        )
        if i in (0, n - 1) or (i + course) % 4 == 2:
            q.box(0.0, -0.149, -0.824, width * 0.602, 0.13, 0.476, NIGHT, False, 0.043)
            for j in range(-4, 5):
                q.box(width * 0.0577 * j, -0.212, -0.821, 0.059, 0.057, 0.45, m.bronze)
            q.box(0.0, -0.17, -0.536, width * 0.794, 0.112, 0.092, m.lit)
        else:
            for j in (-0.265, 0.265):
                q.box(width * j, -0.135, -0.82, 0.044, 0.066, 0.791, m.bronze)
    for d, h, w, t in (
        (0.141, 0.143, 0.419, VEIN),
        (0.277, 0.112, 0.331, m.bronze),
        (0.39, 0.098, 0.363, NIGHT),
        (1.421, 0.14, 0.294, TILE),
        (1.733, 0.211, 0.313, AGED),
    ):
        p.box(0.0, -0.079, -d, length + 0.131, w, h, t, False, min(0.114, w * 0.269))
    for i in range(n):
        u = (i + 0.5) * width - 0.5 * length
        p.box(u, -0.318, -0.157, width - 0.166, 0.177, 0.074, m.brass if i % 6 else m.lit)


def returns(m):
    # Three bays open out on the north loggia. The Atlas Walk and its
    # staff occupy the adjoining centre. Keep all pieces east of x=23.6.
    bay(m, 24.006, 27.872, 0.0, 90.0, 3, 4.837, True)
    q = m.moved(22.0, 0.98)
    q.box(0.0, 0.0, 14.237, 3.733, 0.426, 15.581, NIGHT, True, 0.158, 2)
    q.box(0.0, -0.173, 14.508, 3.036, 0.426, 14.177, GLAZE)
    for x in (-1.71, 1.71):
        q.box(x, -0.156, 14.25, 0.431, 0.883, 15.37, VEIN, True, 0.123)
        q.box(x, -0.621, 14.222, 0.083, 0.127, 12.89, m.brass)
    for j in range(7):
        q.box(
            (j - 3) * 0.442, -0.426, 13.684, 0.139, 0.276, 12.626 - (j - 3) ** 2 * 0.273, m.brass if j % 3 else VEIN
        )
    for h in (7.736, 19.949, 20.513):
        q.box(0.0, -0.34, h, 3.629, 0.572, 0.374, STONE, False, 0.12)
        q.box(0.0, -0.599, h - 0.083, 3.431, 0.224, 0.077, m.lit)
    # Doors have protected sightlines, even when standing in the deep
    # shade of the drum. Cast the reveal on the public side of the shutter.
    p = m.moved(6.87, 2.704)
    p.box(0.038, 0.01, 10.187, 0.21, 1.558, 8.172, m.bronze)
    for j in range(7):
        p.box(0.003, -0.657 + j * 0.219, 10.18, 0.324, 0.086, 7.713, TILE)
    for h in (6.556, 12.666, 14.12):
        p.box(0.0, 0.0, h, 0.341, 1.629, 0.222, VEIN)
        p.box(-0.176, 0.0, h - 0.056, 0.061, 1.372, 0.038, m.lit)
    # Side jamb beside the threshold. A pair of raised, metal insets
    # are part of the stone, not a usable object or directional sign.
    for h, mat in ((7.94, m.brass), (8.313, m.bronze)):
        p.box(-0.156, 0.083, h, 0.132, 1.129, 0.143, mat)


def edge(m, west):
    panel(m, 23.046, -55.977, 0.0, 24.126, 2.0, 1)
    panel(m, 59.819, -55.952, 0.0, 17.658, 2.003, 3)
    panel(m, 69.027, -48.79, 90.0, 13.712, 2.021, 2)
    if west:
        # Broaden the run past the existing overhanging return. The last
        # 3.5 metres merge with the rear landing before the turn.
        plate(m, 69.167, -4.483, -0.061, 0.994, 46.22, 2.08, STONE, True, 0.046, 0.167)
        plate(m, 69.943, 21.497, -0.045, 2.873, 3.597, 2.062, AGED, True, 0.093, 0.197)
        panel(m, 69.639, -3.877, 90.0, 41.976, 2.027, 3)
        for i in range(16):
            slab(m, 67.976, -26.982 + i * 3.07, 2.025, 2.168, 0.041, 0.054, NIGHT)
    else:
        panel(m, 69.057, -5.179, 90.0, 42.641, 2.027, 3)
    panel(m, 65.023, 6.397, 90.0, 26.171, 4.002, 3)
    panel(m, 59.002, 7.965, 90.0, 25.515, 5.997, 2)
    # Light paving bosses cap the cheek walls. Join them with two
    # asymmetrical narrow brass bands tracing the garden-edge walk.
    for k in range(9):
        y = -25.309 + 5.439 * k
        q = m.moved(69.293 if west else 68.684, y)
        plate(q, 0.0, 0.0, 1.915, 0.593, 0.697, 0.384, STONE, True, 0.047, 0.134)
        plate(q, 0.0, 0.0, 2.272, 0.503, 0.628, 0.092, NIGHT, False, 0.024, 0.119)
        plate(q, 0.0, 0.0, 2.313, 0.421, 0.556, 0.119, m.lit, False, 0.027, 0.126)
        plate(q, 0.0, 0.0, 2.384, 0.524, 0.617, 0.118, m.bronze, False, 0.039, 0.106)
    for x in (69.122, 68.708) if west else (68.525, 68.069):
        slab(
            m,
            x,
            -3.987 if west else -2.173,
            2.029 + 0.004 * (x < 68.97) if west else 2.013 + 0.005 * (x < 68.21),
            0.092,
            45.471 if west else 48.298,
            0.029,
            m.brass if x > (68.97 if west else 68.3) else TILE,
        )


def build(m):
    for s in (-1.0, 1.0):
        q = m.moved(side=s)
        returns(q)
        edge(q, s < 0.0)
    panel(m, -42.99, -55.949, 0.0, 14.619, 2.001, 1)
    panel(m, 69.014, -35.306, 90.0, 13.047, 2.005, 0)
    panel(m, 69.024, 27.732, 90.0, 21.875, 2.001, 0)
