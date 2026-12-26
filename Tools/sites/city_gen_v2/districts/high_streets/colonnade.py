"""An occupied arcade in the thickness of a flying stair and its landings.

Use the structural bays themselves for access, joined shopfronts and services.
All drawings are in the local gallery frame, beginning at its bearing surface.
"""

from __future__ import annotations

from dataclasses import dataclass
from ...nightlane.metal import cubic
from ...urban_blocks import kit
from ...urban_blocks.fabrication import at
from ...urban_blocks.plans import PITCH
from ..streetlife import seating
from .service import CUSHION


@dataclass(frozen=True)
class Finish:
    body: int
    fold: int
    edge: int
    seam: int
    light: int


def finish(m, key):
    return {
        "jade": Finish(m.blue, m.enamel, m.brass, m.darkport, m.arc),
        "ceramic": Finish(m.enamel, m.cobalt, m.silver, m.steel, m.white),
        "forge": Finish(m.oxide, m.slate, m.bronze, m.graphite, m.amber),
        "brass": Finish(m.cobalt, m.brass, m.bronze, m.slate, m.honey),
    }[key]


def pier(m, f):
    """Fluted pier with a cast, flared head instead of a scaffold jack."""
    m.solid(0.0, 0.0, 0.17, 0.803, 0.803, 0.34, cut=0.097)
    m.solid(0.0, 0.0, 2.22, 0.51, 0.51, 3.90, cut=0.055)
    m.taper(
        0.0,
        0.0,
        0.0,
        0.787,
        0.787,
        0.147,
        [(0.0, 0.0), (0.154, 0.0), (0.211, 0.033), (0.353, 0.043), (0.491, 0.14)],
        m.graphite,
    )
    m.rim(0.0, 0.0, 0.185, 0.753, 0.753, 0.034, 0.132, 0.066, f.edge)
    m.box(0.0, 0.0, 2.12, 0.468, 0.468, 3.5, f.seam, cut=0.062)
    for i in range(4):
        p = m.moved(yaw=i * 90)
        p.box(0.0, -0.234, 2.02, 0.257, 0.046, 3.14, f.body, cut=0.014)
        p.box(0.103, -0.257, 2.041, 0.039, 0.023, 3.098, f.edge)
        p.box(-0.114, -0.254, 2.75, 0.016, 0.017, 1.646, f.light)
    m.taper(
        0.0,
        0.0,
        3.39,
        0.792,
        0.792,
        0.166,
        [(0.0, 0.129), (0.188, 0.121), (0.466, 0.0), (0.697, 0.0)],
        f.body,
    )
    m.box(0.0, 0.0, 3.843, 0.808, 0.808, 0.074, f.edge, cut=0.175)
    m.box(0.0, 0.0, 4.102, 0.841, 0.841, 0.168, m.graphite, cut=0.168)


def _key(m, f):
    """Coved lintel to either side of a long, uninterrupted view."""
    for d in (-1.0, 1.0):
        path = cubic(
            (0.0, 2.086 * d, 2.478),
            (0.0, 2.024 * d, 3.32),
            (0.0, 1.72 * d, 3.648),
            (0.0, 0.0, 3.758),
            10,
        )
        shell = [
            [(x - 0.226, y, z), (x + 0.226, y, z), (x + 0.226, y, 3.989), (x - 0.226, y, 3.989)]
            for x, y, z in path
        ]
        m.loft(shell if d > 0 else shell[::-1], f.body)
        for side in (-1.0, 1.0):
            m.cable([(0.228 * side, y, z + 0.043) for _, y, z in path], 0.057, f.edge, 6)
        m.cable([(0.0, y, z) for _, y, z in path], 0.061, f.light, 6)


def lintels(m, span, f):
    for x in (-1.83, 1.83):
        _key(m.moved(x), f)
    for x in span.edges:
        side = 1 if x > 0.0 else -1
        x -= side * 0.48
        p = m.moved(x)
        p.box(0.0, 0.0, 3.976, 0.65, 3.123, 0.412, f.seam, cut=0.13)
        p.box(0.193 * side, 0.0, 3.815, 0.49, 3.529, 0.171, f.body, cut=0.084)
        p.box(0.207 * side, 0.0, 3.726, 0.316, 2.92, 0.053, f.edge, cut=0.075)
        p.box(0.207 * side, 0.0, 3.694, 0.134, 2.51, 0.025, f.light, cut=0.055)


def kiosk(m, span, f):
    """The trade room and two jambs bear the small landing. Run the
    through-beams around the occupied volume, never across its roof.
    Called in the right-hand landing frame even for a left-hand unit.
    """
    # The service ends are built into the last bay, from the shop wall to
    # the overhanging coping. Do not cover the shop's own decoration.
    a = 6.16 if span.east == 8 else 5.92
    _landing_return(m.moved(a + 0.009, -3.81, yaw=-90.0), f)
    for i in (-1.0, 1.0):
        end = m.moved(a, -3.81 + i * 2.0, yaw=0.0 if i < 0 else 180.0, side=-i)
        for x, w in ((0.797, 1.395), (2.526, 0.748)) if span.east < 8 else ((1.50, 2.848),):
            p = end.elevation(x, 0.004, 2.156)
            p.box(0.0, 0.0, 0.027, w, 4.225, 0.066, f.seam, cut=0.124)
            p.rim(0.0, -0.011, 0.051, w - 0.075, 4.091, 0.034, 0.126, 0.026, f.edge)
            p.box(0.0, -0.24, 0.067, w - 0.174, 2.972, 0.029, f.body, cut=0.094)
            for j in range(5):
                p.box(0.0, 1.46 + 0.081 * j, 0.081, w - 0.328, 0.038, 0.032, f.fold)
            p.box(0.0, -1.876, 0.067, w - 0.134, 0.159, 0.047, m.graphite)
            if w > 1.0:
                for t in (-1.0, 1.0):
                    p.box(t * (w * 0.5 - 0.26), -0.203, 0.091, 0.047, 2.683, 0.031, f.edge)
                p.ring(0.0, -0.231, 0.087, 0.404, 0.404, 0.031, 0.037, f.edge, segments=28)
                p.ring(0.0, -0.231, 0.096, 0.306, 0.306, 0.012, 0.046, f.light, segments=28)
                for j in range(-2, 3):
                    p.box(j * 0.068, -0.231, 0.113, 0.035, 0.316 - 0.074 * abs(j), 0.042, f.fold)
    if span.east == 8:
        return
    for y in (-1.564, -6.061):
        p = m.moved(7.90, y)
        p.solid(0.0, 0.0, 2.163, 0.60, 0.392, 4.326, cut=0.055)
        p.taper(
            0.0,
            0.0,
            0.0,
            0.618,
            0.429,
            0.073,
            [(0.0, 0.0), (0.22, 0.0), (0.414, 0.055), (3.74, 0.055), (3.959, 0.0), (4.339, 0.0)],
            f.body,
        )
        p.box(0.248, 0.0, 2.03, 0.051, 0.162, 3.41, f.edge)
    m.solid(8.737, -3.81, 4.436, 1.069, 4.371, 0.247, cut=0.059)
    m.box(8.749, -3.81, 4.421, 1.092, 4.398, 0.212, f.seam, cut=0.094)
    m.box(8.861, -3.81, 4.532, 0.946, 4.578, 0.139, f.body, cut=0.06)
    m.box(9.313, -3.81, 4.503, 0.075, 4.463, 0.061, f.edge)
    m.box(9.342, -3.81, 4.506, 0.037, 3.783, 0.028, f.light)


def _cheeks(m, w, f):
    # The crown and return recess up toward the promenade's fascia.
    for side in (-1.0, 1.0):
        q = m.moved(side * (w * 0.5 - 0.104), 0.0, side=side)
        q.solid(0.0, 0.771, 1.933, 0.20, 1.427, 3.866, cut=0.039)
        q.box(0.0, 0.769, 1.892, 0.197, 1.43, 3.784, f.seam, cut=0.037)
        q.box(-0.019, 0.523, 0.252, 0.149, 0.974, 0.457, m.graphite, cut=0.048)
        q.box(0.0, 0.273, 1.707, 0.172, 0.433, 2.862, f.body, cut=0.058)
        q.box(-0.031, 0.053, 1.604, 0.062, 0.047, 2.196, f.edge)
        q.box(-0.093, 0.176, 1.53, 0.035, 0.129, 1.804, f.edge)
        q.box(-0.107, 0.18, 1.528, 0.017, 0.067, 1.663, f.light)
    m.solid(0.0, 0.781, 3.49, w, 1.416, 1.19, cut=0.064)
    m.box(0.0, 0.796, 3.70, w - 0.013, 1.395, 1.11, f.seam, cut=0.062)
    m.taper(
        0.0,
        0.728,
        2.855,
        w - 0.047,
        1.437,
        0.095,
        [(0.0, 0.084), (0.107, 0.0), (0.176, 0.0), (0.22, 0.049), (0.316, 0.049)],
        f.body,
    )
    m.box(0.0, 0.644, 2.846, w - 0.384, 0.719, 0.043, f.edge, cut=0.124)
    m.box(0.0, 0.61, 2.816, w - 0.655, 0.464, 0.033, m.slate, cut=0.118)
    m.box(0.0, 0.573, 2.79, w - 1.05, 0.162, 0.029, m.warm, cut=0.074)
    for z, d, h, k in (
        (3.006, 0.018, 0.035, f.edge),
        (3.212, 0.062, 0.092, f.edge),
        (3.779, 0.074, 0.146, f.body),
    ):
        m.box(0.0, 0.056, z, w - 0.044, d, h, k)
    for i in range(12):
        x = (i - 5.5) * (w - 0.312) / 12
        m.box(x, 0.070, 3.503, 0.041, 0.134, 0.49, f.fold)


def _transom(m, w, f):
    """Keep sight of the external staircase through a framed clerestory."""
    for z, h in ((0.407, 0.814), (2.786, 0.446)):
        m.box(0.0, 1.381, z, w - 0.205, 0.201, h, f.seam, cut=0.052)
        m.solid(0.0, 1.382, z, w - 0.164, 0.20, h, cut=0.015)
    m.solid(0.0, 1.39, 1.677, w - 0.204, 0.047, 1.796)
    for z in (0.813, 2.545):
        m.box(0.0, 1.369, z, w - 0.184, 0.247, 0.078, f.edge, cut=0.035)
        m.box(0.0, 1.251, z - 0.056, w - 0.264, 0.039, 0.067, f.body, cut=0.017)
    for d in (-1.0, 1.0):
        m.box(d * (w * 0.5 - 0.387), 1.404, 1.675, 0.085, 0.126, 1.718, f.fold, cut=0.029)
    m.box(0.0, 1.414, 1.199, w - 0.328, 0.068, 0.059, f.seam)
    m.box(0.0, 1.417, 2.163, w - 0.328, 0.078, 0.026, f.edge)


def _bench(m, w, f):
    seating.bench(m.moved(0.0, CUSHION))
    for side in (-1, 1):
        x = side * (w * 0.25 + 0.459)
        width = w * 0.5 - 1.341
        m.solid(x, 0.677, 0.336, width, 0.837, 0.672, cut=0.036)
        m.box(x, 0.677, 0.336, width, 0.837, 0.672, m.graphite, cut=0.053)
        m.box(x, 0.676, 0.677, width + 0.057, 0.878, 0.061, f.fold, cut=0.036)
        m.box(x, 0.336, 0.363, width + 0.012, 0.155, 0.34, f.body, cut=0.027)
    _transom(m, w, f)


def _screen(m, w, f):
    _transom(m, w, f)
    for i in range(-3, 4):
        side = 1 if i % 2 else -1
        x = i * (w - 0.793) * 0.141
        q = m.moved(x, 1.148, yaw=side * 21.0)
        q.box(0.0, 0.0, 1.708, 0.062, 0.419, 1.862, f.body, cut=0.021)
        q.box(0.0, -0.204, 1.712, 0.067, 0.059, 1.462, f.edge, cut=0.015)
    m.box(0.0, 0.796, 0.39, w - 0.411, 1.298, 0.748, f.seam, cut=0.125)
    m.box(0.0, 0.803, 0.755, w - 0.336, 1.386, 0.085, f.fold, cut=0.121)
    m.solid(0.0, 0.809, 0.397, w - 0.398, 1.348, 0.794, cut=0.091)
    m.solid(0.0, 1.149, 1.699, w - 0.389, 0.415, 1.804, cut=0.07)
    m.box(0.0, 0.634, 0.798, w - 0.692, 0.757, 0.052, f.edge, cut=0.091)


def _service(m, w, f):
    """Heat recovery intake and bolted feed pipes near the landing."""
    # Cassette withdrawal is from outside. Turn the two feeds down
    # through the rear service panel, leaving the access grille between.
    p = m.moved(0.0, 1.476, 0.0, yaw=180.0)
    for side in (-1.0, 1.0):
        q = p.moved(side * (w * 0.5 - 0.533), side=side)
        for j in range(2):
            u = -0.09 + j * 0.213
            q.drum(u, 0.163, 1.572, 0.083, 0.083, 2.635, f.edge if j else f.seam, 10)
            for z in (0.448, 1.787, 2.493):
                q.drum(u, 0.163, z, 0.105, 0.105, 0.081, f.fold, 10)
    p.box(0.0, 0.345, 1.601, w - 1.545, 0.136, 1.895, m.tire, cut=0.046)
    p.elevation(0.0, 0.29, 1.582).rim(0.0, 0.0, 0.058, w - 1.463, 1.977, 0.061, 0.161, 0.098, f.edge)
    for i in range(10):
        p.moved(0.0, 0.185, 0.822 + 0.168 * i).pitched(-21.0).box(
            0.0, 0.0, 0.0, w - 1.635, 0.214, 0.066, f.fold, cut=0.023
        )
    p.box(0.0, 0.16, 0.331, w - 0.455, 0.25, 0.429, f.seam, cut=0.071)
    p.box(0.0, 0.129, 2.746, w - 0.448, 0.202, 0.309, f.seam, cut=0.052)
    p.box(0.0, 0.026, 2.722, w - 1.497, 0.034, 0.046, f.light)
    m.solid(0.0, 0.824, 1.433, w - 0.29, 1.302, 2.866, cut=0.119)
    m.box(0.0, 0.681, 1.455, w - 0.305, 0.762, 2.911, f.body, cut=0.116)
    for z, h, k in ((0.18, 0.35, m.graphite), (0.372, 0.082, f.edge), (2.471, 0.535, f.fold)):
        m.box(0.0, 0.634, z, w - 0.348, 0.905, h, k, cut=0.108)
    s = m.elevation(-0.386, 0.313, 1.274)
    s.drum(0.0, 0.0, 0.049, 0.746, 0.746, 0.162, f.edge, n=32)
    s.drum(0.0, 0.0, 0.125, 0.676, 0.676, 0.039, m.tire, n=32)
    for i in range(10):
        q = s.moved(yaw=36 * i)
        q.beam((-0.116, 0.228, 0.157), (0.128, 0.607, 0.143), 0.16, f.seam, 0.069)
    s.drum(0.0, 0.0, 0.159, 0.23, 0.23, 0.065, m.graphite, n=20)
    s.ring(0.0, 0.0, 0.198, 0.157, 0.157, 0.037, 0.022, f.light, segments=20)
    for j in range(4):
        x = 0.499 + j * 0.18
        q = m.moved(x, 0.236)
        q.drum(0.0, 0.0, 1.374, 0.064, 0.064, 1.933, f.fold if j % 2 else f.edge, 10)
        for z in (0.581, 1.922, 2.064):
            q.drum(0.0, 0.0, z, 0.08, 0.08, 0.065, m.graphite, 10)
    m.box(0.0, 0.177, 2.424, w - 0.564, 0.042, 0.133, m.graphite)
    m.box(0.053, 0.15, 2.415, w - 0.963, 0.018, 0.042, f.light)


def _bar(m, w, f):
    """A clear back aisle between the glazed tea bar and service wall."""
    # Open hatch behind the merchant. A gallery-facing line of flasks
    # can be seen from the other side without crossing the service space.
    m.solid(0.0, 1.427, 1.504, w - 0.2, 0.119, 3.009)
    for z, h in ((0.543, 1.086), (2.514, 0.979)):
        m.box(0.0, 1.427, z, w - 0.188, 0.121, h, f.seam, cut=0.04)
        m.box(0.0, 1.428, z, w - 0.362, 0.137, h - 0.236, f.body, cut=0.046)
        for j in range(-5, 6):
            m.box(j * 0.206, 1.427, z, 0.075, 0.148, h - 0.337, f.edge)
    for z in (1.053, 2.024):
        m.box(0.0, 1.394, z, w - 0.303, 0.194, 0.081, f.edge, cut=0.026)
    for i in (-1.0, 0.0, 1.0):
        m.box(i * (w * 0.5 - 0.178), 1.412, 1.503, 0.064, 0.155, 0.949, f.seam, cut=0.019)
    for i in (-4, -3, -2, 2, 3, 4):
        q = m.moved(0.248 * i, 1.395, 1.082)
        h = (0.206, 0.312, 0.147)[(i + 1) % 3]
        q.drum(0.0, 0.0, h * 0.5, 0.081, 0.081, h, f.fold if i % 2 else f.body, 10)
        q.drum(0.0, 0.0, h, 0.089, 0.089, 0.041, f.edge, 10)
        # Copper suspension collar overlaps both the dispenser and the
        # lintel. In front of this hatch the staff turn needs full headroom.
        q.drum(0.0, 0.0, 0.901, 0.088, 0.088, 0.062, f.edge, 10)
        q.drum(0.0, 0.0, 0.703, 0.096, 0.096, 0.367, m.bronze, 10)
        q.drum(0.0, 0.0, 0.693, 0.097, 0.097, 0.019, m.honey, 10)
    for i in range(4):
        x = (i - 1.5) * 0.637
        q = m.moved(x, 0.453)
        q.drum(0.0, 0.0, 2.569, 0.013, 0.013, 0.57, m.graphite, 8)
        q.drum(0.0, 0.0, 2.418, 0.139, 0.139, 0.066, f.edge, 12)
        q.drum(0.0, 0.0, 2.339, 0.072, 0.072, 0.126, m.honey, 10)


def tea():
    """A real worktop, separately owned so both hand rays can test it."""
    m = kit.studio()
    x, y = -0.432, 0.286
    m.solid(x, y, 0.478, 1.842, 0.407, 0.956, cut=0.067)
    m.solid(x, y, 0.994, 1.919, 0.451, 0.096, cut=0.079)
    m.taper(
        x,
        y,
        0.0,
        1.849,
        0.416,
        0.074,
        [(0.0, 0.022), (0.08, 0.022), (0.143, 0.0), (0.768, 0.0), (0.843, 0.023), (0.903, 0.023)],
        m.graphite,
    )
    m.box(x, y, 0.529, 1.802, 0.411, 0.656, m.timber, cut=0.055)
    for i in range(14):
        m.box(x - 0.756 + i * 0.116, 0.082, 0.526, 0.046, 0.037, 0.639, m.brass, cut=0.013)
    m.box(x, y, 0.932, 1.88, 0.439, 0.119, m.brass, cut=0.089)
    m.box(x, y, 1.001, 1.949, 0.473, 0.073, m.enamel, cut=0.137, segments=3)
    m.rim(x, y, 0.99, 1.963, 0.502, 0.036, 0.142, 0.028, m.amber, 3)
    for j in range(2):
        p = m.moved(-1.166 + j * 0.285, 0.266, 1.038)
        p.drum(0.0, 0.0, 0.042, 0.136, 0.136, 0.084, m.graphite, 16)
        p.drum(0.0, 0.0, 0.198, 0.114, 0.114, 0.277, m.bronze, 16)
        p.drum(0.0, 0.0, 0.355, 0.132, 0.132, 0.062, m.brass, 16)
        p.drum(0.0, 0.0, 0.402, 0.065, 0.065, 0.049, m.graphite, 12)
        p.drum(0.0, 0.0, 0.132, 0.116, 0.116, 0.021, m.honey, 16)
        p.beam((0.0, -0.091, 0.187), (0.0, -0.187, 0.146), 0.027, m.brass, n=8)
        p.drum(0.0, -0.183, 0.127, 0.022, 0.022, 0.049, m.bronze, 8)
    m.solid(-1.023, 0.257, 1.227, 0.557, 0.287, 0.438, cut=0.073)
    for i in range(3):
        x = 0.067 + 0.143 * i
        m.drum(x, 0.258, 1.058, 0.065, 0.065, 0.038, m.slate, 12)
        m.drum(x, 0.258, 1.134, 0.047, 0.047, 0.113, m.blue, 12)
        m.ring(x, 0.258, 1.194, 0.054, 0.054, 0.011, 0.011, m.brass, segments=12)
    return m


def arcade(m, span, scheme):
    f = finish(m, scheme.trim)
    lintels(m, span, f)
    if scheme.wing:
        kiosk(m.moved(yaw=0.0 if scheme.wing == 1 else 180.0), span, f)
    parts = dict(seat=_bench, screen=_screen, service=_service, stall=_bar)
    for bay in scheme.bays:
        q = at(m, bay.axis)
        _cheeks(q, bay.width, f)
        parts[bay.use](q, bay.width, f)
        _returns(q, bay.width, f)
    if scheme.hood:
        sign, y, length = scheme.hood
        x = span.edges[int(sign > 0.0)]
        hood(m.moved(x, y, yaw=0.0 if sign > 0 else 180.0), length, f)
    if scheme.crown:
        crown(m.moved(z=PITCH), span, f)


def crown(m, span, f):
    for side, w in ((-1, span.west), (1, span.east)):
        wide = w == 4
        x = side * (w + 0.151)
        q = m.moved(x, -0.984, side=side)
        depth = 1.446 if wide else (0.176 if side < 0 and not span.twin else 0.396)
        q.solid(depth * 0.5, 0.0, 1.927, depth, 3.198, 3.854, cut=0.067)
        q.box(depth * 0.5, 0.0, 1.985, depth, 3.208, 3.965, f.seam, cut=0.093)
        q.box(depth * 0.5, 0.0, 0.239, depth + 0.069, 3.336, 0.441, m.graphite, cut=0.105)
        q.box(depth * 0.5, 0.0, 0.477, depth + 0.039, 3.284, 0.057, f.edge, cut=0.054)
        q.box(depth * 0.5, 0.0, 3.847, depth + 0.089, 3.326, 0.298, f.body, cut=0.112)
        for i in range(5):
            y = (i - 2) * 0.569
            q.box(depth + 0.006, y, 2.199, 0.082, 0.354, 3.24, f.body, cut=0.039)
            q.box(depth + 0.041, y - 0.129, 2.072, 0.028, 0.069, 2.947, f.edge)
        if not wide:
            continue
        # A fluted shoulder broadens the little pair of shops into a
        # continuous frontage, carrying the edge of the new folded coping.
        p = q.moved(depth * 0.5, 1.62, yaw=180.0)
        p.box(0.0, 0.0, 2.039, depth - 0.149, 0.129, 2.951, f.body, cut=0.053)
        t = p.elevation(0.0, -0.077, 2.063)
        t.rim(0.0, 0.0, 0.019, 1.122, 2.726, 0.081, 0.212, 0.069, f.edge, 4)
        for j in range(-2, 3):
            t.box(j * 0.173, 0.0, 0.058, 0.069, 0.265 + (3 - abs(j)) * 0.631, 0.064, f.seam, cut=0.024)
            t.box(j * 0.173, 0.0, 0.093, 0.034, 0.17 + (3 - abs(j)) * 0.526, 0.025, f.light, cut=0.014)
    if span.west == 4 and span.east == 4:
        _pair_return(m.moved(0.0, -2.494), f)
        m.box(0.0, 1.286, 3.765, 11.506, 1.435, 0.231, f.body, cut=0.199)
        m.box(0.0, 1.326, 3.874, 11.642, 1.397, 0.085, f.edge, cut=0.163)
        m.box(0.0, 1.366, 3.659, 11.485, 1.303, 0.046, f.seam, cut=0.15)
        m.box(0.0, 1.941, 3.601, 11.098, 0.062, 0.067, f.light, cut=0.027)
        for x in (-5.31, -4.366, -0.056, 4.366, 5.31):
            m.beam((x, 0.653, 3.002), (x, 1.836, 3.665), 0.079, f.edge, 0.101)


def _returns(m, w, f):
    # Soffit shoes transfer the weight from the landing girders to each
    # blade wall. Dress the exposed sides as well as the principal faces.
    m.box(0.0, 0.792, 4.239, w - 0.133, 1.371, 0.187, f.seam, cut=0.099)
    for y in (0.115, 1.38):
        m.box(0.0, y, 4.009, w - 0.068, 0.222, 0.258, f.body, cut=0.055)
        m.box(0.0, y, 3.909, w - 0.035, 0.225, 0.055, f.edge)
    for d in (-1.0, 1.0):
        q = m.moved(d * (w * 0.5 - 0.024), 0.768, yaw=90.0 * d)
        q.box(0.0, 0.0, 1.516, 1.276, 0.058, 2.563, f.seam, cut=0.024)
        q.box(0.0, -0.022, 1.746, 0.938, 0.053, 1.895, f.body, cut=0.023)
        p = q.elevation(0.0, -0.047, 1.742)
        p.rim(0.0, 0.0, 0.012, 0.847, 1.733, 0.046, 0.147, 0.024, f.edge, 3)
        for j in range(6):
            p.box(0.0, -0.43 + 0.166 * j, 0.018, 0.641, 0.032, 0.04, f.seam)
        q.box(0.0, -0.021, 0.422, 0.936, 0.057, 0.157, m.graphite, cut=0.026)
        q.box(0.0, -0.045, 0.43, 0.697, 0.037, 0.038, f.fold)
    p = m.moved(0.0, 1.44, yaw=180.0)
    for z, h, k in (
        (0.143, 0.257, m.graphite),
        (0.322, 0.039, f.edge),
        (3.384, 0.327, f.body),
        (3.592, 0.039, f.edge),
    ):
        p.box(0.0, 0.028, z, w - 0.181, 0.161, h, k, cut=0.046)
    for j in range(10):
        p.box((j - 4.5) * 0.254, -0.04, 3.375, 0.133, 0.061, 0.208, f.seam, cut=0.014)
    p.box(0.0, -0.028, 3.729, w - 0.425, 0.044, 0.039, f.light)


def hood(m, length, f):
    """Parallel taper arms carry a slotted, folded roof over the turn.
    Its end always stops before the next business's actual reveal.
    """
    for side in (-1.0, 1.0):
        p = m.moved(0.0, side * 1.112)
        p.beam((-0.306, 0.0, 3.33), (length - 0.159, 0.0, 3.931), 0.137, f.seam, 0.15)
        p.beam((-0.248, 0.0, 3.425), (length - 0.098, 0.0, 4.048), 0.101, f.edge, 0.062)
        p.beam((-0.281, 0.0, 4.112), (length, 0.0, 4.063), 0.184, f.body, 0.218)
        p.beam(
            (-0.15, side * 0.095, 4.057), (length - 0.084, side * 0.095, 4.034), 0.034, f.light, 0.037
        )
        p.beam((-0.369, 0.0, 3.328), (-0.369, 0.0, 4.253), 0.195, f.fold, 0.188)
    for i in range(5):
        u = length * i / 4.0
        for side in (-1.0, 1.0):
            m.beam((u, 0.0, 4.286), (u, side * 1.127, 4.061), 0.066, f.edge, 0.097)
    for sign in (-1.0, 1.0):
        m.solid(length * 0.5, sign * 0.566, 4.19, length, 1.122, 0.311)
        for k in range(3):
            a = sign * (0.186 + 0.374 * k)
            m.beam(
                (-0.135, a, 4.251 - 0.18 * abs(a)),
                (length + 0.037, a, 4.251 - 0.18 * abs(a)),
                0.323,
                f.body if k == 2 else f.seam,
                0.088,
            )
    m.box(length * 0.5, 0.0, 4.32, length + 0.087, 0.16, 0.09, f.fold, cut=0.036)


def _landing_return(m, f):
    """The stair-side maintenance cover has 8 cm of reserved depth.
    Take the air return up from the side access panels to the plenum."""
    p = m.elevation(0.0, 0.0, 2.041)
    p.box(0.0, 0.0, 0.024, 3.882, 3.843, 0.052, f.seam, cut=0.106)
    p.rim(0.0, 0.0, 0.036, 3.85, 3.758, 0.069, 0.151, 0.023, f.body)
    for k in range(3):
        q = p.moved((k - 1) * 1.197)
        q.box(0.0, -0.615, 0.049, 1.12, 2.075, 0.019, f.body, cut=0.076)
        q.rim(0.0, -0.652, 0.052, 0.982, 1.849, 0.027, 0.091, 0.012, f.edge)
        q.box(0.277, -0.628, 0.061, 0.047, 0.429, 0.012, f.seam)
        for j in range(8):
            q.box(0.0, 0.616 + 0.128 * j, 0.054, 1.067, 0.066, 0.029, f.fold)
        q.box(0.0, 0.483, 0.056, 1.094, 0.046, 0.021, f.edge)


def _pair_return(m, f):
    """Share an air circuit between the two low workrooms. The wall is
    2.5125 m behind the centreline. Keep every fitting inside the 2.76 m
    surveyed envelope and clear of the guard at 2.75 m."""
    p = m.elevation()
    p.box(0.0, 2.046, 0.03, 8.137, 3.882, 0.082, f.seam, cut=0.086)
    for x in (-4.042, 0.0, 4.042):
        p.box(x, 2.09, 0.098, 0.149, 3.84, 0.136, f.body, cut=0.039)
        p.box(x, 2.09, 0.158, 0.044, 3.616, 0.034, f.edge)
    for z, h, t, slot in (
        (0.292, 0.408, 0.134, f.body),
        (0.526, 0.037, 0.155, f.edge),
        (3.862, 0.171, 0.184, f.body),
        (3.973, 0.036, 0.177, f.edge),
    ):
        p.box(0.0, z, 0.054, 8.18, h, t, slot, cut=0.024)
    # A bank of deep, sloping fins behind the nearest access rail.
    for side in (-1.0, 1.0):
        q = p.moved(side * 3.199, 1.986)
        q.box(0.0, 0.0, 0.088, 1.282, 2.55, 0.069, f.body, cut=0.108)
        q.box(0.0, 0.0, 0.125, 1.091, 2.399, 0.027, m.tire, cut=0.054)
        q.rim(0.0, 0.0, 0.101, 1.162, 2.463, 0.047, 0.121, 0.065, f.edge)
        for i in range(13):
            q.moved(0.0, (i - 6) * 0.172, 0.171).pitched(-29.0).box(
                0.0, 0.0, 0.0, 1.077, 0.106, 0.047, m.slate, cut=0.009
            )
        for i in (-1.0, 1.0):
            q.box(0.225 * i, -1.111, 0.16, 0.283, 0.036, 0.042, f.light)
    # Twin intake drums above the shop sills. The return pipes are
    # held on the same mounting rail by a series of clamps.
    for side in (-1.0, 1.0):
        q = p.moved(side * 1.268, 1.937)
        q.rim(0.0, 0.0, 0.057, 2.139, 2.197, 0.082, 0.443, 0.074, f.body, 4)
        q.drum(0.0, 0.0, 0.098, 0.928, 0.928, 0.079, f.body, 32)
        q.drum(0.0, 0.0, 0.143, 0.793, 0.793, 0.028, m.tire, 32)
        q.ring(0.0, 0.0, 0.157, 0.863, 0.863, 0.051, 0.039, f.edge, segments=32)
        for i in range(10):
            c = q.moved(yaw=i * 36.0)
            c.beam((-0.108 * side, 0.221, 0.179), (0.115 * side, 0.697, 0.177), 0.146, f.fold, 0.033)
        q.drum(0.0, 0.0, 0.183, 0.242, 0.242, 0.047, f.seam, 18)
        q.ring(0.0, 0.0, 0.207, 0.18, 0.18, 0.028, 0.019, f.edge, segments=18)
    for i in range(3):
        z = 3.376 + i * 0.141
        p.beam((-3.811, z, 0.136), (3.811, z, 0.136), 0.083, f.edge if i == 1 else f.body, n=8)
    for i in range(-3, 4):
        p.box(i * 1.139, 3.511, 0.134, 0.082, 0.44, 0.127, f.fold, cut=0.026)
