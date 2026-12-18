"""Cut stone hoods, screened lights and warm-air extractors in the side walls."""

from math import cos, pi, sin

import numpy as np

from ..kharis_street.sections import boss, rim
from ..kharis_windworks.clay import path
from .bench import louvers, panel, plank, rail, rosette, vent


def _key(p, a, b, back, front, reach, coat):
    """One tapered voussoir, separating neighbouring stones by a narrow joint."""
    rows = []
    for t in np.linspace(a, b, 5):
        rows.append(
            [
                (x * cos(t), y, z * sin(t))
                for x, y, z in (
                    (back, 0.03, 0.833),
                    (back, reach, 0.833),
                    (front, reach, 1.038),
                    (front, 0.03, 1.038),
                )
            ]
        )
    # For an arch going from right to left, Y cross radial points clockwise.
    p.loft(np.asarray(rows)[:, ::-1], coat, smooth=False)


def vault(p, low, h, colour):
    # The hood has three separate arrises. A low internal return into
    # the backing around the panel avoids a thin, unsupported outer lip.
    vent(p, 2.638, low + 0.081, h, 0.852, 0.153, 0.194, "adobe")
    rail(p, 3.128, low, h, 1.014, 0.113, 0.409, 0.313, "adobe", 0.049)
    rail(p, 2.769, low + 0.06, h, 0.891, 0.249, 0.154, 0.302, "lime", 0.028)
    rail(p, 2.565, low + 0.078, h, 0.804, 0.166, 0.089, 0.107, colour, 0.012)
    for j in range(13):
        a, b = pi * j / 13.0, pi * (j + 1) / 13.0
        mat = "lime" if j % 3 == 0 else "sand"
        _key(
            p.place((0.0, 0.0, h)),
            a + 0.007,
            b - 0.007,
            1.350,
            1.527,
            0.453 + 0.013 * np.sin(j * 8.0),
            mat if j != 6 else colour,
        )
    for s in (-1.0, 1.0):
        q = p.place((1.474 * s, 0.0, 0.0))
        panel(q, 0.0, 0.186, 0.5 * (h + low), 0.359, 0.432, h - low + 0.056, "sand", 0.049, 0.019, 2)
        panel(q, 0.0, 0.274, h - 0.176, 0.448, 0.369, 0.334, "lime", 0.045, 0.012, 2)
        q.tile((0.0, 0.245, h - 0.246), (0.483, 0.564, 0.086), colour, 0.031, 0.007, 1)
        rosette(q, 0.0, 0.46, h - 0.104, 0.119, "sand", 4)
        panel(q, 0.0, 0.169, low + 0.091, 0.481, 0.446, 0.376, "sand", 0.076, 0.029, 2)
    p.tile((0.0, 0.186, low), (3.481, 0.469, 0.19), "sand", 0.068, 0.022, 3)
    p.tile((0.0, 0.256, low - 0.049), (3.254, 0.531, 0.086), colour, 0.047, 0.012, 2)
    p.tile((0.0, 0.226, low + 0.12), (3.561, 0.555, 0.103), "lime", 0.078, 0.022, 2)


def _rotor(p, r):
    # Build the aerofoil as a twisted rib with two rounded edges.
    for j in range(11):
        q = p.place(yaw=j * 360.0 / 11.0)
        line = np.linspace(0.0, 1.0, 8)
        rings = []
        for u in line:
            x = 0.178 + 0.78 * u
            y = -0.043 - 0.115 * u + 0.3 * u * u
            w = 0.124 + 0.088 * np.sin(u * 2.3)
            ca = cos(1.49 - u)
            sa = sin(1.49 - u)
            rings.append(
                [
                    (r * x, r * (y + ca * a - sa * b), r * (sa * a + ca * b))
                    for a, b in (
                        (w, 0.0),
                        (0.69 * w, 0.022),
                        (-0.82 * w, 0.025),
                        (-w, 0.0),
                        (-0.65 * w, -0.013),
                        (0.51 * w, -0.017),
                    )
                ]
            )
        q.loft(rings, "bronze")
    p.disc((0.0, 0.0, 0.0), r * 0.223, 0.259, "iron", 22, 0.019)
    boss(p, (0.0, 0.0, 0.11), r * 0.201, "clay", 5)


def extractor(work):
    """Wind reel with fixed vanes, strap guards and a clamped lower return."""
    p = work.art
    q = p.place((0.0, 0.0, 3.32))
    # Lower datum just above the cross tie. The finished upper edge
    # stays below the existing soffit, including the original metal band.
    vault(q, 0.474, 2.477, "clay")
    for j in range(3):
        x = (j - 1) * 0.79
        panel(q, x, 0.183, 0.895, 0.747, 0.107, 0.554, "iron", 0.051, 0.01, 2)
        for u in np.linspace(-0.29, 0.29, 5):
            panel(q, x + u, 0.246, 0.892, 0.081, 0.105, 0.483, "bronze", 0.023, 0.004, 1)
    # Soft return pipes from the filter plenum to the high field sockets.
    for s in (-1.0, 1.0):
        x = 1.111 * s
        r = q.place(mirror=s < 0.0)
        r.tube(
            np.concatenate(
                (
                    path(
                        (0.874, 0.115, 0.657),
                        (1.077, 0.351, 0.657),
                        (1.083, 0.471, 0.746),
                        (1.083, 0.471, 1.039),
                        n=10,
                    ),
                    path(
                        (1.083, 0.471, 1.858),
                        (1.083, 0.466, 2.24),
                        (0.896, 0.432, 2.232),
                        (0.741, 0.373, 2.25),
                        n=10,
                    ),
                )
            ),
            0.076,
            "bronze",
            10,
        )
        panel(q, x, 0.349, 1.56, 0.186, 0.394, 0.135, "iron", 0.026, 0.005, 1)
        rosette(q, x, 0.548, 1.566, 0.051, "brass", 6)
    y, z = 0.272, 2.153
    f = q.front(0.0, y, z)
    f.disc((0.0, 0.0, -0.103), 1.009, 0.152, "iron", 40, 0.018)
    _rotor(f.place((0.0, 0.0, 0.071)), 0.968)
    rim(f, 1.035, 0.079, 0.122, 0.418, "clay", 40)
    rim(f, 1.078, 0.153, 0.314, 0.088, "bronze", 40)
    rim(f, 1.004, 0.054, 0.362, 0.054, "brass", 40)
    for deg in (0, 60, 120):
        t = f.place(yaw=deg)
        plank(t, 0.0, 0.0, 0.338 + deg * 0.00013, 1.943, 0.065, 0.074, "iron")
        for s in (-1.0, 1.0):
            t.disc((0.956 * s, 0.0, 0.379), 0.049, 0.057, "brass", 8, 0.005)
    rim(f, 0.662, 0.035, 0.344, 0.086, "iron", 32)
    rim(f, 0.366, 0.043, 0.358, 0.074, "iron", 28)
    boss(f, (0.0, 0.0, 0.405), 0.26, "clay", 6)
    for j in range(7):
        a = j * pi / 6.0
        r = q.place((1.007 * cos(a), 0.691, z + 1.007 * sin(a)))
        rosette(r, 0.0, -0.038, 0.0, 0.035, "brass", 6)


def comb(work, warm=False):
    """A wall thickness of shaded galleries behind three staggered upper lights."""
    p = work.art
    q = p.place((0.0, 0.0, 3.357))
    colour = "clay" if warm else "blue"
    vault(q, 0.549, 2.267, colour)
    for j in range(3):
        shape = q.place(((j - 1) * 0.827, 0.0, 0.0))
        springline = 2.431 if j == 1 else 2.027
        vent(shape, 0.752, 0.875, springline, 0.375, 0.199, 0.112, "iron")
        rail(shape, 0.754, 0.817, springline, 0.367, 0.228, 0.099, 0.141, "timber", 0.011)
        louvers(shape, 0.706, 0.251, springline - 0.014, 0.908, 0.129, 31.0, "timber")
        for u in np.linspace(-0.222, 0.222, 3):
            x = float(u)
            plank(shape, x, 0.277, springline + 0.114, 0.042, 0.044, 0.359, "bronze")
        for z in (0.987, springline - 0.067):
            plank(shape, 0.0, 0.327, z, 0.781, 0.064, 0.059, "bronze")
        # A pivot closed by the last board on the right.
        for s in (-1.0, 1.0):
            rosette(shape, 0.342 * s, 0.358, springline - 0.067, 0.047, colour, 6)
    # A trough and three wooden joists beneath it.
    q.tile((0.0, 0.317, 0.664), (2.842, 0.676, 0.242), "adobe", 0.161, 0.043, 3)
    q.tile((0.0, 0.348, 0.79), (2.911, 0.709, 0.104), colour, 0.081, 0.014, 3)
    for x in (-1.078, 0.0, 1.078):
        q.tile((x, 0.317, 0.393), (0.183, 0.794, 0.206), "timber", 0.033, 0.005, 1)
        q.brace((x, 0.041, 0.082), (x, 0.632, 0.334), 0.136, 0.126, "timber", bevel=0.008)
        rosette(q, x, 0.712, 0.396, 0.054, "bronze", 6)


def pantry(work):
    """A pale, hooded ventilator sited above the shutters of low workshops."""
    p = work.art
    panel(p, 0.0, 0.046, 3.591, 3.42, 0.146, 1.028, "lime", 0.213, 0.04, 4)
    for j in (-1.0, 1.0):
        q = p.place((j * 0.787, 0.0, 3.608))
        plate = q.front()
        plate.polygon(
            [(-0.639, -0.289), (-0.729, 0.0), (-0.593, 0.268), (0.639, 0.268), (0.733, 0.0), (0.639, -0.289)],
            0.063,
            0.152,
            "iron",
        )
        for z in (-0.217, -0.108, 0.0, 0.108, 0.207):
            plank(
                q.place((0.0, 0.181, z), roll=-30.0), 0.0, 0.0, 0.0, 1.421 - 0.71 * abs(z), 0.173, 0.042, "timber"
            )
        plank(q, 0.0, 0.274, 0.0, 0.067, 0.061, 0.633, "bronze")
    p.tile((0.0, 0.10, 3.179), (3.286, 0.319, 0.112), "clay", 0.031, 0.007, 2)
    for x in (-1.479, 0.0, 1.479):
        p.brace((x, 0.006, 3.851), (x, 0.472, 4.057), 0.108, 0.09, "timber", bevel=0.01)
        p.tile((x, 0.251, 4.069), (0.146, 0.64, 0.126), "timber", 0.018, 0.005, 1)
        rosette(p, x, 0.57, 4.076, 0.044, "bronze", 6)
    p.place((0.0, 0.239, 4.198), roll=-8.0).tile((0.0, 0.0, 0.0), (3.581, 0.682, 0.154), "sand", 0.084, 0.021, 3)
    p.tile((0.0, 0.515, 4.181), (3.531, 0.133, 0.092), "clay", 0.039, 0.009, 2)
