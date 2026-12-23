"""Closed-loop coolant recovery plant with a pressure vessel and fin stack."""

from __future__ import annotations

from .parts import GRATE, cubic, skid, switchbox


def separator(m):
    """Oil separator on a lifting ring, with a removable top dome."""
    p = m.moved(-1.579, 0.236)
    p.box(0.0, 0.0, 0.371, 1.531, 1.761, 0.189, m.graphite, cut=0.122)
    p.lathe(
        [
            (0.422, 0.673),
            (0.508, 0.722),
            (0.681, 0.722),
            (0.877, 0.647),
            (2.278, 0.647),
            (2.393, 0.686),
            (2.526, 0.683),
            (2.658, 0.641),
            (2.777, 0.532),
            (2.869, 0.381),
            (2.915, 0.189),
        ],
        m.blue,
        32,
    )
    p.drum(0.0, 0.0, 1.477, 0.727, 0.727, 2.363, -1, 14, True)
    p.drum(0.0, 0.0, 2.765, 0.513, 0.513, 0.347, -1, 12, True)
    for h in (0.621, 0.864, 1.976, 2.434):
        p.ring(0.0, 0.0, h, 0.731, 0.731, 0.096, 0.097, m.graphite, 26)
        p.ring(0.0, 0.0, h + 0.033, 0.739, 0.739, 0.032, 0.027, m.steel, 26)
    for i in range(12):
        v = p.moved(yaw=30.0 * i)
        v.box(0.646, 0.0, 1.418, 0.088, 0.069, 1.161, m.slate)
        v.box(0.693, 0.0, 2.494, 0.113, 0.095, 0.134, m.graphite, cut=0.024)
        v.drum(0.691, 0.0, 2.571, 0.047, 0.047, 0.04, m.steel, 6)
    p.drum(0.0, 0.0, 2.913, 0.236, 0.236, 0.143, m.tire, 14)
    p.drum(0.0, 0.0, 2.997, 0.181, 0.181, 0.144, m.bronze, 14)
    for side in (-1.0, 1.0):
        p.elevation(0.417 * side, 0.0, 2.827).ring(0.0, 0.0, 0.0, 0.17, 0.17, 0.075, 0.109, m.slate, 14)
    # Feed and return lines saddle the head. Offset their elbows in depth.
    for i, y in enumerate((0.391, 0.08)):
        h = 2.996 - i * 0.075
        points = cubic(
            (-1.559, y, h), (-1.116, y, h + 0.227), (-0.558, y, h + 0.234), (-0.240, y, h + 0.146), 8
        )
        points += [(-0.127, y, h + 0.057), (-0.088, y, h - 0.022), (-0.087, y, 2.726)]
        m.cable(points, 0.183, m.bronze if not i else m.steel, 9)
        m.drum(-0.087, y, 2.829, 0.128, 0.128, 0.122, m.slate, 10)
    m.box(-0.087, 0.156, 2.621, 0.472, 0.892, 0.36, m.graphite, cut=0.085)
    m.box(-0.087, 0.55, 2.63, 0.307, 0.126, 0.186, m.orange, cut=0.036)
    m.solid(-0.087, 0.159, 2.586, 0.469, 0.869, 0.387, cut=0.054)
    m.solid(-0.825, 0.237, 2.992, 1.449, 0.51, 0.487, cut=0.124)


def pump(m):
    """Front pump housing, recessed handwheel and analogue pressure gauge."""
    p = m.elevation(-1.567, -0.713, 1.003)
    p.lathe(
        [(-0.662, 0.483), (-0.376, 0.479), (-0.269, 0.571), (0.349, 0.571), (0.428, 0.529), (0.461, 0.435)],
        m.slate,
        24,
    )
    p.drum(0.0, 0.0, 0.13, 0.584, 0.584, 0.757, -1, 12, True)
    for z in (0.001, 0.314):
        p.ring(0.0, 0.0, z, 0.612, 0.612, 0.086, 0.063, m.graphite, 22)
    for i in range(12):
        q = p.moved(yaw=30.0 * i)
        q.box(0.569, 0.0, 0.171, 0.108, 0.061, 0.259, m.steel)
        q.drum(0.477, 0.0, 0.417, 0.042, 0.042, 0.062, m.tire, 6)
    p.drum(0.0, 0.0, 0.457, 0.41, 0.41, 0.037, m.tire, 20)
    p.drum(0.0, 0.0, 0.513, 0.151, 0.151, 0.166, m.bronze, 14)
    for i in range(5):
        q = p.moved(yaw=72.0 * i)
        q.beam((0.089, 0.0, 0.568), (0.343, 0.0, 0.665), 0.056, m.orange, 0.083)
    p.ring(0.0, 0.0, 0.647, 0.392, 0.392, 0.089, 0.087, m.orange, 24)
    p.drum(0.0, 0.0, 0.642, 0.108, 0.108, 0.129, m.steel, 6)
    p.drum(0.0, 0.0, 0.557, 0.404, 0.404, 0.229, -1, 10, True)
    m.box(-1.566, -0.859, 0.453, 0.88, 0.739, 0.33, m.graphite, cut=0.048)
    m.solid(-1.566, -0.871, 0.458, 0.857, 0.739, 0.349)
    # The dial is plumbed directly into the vessel.
    q = m.moved(-1.586, -0.474, 1.97).pitched(-18.0).elevation()
    q.drum(0.0, 0.0, 0.027, 0.278, 0.278, 0.341, m.graphite, 20)
    q.ring(0.0, 0.0, 0.225, 0.251, 0.251, 0.044, 0.074, m.steel, 24)
    q.drum(0.0, 0.0, 0.214, 0.209, 0.209, 0.038, m.tire, 22)
    for j in range(12):
        q.moved(yaw=225.0 - 21.79 * j).box(
            0.168, 0.0, 0.236, 0.042, 0.012, 0.013, m.honey if j > 8 else m.steel
        )
    q.moved(yaw=65.0).box(0.069, 0.0, 0.242, 0.186, 0.019, 0.022, m.orange)
    q.drum(0.0, 0.0, 0.246, 0.036, 0.036, 0.031, m.steel, 8)
    q.drum(0.0, 0.0, 0.044, 0.266, 0.266, 0.383, -1, 10, True)
    m.cable(
        cubic(
            (-1.913, -0.788, 1.433), (-2.229, -0.939, 2.104), (-2.368, -0.567, 2.204), (-1.986, -0.206, 2.173)
        ),
        0.143,
        m.bronze,
        8,
    )


def receiver(m):
    """Cylindrical horizontal receiver on two bents behind the radiator."""
    for x in (-0.285, 1.798):
        m.box(x, 0.456, 0.578, 0.399, 1.544, 0.578, m.graphite, cut=0.112)
        m.solid(x, 0.456, 0.57, 0.365, 1.51, 0.575)
    p = m.section(0.789, 0.562, 1.057)
    shell = [
        (0.0, 0.694),
        (1.084, 0.694),
        (1.227, 0.661),
        (1.354, 0.591),
        (1.468, 0.469),
        (1.553, 0.317),
        (1.602, 0.123),
    ]
    p.lathe([(-a, b) for a, b in shell[:0:-1]] + shell, m.steel, 24)
    p.drum(0.0, 0.0, 0.0, 0.712, 0.712, 2.756, -1, 12, True)
    for side in (-1.0, 1.0):
        p.ring(0.0, 0.0, side * 1.026, 0.763, 0.763, 0.092, 0.119, m.graphite, 20)
        p.ring(0.0, 0.0, side * 1.04, 0.774, 0.774, 0.039, 0.053, m.orange, 20)
        p.drum(0.0, 0.0, side * 1.611, 0.192, 0.192, 0.128, m.bronze, 14)
        p.drum(0.0, 0.0, side * 1.429, 0.483, 0.483, 0.303, -1, 10, True)
    # This duct carries the exchanger and joins it to the tank.
    m.box(0.974, 0.244, 1.863, 2.573, 0.901, 0.597, m.graphite, cut=0.141)
    m.solid(0.974, 0.239, 1.823, 2.532, 0.932, 0.696, cut=0.123)
    for x in (0.047, 1.869):
        m.beam((x, 1.148, 1.078), (x, 0.142, 2.781), 0.154, m.slate, solid=True)
        m.beam((x, 0.702, 1.823), (x, -0.028, 1.894), 0.138, m.bronze)


def exchanger(p):
    """Folded fin packs exposed between two sloping header rails."""
    p.box(0.0, 0.0, 0.0, 2.949, 1.827, 0.413, p.tire, cut=0.12)
    p.box(0.0, 0.0, 0.207, 2.84, 1.701, 0.063, GRATE)
    p.solid(0.0, 0.0, 0.127, 2.994, 1.889, 0.664, cut=0.087)
    for sign in (-1.0, 1.0):
        p.box(0.0, sign * 0.868, 0.16, 2.973, 0.184, 0.554, p.slate, cut=0.051)
        p.box(0.0, sign * 0.868, 0.447, 2.671, 0.072, 0.043, p.graphite)
        p.box(0.129, sign * 0.868, 0.472, 2.174, 0.043, 0.019, p.arc)
        p.box(1.424 * sign, 0.0, 0.077, 0.179, 1.741, 0.632, p.blue, cut=0.055)
        p.box(1.424 * sign, 0.0, 0.414, 0.081, 1.434, 0.054, p.steel)
        for y in (-0.746, 0.746):
            p.drum(1.424 * sign, y, 0.417, 0.071, 0.071, 0.092, p.graphite, 6)
    # Each seam steps forward into its own brass return and catches the sun.
    for i in range(11):
        q = p.moved((i - 5) * 0.245)
        for side in (-1.0, 1.0):
            q.beam((-0.058 * side, -0.789, 0.22), (-0.058 * side, 0.79, 0.22), 0.062, p.bronze, n=7)
        profile = [
            (-0.788, 0.285),
            (-0.665, 0.432),
            (-0.184, 0.436),
            (0.053, 0.369),
            (0.321, 0.442),
            (0.674, 0.442),
            (0.784, 0.305),
        ]
        q.loft(
            [[(-0.038, y, 0.204), (-0.038, y, z), (0.028, y, z), (0.028, y, 0.204)] for y, z in profile],
            p.steel,
        )
        q.box(0.01, 0.523, 0.449, 0.052, 0.258, 0.021, p.orange if not i % 4 else p.graphite)
    # Secondary fins preserve the machinery silhouette from the alley behind.
    for j in range(13):
        p.box(0.2 * (j - 6), 0.0, -0.207, 0.053, 1.658, 0.136, p.slate)
    for y in (-0.392, 0.209):
        p.box(0.0, y, 0.447, 2.752, 0.053, 0.068, p.graphite)
        p.box(0.0, y, 0.478, 2.543, 0.022, 0.017, p.bronze)


def build(m):
    skid(m, 5.082, 2.897)
    separator(m)
    pump(m)
    receiver(m)
    exchanger(m.moved(0.937, -0.445, 2.035).pitched(-14.0).elevation())
    # Quick service panel below the inclined radiator.
    q = m.moved(0.751, -0.749, 0.697)
    q.box(0.0, 0.0, 0.0, 3.077, 0.979, 0.836, m.graphite, cut=0.083)
    q.solid(0.0, -0.035, 0.0, 3.073, 1.039, 0.835, cut=0.082)
    q.box(-0.53, -0.489, 0.0, 1.873, 0.094, 0.656, m.blue, cut=0.038)
    for j in range(8):
        q.box(-0.504, -0.536, -0.217 + j * 0.061, 1.628, 0.022, 0.036, m.slate)
    q.box(0.954, -0.472, 0.0, 0.899, 0.153, 0.764, m.orange, cut=0.073)
    switchbox(q.elevation(0.954, -0.544, 0.0), m.honey)
    for y in (-0.291, 0.414):
        m.box(1.094, y, 0.346, 2.391, 0.127, 0.218, m.tire)
