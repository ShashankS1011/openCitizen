"""Sand trap with a removable fin rack and a counterflow cooler.

The heavy casting is strapped to two piers on a sloping sill. A double
return bend carries the condensate to the second stage. Both lines seat
in the wall. Trim and pulled sheet fold over the hot upper edge.
"""

import numpy as np

from ..kharis_street.sections import boss, ferrule, rim
from ..kharis_windworks.clay import path
from .bench import bay, panel, plank, rosette


def _drum(p, glaze):
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.334, 0.296),
            (0.417, 0.393),
            (0.518, 0.452),
            (0.791, 0.452),
            (0.842, 0.396),
            (1.064, 0.409),
            (1.135, 0.479),
            (1.295, 0.483),
            (1.597, 0.484),
            (1.7, 0.466),
            (1.786, 0.398),
            (2.136, 0.394),
            (2.281, 0.414),
            (2.335, 0.442),
            (2.407, 0.436),
            (2.465, 0.391),
            (2.548, 0.322),
            (2.623, 0.166),
        ],
        [
            "iron",
            "bronze",
            "clay",
            "brass",
            "slip",
            "bronze",
            "iron",
            "iron",
            "bronze",
            glaze,
            glaze,
            "bronze",
            "brass",
            "slip",
            "slip",
            "slip",
            glaze,
        ],
        24,
    )
    for z, r, coat in (
        (0.525, 0.475, "bronze"),
        (0.789, 0.464, "brass"),
        (1.082, 0.482, glaze),
        (1.18, 0.503, "bronze"),
        (1.699, 0.482, "bronze"),
        (1.756, 0.469, "brass"),
        (1.81, 0.423, glaze),
        (2.252, 0.427, glaze),
        (2.361, 0.472, "bronze"),
    ):
        p.disc((0.0, 0.0, z), r, 0.062, coat, 20, 0.011)
    for j, a in enumerate(np.arange(-7, 8) * 0.20944):
        r = 0.486
        q = p.place((r * np.sin(a), r * np.cos(a), 1.429), yaw=-np.degrees(a))
        q.tile((0.0, 0.0, 0.0), (0.041, 0.11, 0.534), "brass" if j % 3 else "bronze", 0.014, 0.004, 1)
    for sign in (-1.0, 1.0):
        a = sign * 0.232
        p.rod((a, 0.346, 1.784), (a, 0.346, 2.284), 0.032, "bronze", 9)
        for z in (1.866, 2.161):
            p.disc((a, 0.346, z), 0.062, 0.067, "brass", 9, 0.004)
    panel(p, 0.0, 0.407, 2.031, 0.252, 0.107, 0.348, "iron", 0.058, 0.017, 2)
    for z in (1.927, 1.974, 2.021, 2.068, 2.115):
        plank(p, 0.0, 0.469, z, 0.174 if z != 2.115 else 0.118, 0.034, 0.019, "slip" if z < 2.0 else "clay")
    # Curved protective handles at near hand height, separated from the
    # hot castings by a finger span.
    for sign in (-1.0, 1.0):
        p.tube(
            path(
                (sign * 0.435, 0.0, 1.661),
                (sign * 0.67, 0.0, 1.687),
                (sign * 0.613, 0.0, 1.936),
                (sign * 0.362, 0.0, 1.991),
                n=10,
            ),
            0.041,
            "bronze",
            11,
        )
    q = p.front(0.0, 0.461, 0.666)
    boss(q, (0.0, 0.0, 0.0), 0.133, "bronze", 6, tip="brass", shell="iron")


def _rack(p, glaze):
    panel(p, 0.0, 0.138, 1.363, 1.169, 0.352, 1.817, "bronze", 0.129, 0.027, 3)
    panel(p, 0.0, 0.313, 1.406, 0.978, 0.122, 1.618, "iron", 0.086, 0.013, 3)
    for j in range(13):
        z = 0.782 + 0.096 * j
        x = -0.033 if j == 3 else 0.0
        q = p.place((x, 0.415, z), roll=-4.0 if j == 3 else -13.0)
        q.tile((0.0, 0.0, 0.0), (1.041, 0.397, 0.039), glaze if j in (2, 10) else "bronze", 0.051, 0.007, 1)
        plank(q, 0.0, 0.192, 0.0, 0.944, 0.033, 0.026, "brass")
    for x in (-0.415, 0.415):
        for z in (0.716, 1.979):
            panel(p, x, 0.473, z, 0.157, 0.363, 0.198, "bronze", 0.032, 0.008, 2)
        p.rod((x, 0.637, 0.698), (x, 0.637, 2.031), 0.026, "iron", 10)
        for z in (0.771, 1.94):
            p.disc((x, 0.635, z), 0.055, 0.092, "brass", 11, 0.007)
    for z in (0.557, 2.104):
        panel(p, 0.0, 0.432, z, 0.947, 0.384, 0.182, glaze, 0.045, 0.016, 3)
        for x in (-0.283, 0.283):
            rosette(p, x, 0.629, z, 0.053, "bronze", 6)
    # Enamel-faced pressure dial under its own raised shade.
    q = p.front(0.024, 0.584, 1.537)
    q.pot(
        (0.0, 0.0, 0.0),
        [(0.0, 0.182), (0.077, 0.231), (0.156, 0.253), (0.182, 0.215)],
        ["bronze", "iron", "brass"],
        19,
    )
    q.disc((0.0, 0.0, 0.188), 0.205, 0.029, "slip", 21, 0.006)
    rim(q, 0.218, 0.024, 0.205, 0.047, "bronze", 24)
    for t in np.linspace(-1.815, 1.78, 11):
        r = q.place(yaw=np.degrees(t))
        plank(r, 0.0, 0.158, 0.205, 0.016, 0.043, 0.016, "clay" if t < -0.92 else "iron")
    q.rod((-0.121, 0.09, 0.218), (0.057, -0.039, 0.218), 0.011, "iron", 8)
    q.disc((0.0, 0.0, 0.229), 0.038, 0.056, "bronze", 12, 0.003)


def _returns(p, glaze):
    for x, top, r in ((-1.491, 2.313, 0.052), (1.394, 2.571, 0.084), (1.593, 2.196, 0.049)):
        line = np.concatenate(
            (
                path((x, -0.058, 0.477), (x, 0.311, 0.455), (x, 0.323, 0.769), n=8),
                path((x, 0.32, top - 0.39), (x, 0.339, top), (x, -0.051, top), n=9),
            )
        )
        p.tube(line, r, "bronze", 12)
        for z in (0.857, 1.881):
            panel(p, x, 0.14, z, 0.147, 0.364, 0.089, "iron", 0.014, 0.003, 1)
            ferrule(p, (x, 0.321, z - 0.08), (x, 0.321, z + 0.08), r * 1.367, "brass", band=glaze, n=11)
        ferrule(p, (x, -0.037, top), (x, 0.15, top), r * 1.519, glaze, band="bronze")
    p.tube(
        np.vstack(
            [
                path((-0.712, 0.494, 2.58), (-0.724, 0.489, 2.827), (-0.51, 0.482, 2.821), n=8),
                path((0.39, 0.481, 2.827), (0.712, 0.473, 2.823), (0.721, 0.456, 2.365), n=8),
                path((0.721, 0.455, 2.365 - 0.041), (0.729, 0.448, 2.246), (0.735, 0.421, 2.103), n=5),
            ]
        ),
        0.088,
        "bronze",
        11,
    )
    ferrule(p, (-0.318, 0.483, 2.824), (0.211, 0.483, 2.825), 0.121, glaze, band="brass", n=14)
    for s in (-1.0, 1.0):
        p.rod((s * 0.251, 0.493, 0.649), (s * 0.251, 0.493, 1.319), 0.035, "brass", 9)
        p.rod((s * 0.251, 0.493, 0.656), (s * 0.251, 0.119, 0.672), 0.074, "bronze", 9)
        p.rod((s * 0.251, 0.493, 1.292), (s * 0.251, 0.144, 1.295), 0.067, "bronze", 9)


def cooler(work):
    p, c = work.art, work.body
    glaze = "lagoon"
    bay(
        p,
        [
            (-1.673, 1.537, 1.308, 0.707, 0.405),
            (0.084, 1.548, 1.328, 0.694, 0.431),
            (0.174, 1.546, 1.323, 0.747, 0.508),
            (0.229, 1.471, 1.294, 0.738, 0.481),
            (0.407, 1.432, 1.267, 0.719, 0.437),
            (0.464, 1.416, 1.256, 0.71, 0.436),
        ],
        ["sand", "clay", "sand", "sand", "bronze"],
    )
    panel(p, 0.0, 0.094, 1.577, 2.304, 0.296, 2.166, "iron", 0.198, 0.027, 3)
    _drum(p.place((-0.712, 0.494, 0.0)), glaze)
    _rack(p.place((0.631, 0.0, 0.0)), glaze)
    _returns(p, glaze)
    bay(c, [(-1.623, 1.481, 1.264, 0.712, 0.419), (0.457, 1.418, 1.227, 0.704, 0.42)], "iron")
    q = c.place((-0.712, 0.494, 0.0))
    q.pot(
        (0.0, 0.0, 0.0),
        [(0.436, 0.431), (1.079, 0.467), (1.619, 0.51), (2.385, 0.423), (2.621, 0.143)],
        "iron",
        10,
    )
    plank(c, 0.663, 0.302, 1.304, 1.124, 0.638, 1.773, "iron")
    plank(c, 1.484, 0.181, 1.269, 0.259, 0.326, 1.821, "iron")
    plank(c, -1.493, 0.173, 1.223, 0.107, 0.311, 1.673, "iron")


def _cartridge(p, x, r, high, coat):
    q = p.place((x, 0.334, 0.0))
    stem = high - 0.406
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (0.401, 0.756 * r),
            (0.449, 0.942 * r),
            (0.537, r),
            (0.597, 0.943 * r),
            (stem - 0.257, 0.935 * r),
            (stem - 0.199, 0.974 * r),
            (stem - 0.149, r),
            (stem - 0.072, r),
            (stem, 0.871 * r),
            (stem + 0.093, 0.714 * r),
            (stem + 0.117, 0.415 * r),
            (stem + 0.195, 0.387 * r),
        ],
        ["bronze", "brass", "bronze", coat, coat, "clay", "brass", "bronze", coat, coat, "bronze"],
        17,
    )
    for z in (0.642, stem - 0.371):
        q.disc((0.0, 0.0, z), r * 1.019, 0.131, "blue", 17, 0.014)
        q.disc((0.0, 0.0, z + 0.062), r * 1.027, 0.019, "brass", 17, 0.003)
    panel(q, 0.0, 0.929 * r, 1.063, 0.177, 0.063, 0.443, "bronze", 0.071, 0.013, 2)
    panel(q, 0.0, 0.985 * r + 0.013, 1.069, 0.093, 0.051, 0.376, "iron", 0.037, 0.009, 2)
    for j in range(6):
        plank(q, 0.0, 0.989 * r + 0.046, 0.949 + 0.048 * j, 0.068, 0.026, 0.021, "brass" if j < 4 else "clay")
    for d in (-1.0, 1.0):
        a = q.place((d * 0.764 * r, 0.59 * r, 1.157), yaw=d * -51.0)
        a.rod((0.0, 0.0, -0.456), (0.0, 0.0, 0.494), 0.017, "bronze", 8)
    q.tube(
        path((0.0, 0.0, stem + 0.173), (0.0, 0.0, high), (0.0, -0.248, high), (0.0, -0.374, high), n=15),
        0.046,
        "bronze",
        10,
    )
    q.disc((0.0, 0.0, stem + 0.153), r * 0.513, 0.093, "brass", 12, 0.013)
    # Thick port clamp at the wall.
    q.rod((0.0, -0.233, high), (0.0, -0.372, high), 0.123, "blue", 14)


def still(work):
    """The other workshop trades spent ceramic cores for washed cores."""
    p, c = work.art, work.body
    bay(
        p,
        [
            (-1.718, 1.46, 1.271, 0.622, 0.361),
            (0.214, 1.408, 1.212, 0.603, 0.344),
            (0.297, 1.414, 1.215, 0.617, 0.379),
            (0.402, 1.576, 1.362, 0.738, 0.347),
            (0.449, 1.563, 1.351, 0.742, 0.35),
        ],
        ["sand", "blue", "sand", "bronze"],
    )
    panel(p, 0.0, 0.069, 1.397, 3.011, 0.187, 2.116, "bronze", 0.162, 0.023, 3)
    for x, h, r, k in (
        (-0.925, 2.347, 0.313, "slip"),
        (-0.21, 2.588, 0.291, "clay"),
        (0.498, 2.429, 0.308, "slip"),
    ):
        _cartridge(p, x, r, h, k)
        q = c.place((x, 0.332, 0.0))
        q.pot((0.0, 0.0, 0.0), [(0.401, r * 0.942), (h - 0.426, r * 0.96), (h - 0.302, r * 0.612)], "iron", 10)
    # A removable expansion rack leans away from the three pressure lines.
    panel(p, 1.133, 0.236, 1.32, 0.529, 0.409, 1.697, "iron", 0.124, 0.021, 3)
    for j in range(14):
        z = 0.741 + 0.085 * j
        q = p.place((1.122, 0.473, z), roll=-13.0)
        q.tile((0.0, 0.0, 0.0), (0.556, 0.49, 0.05), "bronze", 0.05, 0.007, 2)
        plank(q, 0.0, 0.217, 0.006, 0.481, 0.052, 0.053, "brass" if j % 4 else "blue")
    for z in (0.574, 1.997):
        panel(p, 1.131, 0.452, z, 0.53, 0.562, 0.124, "blue", 0.059, 0.014, 2)
        for x in (0.994, 1.293):
            rosette(p, x, 0.741, z, 0.039, "brass", 6)
    q = p.front(1.103, 0.307, 2.316)
    q.disc((0.0, 0.0, -0.176), 0.217, 0.384, "bronze", 17, 0.017)
    boss(q, (0.0, 0.0, 0.027), 0.191, "blue", 6, shell="iron")
    p.rod((-1.373, 0.672, 1.376), (0.821, 0.672, 1.376), 0.035, "brass", 10)
    for x in (-1.371, -0.546, 0.123, 0.834):
        p.rod((x, 0.124, 1.376), (x, 0.683, 1.376), 0.047, "bronze", 11)
        q = p.front(x, 0.684, 1.376)
        q.disc((0.0, 0.0, 0.0), 0.073, 0.078, "blue", 10, 0.008)
    # The rear rail covers the ports. Two stepped arms tie it into the casting.
    for side in (-1.0, 1.0):
        x = side * 1.324
        p.brace((x, 0.039, 2.147), (x, 0.539, 2.644), 0.098, 0.118, "bronze", bevel=0.019)
        p.tile((x, 0.211, 2.636), (0.187, 0.691, 0.154), "bronze", 0.047, 0.013, 2)
    p.tile((0.0, 0.302, 2.726), (3.16, 0.718, 0.137), "sand", 0.113, 0.027, 3)
    p.tile((0.0, 0.332, 2.711), (3.086, 0.748, 0.069), "blue", 0.056, 0.011, 2)
    bay(c, [(-1.683, 1.414, 1.205, 0.613, 0.342), (0.411, 1.51, 1.303, 0.709, 0.342)], "iron")
    plank(c, 1.126, 0.316, 1.243, 0.492, 0.669, 1.681, "iron")
