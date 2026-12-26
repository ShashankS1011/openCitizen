"""Terrace shoulders. X follows the parapet. +Y faces the walking deck.

The palette and rainfall choose between horticulture, food and sheltered
work. These are open standing tables. They do not advertise a vacant chair
or a counter activity that has no route or operator.
"""

from math import cos, sin, pi
from ...harbour.metal import bend
from ...urban_blocks.fabrication import GRATE
from ..lower_city.cabinets import plant_cluster

BEDS = ("rill", "orchard")
TABLES = ("veranda", "worktop")
STYLES = BEDS + TABLES


def reservoir(m, w, d, h, coat):
    q = m
    q.taper(
        0.0,
        0.0,
        0.0,
        w,
        d,
        0.23,
        ((-0.008, 0.038), (0.058, 0.0), (0.118, 0.0), (0.142, 0.047)),
        m.graphite,
        n=3,
    )
    q.taper(
        0.0,
        0.0,
        0.0,
        w - 0.064,
        d - 0.058,
        0.21,
        ((0.127, 0.038), (0.218, 0.0), (h - 0.086, 0.0), (h - 0.04, 0.035)),
        coat,
        n=4,
    )
    q.rim(0.0, 0.0, h - 0.091, w - 0.05, d - 0.046, 0.052, 0.218, 0.096, m.bronze, 3)
    q.box(0.0, 0.0, h - 0.042, w - 0.115, d - 0.107, 0.03, m.tire, cut=0.179, segments=4)
    q.solid(0.0, 0.0, h * 0.5, w - 0.01, d - 0.01, h + 0.006, cut=0.142)


def overflow(m, length, slot):
    m.box(0.0, 0.0, 0.0, length, 0.056, 0.082, m.graphite, cut=0.024, segments=2)
    m.box(-0.046, 0.022, 0.005, length - 0.196, 0.025, 0.024, slot, cut=0.008)
    m.drum(length * 0.5 - 0.069, 0.0, 0.041, 0.019, 0.019, 0.012, m.steel, n=8)


def rill(m):
    """Split-level grit channel giving way to the dense end of a reed bed."""
    a = m.moved(-0.484, 1.145)
    reservoir(a, 1.955, 1.017, 0.447, m.cobalt)
    b = m.moved(0.889, 1.123)
    reservoir(b, 1.137, 0.917, 0.347, m.steel)
    b.box(0.093, 0.0, 0.332, 0.752, 0.705, 0.032, GRATE, cut=0.109)
    for x in (0.064, 0.174, 0.284, 0.394):
        b.box(x, 0.0, 0.356, 0.042, 0.636, 0.019, m.graphite, cut=0.007)
    for y in (-0.211, 0.211):
        b.box(-0.196, y, 0.427, 0.511, 0.114, 0.108, m.bronze, cut=0.036, segments=2)
        b.drum(0.012, y, 0.387, 0.073, 0.073, 0.137, m.bronze, n=12)
        b.drum(0.012, y, 0.358, 0.112, 0.112, 0.035, m.graphite, n=12)
    overflow(a.moved(0.277, 0.473, 0.319), 0.943, m.arc)
    for i in range(12):
        x = (i // 2 - 2.5) * 0.291 + 0.053 * sin(13.16 * i)
        y = (i % 2 - 0.5) * 0.316 + 0.067 * cos(i * 8.07)
        plant_cluster(
            a.moved(x, y, 0.419),
            31 + i,
            radius=0.284,
            depth=0.257,
            height=0.37 + 0.148 * cos(i * 2.343),
            leaves=10 if i % 3 else 8,
            flower=m.linen if i in (4, 7, 10) else None,
        )


def orchard(m):
    """Wick-fed ceramic ollas seated in a timber trough."""
    p = m.moved(0.0, 1.149)
    p.taper(
        0.0,
        0.0,
        0.0,
        2.914,
        0.871,
        0.265,
        ((-0.007, 0.04), (0.062, 0.0), (0.173, 0.0), (0.226, 0.051)),
        m.graphite,
        n=3,
    )
    p.box(0.0, 0.0, 0.225, 2.764, 0.742, 0.057, m.timber, cut=0.157, segments=3)
    p.solid(0.0, 0.0, 0.12, 2.902, 0.865, 0.24, cut=0.193)
    for i, (x, r, z) in enumerate(
        ((-0.918, 0.46, 0.403), (0.137, 0.49, 0.579), (0.984, 0.294, 0.372))
    ):
        a = p.moved(x, 0.0)
        a.lathe(
            (
                (0.231, r * 0.57),
                (0.253, r * 0.598),
                (0.252 + (0.49 * (z - 0.252)), r * 0.957),
                (z - 0.034, r),
                (z, r * 0.926),
            ),
            m.hull if i != 1 else m.bronze,
            n=22,
        )
        a.drum(0.0, 0.0, z - 0.021, r * 1.021, r * 1.021, 0.026, m.graphite, n=22)
        a.drum(0.0, 0.0, z + 0.004, r * 0.844, r * 0.844, 0.024, m.tire, n=22)
        a.drum(0.0, 0.0, (0.215 + z) * 0.5, r * 0.94, r * 0.94, z - 0.174, -1, n=10, solid=True)
        for k in range(5):
            t = 2 * pi * k / 5 + 0.236 * i
            y = 0.363 * r * cos(t)
            plant_cluster(
                a.moved(0.386 * r * sin(t), y, z + 0.014),
                137 + i * 23 + k,
                radius=r * 0.71,
                depth=r * 0.665,
                height=(0.49, 0.444, 0.333)[i] * (0.851 + 0.149 * sin(k * 1.3)),
                leaves=9,
                flower=m.plaster if k in (1, 4) and i != 1 else None,
            )
    overflow(p.moved(-0.376, 0.429, 0.115), 1.318, m.warm)


def awning(m, trade, cap):
    """Rain curls to a central box gutter. The rear stays open between braces."""
    for x in (-1.025, 1.025):
        p = m.moved(x, 0.763)
        p.taper(
            0.0,
            0.0,
            0.0,
            0.372,
            0.356,
            0.069,
            ((-0.009, 0.0), (0.101, 0.0), (0.156, 0.046), (0.259, 0.046)),
            m.graphite,
            n=2,
        )
        p.box(0.0, 0.0, 1.321, 0.157, 0.161, 2.366, m.slate, cut=0.036, segments=2)
        p.box(0.067, 0.0, 1.456, 0.069, 0.108, 2.391, m.bronze, cut=0.019)
        p.solid(0.0, 0.0, 1.215, 0.211, 0.179, 2.446, cut=0.031)
        p.solid(0.0, 0.0, 0.107, 0.351, 0.332, 0.22, cut=0.052)
        p.box(0.0, 0.089, 2.089, 0.068, 0.053, 0.571, m.graphite, cut=0.017)
        p.box(0.0, 0.116, 2.108, 0.026, 0.016, 0.452, m.honey if trade else m.arc)
        bend(
            p,
            [
                (0.0, 0.013, 1.979),
                (0.0, 0.108, 2.155),
                (0.0, 0.361, 2.262),
                (0.0, 0.668, 2.335),
                (0.0, 1.167, 2.417),
                (0.0, 1.728, 2.537),
            ],
            0.11,
            0.102,
            cap,
            cut=0.016,
        )
    m.solid(0.0, 1.752, 2.507, 2.977, 2.31, 0.186, cut=0.118)
    # Drain into a collector along the spines. Each visor has a rolled front edge.
    m.box(0.0, 0.761, 2.49, 2.638, 0.231, 0.176, m.graphite, cut=0.038)
    for j, xc in enumerate((-0.955, 0.0, 0.955)):
        q = m.moved(xc, 0.758, 2.49)
        arc = [
            (0.0, -0.167, 0.118),
            (0.0, -0.084, 0.043),
            (0.0, 0.08, 0.032),
            (0.0, 0.65, 0.069),
            (0.0, 1.478, 0.191),
            (0.0, 1.921, 0.176),
            (0.0, 2.064, 0.136),
            (0.0, 2.124, 0.091),
            (0.0, 2.117, 0.033),
        ]
        bend(q, arc, 0.948, 0.064, cap if j != 1 or not trade else m.bronze, cut=0.018)
        q.box(0.0, 2.069, 0.028, 0.967, 0.116, 0.056, m.graphite, cut=0.013)
        q.box(0.0, 2.108, 0.006, 0.774, 0.036, 0.035, m.warm if trade else m.arc, cut=0.009)
        q.beam((-0.46, 0.782, 0.048), (-0.46, 1.88, 0.119), 0.093, m.slate, 0.069)
        q.beam((0.46, 0.782, 0.048), (0.46, 1.88, 0.119), 0.093, m.slate, 0.069)
        q.box(0.0, 1.769, 0.125, 0.967, 0.116, 0.086, m.slate, cut=0.024)
        q.box(0.0, 1.765, 0.087, 0.727, 0.062, 0.046, m.graphite, cut=0.017)
        for seam in (1.08, 1.119):
            q.box(0.0, seam, 0.117, 0.777, 0.021, 0.041, m.bronze, cut=0.007)
        for x in (-0.466, 0.466):
            bend(q.moved(x=x), arc, 0.041, 0.092, m.graphite, cut=0.009)
        q.box(0.0, 0.381, 0.001, 0.396, 0.417, 0.081, m.slate, cut=0.077)
        for y in (0.278, 0.338, 0.398, 0.458):
            q.box(0.0, y, -0.04, 0.26, 0.036, 0.021, m.honey if trade else m.warm, cut=0.009)


def counter(m, work):
    """Cantilevered high table for two standing visitors on the inboard side."""
    for x in (-0.838, 0.838):
        p = m.moved(x, 1.047)
        p.taper(
            0.0,
            0.0,
            0.0,
            0.348,
            0.724,
            0.126,
            ((-0.008, 0.026), (0.06, 0.0), (0.134, 0.036)),
            m.graphite,
            n=2,
        )
        p.solid(0.0, 0.0, 0.069, 0.341, 0.718, 0.142, cut=0.082)
        p.box(0.0, -0.13, 0.502, 0.217, 0.296, 0.842, m.slate, cut=0.069, segments=3)
        p.solid(0.0, -0.13, 0.509, 0.224, 0.289, 0.891, cut=0.041)
        p.beam((0.0, -0.132, 0.363), (0.0, 0.411, 0.973), 0.13, m.bronze, 0.079)
        p.box(0.0, 0.193, 0.949, 0.211, 0.78, 0.081, m.graphite, cut=0.031, segments=3)
        p.beam((0.0, -0.112, 0.232), (0.0, 0.338, 0.232), 0.054, m.graphite, n=8)
    m.beam((-0.887, 1.377, 0.232), (0.887, 1.377, 0.232), 0.059, m.steel, n=10)
    m.taper(
        0.0,
        1.233,
        0.0,
        2.626,
        0.921,
        0.25,
        ((0.973, 0.071), (1.001, 0.0), (1.079, 0.0), (1.096, 0.019)),
        m.steel if work else m.timber,
        n=4,
    )
    m.rim(0.0, 1.233, 1.017, 2.646, 0.932, 0.035, 0.265, 0.049, m.graphite, 4)
    m.solid(0.0, 1.233, 1.037, 2.629, 0.924, 0.139, cut=0.176)


def veranda(m):
    awning(m, True, m.hull)
    counter(m, False)
    # A planter on the return keeps the centre free for trays.
    q = m.moved(-0.656, 1.104, 1.095)
    q.taper(
        0.0, 0.0, 0.0, 0.433, 0.239, 0.071, ((-0.011, 0.014), (0.039, 0.0), (0.136, 0.0)), m.hull
    )
    q.box(0.0, 0.0, 0.135, 0.403, 0.212, 0.034, m.tire, cut=0.044)
    for j in range(4):
        plant_cluster(
            q.moved(0.096 * (j - 1.5), 0.0, 0.15),
            82 + j,
            radius=0.124,
            depth=0.148,
            height=0.211 + 0.03 * j,
            leaves=7,
            flower=m.linen if j == 1 else None,
        )
    # Flush induction holding plate, easy to reach without losing an entire table.
    a = m.moved(0.555, 1.246, 1.094)
    a.drum(0.0, 0.0, 0.004, 0.224, 0.224, 0.014, m.bronze, n=24)
    a.drum(0.0, 0.0, 0.011, 0.195, 0.195, 0.01, m.graphite, n=24)
    a.drum(0.0, 0.0, 0.017, 0.153, 0.153, 0.004, m.honey, n=24)
    a.drum(0.0, 0.0, 0.019, 0.146, 0.146, 0.006, m.tire, n=24)


def worktop(m):
    awning(m, False, m.cobalt)
    counter(m, True)
    # Roller bed and self-coiling service lead, below elbow height at the edges.
    a = m.moved(-0.38, 1.246, 1.091)
    a.box(0.0, 0.0, 0.0, 0.904, 0.586, 0.029, m.tire, cut=0.077)
    for j in range(9):
        x = (j - 4) * 0.094
        a.beam((x, -0.242, 0.014), (x, 0.242, 0.014), 0.044, m.slate, n=8)
    for y in (-0.219, 0.219):
        a.box(0.0, y, 0.021, 0.863, 0.039, 0.049, m.graphite, cut=0.011)
    p = m.moved(0.818, 1.118, 1.092)
    p.lathe(((-0.018, 0.167), (0.082, 0.151), (0.121, 0.105)), m.graphite)
    p.drum(0.0, 0.0, 0.103, 0.139, 0.139, 0.022, m.orange)
    p.box(0.0, 0.0, 0.129, 0.142, 0.053, 0.033, m.steel, cut=0.021)
    p.cable(
        [
            (0.0, 0.0, 0.091),
            (0.174, -0.037, 0.084),
            (0.196, -0.101, 0.051),
            (0.189, -0.173, 0.042),
            (0.127, -0.204, 0.029),
            (0.016, -0.206, 0.023),
        ],
        0.029,
        m.tire,
    )


def drain(m, table):
    """A flush collector taps the yellow deck-edge drain at each end.

    A post discharges behind the footrest or a planter weir spills to the
    outside course. Both leave the continuous guard and the view intact.
    """
    for x in (-1.025, 1.025):
        q = m.moved(x, 0.601)
        q.taper(
            0.0,
            0.0,
            0.0,
            0.337,
            0.458,
            0.084,
            ((-0.008, 0.027), (0.029, 0.0), (0.044, 0.021)),
            m.graphite,
            n=2,
        )
        q.box(0.0, -0.102, 0.045, 0.261, 0.151, 0.013, GRATE, cut=0.027)
        for y in (-0.144, -0.103, -0.061):
            q.box(0.0, y, 0.053, 0.243, 0.012, 0.011, m.steel, cut=0.005)
        if not table:
            q.box(0.0, 0.122, 0.082, 0.164, 0.235, 0.111, m.bronze, cut=0.029)
            q.box(0.0, 0.093, 0.135, 0.117, 0.179, 0.029, m.graphite, cut=0.016)
    m.box(0.0, 0.571, 0.029, 2.053, 0.097, 0.066, m.slate, cut=0.029)


def build(m, style):
    drain(m, style in TABLES)
    {"rill": rill, "orchard": orchard, "veranda": veranda, "worktop": worktop}[style](m)
