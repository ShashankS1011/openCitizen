"""Air harvesters and irrigated terrace beds on a shared cistern.

Unlike the open civic mirror, independent flanged islands rise through
the water. Collectors and soil cassettes key into the submerged floor.
"""

from __future__ import annotations

from math import tau
from . import vessels, canopy, hydraulics
from .collectors import Throat


def _tank(m, service, wet):
    n = 52
    b = vessels.Vessel(0.0, 1.019, 5.341, 2.31, 0.382 if service else 0.293)
    skin = m.slate if service else m.sand
    accent = m.cobalt if service else m.bronze
    b.form(
        m,
        [
            (0.168, -0.018, m.tire),
            (0.127, 0.109, m.graphite),
            (0.042, 0.147, m.slate),
            (0.0, 0.244, skin),
            (0.0, 0.363, skin),
            (0.029, 0.409, accent),
            (0.026, 0.488, m.tire),
            (0.0, 0.497, m.steel),
            (0.0, 0.555, skin),
            (0.051, 0.583, skin),
            (0.223, 0.583, skin),
            (0.242, 0.561, m.slate),
            (0.242, 0.403, m.tire),
        ],
        n,
    )
    b.line(m, 0.014, 0.047, 0.435, 0.464, n, m.cyan if service else m.warm)
    b.form(
        m,
        [
            (0.14, -0.018, -1),
            (0.109, 0.126, -1),
            (0.0, 0.211, -1),
            (0.0, 0.572, -1),
            (0.231, 0.572, -1),
            (0.249, 0.496, -1),
        ],
        32,
        True,
    )
    for j in (0, 4, 8, 14, 18, 22, 26, 30, 34, 39, 44, 48):
        k = j * tau / n
        b.strip(
            m,
            k - 0.014,
            k + 0.014,
            [(-0.027, 0.167), (0.076, 0.167), (0.076, 0.425), (-0.027, 0.425)],
            2,
            m.graphite,
        )
    eye, radius = ((-1.23, -0.368), 0.49) if service else ((0.164, -0.724), 0.27)
    vessels.water(m, b, wet, 0.242, 0.496, n, eye, radius)


def _island(m, v, z, skin):
    v.form(
        m,
        [
            (0.12, 0.379, m.tire),
            (0.111, z - 0.272, m.graphite),
            (0.038, z - 0.199, m.bronze),
            (0.011, z - 0.181, skin),
            (0.0, z - 0.082, skin),
            (0.037, z - 0.021, m.steel),
            (0.115, z - 0.003, m.slate),
            (0.127, z, m.graphite),
        ],
        28,
    )
    v.form(m, [(0.103, 0.38, -1), (0.0, z - 0.189, -1), (0.014, z, -1)], 18, True)


def _field(m, v, z, soil, paint, root):
    v.form(
        m,
        [
            (0.104, root, m.tire),
            (0.076, z - 0.217, m.graphite),
            (0.009, z - 0.186, paint),
            (0.001, z - 0.084, paint),
            (0.0, z, m.bronze),
            (0.039, z + 0.034, paint),
            (0.13, z + 0.034, paint),
            (0.135, z - 0.027, soil),
        ],
        28,
    )
    v.form(
        m,
        [
            (0.087, root, -1),
            (0.002, z - 0.195, -1),
            (0.0, z + 0.017, -1),
            (0.131, z + 0.017, -1),
            (0.138, z - 0.025, -1),
        ],
        16,
        True,
    )


def _beds(m, beds, soil, paints, service):
    # The high cassette bears on the lower bed, while its two neighbours
    # key independently into the tank floor at staggered levels. No
    # coincident undersides or suspended islands under the surface.
    roots = (0.354, beds[0][1] - 0.109, 0.389)
    for (v, z), p, base in zip(beds, paints, roots):
        _field(m, v, z, soil, p, base)
    canopy.plant(m, beds, service)


def _mist(m, soil):
    island = vessels.Vessel(-2.422, 1.278, 2.202, 1.082, 0.338)
    _island(m, island, 1.243, m.cobalt)
    hydraulics.fit(m, island, 1.243, True)
    hydraulics.main(m)
    Throat(4.358, 1.158, -0.581, -0.416, 19).cast(m.moved(-3.297, 1.261, 1.243, -13.0), True)
    Throat(3.031, 0.839, 0.461, 0.332, 14).cast(m.moved(-1.507, 1.39, 1.243, 14.0), True)
    beds = (
        (vessels.Vessel(2.319, 1.501, 2.318, 1.106, 0.36), 1.086),
        (vessels.Vessel(2.606, 1.743, 1.647, 0.731, 0.203), 1.412),
        (vessels.Vessel(1.794, 0.077, 2.086, 0.574, 0.225, -0.012), 0.847),
    )
    _beds(m, beds, soil, (m.slate, m.hull, m.hull), True)


def _dew(m, soil):
    for i in (-1, 1):
        z = 1.09 + i * 0.072
        island = vessels.Vessel(i * 3.393, 1.33, 1.165, 1.0, 0.278)
        _island(m, island, z, m.bronze)
        hydraulics.fit(m, island, z, False)
        hydraulics.lateral(m, i)
        Throat(3.196 + i * 0.23, 1.073, 0.688, 0.461, 15 + i).cast(
            m.moved(i * 3.378, 1.32, z, i * 23.0, side=i), False
        )
    beds = (
        (vessels.Vessel(0.0, 1.546, 2.158, 1.252, 0.278), 1.187),
        (vessels.Vessel(-0.364, 1.692, 1.55, 0.887, 0.214), 1.462),
        (vessels.Vessel(-0.164, 0.134, 2.149, 0.579, 0.196, 0.117), 0.881),
    )
    _beds(m, beds, soil, (m.sand, m.bronze, m.sand), False)


def build(m, style, wet, soil):
    service = style == "mist"
    _tank(m, service, wet)
    if service:
        _mist(m, soil)
    else:
        _dew(m, soil)
