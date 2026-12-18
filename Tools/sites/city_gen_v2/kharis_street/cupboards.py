"""Working alcoves for the old street dwellings.

The two recesses have 215 mm usable depth. Their floors are 0.94 m from
the foundation. Leave the little vessel on the west sill and the power
feed in the masonry alone. Only the drying line reaches past the cornice.
"""

from __future__ import annotations

from math import pi
import numpy as np

from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import path, point
from .sections import SIDES, arc, rim, lip, box, boss, cable, ferrule


def _rack(k, levels, timber):
    for x in SIDES:
        lip(k, (x * 0.354, 0.097, 0.748), (0.062, 0.151, 1.462), timber, "bronze", 0.014)
        for z in (0.148, 1.393):
            k.front(x * 0.354, 0.171, z).disc((0.0, 0.0, 0.017), 0.027, 0.041, "brass", n=7)
    for z in levels:
        lip(k, (0.0, 0.149, z - 0.024), (0.778, 0.259, 0.054), timber, "bronze", 0.011)
        for x in SIDES:
            box(k, (x * 0.353, 0.245, z - 0.026), (0.059, 0.097, 0.058), "bronze")
    lip(k, (0.0, 0.133, 1.479), (0.791, 0.249, 0.063), timber, "bronze", 0.013)


def _jar(p, r, h, coat, slip):
    # Bellied and turned in the round, including the tucked-in foot and a
    # wet rim. Each glaze stripe is cut into the profile rather than coplanar.
    prof = (
        (0.0, 0.605),
        (0.059, 0.691),
        (0.101, 0.643),
        (0.188, 0.846),
        (0.327, 0.963),
        (0.412, 0.994),
        (0.521, 1.0),
        (0.656, 0.958),
        (0.723, 0.853),
        (0.808, 0.553),
        (0.834, 0.407),
        (0.906, 0.368),
        (0.924, 0.468),
        (0.967, 0.471),
        (1.0, 0.426),
        (1.0, 0.349),
        (0.939, 0.329),
    )
    c = [coat, slip, coat, coat, coat, slip, coat, slip, coat, coat, coat, "bronze", slip, slip, slip, "bronze"]
    p.pot((0.0, 0.0, 0.0), [(z * h, r * x) for z, x in prof], c, n=14)


def _trays(q, origin, r, n, colors):
    # Stack shallow dishes at slightly irregular pitch. A smaller one sits inside.
    x, y, z = origin
    for j in range(n):
        u = r * (1.0 - j * 0.062)
        k = q.place((x + 0.002 * j, y, z + u * 0.243 * j))
        k.pot(
            (0.0, 0.0, 0.0),
            [
                (0.0, 0.56 * u),
                (0.09 * u, 0.63 * u),
                (0.334 * u, 0.92 * u),
                (0.454 * u, u),
                (0.502 * u, u),
                (0.538 * u, 0.923 * u),
                (0.464 * u, 0.876 * u),
                (0.128 * u, u * 0.554),
            ],
            [colors[j % 2]] * 3 + ["bronze", colors[1 - j % 2], colors[1 - j % 2], colors[j % 2]],
            n=15,
        )


def _hoop(p, r, z, coat):
    p.tube(arc(r, z, 0.0, 360.0, 17), 0.012, coat, n=6, loop=True)


def _rail(q, z, metal):
    cable(q, (-0.367, 0.169, z), (0.371, 0.169, z), 0.026, metal, taps=(0.061, 0.611, 0.939), n=10)
    for x in SIDES:
        q.brace((x * 0.344, 0.017, z + 0.011), (x * 0.344, 0.211, z), 0.06, 0.068, metal, bevel=0.007)


def _flask(q, z, x, color, inner):
    f = q.place((x, 0.154, z))
    f.pot(
        (0.0, 0.0, 0.0),
        [
            (0.0, 0.054),
            (0.021, 0.074),
            (0.072, 0.079),
            (0.154, 0.072),
            (0.17, 0.082),
            (0.194, 0.085),
            (0.209, 0.073),
            (0.178, 0.064),
            (0.044, 0.05),
        ],
        [inner, color, color, inner, "bronze", inner, inner, inner],
        n=13,
    )
    loop = arc(0.055, 0.0, -110.0, 110.0, 12)
    f.tube(point(loop[:, 0] + 0.074, 0.0, loop[:, 1] + 0.117), 0.013, "brass", n=6)


def spring(p):
    """An open tea shop, an uneven stack of dishes and a shelf of working jugs."""
    q = p.place((0.95, 0.0, 0.942))
    _rack(q, (0.067, 0.513, 0.923), "cedar")
    _jar(q.place((-0.162, 0.154, 0.068)), 0.132, 0.389, "slip", "lagoon")
    _jar(q.place((0.112, 0.157, 0.068)), 0.108, 0.334, "clay", "slip")
    for x in (-0.203, 0.026):
        _flask(q, 0.514, x, "lagoon", "slip")
    _trays(q, (0.219, 0.152, 0.516), 0.089, 4, ("slip", "clay"))
    # A shaded basin hung below the cupboard canopy with two connected taps.
    k = q.place((-0.116, 0.164, 0.933))
    k.pot(
        (0.0, 0.0, 0.0),
        [
            (0.0, 0.138, 0.091),
            (0.041, 0.176, 0.107),
            (0.073, 0.178, 0.108),
            (0.232, 0.194, 0.111),
            (0.368, 0.185, 0.107),
            (0.406, 0.14, 0.083),
            (0.417, 0.125, 0.072),
            (0.428, 0.058, 0.047),
        ],
        ["bronze", "brass", "slip", "slip", "lagoon", "brass", "bronze"],
        n=20,
    )
    for z in (0.146, 0.301):
        k.pot((0.0, 0.0, z), [(-0.016, 0.197, 0.115), (0.011, 0.197, 0.115)], "bronze", n=16)
    cable(q, (0.165, 0.151, 0.938), (0.165, 0.151, 1.455), 0.058, "bronze", taps=(0.128, 0.436, 0.86), n=13)
    q.tube(
        path((-0.12, 0.188, 1.368), (0.0, 0.139, 1.485), (0.084, 0.161, 1.288), (0.157, 0.151, 1.302)),
        0.021,
        "brass",
    )
    f = k.front(0.0, 0.124, 0.087)
    boss(f, (0.0, 0.0, 0.0), 0.062, "lagoon", 3, n=10)
    f.tube(
        path((0.0, 0.0, 0.025), (0.0, 0.0, 0.079), (0.0, -0.033, 0.095), (0.0, -0.063, 0.079)),
        0.016,
        "brass",
        n=7,
    )
    _trays(p, (-1.203, 0.148, 0.941), 0.105, 5, ("slip", "lagoon"))
    _flask(p, 0.942, -0.69, "clay", "slip")
    f = p.place((-0.95, 0.0, 0.942))
    _rail(f, 1.401, "bronze")
    lip(f, (0.0, 0.123, 0.714), (0.796, 0.218, 0.049), "cedar", "bronze", 0.012)
    _jar(f.place((0.169, 0.151, 0.736)), 0.116, 0.383, "slip", "clay")
    _jar(f.place((-0.097, 0.159, 0.736)), 0.109, 0.511, "clay", "slip")
    for s in SIDES:
        f.brace((s * 0.289, 0.0, 0.539), (s * 0.289, 0.191, 0.702), 0.039, 0.038, "bronze", bevel=0.004)


def _bolt(k, x, z, coat, second):
    """A rolled length of fabric with a slubbed edge and two retaining belts."""
    p = k.place((x, 0.162, z))
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (0.0, 0.086),
            (0.033, 0.093),
            (0.123, 0.088),
            (0.349, 0.096),
            (0.417, 0.088),
            (0.417, 0.059),
            (0.37, 0.058),
        ],
        [coat, coat, coat, coat, second, coat],
        n=14,
    )
    for b in (0.086, 0.279, 0.312):
        p.disc((0.0, 0.0, b), 0.097, 0.019, second, n=14, b=0.005)


def _linen(q, x, h, width, coat, phase):
    """Looped over a bar at local y=0.169. Lower selvage is pulled by its own weight."""

    def drape(u, v):
        # Long front fall with a curved hook at the top, not a floating panel.
        wr = 0.024 * np.cos(2.13 * pi * u + phase + v * 0.946) + 0.013 * np.sin(5.16 * pi * u - 0.6 * v)
        return point(
            x + width * u * (0.91 + 0.128 * v) + 0.015 * np.sin(phase + 3.76 * v),
            0.222 + wr * (0.78 + 0.41 * v) + 0.038 * np.sin(2.63 * v),
            1.412 - h * v + 0.021 * np.cos(pi * u + phase) * v + 0.032 * u * v,
        )

    u = np.linspace(-1.0, 1.0, 24)[None, :]
    a = drape(u, np.linspace(0.0, 1.0, 12)[:, None])
    hook = drape(u, np.zeros((3, 1)))
    hook[:, :, 1] = np.broadcast_to(np.array([[0.116, 0.164, 0.193]]).T, hook[:, :, 1].shape)
    hook[:, :, 2] = np.broadcast_to(np.array([[1.322, 1.466, 1.461]]).T, hook[:, :, 2].shape)
    cloth(q, np.vstack((hook, a)), coat, 0.011)
    for v in (0.823, 0.86, 0.939):
        q.tube(drape(u, v)[0] + [0.0, 0.009, 0.0], 0.009, "linen", n=5)
    for ix in (0, -1):
        q.tube(a[:, ix], 0.009, "reed", n=5)
    # Twisted fringe with a line of knots.
    for i, v in enumerate(a[-1, 1:-1:3]):
        q.rod(v, v + [0.003, 0.0, -0.052 + 0.006 * (i % 3)], 0.007, "reed", n=5)


def dyer(p):
    q = p.place((0.95, 0.0, 0.942))
    _rack(q, (0.069, 0.558), "bronze")
    for j, c in enumerate(("indigo", "madder", "linen")):
        _bolt(q, 0.207 * (j - 1), 0.069, c, "reed")
    for i in range(4):
        lip(
            q,
            (0.043 - 0.01 * i, 0.169, 0.606 + i * 0.089),
            (0.545 - 0.018 * i, 0.242, 0.091),
            "linen" if i % 2 else "reed",
            "indigo",
            0.025,
        )
    for x in (-0.136, 0.189):
        lip(q, (x, 0.168, 0.756), (0.036, 0.256, 0.427), "bronze", "brass", 0.012)
    q.pot(
        (0.0, 0.149, 0.932),
        [(0.0, 0.213, 0.09), (0.134, 0.249, 0.105), (0.191, 0.26, 0.11), (0.213, 0.233, 0.096)],
        ["reed", "madder", "reed"],
        n=14,
    )
    q.disc((0.0, 0.15, 1.146), 0.099, 0.048, "indigo", n=16)
    f = p.place((-0.95, 0.0, 0.942))
    _rail(f, 1.401, "bronze")
    _linen(f, -0.208, 0.661, 0.151, "indigo", 0.47)
    _linen(f, 0.134, 0.892, 0.163, "madder", 2.341)
    # A reed step by the vase. Original sill and old jug stay in place.
    _trays(p, (-1.217, 0.141, 0.943), 0.091, 3, ("linen", "reed"))


def _spool(q, pigment):
    """Six radial, open-ended brackets expose the skein on the spindle."""
    q.disc((0.0, 0.0, 0.048), 0.214, 0.106, "iron", n=18, b=0.009)
    for j in range(6):
        q.disc((0.0, 0.0, 0.047 + 0.023 * j), 0.204, 0.021, pigment, n=20, b=0.008)
    rim(q, 0.247, 0.038, 0.179, 0.048, "bronze", n=24)
    q.disc((0.0, 0.0, 0.093), 0.071, 0.23, "brass", n=14, b=0.008)
    for a in np.arange(0.0, 360.0, 60.0):
        k = q.place(yaw=a)
        k.brace((0.052, 0.0, 0.191), (0.231, 0.0, 0.173), 0.042, 0.04, "bronze", bevel=0.007)
        k.disc((0.222, 0.0, 0.199), 0.016, 0.029, "brass", n=7, b=0.002)
    boss(q, (0.0, 0.0, 0.218), 0.069, "slate", 4, n=12)


def winding(p):
    """An unwound copper bobbin, servicing shelf and reconditioned insulators."""
    q = p.place((0.95, 0.0, 0.942))
    _rack(q, (0.071, 0.584), "slate")
    for j in range(3):
        k = q.place((-0.216 + j * 0.204, 0.144, 0.073))
        h = 0.307 if j == 1 else 0.441
        cable(k, (0.0, 0.0, 0.0), (0.0, 0.0, h), 0.051, "bronze", taps=(0.105, 0.432, 0.911))
        for z in np.linspace(0.122, h - 0.064, 5):
            k.disc((0.0, 0.0, z), 0.078, 0.036, "slip", n=12, b=0.012)
        k.disc((0.0, 0.0, h - 0.032), 0.069, 0.071, "lagoon", n=8, b=0.012)
    # Bolted backplate, axle, exposed winding and hinged guide for the loop.
    lip(q, (-0.045, 0.042, 0.996), (0.496, 0.109, 0.72), "iron", "bronze", 0.034)
    _spool(q.front(-0.053, 0.085, 1.097), "brass")
    lip(q, (0.249, 0.157, 1.051), (0.098, 0.229, 0.419), "lagoon", "brass", 0.019)
    for z in (0.913, 1.023, 1.138):
        f = q.front(0.253, 0.267, z)
        f.disc((0.0, 0.0, 0.0), 0.041, 0.034, "slip", n=10, b=0.004)
    q.tube(
        path(
            (-0.194, 0.259, 0.964), (-0.219, 0.262, 0.411), (0.248, 0.242, 0.659), (0.243, 0.243, 0.992), n=16
        ),
        0.019,
        "brass",
        n=8,
    )
    _rail(q, 0.741, "bronze")
    # A second leeward shelf above the old vessel, in everyday use.
    f = p.place((-0.95, 0.0, 0.942))
    lip(f, (0.0, 0.139, 0.71), (0.793, 0.242, 0.071), "slate", "bronze", 0.016)
    for s in SIDES:
        f.brace((s * 0.314, 0.0, 0.523), (s * 0.314, 0.199, 0.677), 0.04, 0.041, "bronze", bevel=0.007)
        k = f.place((s * 0.187, 0.148, 0.748))
        k.pot(
            (0.0, 0.0, 0.0),
            [
                (0.0, 0.108),
                (0.037, 0.137),
                (0.106, 0.144),
                (0.334, 0.131),
                (0.413, 0.088),
                (0.467, 0.079),
                (0.52, 0.059),
            ],
            ["bronze", "brass", "clay", "clay", "bronze", "slate"],
            n=17,
        )
        _hoop(k, 0.139, 0.154, "brass")
        _hoop(k, 0.136, 0.257, "bronze")
        k.disc((0.0, 0.0, 0.529), 0.044, 0.036, "brass", n=9, b=0.006)
    ferrule(f, (-0.207, 0.165, 1.266), (0.214, 0.165, 1.292), 0.039, "iron")
    # A supply loop rises from the existing 360 mm distribution box to the
    # reel. Keep the old panel visible from the street and out of the niche.
    for x in (1.476, 1.844):
        lip(p, (x, 0.318, 1.585), (0.057, 0.178, 0.462), "bronze", "brass", 0.013)
        for z in (1.428, 1.762):
            p.front(x, 0.409, z).disc((0.0, 0.0, 0.0), 0.025, 0.019, "iron", n=6, b=0.002)
    lip(p, (1.66, 0.302, 1.373), (0.391, 0.179, 0.073), "slate", "bronze", 0.017)
    for j in (0.0, 1.0):
        line = path(
            (1.52, 0.336, 1.438 + 0.072 * j),
            (1.268, 0.518, 1.236 + 0.181 * j),
            (1.411, 0.344, 1.768 + 0.172 * j),
            (1.196, 0.273, 1.851 + 0.123 * j),
            n=18,
        )
        p.tube(line, 0.027 if j == 0 else 0.018, "iron" if j == 0 else "brass", n=8)
    lip(p, (1.366, 0.332, 1.426), (0.081, 0.146, 0.216), "bronze", "brass", 0.011)
    p.brace((1.208, 0.157, 2.096), (1.457, 0.223, 2.297), 0.059, 0.054, "bronze", bevel=0.008)
    # Small offcuts and an insulator brought down from the shelf.
    k = p.place((-1.206, 0.13, 0.938))
    k.pot(
        (0.0, 0.0, 0.0),
        [
            (0.0, 0.073),
            (0.015, 0.093),
            (0.047, 0.097),
            (0.06, 0.087),
            (0.162, 0.082),
            (0.193, 0.099),
            (0.229, 0.094),
            (0.233, 0.063),
            (0.199, 0.053),
        ],
        ["bronze", "slate", "brass", "clay", "bronze", "brass", "brass", "iron"],
        n=13,
    )
    k.tube(
        path((-0.013, 0.0, 0.126), (-0.048, 0.086, 0.284), (0.072, 0.068, 0.377), (0.059, -0.032, 0.287)),
        0.014,
        "brass",
        n=7,
    )
    _trays(p, (-0.706, 0.16, 0.942), 0.086, 3, ("clay", "slate"))
