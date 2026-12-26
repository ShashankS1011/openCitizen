"""Stay pipes, filter caps and curved plant feeds on the wet side only."""

from __future__ import annotations

from math import pi
from ...nightlane.metal import tube_sections


def _cartridge(m, signal):
    # The axis points out of the pump and into the reservoir. The fasteners
    # and the low guard protect the illuminated pressure ring.
    m.taper(
        0.0, 0.0, 0.0, 0.735, 0.445, 0.163, ((-0.125, 0.044), (0.049, 0.0), (0.094, 0.021)), m.slate, n=2
    )
    m.drum(0.0, 0.0, 0.079, 0.204, 0.204, 0.092, m.tire, 16)
    m.ring(0.0, 0.0, 0.142, 0.179, 0.179, 0.032, 0.053, m.steel, 18)
    m.drum(0.0, 0.0, 0.136, 0.138, 0.138, 0.038, signal, 14)
    m.lathe([(0.152, 0.116), (0.193, 0.116), (0.213, 0.092)], m.graphite, n=10)
    m.box(0.0, 0.0, 0.221, 0.142, 0.047, 0.033, m.bronze, cut=0.018)
    for side in (-1.0, 1.0):
        for j in (-1, 1):
            m.drum(0.264 * side, 0.112 * j, 0.097, 0.031, 0.031, 0.023, m.steel, 6)
    m.solid(0.0, 0.0, 0.007, 0.705, 0.423, 0.193, cut=0.135)
    m.drum(0.0, 0.0, 0.153, 0.171, 0.171, 0.131, -1, 10, True)


def _rear(m, v, z, accent):
    # Two-stage clamp along the back of the collector well.
    h = 0.5 * (0.239 + z)
    a, b = pi * 0.118, pi * 0.882
    v.strip(
        m,
        a,
        b,
        [(0.029, h - 0.074), (0.157, h - 0.074), (0.157, h + 0.086), (0.029, h + 0.086)],
        13,
        m.slate,
    )
    v.strip(
        m,
        a + 0.019,
        b - 0.019,
        [(0.017, h + 0.019), (0.081, h + 0.019), (0.081, h + 0.061), (0.017, h + 0.061)],
        13,
        accent,
    )
    for k in (2, 6, 11):
        t = a + (b - a) * k / 13
        v.strip(
            m,
            t - 0.042,
            t + 0.042,
            [(0.004, h - 0.099), (0.146, h - 0.099), (0.146, h + 0.116), (0.004, h + 0.116)],
            2,
            m.tire,
        )


def socket(m, height, spread, line):
    # Lift the paired drains over the foot of the intake and down into the
    # wet island. The cuts in the apron are outside the visitor path.
    w = spread * 0.266
    for side in (-w, w):
        x = side
        z = height * 0.11
        m.cable(
            [
                (x, -0.226, z),
                (x, -0.467, z),
                (x, -0.536, z - 0.017),
                (x, -0.589, z - 0.067),
                (x, -0.605, z - 0.132),
                (x, -0.605, 0.031),
            ],
            0.105,
            m.bronze,
        )
        m.drum(x, -0.605, 0.128, 0.084, 0.084, 0.163, m.tire, 9)
        m.drum(x, -0.605, 0.186, 0.09, 0.09, 0.037, m.steel, 9)
        m.beam((x, -0.598, 0.086), (x, -0.598, z), 0.113, -1, solid=True, n=6)
        m.beam((x, -0.598, z), (x, -0.274, z), 0.114, -1, solid=True, n=6)
    # A half-recessed maintenance latch and two short status marks in the
    # inspection hatch between the two downpipes.
    p = m.elevation(0.0, -0.348, 0.069 * height + 0.06)
    p.box(0.0, 0.0, 0.013, 1.421 * w, 0.061 * height, 0.106, m.slate, cut=0.052)
    p.box(0.0, 0.0, 0.064, 1.176 * w, 0.041 * height, 0.04, m.tire, cut=0.021)
    for x in (-0.265 * w, 0.234 * w):
        p.box(x, 0.023, 0.088, 0.391 * w, 0.023, 0.018, line)
    p.box(0.0, -0.028, 0.089, 0.756 * w, 0.016, 0.043, m.steel)


def fit(m, v, z, service):
    _rear(m, v, z, m.bronze)
    _cartridge(m.elevation(v.x, v.y - v.b + 0.099, 0.5 * (0.361 + z)), m.cyan if service else m.warm)


def _branch(m, points):
    # An insulated delivery line, with actual sockets at both ends and
    # unions where straight runs turn. The simple solid follows every bend.
    m.cable(points, 0.147, m.bronze, n=9)
    m.loft(list(tube_sections(points, 0.154, 6)), -1, True)
    for j, (a, b) in enumerate(zip(points, points[1:])):
        if j in (1, 3, len(points) - 2):
            collar = m.along(a, b)
            collar.drum(0.0, 0.0, 0.019, 0.104, 0.104, 0.128, m.tire, 9)
            collar.drum(0.0, 0.0, 0.043, 0.1075, 0.1075, 0.032, m.steel, 9)


def main(m):
    _branch(
        m,
        [
            (-2.131, 0.314, 0.807),
            (-2.07, 0.132, 0.807),
            (-1.906, 0.044, 0.807),
            (-1.271, 0.044, 0.807),
            (-0.766, 0.129, 0.807),
            (-0.552, 0.126, 0.807),
            (-0.362, 0.0, 0.709),
            (-0.041, -0.034, 0.684),
        ],
    )
    _branch(
        m,
        [
            (-2.72, 0.314, 0.809),
            (-2.811, 0.128, 0.809),
            (-2.994, 0.042, 0.809),
            (-3.479, 0.042, 0.809),
            (-3.739, 0.126, 0.809),
            (-3.907, 0.327, 0.809),
            (-3.937, 0.584, 0.809),
            (-3.937, 0.787, 0.829),
        ],
    )


def lateral(m, side):
    p = m.moved(side * 3.393, 1.33, side=side)
    _branch(
        p,
        [
            (-0.29, -0.897, 0.709),
            (-0.389, -1.091, 0.709),
            (-0.545, -1.152, 0.709),
            (-0.852, -1.226, 0.694),
            (-1.154, -1.326, 0.672),
            (-1.268, -1.341, 0.666),
            (-1.493, -1.303, 0.662),
            (-1.813, -1.243, 0.662),
        ],
    )
