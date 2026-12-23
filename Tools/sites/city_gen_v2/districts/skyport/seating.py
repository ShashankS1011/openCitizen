"""Suspended passenger seats, bag island and a low personal luggage rack."""

from __future__ import annotations

from ...nightlane.metal import cubic
from ...waterfront_mesh import rect
from .canopy import sweep

PITCH = 1.137
CUSHION = 0.469


def _support(m):
    m.taper(
        0.0, 0.0, 0.0, 0.347, 0.667, 0.111, [(-0.015, 0.024), (0.041, 0.0), (0.069, 0.018)], m.graphite, n=3
    )
    for sign in (-1.0, 1.0):
        m.drum(0.0, 0.246 * sign, 0.068, 0.043, 0.043, 0.029, m.steel, 6)
        m.loft(
            [
                rect(0.0, 0.146 * sign * (1.0 - t), 0.049 + 0.289 * t, 0.181 - 0.051 * t, 0.177, 0.03)
                for t in (0.0, 0.24, 1.0)
            ],
            m.slate,
        )
    m.solid(0.0, 0.0, 0.16, 0.313, 0.582, 0.361, cut=0.077)


def _bucket(m, coat):
    # Broad seat pan, angled lumbar and a separate padded head restraint.
    m.taper(
        0.0, 0.328, 0.0, 0.917, 0.657, 0.177, [(0.308, 0.063), (0.354, 0.0), (0.41, 0.014)], m.slate, n=4
    )
    m.taper(
        0.0,
        0.291,
        0.0,
        0.856,
        0.568,
        0.139,
        [(0.37, 0.015), (0.399, 0.0), (0.439, 0.01), (CUSHION, 0.044)],
        coat,
        n=5,
    )
    m.solid(0.0, 0.303, (0.308 + CUSHION) * 0.5, 0.871, 0.619, CUSHION - 0.308, cut=0.098)

    def section(x):
        roll = (x / 0.459) ** 4
        y = 0.565 - 0.13 * roll
        h = 1.135 - 0.067 * roll
        return [
            (y, 0.397),
            (y + 0.122, 0.327),
            (y + 0.218, h - 0.102),
            (y + 0.155, h),
            (y + 0.056, h - 0.018),
        ]

    sweep(m, [(x, section(x)) for x in (i * 0.0459 for i in range(-10, 11))], m.hull)
    sweep(m, [(x, section(x)) for x in (i * 0.15 for i in range(-3, 4))], -1, True)
    for j in range(3):
        z = 0.484 + j * 0.169
        y = 0.486 + j * 0.017
        q = m.elevation(0.0, y, z + 0.079).pitched(4.0)
        q.plate(0.749, 0.171, 0.062, coat, 0.057, n=3)
    q = m.elevation(0.0, 0.584, 1.034).pitched(7.0)
    q.plate(0.601, 0.191, 0.129, m.hide, 0.077, 0.04, 4)
    # Inset spine trim remains visible on the way into the terminal.
    q = m.moved(y=0.718, z=0.718, yaw=180.0).elevation().pitched(7.0)
    q.plate(0.406, 0.532, 0.064, m.graphite, 0.108)
    q.moved(z=0.063).plate(0.261, 0.409, 0.043, m.timber, 0.053)
    q.box(0.0, 0.157, 0.113, 0.169, 0.029, 0.018, m.warm, cut=0.006)


def seats(m, quiet=False):
    # Suspension rail shared by all three shells, with power behind it.
    m.box(0.0, 0.319, 0.303, 3.709, 0.228, 0.103, m.graphite, cut=0.065)
    m.beam((-1.827, 0.223, 0.268), (1.827, 0.223, 0.268), 0.071, m.brass, n=10)
    m.solid(0.0, 0.347, 0.281, 3.667, 0.242, 0.118, cut=0.067)
    for x in (-1.132, 1.132):
        _support(m.moved(x, 0.331))
    for j in (-1, 0, 1):
        _bucket(m.moved(j * PITCH), m.fabric if quiet else m.indigo)
    for j in range(4):
        q = m.moved((j - 1.5) * PITCH, 0.015)
        elbow = cubic((0.0, 0.378, 0.301), (0.0, 0.414, 0.579), (0.0, 0.406, 0.646), (0.0, 0.283, 0.658), 7)
        q.loft([rect(x, y, z, 0.104, 0.207, 0.038) for x, y, z in elbow], m.bronze)
        q.taper(
            0.0,
            0.24,
            0.632,
            0.172,
            0.517,
            0.079,
            [(0.0, 0.013), (0.047, 0.0), (0.072, 0.015)],
            m.timber if quiet else m.slate,
            n=3,
        )
        q.box(0.0, 0.071, 0.706, 0.114, 0.097, 0.008, m.black, cut=0.04, segments=4)
        q.ring(0.0, 0.071, 0.713, 0.042, 0.042, 0.007, 0.006, m.honey if quiet else m.arc, 14)
        q.solid(0.0, 0.281, 0.508, 0.133, 0.443, 0.388, cut=0.047)
    # Recessed charging sockets and read lights at the two row ends.
    for sign in (-1.0, 1.0):
        q = m.moved(1.736 * sign, 0.312, side=sign)
        q.taper(
            0.0, 0.0, 0.0, 0.283, 0.696, 0.134, [(0.235, 0.033), (0.569, 0.0), (0.679, 0.011)], m.hull, n=3
        )
        q.solid(0.0, 0.0, 0.453, 0.271, 0.66, 0.43, cut=0.094)
        u = q.elevation(0.0, -0.327, 0.466)
        u.plate(0.177, 0.264, 0.042, m.black, 0.05)
        u.drum(0.0, 0.052, 0.043, 0.048, 0.048, 0.028, m.brass, 10)
        u.drum(0.0, 0.052, 0.059, 0.03, 0.03, 0.014, m.tire, 10)
        u.box(0.0, -0.029, 0.052, 0.088, 0.026, 0.024, m.jade)
        u.box(0.0, -0.067, 0.053, 0.089, 0.026, 0.024, m.slate)
        if quiet:
            gooseneck = cubic(
                (0.0, 0.261, 0.635),
                (0.013, 0.438, 1.434),
                (-0.132, 0.471, 1.511),
                (-0.317, 0.115, 1.407),
                13,
            )
            q.cable(gooseneck, 0.041, m.brass, 8)
            x, y, z = gooseneck[-1]
            q.drum(x, y, z, 0.091, 0.114, 0.102, m.graphite, 14)
            q.drum(x, y, z - 0.058, 0.077, 0.096, 0.024, m.warm, 14)
            q.beam((0.0, 0.261, 0.625), (-0.041, 0.322, 1.226), 0.063, -1, solid=True, n=6)


def case(m, w, d, h, coat, tall):
    m.taper(
        0.0,
        0.0,
        0.0,
        w,
        d,
        0.083,
        [
            (0.036, 0.039),
            (0.08, 0.006),
            (0.136, 0.0),
            (h - 0.113, 0.004),
            (h - 0.066, 0.019),
            (h - 0.034, 0.054),
        ],
        coat,
        n=3,
    )
    m.solid(0.0, 0.0, h * 0.5, w - 0.016, d - 0.019, h - 0.029, cut=0.04)
    for sign in (-1.0, 1.0):
        # Compression straps wrap all four faces, including the buckle side.
        q = m.moved(sign * w * 0.286)
        q.elevation(0.0, 0.0, h * 0.5).section().rim(
            0.0, 0.0, -0.023, h - 0.07, d + 0.018, 0.016, 0.053, 0.046, m.graphite, 2
        )
        q.box(0.0, -0.5 * d - 0.005, h * 0.65, 0.073, 0.046, 0.127, m.brass, cut=0.014)
        q.drum(0.0, 0.0, 0.044, 0.042, 0.073, 0.094, m.tire, 9)
        q.box(0.0, 0.0, h - 0.03, 0.048, d - 0.045, 0.021, m.black, cut=0.005)
        if tall:
            q.beam((0.0, 0.063, h - 0.068), (0.0, 0.063, h + 0.306), 0.019, m.steel, n=7)
    y, z = (0.063, h + 0.313) if tall else (0.0, h + 0.027)
    if not tall:
        for x in (-0.124, 0.124):
            m.box(x, 0.0, h - 0.003, 0.041, 0.047, 0.073, m.tire, cut=0.01)
    w0 = 0.591 * w if tall else 0.272
    m.beam((-w0 / 2, y, z), (w0 / 2, y, z), 0.041, m.graphite, n=7)


def cases(m):
    for x, y, w, d, h, a, k, t in (
        (-0.54, 0.31, 0.499, 0.366, 0.81, 7.0, m.orange, True),
        (0.0, 0.202, 0.416, 0.281, 0.681, -8.0, m.cobalt, False),
        (0.566, 0.324, 0.474, 0.35, 0.897, 14.0, m.hide, True),
    ):
        case(m.moved(x, y, 0.0, a), w, d, h, k, t)


def carousel(m):
    # A compact baggage reclaim island. Open around all four sides.
    m.taper(
        0.0,
        0.811,
        0.0,
        4.576,
        1.621,
        0.803,
        [(-0.027, 0.239), (0.153, 0.213), (0.31, 0.0), (0.41, 0.022)],
        m.graphite,
        n=8,
    )
    m.rim(0.0, 0.811, 0.323, 4.599, 1.653, 0.054, 0.81, 0.039, m.arc, 8)
    m.taper(
        0.0, 0.811, 0.0, 4.573, 1.621, 0.799, [(0.393, 0.023), (0.466, 0.0), (0.506, 0.031)], m.hull, n=8
    )
    m.rim(0.0, 0.811, 0.503, 4.507, 1.552, 0.062, 0.77, 0.038, m.brass, 8)
    for i in range(29):
        x = (i - 14) * 0.135
        r = max(0.0, abs(x) - 1.422)
        width = 1.307 * (1.0 - (r / 0.731) ** 2) ** 0.5
        m.box(x, 0.811, 0.514, 0.121, width, 0.024, m.slate if i % 4 else m.graphite)
    m.solid(0.0, 0.811, 0.254, 4.521, 1.578, 0.539, cut=0.732)
    for x, y, k, h, a in (
        (-1.201, 0.755, m.cobalt, 0.609, -11.0),
        (0.247, 0.866, m.red, 0.81, 31.0),
        (1.10, 0.587, m.sage, 0.728, -18.0),
    ):
        case(m.moved(x, y, 0.524, a), 0.602, 0.398, h, k, False)
    q = m.moved(-1.887, 0.884, 0.491)
    q.box(0.0, 0.0, 0.413, 0.188, 0.212, 0.913, m.steel, cut=0.081)
    q.solid(0.0, 0.0, 0.438, 0.182, 0.209, 0.934, cut=0.079)
    f = q.elevation(0.0, -0.069, 0.948).pitched(-21.0)
    f.plate(0.577, 0.334, 0.123, m.tire, 0.082)
    f.moved(z=0.118).plate(0.491, 0.251, 0.012, m.black, 0.053)
    for i in range(6):
        f.box(-0.18 + i * 0.069, 0.0, 0.131, 0.028, 0.126 - 0.012 * i, 0.014, m.arc if i < 3 else m.steel)
    f.solid(0.0, 0.0, 0.061, 0.562, 0.321, 0.134, cut=0.063)


def freight(m):
    """Crew duffel and a protective instrument case beside a rolling bag."""
    q = m.moved(-0.446, 0.337, 0.0, -8.0)
    case(q, 0.574, 0.413, 0.847, m.sage, True)
    for i in range(4):
        q.box(-0.096 + i * 0.061, -0.208, 0.358, 0.027, 0.014, 0.338, m.graphite, cut=0.005)
    q = m.moved(0.423, 0.398, 0.0, 5.0)
    q.taper(
        0.0,
        0.0,
        0.0,
        0.872,
        0.536,
        0.125,
        [(-0.011, 0.037), (0.026, 0.0), (0.246, 0.0), (0.293, 0.029)],
        m.slate,
        n=3,
    )
    q.rim(0.0, 0.0, 0.212, 0.888, 0.551, 0.035, 0.143, 0.036, m.brass, 3)
    q.solid(0.0, 0.0, 0.142, 0.847, 0.521, 0.303, cut=0.086)
    for sign in (-1.0, 1.0):
        q.box(0.21 * sign, -0.261, 0.155, 0.098, 0.055, 0.177, m.black, cut=0.02)
        q.box(0.21 * sign, -0.29, 0.174, 0.068, 0.024, 0.091, m.steel, cut=0.008)
    # Soft case, webbing, arched handle and exposed leather ends.
    bag = q.section(0.0, 0.0, 0.494)
    bag.lathe(
        [
            (-0.411, 0.109),
            (-0.364, 0.186),
            (-0.292, 0.219),
            (-0.112, 0.223),
            (0.158, 0.217),
            (0.321, 0.209),
            (0.389, 0.159),
            (0.418, 0.092),
        ],
        m.wine,
        15,
    )
    for sign in (-1.0, 1.0):
        bag.drum(0.0, 0.0, 0.404 * sign, 0.123, 0.123, 0.034, m.hide, 12)
        bag.ring(0.0, 0.0, 0.238 * sign, 0.235, 0.235, 0.028, 0.051, m.tire, 15)
    gooseneck = cubic(
        (-0.239, -0.059, 0.627), (-0.129, -0.08, 0.831), (0.144, -0.063, 0.888), (0.246, -0.013, 0.643), 10
    )
    q.cable(gooseneck, 0.039, m.hide, 8)
    q.solid(0.0, 0.0, 0.479, 0.766, 0.396, 0.416, cut=0.081)
