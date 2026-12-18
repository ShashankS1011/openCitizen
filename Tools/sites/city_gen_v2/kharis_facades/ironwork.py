"""Exposed masonry services and the upturned end shoes of the large street hoods."""

from __future__ import annotations

import numpy as np

from ..kharis_street.sections import boss, ferrule, rim
from ..kharis_windworks.clay import path
from .bench import panel, plank, rosette, spring


def shoe(work):
    """A braced outer clip on the shop visor, clear of the old illumination.

    The flat tie beds 6 mm into the underside. The end fitting turns back
    above the outer rib of the visor, leaving an open slot around the light.
    """
    p = work.art
    core = p.place((0.0, 0.688, -0.074))
    core.tile((0.0, 0.0, 0.0), (0.194, 1.462, 0.16), "timber", 0.047, 0.009, 2)
    panel(p, 0.0, 0.065, -0.207, 0.353, 0.196, 0.388, "sand", 0.062, 0.018, 3)
    panel(p, 0.0, 0.136, -0.273, 0.274, 0.157, 0.269, "clay", 0.085, 0.009, 3)
    rosette(p, 0.0, 0.215, -0.294, 0.097, "brass", 4)
    q = path((0.0, 0.063, -0.239), (0.0, 0.809, -0.439), (0.0, 1.771, -0.177), (0.0, 2.131, -0.283), n=25)
    spring(p, q, 0.17, 0.192, "timber", bevel=0.027, forward=(1.0, 0.0, 0.0))
    for j, y in enumerate((0.384, 1.071, 1.396)):
        panel(p, 0.0, y, -0.179, 0.154, 0.095, 0.312 if j < 2 else 0.247, "bronze", 0.027, 0.009, 1)
    # Narrow fork with a carved cusp. The copper ties are seen
    # against both the underside of the hood and the open lane.
    for s in (-1.0, 1.0):
        x = s * 0.086
        qp = p.place((x, 0.0, 0.0))
        curve = path(
            (0.0, 0.423, -0.248),
            (0.0, 1.214, -0.509),
            (0.0, 1.785, -0.913),
            (0.0, 1.885, -0.266),
            (0.0, 2.145, -0.137),
            n=18,
        )
        qp.tube(curve, 0.036, "bronze", 10)
        t = qp.place((0.0, 1.518, -0.421), pitch=90.0)
        t.disc((0.0, 0.0, 0.0), 0.186, 0.097, "clay", 15, 0.013)
        u = t.place(axes=np.diag([1.0, 1.0, s]))
        boss(u, (0.0, 0.0, 0.053), 0.14, "lime", 6)
    # The short crooked return rises in front of the light. Its ceramic
    # socket has a smaller brass centre on both sides of the alley.
    stem = path((0.0, 1.91, -0.264), (0.0, 2.215, -0.279), (0.0, 2.211, -0.003), (0.0, 2.191, 0.154), n=14)
    spring(p, stem, 0.198, 0.197, "clay", bevel=0.027, forward=(1.0, 0.0, 0.0))
    p.tile((0.0, 2.191, 0.184), (0.299, 0.253, 0.174), "lime", 0.068, 0.021, 3)
    p.tile((0.0, 2.19, 0.154), (0.328, 0.269, 0.057), "clay", 0.068, 0.009, 3)
    panel(p, 0.0, 2.224, -0.137, 0.181, 0.143, 0.367, "bronze", 0.078, 0.009, 3)
    rosette(p, 0.0, 2.299, -0.124, 0.083, "lime", 4)
    rosette(p, 0.0, 2.317, -0.124, 0.047, "brass", 4)


def bypass(work):
    """An old buried cooling line brought to the surface for a repair.

    Three clay collars protect a bent return leg. A bank of ridged
    compression cylinders carries the other side of the circuit. Close
    to the wall, its raised channel occupies only 18 cm of the lane.
    """
    p = work.art
    # A torn path in the original render, closed with different batches
    # of fired brick and warm lime. The soft patch sits behind the metal.
    panel(p, -0.21, 0.006, 1.666, 1.711, 0.069, 1.814, "sand", 0.306, 0.012, 4)
    panel(p, -0.327, 0.026, 1.77, 1.588, 0.054, 1.467, "lime", 0.227, 0.011, 4)
    for x, z, w, coat in (
        (-0.967, 2.367, 0.427, "clay"),
        (-0.738, 2.481, 0.388, "sand"),
        (-1.124, 2.239, 0.366, "sand"),
        (0.685, 0.977, 0.348, "sand"),
        (0.427, 0.871, 0.33, "clay"),
        (0.314, 0.742, 0.382, "sand"),
    ):
        panel(p, x, 0.026, z, w, 0.118, 0.107, coat, 0.033, 0.009, 2)
    # Broad loop anchored at the two upper and lower compression unions.
    path1 = np.concatenate(
        (
            path((-0.553, 0.072, 2.665), (-0.549, 0.099, 2.312), (-0.383, 0.101, 2.313), n=8),
            path((0.613, 0.101, 2.313), (0.966, 0.113, 2.313), (0.966, 0.104, 2.038), n=12),
            path((0.966, 0.104, 1.314), (0.961, 0.104, 1.151), (0.714, 0.097, 1.15), n=10),
            path(
                (-0.377, 0.099, 1.15),
                (-0.559, 0.099, 1.14),
                (-0.547, 0.093, 0.668),
                (-0.539, -0.024, 0.673),
                n=11,
            ),
        )
    )
    p.tube(path1, 0.049, "bronze", 12)
    for z in (1.418, 1.947):
        panel(p, 0.954, 0.039, z, 0.285, 0.151, 0.215, "clay", 0.043, 0.012, 2)
        p.disc((0.966, 0.102, z), 0.074, 0.177, "brass", 12, 0.009)
        p.disc((0.966, 0.103, z), 0.067, 0.083, "lime", 12, 0.009)
    for z in (1.15, 2.313):
        for x in (-0.225, 0.528):
            panel(p, x, 0.048, z, 0.153, 0.149, 0.193, "clay", 0.046, 0.012, 2)
            ferrule(p, (x - 0.097, 0.099, z), (x + 0.097, 0.099, z), 0.071, "bronze", "brass", 11)
    # Small control bogie with three distinct metering barrels.
    panel(p, 0.112, 0.051, 1.751, 0.841, 0.071, 0.913, "iron", 0.119, 0.021, 3)
    for j, x in enumerate((-0.155, 0.112, 0.379)):
        q = p.place((x, 0.107, 1.748))
        q.disc((0.0, 0.0, -0.019), 0.033, 1.162, "bronze", 11)
        for z in (-0.364, -0.285, 0.267, 0.344):
            q.disc((0.0, 0.0, z), 0.065, 0.063, "brass", 11, 0.005)
        panel(q, 0.0, 0.0, 0.0, 0.17, 0.093, 0.543, "lime" if j == 1 else "clay", 0.061, 0.012, 3)
        panel(q, 0.0, 0.044, 0.0, 0.11, 0.033, 0.38, "iron", 0.045, 0.006, 2)
        for z in np.linspace(-0.122, 0.122, 5):
            plank(q, 0.0, 0.063, z, 0.083, 0.021, 0.023, "brass")
    # Recessed air-release wheel with four spokes, supported from the
    # main line. Only two old mounting straps survive below it.
    panel(p, -0.547, 0.042, 2.586, 0.397, 0.152, 0.284, "sand", 0.066, 0.014, 2)
    panel(p, -0.547, 0.053, 1.498, 0.292, 0.156, 1.396, "bronze", 0.084, 0.019, 3)
    for z in (1.193, 1.882):
        panel(p, -0.604, 0.067, z, 0.513, 0.125, 0.115, "clay", 0.042, 0.011, 2)
        rosette(p, -0.798, 0.126, z, 0.039, "brass", 6)
    f = p.front(-0.719, 0.102, 1.761)
    f.disc((0.0, 0.0, -0.02), 0.25, 0.076, "iron", 22, 0.009)
    rim(f, 0.249, 0.041, 0.037, 0.064, "clay", 22)
    for a in (31.0, 121.0):
        plank(f.place(yaw=a), 0.0, 0.0, 0.033, 0.437, 0.028, 0.036, "brass")
    boss(f, (0.0, 0.0, 0.041), 0.089, "bronze", 5)
