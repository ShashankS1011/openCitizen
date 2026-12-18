"""Three small hanging gardens on the public mainland side of the tidal cut.

The narrowest reach is opposite the backs of the observation rooms.
Keep the bridge mouths open, the forecourt wall intact and the overhangs
inside a fifth of that crossing. The iris and the trailing vine come from
the municipal gardens, on their original two-sided leaf material.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, sin, degrees, atan
import numpy as np

from . import layout, wall
from .metal import CONCRETE, STONE, GRIT, GRATE, shell, pin, bend


BANK = wall.Reach(
    "canal", (273.0, 297.0, 0.0), 17, ((7, -15.83, 16.883), (8, -14.212, 14.256), (9, -19.638, 18.768))
)
GROW = ("iris", "rush", "cascade")


@dataclass(frozen=True)
class Bowl:
    index: int
    tile: int
    centre: float
    radius: float
    depth: float
    crest: float
    waterfall: tuple[float, ...]
    planting: tuple[tuple[float, float, str, float], ...]

    def thickness(self, x):
        u = x / self.radius
        return self.depth * (1.0 - 0.492 * u * u - 0.188 * u**6) + (0.206 if self.index != 1 else -0.161) * u

    def slope(self, x):
        u = x / self.radius
        return (self.depth * (-0.984 * u - 1.128 * u**5) + (0.206 if self.index != 1 else -0.161)) / self.radius

    def plants(self):
        for k, x in enumerate(self.waterfall):
            yaw = -90.0 - degrees(atan(self.slope(x)))
            yield "cascade", x, -self.thickness(x) + 0.324, self.crest + 0.025, yaw
        for x, y, s, a in self.planting:
            yield s, x, y, self.crest - 0.018, a


BOWLS = (
    Bowl(
        0,
        7,
        -4.115,
        6.827,
        4.727,
        0.481,
        (-2.921, 1.443),
        (
            (-4.322, -1.76, "iris", 15.0),
            (-2.685, -2.032, "rush", 44.0),
            (-1.412, -2.723, "iris", -83.0),
            (0.076, -2.269, "iris", 96.0),
            (1.643, -2.083, "rush", 146.0),
            (3.236, -2.414, "iris", -28.0),
            (4.418, -1.61, "iris", 166.0),
        ),
    ),
    Bowl(
        1,
        8,
        3.421,
        5.437,
        3.653,
        0.174,
        (-1.611, 1.728),
        (
            (-3.116, -1.483, "iris", -16.0),
            (-1.163, -1.493, "iris", 44.0),
            (0.347, -1.924, "rush", -88.0),
            (1.796, -1.653, "iris", 96.0),
            (3.152, -1.435, "iris", 166.0),
        ),
    ),
    Bowl(
        2,
        9,
        5.911,
        6.018,
        3.768,
        0.373,
        (0.613,),
        (
            (-3.836, -1.41, "iris", 144.0),
            (-2.218, -1.991, "iris", -7.0),
            (-0.843, -1.503, "rush", 122.0),
            (0.712, -1.713, "iris", 64.0),
            (2.385, -2.023, "rush", 21.0),
            (3.627, -1.638, "iris", -48.0),
        ),
    ),
)


def plants():
    for b in BOWLS:
        bank = layout.bank(17, b.tile)
        for s, x, y, z, a in b.plants():
            yield "cp36_plant_" + s, bank.pose(b.centre + x, y, z, a)


def garden(m, b):
    """Domed tidal compartment and its fluted bowl. Stations are paired
    top and bottom for the rock surface, pressure skirt and lamp channel.
    """
    crest = b.crest

    def section(x, d, rise):
        y = b.thickness(x)
        return [
            (x, -y * d - 0.019, rise - 0.226),
            (x, -0.38, rise - 0.226),
            (x, -0.38, rise),
            (x, -y * d - 0.019, rise),
        ]

    pts = np.linspace(-b.radius, b.radius, 17)
    soil = np.linspace(0.938 * pts[0], 0.938 * pts[-1], 21)
    m.loft([section(x, 0.923, crest) for x in soil], GRIT, True)
    shell_rows = []
    for x in pts:
        d = b.thickness(x)
        # A broad lower lip, an undercut and a polished return under
        # the foliage. The real parapet receives the back of the shell.
        shell_rows.append(
            [
                (x, -y, z)
                for y, z in [
                    (0.552 * d, -1.677),
                    (0.281, -1.677),
                    (0.281, crest - 0.118),
                    (d - 0.087, crest - 0.118),
                    (d + 0.021, crest - 0.312),
                    (0.983 * d, crest - 0.574),
                    (0.846 * d, -0.97),
                ]
            ]
        )
    m.loft(shell_rows, STONE, True)

    def wrap(z, q, w, h, slot):
        band = [(u, -b.thickness(u) - q, z) for u in pts]
        bend(m, band, w, h, slot, along=(0.0, 1.0, 0.0), cut=0.022)

    wrap(crest - 0.09, 0.0, 0.233, 0.227, m.bronze)
    wrap(crest - 0.014, 0.044, 0.196, 0.107, STONE)
    wrap(crest - 0.331, 0.027, 0.082, 0.097, m.graphite)
    wrap(crest - 0.48, 0.004, 0.116, 0.093, m.bronze)
    for i, x in enumerate(np.linspace(-0.719 * b.radius, 0.73 * b.radius, 5)):
        q = m.moved(x=x, y=-b.thickness(x) + 0.047, yaw=-degrees(atan(b.slope(x))))
        q.box(0.0, -0.013, crest - 0.378, 0.439, 0.354, 0.557, m.graphite, cut=0.139)
        q.box(0.0, -0.162, crest - 0.388, 0.316, 0.157, 0.181, m.bronze, cut=0.053)
        if i in (0, 4):
            q.box(0.0, -0.223, crest - 0.383, 0.222, 0.076, 0.097, m.lit, cut=0.022)
    # Pair of flared cradles, keying into a cast foot below the canal.
    for s in (-1.0, 1.0):
        p = m.moved(x=0.493 * s * b.radius)
        d = b.thickness(0.493 * s * b.radius)
        shell(
            p,
            [
                (0.0, -0.415 * d, -13.776, 1.561, 1.797, 0.287),
                (0.0, -0.456 * d, -4.057, 1.55, 1.853, 0.226),
                (0.0, -0.528 * d, -2.379, 1.77, 2.161, 0.313),
                (0.0, -0.603 * d, -1.672, 2.337, 2.16, 0.388),
                (0.0, -0.653 * d, -0.667, 2.896, 2.319, 0.493),
            ],
            CONCRETE,
            True,
        )
        p.box(0.0, -0.548 * d, -2.245, 1.912, 2.39, 0.422, m.graphite, cut=0.353)
        p.box(0.0, -0.527 * d, -2.393, 1.982, 2.513, 0.162, m.bronze, cut=0.415)
        p.box(0.0, -0.452 * d, -3.887, 1.798, 2.174, 0.532, m.tire, cut=0.327)
        # Dark ceramic bracket. Rounded heel and outboard bumper.
        arc = np.array(
            [
                (0.0, -0.498 * d, -3.893),
                (0.0, -0.812 * d, -2.731),
                (0.0, -0.952 * d, -2.039),
                (0.0, -d, -1.286),
                (0.0, -d, crest - 0.499),
            ]
        )
        bend(
            p,
            arc,
            [0.624, 0.656, 0.716, 0.724, 0.911],
            [0.396, 0.398, 0.429, 0.397, 0.624],
            m.graphite,
            cut=0.127,
            solid=True,
        )
        arc[-1, 2] -= 0.053
        bend(p, arc + np.array([0.0, -0.187, 0.0]), 0.349, 0.191, m.steel, cut=0.059)
        p.box(0.0, -d - 0.317, -1.244, 0.246, 0.258, 0.856, m.lit, cut=0.037)


def lining(m, span, index):
    """Cast keel, lattice intake and upturned lip of an independent wall bay."""
    w = span - 0.089
    m.box(0.0, -0.443, -2.785, span - 0.016, 0.212, 5.731, CONCRETE, True)
    m.box(0.0, -0.437, 0.236, span - 0.021, 0.403, 0.613, m.slate, True)
    m.box(0.0, -0.464, 0.571, w, 0.518, 0.185, m.bronze, cut=0.064)
    m.box(0.0, -0.506, 0.713, w - 0.012, 0.398, 0.142, STONE, cut=0.079)
    m.box(0.0, -0.686, 0.437, w - 0.072, 0.202, 0.248, m.graphite, cut=0.04)
    m.box(0.0, -0.789, 0.492, w - 0.172, 0.136, 0.057, m.steel)
    m.box(0.0, -0.668, -1.25, w, 0.429, 2.599, m.slate)
    m.box(0.0, -0.739, -0.641, w - 0.263, 0.667, 1.132, STONE, cut=0.107)
    m.box(0.0, -0.929, -2.043, w - 0.329, 0.535, 1.0, m.graphite)
    m.box(0.0, -1.097, -2.132, w - 0.645, 0.418, 0.424, GRATE)
    m.box(0.0, -1.239, -2.488, w - 0.231, 0.435, 0.299, m.slate, cut=0.096)
    m.box(0.0, -1.106, -1.585, w - 0.382, 0.337, 0.146, m.bronze)
    m.box(0.0, -0.823, -3.169, w - 0.161, 0.991, 1.387, CONCRETE, True, cut=0.137)
    if index % 3 != 2:
        for k in range(5):
            m.box((k - 2) * (w - 0.572) / 5.0, -1.286, -2.061, 0.135, 0.218, 0.791, m.steel, cut=0.059)
    for sign in (-1.0, 1.0):
        p = m.moved(sign * (0.5 * w - 0.179), -0.715)
        shell(
            p,
            [
                (0.0, -0.096, -4.986, 0.264, 0.974, 0.078),
                (0.0, -0.11, -3.295, 0.296, 1.236, 0.115),
                (0.0, -0.243, -2.358, 0.312, 1.259, 0.14),
                (0.0, -0.236, -1.453, 0.317, 0.955, 0.084),
                (0.0, 0.002, 0.478, 0.221, 0.586, 0.066),
            ],
            m.graphite,
            True,
        )
        p.box(0.0, -0.571, -2.481, 0.381, 0.971, 0.351, m.bronze, cut=0.115)
    # Keyed bronze relief on the blank faces of the limestone.
    p = m.elevation()
    for x in (-0.239 * w, 0.239 * w):
        p.box(x, -0.529, 1.075, 0.364 * w, 0.344, 0.113, m.slate, cut=0.071)
        p.box(x, -0.515, 1.128, 0.316 * w, 0.139, 0.039, m.bronze, cut=0.059)


# Six-metre-spaced rub rails carry a small number of taller deck lanterns.
# Keep the chins and the hood outside the wall. The glazing faces the walk.
BEACONS = ((7, -13.551, 3.162, -1.0), (8, -5.318, 3.842, 1.0), (9, -7.79, 2.678, -1.0), (9, 15.408, 3.084, 1.0))


def beacon(m, h):
    shell(
        m,
        [
            (0.0, -0.691, -6.633, 0.694, 0.683, 0.164),
            (0.0, -0.904, -3.03, 1.14, 1.512, 0.316),
            (0.0, -0.955, -0.348, 1.51, 1.492, 0.211),
            (0.0, -0.891, 0.341, 1.685, 1.098, 0.247),
        ],
        m.slate,
        True,
    )
    m.box(0.0, -0.82, 0.471, 1.784, 1.158, 0.395, m.graphite, cut=0.211)
    m.box(0.0, -0.85, 0.667, 1.473, 1.046, 0.279, m.bronze, cut=0.214)
    m.box(0.0, -0.976, 0.859, 1.243, 1.126, 0.287, STONE, True, cut=0.244)
    # The frame is rolled forward from a heavy bronze heel. Wrap the
    # pressed fairing around the outer bend, leave the throat in shadow.
    p = m.moved(y=-1.071)
    verts = [
        (-0.132, 0.0, 0.76),
        (-0.314, -0.026, 1.192),
        (-0.346, -0.171, 0.51 * h + 0.197),
        (-0.282, -0.276, 0.803 * h),
        (-0.066, -0.276, 0.922 * h),
        (0.274, -0.153, h),
        (0.717, -0.011, h - 0.081),
    ]
    bend(
        p,
        verts,
        [0.54, 0.434, 0.367, 0.318, 0.296, 0.267, 0.163],
        [0.664, 0.641, 0.436, 0.367, 0.289, 0.263, 0.192],
        m.graphite,
        along=(0, 1.0, 0.0),
        cut=0.059,
        solid=True,
    )
    edge = np.array(verts)[1:-1]
    edge[:, 1] += 0.159
    bend(
        p,
        edge,
        [0.204, 0.156, 0.114, 0.111, 0.084],
        [0.497, 0.375, 0.297, 0.265, 0.224],
        m.hull,
        along=(0, 1.0, 0.0),
        cut=0.031,
    )
    bend(
        p,
        [
            (-0.03, 0.0, 0.861),
            (0.273, -0.034, 1.275),
            (0.344, -0.124, 1.754),
            (0.398, -0.104, h - 0.361),
            (0.476, -0.062, h - 0.109),
        ],
        0.16,
        0.214,
        m.bronze,
        along=(0.0, 1.0, 0.0),
        cut=0.043,
    )
    p.drum(0.409, -0.124, h - 0.568, 0.154, 0.154, 0.583, m.lit, 10)
    p.drum(0.409, -0.124, h - 0.868, 0.242, 0.242, 0.163, m.graphite, 10)
    p.drum(0.409, -0.124, h - 0.893, 0.218, 0.218, 0.117, m.steel, 10)
    p.drum(0.409, -0.124, h - 0.256, 0.204, 0.204, 0.144, m.graphite, 10)
    p.drum(0.409, -0.124, h - 0.205, 0.333, 0.333, 0.122, m.bronze, 10)
    # Clevis at water height and a mounting ring over the old stone.
    p.drum(0.0, 0.0, 1.014, 0.423, 0.423, 0.184, m.graphite, 10, True)
    p.drum(0.0, 0.0, 1.141, 0.364, 0.364, 0.152, m.steel, 10)
    for sign in (-1.0, 1.0):
        x = sign * 0.51
        p.box(x, -0.591, -2.277, 0.295, 0.313, 3.876, m.tire, cut=0.055)
        p.box(x, -0.616, -0.562, 0.411, 0.456, 0.618, m.slate, cut=0.089)
        pin(p.elevation(), x, -0.556, 0.856, 0.146)
    p.box(0.0, -0.673, -1.12, 0.51, 0.237, 0.816, m.graphite, cut=0.053)
    for i in range(3):
        p.box(0.0, -0.771, -1.24 + 0.14 * i, 0.411, 0.088, 0.087, m.bronze)


def spring(m, b):
    # Irrigation headers are fastened to the roots of the curb. Wear bars
    # are independent of the shoots carried out over the front of the bowl.
    half = 0.742 * b.radius
    x0 = -half
    for j in range(6):
        d = 2.0 * half / 6.0
        x = x0 + (j + 0.5) * d
        m.box(x, -0.927, b.crest + 0.043, d - 0.024, 0.118, 0.126, m.slate, cut=0.026)
        m.box(x, -0.952, b.crest + 0.109, d - 0.058, 0.074, 0.066, m.bronze, cut=0.014)
        m.box(x + 0.22 * d, -1.043, b.crest + 0.071, 0.116, 0.257, 0.124, m.graphite, cut=0.047)
    for sign in (-1.0, 1.0):
        for j in range(5):
            x = sign * b.radius * (0.351 + 0.103 * j)
            d = b.thickness(x)
            sear = m.moved(x, -d + 0.443, b.crest)
            # Sediment and pale rounded chips in the outer gutter.
            for k in range(3):
                t = 7.1 * x + 3.1 * k
                sear.box(
                    0.083 * cos(t) + k * 0.159 - 0.159,
                    0.173 + 0.149 * sin(t),
                    0.006,
                    0.179 + 0.079 * cos(t),
                    0.131 + 0.064 * sin(t),
                    0.131 + 0.065 * sin(0.71 * t),
                    GRIT if k != 1 else CONCRETE,
                    cut=0.021,
                )


def build(m):
    for i, a, b in BANK.intervals:
        n = int(round((b - a) / 5.531))
        pitch = (b - a) / n
        for j in range(n):
            p = wall.bent(m, BANK, i, a + (j + 0.5) * pitch)
            lining(p, pitch, 4 * i + j)
    for b in BOWLS:
        p = wall.bent(m, BANK, b.tile, b.centre)
        garden(p, b)
        spring(p, b)
    for number, x, h, sign in BEACONS:
        beacon(wall.bent(m, BANK, number, x).moved(side=sign), h)
