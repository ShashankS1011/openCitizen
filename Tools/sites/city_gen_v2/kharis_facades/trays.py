"""Goods at the masonry sills of the working shops.

All visible stock remains below the published openings. Tall pressure
gear goes with the high sills of the workshops. The low tea shop carries
shallow, covered tea jars, spare cup stacks and the potter's copper trays.
"""

from math import pi

import numpy as np

from ..kharis_street.sections import rim
from ..kharis_windworks.clay import path, point
from .bench import panel, plank, rosette, stone


def _counter(work, h, glaze, wide=False):
    p, c = work.art, work.body
    w = 3.23 if wide else 2.763
    stone(
        p,
        0.0,
        -0.069,
        w,
        0.621,
        [
            (-1.733, 0.941, 0.984, 0.092),
            (-0.195, 0.926, 0.917, 0.078),
            (h - 0.146, 0.899, 0.911, 0.069),
            (h - 0.099, 0.97, 0.964, 0.085),
        ],
        ["sand", "sand", glaze],
    )
    p.tile((0.0, 0.237, h - 0.104), (0.979 * w, 0.616, 0.097), glaze, 0.093, 0.014, 2)
    p.tile((0.0, 0.258, h - 0.034), (w, 0.673, 0.068), "timber", 0.064, 0.013, 3)
    if h > 0.25:
        # Recessed veneer flanked by fired plugs under the projecting lip.
        panel(p, 0.0, 0.495, h - 0.272, w * 0.633, 0.058, 0.15, "timber", 0.044, 0.009, 2)
        for k in range(7):
            rosette(p, (k - 3) * w * 0.081, 0.524, h - 0.274, 0.043 if k % 3 else 0.06, glaze, 4)
        for s in (-1.0, 1.0):
            rosette(p, w * 0.392 * s, 0.49, h - 0.254, 0.079, "timber", 6)
            rosette(p, w * 0.392 * s, 0.511, h - 0.254, 0.053, "brass", 6)
    plank(c, 0.0, 0.259, (h - 1.675) * 0.5, w * 0.963, 0.586, h + 1.663, "iron")


def _gourd(p, x, y, r, h, coat, band):
    # Unequal neck diameters and a double ring impressed below the glaze.
    shape = [
        (-0.004, 0.68),
        (0.063, 0.81),
        (0.388, 1.0),
        (0.671, 0.956),
        (0.811, 0.744),
        (0.87, 0.417),
        (0.97, 0.412),
    ]
    q = p.place((x, y, 0.0))
    q.pot((0.0, 0.0, 0.0), [(z * h, a * r) for z, a in shape], coat, 18)
    q.disc((0.0, 0.0, 0.622 * h), 0.981 * r, 0.069 * h, band, 18, 0.004)
    q.disc((0.0, 0.0, 0.696 * h), 0.946 * r, 0.029 * h, band, 18, 0.001)
    q.disc((0.0, 0.0, 0.967 * h), 0.5 * r, 0.062 * h, band, 15, 0.002)
    q.disc((0.0, 0.0, 0.995 * h), 0.32 * r, 0.051 * h, "timber", 11, 0.003)
    return q


def _cups(p, x, y, r, h, n, coat, trim):
    q = p.place((x, y, 0.0))
    for k in range(n):
        z = 0.041 * k
        # Nested cups share a broad shoulder. Only the top cup is hollow.
        u = q.place((0.0, 0.0, z))
        u.pot((0.0, 0.0, 0.0), [(-0.008, r * 0.613), (0.037, 0.823 * r), (h - 0.005, r), (h, r)], coat, 17)
        u.disc((0.0, 0.0, h - 0.009), r * 1.024, 0.015, trim, 17, 0.002)
        if k == n - 1:
            rim(u, r, 0.013, h + 0.014, 0.041, coat, 17)
            u.disc((0.0, 0.0, h + 0.004), r - 0.012, 0.013, "timber", 17, 0.002)
    return 0.041 * (n - 1) + h + 0.038


def _pallet(p, c, x, y, z, w, d, h):
    plank(c, x, y, z + 0.5 * h, w, d, h, "iron")
    p.tile((x, y, z + 0.011), (w, d, 0.027), "bronze", 0.053, 0.008, 2)


def tea(work):
    p, c = work.art, work.body
    _counter(work, 0.297, "clay", True)
    q = p.place((0.0, 0.0, 0.297))
    for x in (-1.29, -0.894):
        _gourd(q, x, 0.276, 0.182, 0.412 if x < -1.0 else 0.367, "clay", "slip")
    for x, y, h in ((-0.577, 0.158, 0.304), (-0.293, 0.144, 0.261), (-0.524, 0.403, 0.234)):
        _gourd(q, x, y, 0.117, h, "slip", "clay")
    plank(c, -0.796, 0.258, 0.458, 1.264, 0.418, 0.352, "iron")
    _pallet(p, c, 0.225, 0.242, 0.294, 0.994, 0.447, 0.247)
    u = q.place((0.0, 0.0, 0.022))
    for j in range(5):
        x = 0.212 + (j - 2) * 0.173
        _cups(u, x, 0.214, 0.079, 0.071, 2 + j % 3, "slip" if j != 2 else "clay", "bronze")
    _pallet(p, c, 1.116, 0.256, 0.294, 0.645, 0.435, 0.323)
    for x, h in ((0.964, 0.304), (1.255, 0.249)):
        _gourd(u, x, 0.254, 0.132, h, "lagoon", "brass")


def cups(work):
    p, c = work.art, work.body
    _counter(work, 0.303, "clay")
    for x in (-0.718, 0.595):
        _pallet(p, c, x, 0.266, 0.301, 1.075, 0.421, 0.212)
    q = p.place((0.0, 0.0, 0.324))
    for i, x in enumerate((-0.986, -0.764, -0.538, -0.329)):
        _cups(q, x, 0.172, 0.097, 0.081, (2, 3, 4, 2)[i], "clay", "slip")
    for j, x in enumerate((0.214, 0.472, 0.701, 0.955)):
        _gourd(q, x, 0.197, 0.098, 0.208 if j % 2 else 0.232, "clay" if j % 2 else "slip", "lagoon")
    for x in (-0.91, -0.41, 0.471, 0.691, 0.972):
        _cups(q, x, 0.37, 0.081, 0.065, 1, "slip", "clay")


def _cylinder(p, at, r, h, coat, glaze):
    q = p.place(at)
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.022, r * 0.912),
            (0.041, r),
            (0.072, r * 0.929),
            (h - 0.108, r * 0.941),
            (h - 0.074, r),
            (h - 0.035, r * 0.919),
            (h - 0.015, r * 0.706),
        ],
        ["bronze", coat, coat, glaze, coat, "bronze"],
        18,
    )
    for z in (0.054, h - 0.106):
        q.disc((0.0, 0.0, z), r * 1.034, 0.019, "brass", 18)
    q.disc((0.0, 0.0, h - 0.018), r * 0.69, 0.043, "bronze", 13)
    q.rod((-0.051, 0.0, h + 0.019), (0.051, 0.0, h + 0.019), 0.018, glaze, 8)
    return q


def distiller(work):
    """Closed ceramic drinking cisterns shared by the clinic and public bar."""
    p, c = work.art, work.body
    _counter(work, 0.208, "lagoon", True)
    for j in range(2):
        x = 0.749 if j else -0.655
        q = p.place((x, 0.0, 0.201))
        q.tile((0.0, 0.241, 0.083), (1.318, 0.431, 0.198), "slip", 0.082, 0.031, 3)
        q.tile((0.0, 0.248, 0.169), (1.303, 0.461, 0.066), "lagoon", 0.084, 0.012, 2)
        for s in (-1.0, 1.0):
            t = s * 0.413
            _cylinder(q, (t, 0.241, 0.176), 0.166, 0.163, "slip", "lagoon")
        panel(q, 0.0, 0.444, 0.092, 0.439, 0.053, 0.111, "bronze", 0.037, 0.009, 2)
        for a in (-0.141, 0.0, 0.141):
            rosette(q, a, 0.472, 0.094, 0.028, "brass", 6)
        loop = path(
            (-0.21, 0.264, 0.157), (-0.228, 0.264, 0.407), (0.228, 0.264, 0.407), (0.211, 0.264, 0.157), n=13
        )
        q.tube(loop, 0.027, "bronze", 9)
        plank(c, x, 0.241, 0.342, 1.314, 0.424, 0.304, "iron")


def spools(work):
    """Two returned exchange modules, cable on a bobbin and stacks of spare fins."""
    p, c = work.art, work.body
    _counter(work, 0.432, "clay")
    q = p.place((0.0, 0.0, 0.426))
    for x, h in ((-0.991, 0.424), (-0.566, 0.363)):
        _cylinder(q, (x, 0.252, 0.0), 0.193, h, "lagoon", "bronze")
    for i, x in enumerate((-0.173, 0.183)):
        r = 0.141 if i else 0.161
        for k in range((5, 3)[i]):
            q.disc((x, 0.256, 0.017 + k * 0.053), r, 0.049, "bronze", 19, 0.005)
            q.disc((x, 0.256, 0.044 + k * 0.053), r * 0.78, 0.017, "brass", 14, 0.002)
        q.disc((x, 0.254, 0.156), r * 0.39, 0.342, "iron", 12)
    plank(c, -0.47, 0.254, 0.609, 1.416, 0.33, 0.37, "iron")
    q.tile((0.856, 0.236, 0.056), (0.669, 0.404, 0.127), "bronze", 0.041, 0.006, 2)
    # The spool lies in two stretcher sockets. Both flanges sit in the studs.
    u = q.place((0.857, 0.267, 0.253), pitch=90.0)
    for z in (-0.237, 0.237):
        u.disc((0.0, 0.0, z), 0.207, 0.023, "lagoon", 20)
        u.disc((0.0, 0.0, z), 0.094, 0.049, "bronze", 16)
    u.disc((0.0, 0.0, 0.0), 0.152, 0.473, "iron", 22)
    a = np.linspace(0.0, 20.0 * pi, 145)
    u.tube(point(np.cos(a) * 0.164, np.sin(a) * 0.164, np.linspace(-0.206, 0.205, len(a))), 0.021, "brass", 7)
    plank(c, 0.856, 0.252, 0.599, 0.618, 0.386, 0.392, "iron")


def grate(work):
    """Shallow slotted plinth under the low avionics glazing."""
    p = work.art
    for i in (-1.0, 1.0):
        q = p.place((i * 0.931, 0.0, 0.145))
        panel(q, 0.0, 0.022, 0.0, 1.832, 0.124, 0.356, "sand", 0.048, 0.016, 3)
        panel(q, 0.0, 0.096, 0.0, 1.671, 0.067, 0.269, "bronze", 0.044, 0.008, 2)
        panel(q, 0.0, 0.132, 0.0, 1.586, 0.028, 0.175, "iron", 0.046, 0.005, 2)
        for x in np.linspace(-0.643, 0.651, 14):
            plank(q.place((x, 0.149, 0.0), pitch=31.0), 0.0, 0.0, 0.0, 0.035, 0.045, 0.236, "brass")
        for s in (-1.0, 1.0):
            rosette(q, s * 0.854, 0.087, 0.0, 0.038, "clay", 6)
