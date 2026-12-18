"""Braced flanks of the four canal-side diaphragm piers.

Only the exposed stone apron and piers from harbour_geometry.add_market
are touched. The public deck, historic berth, Metro bridge aperture,
rail height and all upper storeys retain their original geometry.
"""

from __future__ import annotations

import math
import numpy as np

from . import layout
from .metal import bend, pin, shell, flank, GRATE, CONCRETE


CENTRE = 87.0
PILES = (49.0, 73.0, 97.0, 121.0)


def placement():
    (station,) = [r for r in layout.geometry()[17]["markets"] if r["side"] == 1]
    x, y, z = station["origin"]
    a = station["yaw_deg"]
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    if (x, y, z, a) != (213.273, 214.47, 6.36, 6.16) or station["bridge_end"] != [340.58, 304.435, 3.71]:
        raise ValueError("Stale canal-side pier survey")
    return (round(x + c * CENTRE - 56.0 * s, 5), round(y + s * CENTRE + 56.0 * c, 5), z, a)


def saddle(p):
    # Sleeve on the true 4 x 4 m column. The concrete and iron meet
    # below low water. Leave the opening under the old pier readable.
    shell(
        p,
        [
            (0.0, 0.0, -15.223, 4.376, 4.381, 0.371),
            (0.0, 0.0, -7.349, 4.53, 4.61, 0.457),
            (0.0, 0.0, -5.368, 4.763, 4.806, 0.522),
            (0.0, 0.0, -4.067, 5.125, 5.391, 0.539),
            (0.0, 0.0, -2.31, 5.421, 5.568, 0.496),
        ],
        CONCRETE,
        True,
    )
    for z, w, h, slot in (
        (-7.42, 4.932, 0.44, p.tire),
        (-5.302, 5.114, 0.521, p.graphite),
        (-4.959, 5.197, 0.197, p.bronze),
        (-2.595, 5.943, 0.443, p.slate),
    ):
        p.box(0.0, 0.0, z, w, w, h, slot, cut=0.483)
    # The old storefronts have independent foundation rafts extending to
    # a local Y of 54.438, Z of -3.884. The piles enter those footings
    # from below. Keep the actual bearing faces clear of the outer raft.
    shell(
        p,
        [
            (0.0, 2.537, -5.604, 2.946, 1.561, 0.256),
            (0.0, 2.873, -4.439, 3.625, 1.857, 0.257),
            (0.0, 3.065, -3.212, 3.712, 1.524, 0.232),
            (0.0, 3.386, -2.676, 2.616, 1.348, 0.227),
        ],
        p.slate,
        True,
    )
    front = p.moved(yaw=180.0).elevation()
    front.drum(0.0, -4.147, 3.793, 1.191, 1.161, 0.719, p.graphite, 14, True)
    front.ring(0.0, -4.147, 4.153, 1.049, 1.049, 0.194, 0.231, p.steel, 14)
    front.ring(0.0, -4.147, 4.243, 0.661, 0.661, 0.086, 0.134, p.bronze, 14)
    pin(front, 0.0, -4.147, 4.277, 0.412)
    for side in flank(p):
        side.box(1.53, 3.809, -4.036, 0.66, 0.683, 2.503, p.slate, cut=0.211)
        side.box(1.456, 4.129, -3.846, 0.258, 0.271, 1.829, p.bronze, cut=0.067)
        side.box(1.49, 4.278, -3.59, 0.138, 0.139, 0.746, p.lit, cut=0.037)
    # Diagonal cheek rising to the compression member under the outer lip.
    p.beam((0.0, 2.418, -4.616), (0.0, 3.668, -2.171), 0.537, p.slate, depth=0.701, solid=True)
    p.box(0.0, 4.163, -2.416, 2.918, 1.837, 0.776, p.graphite, True, cut=0.304)


def spring(m, limit):
    # Each pair of braces has a negative space between stiffener and flange.
    curve = np.array(
        [
            (1.442, 3.527, -4.698),
            (2.331, 3.813, -4.189),
            (3.654, 3.988, -3.67),
            (5.751, 4.109, -3.032),
            (7.661, 4.224, -2.609),
            (9.176, 4.281, -2.188),
        ]
    )
    curve[:, 0] *= limit
    bend(m, curve, 0.531, 0.714, m.graphite, along=(0.0, 1.0, 0.0), cut=0.127, solid=True)
    bend(m, curve + [0.0, 0.236, 0.0], 0.214, 0.47, m.steel, along=(0.0, 1.0, 0.0), cut=0.047)
    bend(m, curve + [0.0, 0.329, 0.007], 0.119, 0.162, m.bronze, along=(0.0, 1.0, 0.0), cut=0.046)
    for j in (2, 3):
        x, y, z = curve[j]
        m.beam((x, y, z), (x - 0.286, y + 0.538, -2.052), 0.27, m.slate, depth=0.385)
    # Under-deck saddle on the lattice heel.
    m.box(curve[-1, 0], 3.771, -2.212, 1.319, 2.071, 0.502, m.slate, cut=0.166)


def rib(p, i):
    # At each 1.23 m historic stone key the outside bow curls over the
    # lower edge. Light stays below the parapet. Preserve the cyan reveal.
    p.box(0.0, 0.364, -1.174, 1.039, 0.372, 1.593, p.slate, True, cut=0.127)
    p.box(0.0, 0.193, -0.157, 1.482, 0.441, 0.426, p.graphite, cut=0.108)
    p.box(0.0, 0.361, -0.209, 0.928, 0.252, 0.156, p.bronze, cut=0.052)
    p.box(0.0, 0.101, 0.411, 1.211, 0.324, 0.866, p.slate, True, cut=0.123)
    p.box(0.0, 0.227, 0.673, 1.347, 0.307, 0.149, p.steel, cut=0.065)
    arc = np.array(
        [
            (0.0, -2.251, -2.265),
            (0.0, -0.998, -2.166),
            (0.0, 0.01, -1.989),
            (0.0, 0.393, -1.65),
            (0.0, 0.543, -1.128),
            (0.0, 0.501, -0.576),
        ]
    )
    bend(
        p,
        arc,
        [0.572, 0.737, 0.837, 0.81, 0.751, 0.677],
        [0.499, 0.519, 0.502, 0.537, 0.459, 0.376],
        p.graphite,
        cut=0.117,
        solid=True,
    )
    bend(p, arc + [0.0, 0.191, -0.111], 0.277, 0.226, p.bronze, cut=0.072)
    p.box(0.0, 0.727, -0.811, 0.376, 0.274, 0.469, p.cobalt, cut=0.069)
    p.box(0.0, 0.841, -0.813, 0.241, 0.127, 0.303, p.lit, cut=0.049)
    if i % 2:
        face = p.moved(yaw=180).elevation()
        pin(face, 0.0, 0.343, 0.283, 0.211)


def fascia(m, a, b, index, high=True):
    w = b - a
    p = m.moved(x=(a + b) * 0.5)
    if high:
        # Pressed apron faces carry two horizontal shoulders and recessed
        # grilles. Contact is on the outside of the original parapet.
        p.box(0.0, 0.052, 0.541, w - 0.053, 0.183, 0.831, p.slate, True, cut=0.046)
        p.box(0.0, 0.139, 0.802, w - 0.089, 0.183, 0.152, p.steel, cut=0.041)
        p.box(0.0, 0.196, 0.739, w - 0.197, 0.177, 0.066, p.bronze, cut=0.048)
        p.box(0.0, 0.078, 0.923, w - 0.117, 0.231, 0.086, p.bronze, cut=0.062)
        p.box(0.0, 0.148, 0.449, w - 0.277, 0.176, 0.416, p.graphite, cut=0.069)
        for j in (-1.0, 1.0):
            p.box(w * 0.237 * j, 0.232, 0.449, w * 0.458, 0.129, 0.314, p.hull, cut=0.031)
            p.box(w * 0.246 * j, 0.288, 0.496, w * 0.394, 0.069, 0.128, p.slate, cut=0.018)
    p.box(0.0, 0.047, -0.125, w - 0.074, 0.267, 0.457, p.graphite, True, cut=0.046)
    p.box(0.0, 0.118, -0.023, w - 0.228, 0.278, 0.157, p.steel, cut=0.061)
    # Set back the socket row immediately below the original light line.
    p.box(0.0, 0.119, -1.239, w - 0.058, 0.378, 1.136, p.slate, True, cut=0.079)
    p.box(0.0, 0.247, -1.037, w - 0.178, 0.273, 0.562, p.graphite, cut=0.081)
    p.box(0.0, 0.351, -0.956, w - 0.437, 0.233, 0.293, GRATE, cut=0.069)
    count = max(2, int(w / 1.141))
    for i in range(count):
        p.box((i + 0.5 - 0.5 * count) * (w - 0.579) / count, 0.456, -1.029, 0.132, 0.116, 0.459, p.steel, cut=0.036)
    p.box(0.0, 0.27, -1.662, w - 0.062, 0.441, 0.491, p.graphite, cut=0.126)
    p.box(0.0, 0.434, -1.669, w - 0.193, 0.176, 0.128, p.bronze, cut=0.067)
    if index % 3 == 1:
        p.box(0.0, 0.489, -1.655, 0.494 * w, 0.186, 0.09, p.lit, cut=0.036)


def build(m):
    for i, x in enumerate(PILES):
        seat = m.moved(x - CENTRE, -5.0)
        saddle(seat)
        spring(seat, 0.917 if i == 3 else 1.0)
        spring(seat.moved(side=-1), 0.655 if i == 0 else 1.0)
    # Cantilevered compression chord. End before the 8.46 m bridge.
    m.box(-0.447, -1.071, -2.042, 88.472, 1.605, 0.693, m.graphite, True, cut=0.351)
    m.box(-0.491, -0.46, -2.294, 88.279, 0.748, 0.257, m.slate, cut=0.244)
    m.box(-0.5, -0.169, -2.322, 88.26, 0.395, 0.089, m.bronze, cut=0.084)
    for k in range(10):
        x = 43.0 + 9.4 * k
        rib(m.moved(x + 0.615 - CENTRE), k)
        finish = min(x + 9.4, 131.449)
        if finish - x > 2.01:
            fascia(m, x + 1.23 - CENTRE, finish - CENTRE, k)
    # A short return turns toward the existing station stairs. It stops
    # clear of the gate, its supports and all of the functional entrances.
    corner = m.moved(42.0 - CENTRE, 55.997 - 56.0, yaw=90.0)
    for k in range(3):
        fascia(corner, -20.752 + k * 6.933, -13.819 + k * 6.933, k, high=False)
    corner.box(-10.383, -0.671, -2.058, 20.811, 1.239, 0.588, m.graphite, True, cut=0.192)
    corner.box(-10.395, -0.183, -2.211, 20.759, 0.591, 0.218, m.slate, cut=0.144)
