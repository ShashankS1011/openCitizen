"""Dockside trade carts, cable tackle, courier trike and an orchard trough."""

from __future__ import annotations

from math import cos, sin, tau
from random import Random

from . import nursery, plant, service
from .metal import add, cubic, radial


def _castor(q, r):
    """A wheel, fork and thrust washer with its tyre tangent to grade."""
    p = q.elevation(z=r)
    p.drum(0.0, 0.0, 0.0, r, r, r * 0.654, q.tire, 16)
    p.drum(0.0, 0.0, 0.0, r * 0.614, r * 0.614, r * 0.793, q.steel, 10)
    p.drum(0.0, 0.0, 0.0, r * 0.281, r * 0.281, r * 1.152, q.bronze, 8)
    for s in (-1.0, 1.0):
        q.beam((0.0, s * r * 0.424, r), (-r * 0.213, s * r * 0.424, 2.09 * r), r * 0.233, q.graphite)
    q.drum(-r * 0.207, 0.0, r * 2.069, 0.636 * r, 0.636 * r, r * 0.271, q.graphite, 10)


def _skate(m, w, d, r, coat):
    z = 2.357 * r
    for i in (-1.0, 1.0):
        for j in (-1.0, 1.0):
            p = m.moved(i * (w * 0.5 - 1.22 * r), j * (d * 0.5 - 0.79 * r), yaw=180.0 if i < 0 else 0.0)
            _castor(p, r)
    m.box(0.0, 0.0, z - 0.031, w, d, 0.082, coat, cut=0.051, segments=2)
    m.rim(0.0, 0.0, z - 0.027, w + 0.015, d + 0.015, 0.047, 0.061, 0.074, m.graphite)
    m.solid(0.0, 0.0, z * 0.5, w - 0.057, d - 0.047, z + 0.007, cut=0.059)
    return z + 0.008


def carboy(m):
    """Two low-pressure grow vessels nested in the same handtruck."""
    z = _skate(m, 1.019, 0.63, 0.101, m.steel)
    q = m.moved(z=z)
    q.solid(0.0, 0.0, 0.607, 0.983, 0.548, 1.219, cut=0.108)
    for j in (-1.0, 1.0):
        x = 0.244 * j
        p = q.moved(x, -0.017)
        h = 0.843 if j > 0 else 1.017
        service.cell(p, h, 0.213, p.hull if j > 0 else p.blue)
        # Rubber cradle, screw collar and spring-loaded blow-off cap.
        p.ring(0.0, 0.0, 0.079, 0.239, 0.239, 0.047, 0.138, q.tire, 12)
        p.ring(0.0, 0.0, h * 0.386, 0.218, 0.218, 0.024, 0.117, q.bronze, 18)
        panel = p.elevation(y=-0.21, z=h * 0.54)
        panel.plate(0.132, 0.086, 0.022, q.steel, 0.019)
        panel.moved(z=0.019).plate(0.107, 0.047, 0.013, q.tire, 0.015)
        for mark in range(4):
            panel.box(
                (mark - 1.5) * 0.019, 0.0, 0.031, 0.008, 0.023, 0.009, q.honey if mark < 2 + j else q.steel
            )
        c = p.moved(z=h + 0.011)
        c.drum(0.0, 0.0, 0.061, 0.066, 0.066, 0.144, q.bronze, 10)
        c.drum(0.0, 0.0, 0.129, 0.084, 0.084, 0.056, q.tire, 10)
        c.elevation(y=-0.092, z=0.125).drum(0.0, 0.0, -0.013, 0.043, 0.043, 0.103, q.bronze, 9)
        plant.pressure(c.elevation(y=-0.116, z=0.125), 0.077, q.graphite)
        c.box(0.0, 0.019, 0.009, 0.197, 0.04, 0.056, q.tire, cut=0.008)
        c.beam((-0.053, 0.0, 0.127), (0.111, 0.0, 0.127), 0.021, q.steel, n=6)
        q.beam((x, 0.233, 0.0), (x, 0.242, 1.273), 0.044, q.steel, n=7)
        q.beam((j * 0.476, -0.118, 0.0), (x, 0.245, 0.657), 0.043, q.steel, n=6)
    q.beam((-0.361, 0.244, 1.262), (0.361, 0.244, 1.262), 0.053, q.graphite, n=8)
    q.box(0.0, 0.246, 0.913, 0.584, 0.048, 0.157, q.blue, cut=0.017)
    q.cable(
        cubic((-0.244, 0.0, 1.144), (-0.163, 0.024, 1.486), (0.247, -0.113, 1.452), (0.244, 0.0, 0.982), 14),
        0.034,
        q.tire,
        8,
    )
    for z in (0.198, 0.641):
        q.rim(0.0, -0.008, z, 0.972, 0.527, 0.043, 0.119, 0.054, q.graphite)
        q.box(0.0, -0.274, z + 0.026, 0.089, 0.054, 0.114, q.bronze, cut=0.011)
    # The two unloading straps turn over a rear cleat.
    for s in (-1.0, 1.0):
        p = q.moved(0.401 * s, -0.246, 0.083)
        p.beam((0.0, 0.0, 0.019), (-0.364 * s, -0.011, 0.598), 0.039, q.tire, depth=0.024)


def reels(m):
    """An insulated umbilical winding drum with a brake and ratchet plate."""
    m.solid(0.0, 0.0, 0.356, 1.271, 0.661, 0.712, cut=0.136)
    m.solid(0.0, 0.0, 0.856, 0.836, 0.627, 0.501, cut=0.192)
    for side in (-1.0, 1.0):
        y = side * 0.311
        p = m.moved(y=y)
        p.box(0.0, 0.0, 0.082, 1.337, 0.109, 0.101, m.steel, cut=0.036)
        for s in (-1.0, 1.0):
            p.box(0.531 * s, 0.0, 0.028, 0.237, 0.134, 0.061, m.tire, cut=0.029)
            p.beam((0.021 * s, 0.0, 0.634), (0.543 * s, 0.0, 0.084), 0.079, m.graphite)
        m.beam((0.547 * side, -0.31, 0.091), (0.547 * side, 0.31, 0.091), 0.061, m.graphite)
    p = m.elevation(z=0.631)
    p.drum(0.0, 0.0, 0.0, 0.211, 0.211, 0.455, m.bronze, 20)
    for j in (-1.0, 1.0):
        q = p.moved(z=0.241 * j)
        q.ring(0.0, 0.0, 0.0, 0.428, 0.428, 0.08, 0.04, m.cobalt, 20)
        q.ring(0.0, 0.0, 0.0, 0.217, 0.217, 0.129, 0.054, m.cobalt, 20)
        q.ring(0.0, 0.0, 0.0, 0.454, 0.454, 0.055, 0.062, m.steel, 24)
        for k in range(8):
            node = q.moved(yaw=45.0 * k)
            node.box(0.279, 0.0, 0.019 * j, 0.259, 0.043, 0.039, m.graphite)
            node.box(0.284, 0.001, 0.002, 0.242, 0.056, 0.025, m.steel)
            node.drum(0.385, 0.0, 0.039 * j, 0.027, 0.027, 0.022, m.bronze, 8)
    # Raised windings, exposed between the cheeks on either side.
    p.drum(0.0, 0.0, 0.0, 0.311, 0.311, 0.449, m.bronze, 20)
    p.cable(
        [
            (0.334 * cos(i * tau / 20.0), 0.334 * sin(i * tau / 20.0), -0.185 + i * 0.00231)
            for i in range(161)
        ],
        0.052,
        m.orange,
        7,
    )
    p.drum(0.0, 0.0, 0.0, 0.136, 0.136, 0.742, m.graphite, 14)
    p.ring(0.0, 0.0, 0.377, 0.13, 0.13, 0.031, 0.025, m.honey, 16)
    for side in (-1.0, 1.0):
        q = p.moved(yaw=side * 47.0)
        q.box(0.0, -0.481, 0.347, 0.249, 0.051, 0.024, m.bronze, cut=0.009)
        q.box(0.0, -0.481, 0.365, 0.183, 0.031, 0.023, m.tire)
    p.drum(0.0, 0.0, 0.374, 0.061, 0.061, 0.065, m.steel, 10)
    p.drum(0.0, 0.0, 0.412, 0.041, 0.041, 0.029, m.graphite, 6)
    # Returned length loops behind the headstock, then out to the socket.
    b = m.moved(0.596, 0.097, 0.222)
    b.box(0.0, 0.0, 0.0, 0.124, 0.336, 0.277, m.steel, cut=0.036)
    b.elevation(y=-0.161).drum(0.0, 0.0, 0.0, 0.048, 0.048, 0.128, m.graphite, 8)
    m.cable(
        cubic((0.0, 0.181, 0.994), (0.32, 0.17, 1.141), (0.611, 0.027, 0.723), (0.596, 0.076, 0.318)),
        0.053,
        m.orange,
    )


def porter(m):
    """A stack of reefers strapped to a folding porter frame."""
    z = _skate(m, 0.997, 0.927, 0.114, m.graphite)
    p = m.moved(y=-0.052, z=z)
    service.bin_rail(p, 0.863, 0.697, 0.482, m.hull)
    service.bin_rail(p.moved(x=-0.019, z=0.479, yaw=4.0), 0.842, 0.653, 0.383, m.cobalt)
    service.bin_rail(p.moved(x=0.047, z=0.857, yaw=-3.0), 0.679, 0.606, 0.421, m.blue)
    for s in (-1.0, 1.0):
        x = 0.394 * s
        p.beam((x, 0.421, 0.0), (x, 0.421, 1.396), 0.044, m.steel, n=8)
        p.beam((x, 0.387, 0.52), (x, 0.387, 1.397), 0.047, m.graphite, n=8)
        p.beam((x, 0.416, 0.71), (s * 0.46, -0.131, 0.0), 0.052, m.bronze)
    p.beam((-0.431, 0.417, 1.391), (0.431, 0.417, 1.391), 0.068, m.tire, n=9)
    p.solid(0.0, 0.029, 0.601, 0.925, 0.813, 1.243, cut=0.084)
    for s in (-1.0, 1.0):
        # Nylon web goes right over the top case. Small lower cam cleats
        # house the clips on both ends rather than terminating in air.
        p.cable(
            [
                (0.214 * s, -0.391, 0.0),
                (0.211 * s, -0.389, 0.386),
                (0.217 * s, -0.361, 0.719),
                (0.182 * s, -0.303, 1.303),
                (0.22 * s, 0.331, 1.286),
                (0.221 * s, 0.367, 0.0),
            ],
            0.042,
            m.bronze,
            n=4,
        )
        p.box(0.212 * s, -0.378, 0.398, 0.084, 0.049, 0.171, m.steel, cut=0.011)
        p.box(0.212 * s, -0.404, 0.409, 0.044, 0.022, 0.113, m.tire, cut=0.009)
    q = p.elevation(-0.021, -0.272, 1.061)
    q.plate(0.228, 0.237, 0.043, m.graphite)
    for i in range(4):
        q.box(0.0, -0.053 + 0.037 * i, 0.039, 0.153, 0.021, 0.02, m.jade if i < 3 else m.steel)


def _rim(q, r):
    """Twin lips on a low-profile tyre. The centre exposes its brake rotor."""

    # Rounded tyre with a separate central tread and stamped sidewall.
    def edge(z, scale):
        return [(r * scale * cos(t), r * scale * sin(t), r * z) for t in (j * tau / 24 for j in range(24))]

    q.loft(
        [
            edge(z, k)
            for z, k in (
                (-0.159, 0.798),
                (-0.172, 0.921),
                (-0.121, 0.969),
                (-0.047, 1.0),
                (0.047, 1.0),
                (0.121, 0.969),
                (0.172, 0.921),
                (0.159, 0.798),
                (-0.159, 0.798),
            )
        ],
        q.tire,
        False,
        False,
    )
    for j in range(2):
        q.ring(0.0, 0.0, (-0.022 if j == 0 else 0.022), r + 0.0008, r + 0.0008, 0.024, 0.012, q.graphite, 24)
    q.ring(0.0, 0.0, 0.0, 0.798 * r, 0.798 * r, 0.105 * r, 0.267 * r, q.steel, 24)
    q.drum(0.0, 0.0, 0.0, 0.351 * r, 0.351 * r, 0.371 * r, q.graphite, 16)
    q.drum(0.0, 0.0, 0.0, 0.238 * r, 0.238 * r, 0.662 * r, q.bronze, 12)
    for j in range(9):
        g = q.moved(yaw=j * 40.0)
        g.beam((0.296 * r, 0.0, -0.044 * r), (0.711 * r, 0.221 * r, 0.074 * r), 0.033, q.graphite)
    for s in (-1.0, 1.0):
        q.ring(0.0, 0.0, s * 0.139 * r, 0.741 * r, 0.741 * r, 0.037 * r, 0.021 * r, q.honey, 24)
        q.ring(0.0, 0.0, s * 0.16 * r, 0.383 * r, 0.383 * r, 0.161 * r, 0.054 * r, q.steel, 16)
        for j in range(5):
            q.moved(yaw=72.0 * j).drum(
                0.28 * r, 0.0, s * 0.19 * r, 0.031 * r, 0.031 * r, 0.092 * r, q.tire, 6
            )
        q.drum(0.0, 0.0, 0.329 * s * r, 0.114 * r, 0.114 * r, 0.104 * r, q.steel, 8)


def _guard(q, r, coat, lo, hi):
    """Rolled mudguard in a vertical plane, turned edge at either side."""
    n = 18
    bands = [
        radial(lo, hi, r * i, n, r * j)
        for i, j in ((1.041, -0.251), (1.132, -0.226), (1.132, 0.226), (1.041, 0.251), (1.041, -0.251))
    ]
    for i in range(len(bands) - 1):
        for j in range(n):
            q.face([bands[i][j], bands[i][j + 1], bands[i + 1][j + 1], bands[i + 1][j]], coat)
    for j in (0, n):
        q.face([b[j] for b in bands[:-1]][:: 1 if j == 0 else -1], coat)


def trike(m):
    """A short-wheelbase delivery trike, parked with the forks tucked in."""
    r = 0.294
    back = -0.814
    front = 0.854
    # The broad trolley bed loads two sprung bogies. The rider remains
    # in front of the load, with a step-through channel under the saddle.
    m.beam((back, -0.403, r), (back, 0.403, r), 0.107, m.graphite, n=10)
    for s in (-1.0, 1.0):
        y = 0.389 * s
        p = m.elevation(back, y, r)
        _rim(p, r)
        _guard(p, r, m.orange, 27.0, 173.0)
        for j in (-1.0, 1.0):
            x = back + 0.235 * j
            m.beam((x, y, 0.437), (x, y, 0.687), 0.041, m.graphite, n=6)
            m.beam((back, y + 0.081 * s, r), (x, y, 0.658), 0.047, m.steel)
        m.beam((back, y * 0.633, r), (-0.439, y, 0.714), 0.071, m.graphite, n=7)
    m.box(back, 0.0, 0.693, 0.784, 0.936, 0.132, m.graphite, cut=0.073, segments=2)
    m.rim(back, 0.0, 0.716, 0.796, 0.947, 0.044, 0.077, 0.097, m.orange)
    service.bin_rail(m.moved(back, 0.0, 0.756), 0.721, 0.831, 0.571, m.hull)
    m.solid(back, 0.0, 0.661, 0.787, 0.934, 1.322, cut=0.067)
    for s in (-1.0, 1.0):
        m.beam((-0.471, 0.271 * s, 0.616), (0.419, 0.251 * s, 0.218), 0.089, m.steel)
        m.beam((-0.491, 0.268 * s, 0.626), (-0.562, 0.12 * s, 0.203), 0.051, m.tire, n=6)
        m.beam((-0.549, 0.116 * s, 0.207), (0.431, 0.116 * s, 0.207), 0.078, m.graphite)
        m.box(0.219, 0.178 * s, 0.286, 0.47, 0.183, 0.061, m.tire, cut=0.047)
        m.box(0.219, 0.259 * s, 0.302, 0.281, 0.049, 0.042, m.honey, cut=0.009)
    m.box(-0.386, 0.0, 0.457, 0.369, 0.497, 0.471, m.orange, cut=0.09, segments=3)
    m.box(-0.106, 0.0, 0.329, 0.51, 0.387, 0.231, m.graphite, cut=0.061)
    m.beam((-0.308, 0.0, 0.601), (-0.162, 0.0, 0.892), 0.114, m.steel, n=9)
    m.box(-0.137, 0.0, 0.869, 0.397, 0.37, 0.122, m.tire, cut=0.13, segments=3)
    m.taper(
        -0.164,
        0.0,
        0.897,
        0.439,
        0.394,
        0.153,
        ((-0.022, 0.021), (0.021, 0.0), (0.062, 0.016), (0.079, 0.066)),
        m.hide,
        n=4,
    )
    m.rim(-0.164, 0.0, 0.916, 0.441, 0.396, 0.036, 0.154, 0.009, m.tire, 4)
    m.cable(
        cubic((-0.241, 0.0, 0.831), (-0.59, 0.0, 0.681), (-0.127, 0.0, 0.579), (-0.356, 0.0, 0.442)),
        0.034,
        m.tire,
        n=8,
    )
    for s in (-1.0, 1.0):
        q = m.moved(yaw=0.0 if s < 0 else 180.0)
        h = q.elevation(-0.817 if s < 0 else 0.817, -0.403, 1.009)
        h.plate(0.501, 0.261, 0.038, m.graphite, 0.031)
        h.moved(z=0.034).plate(0.427, 0.199, 0.021, m.steel, 0.017)
        for i in (-1.0, 0.0, 1.0):
            h.box(i * 0.137, 0.0, 0.054, 0.037, 0.121, 0.02, m.graphite)
        h.box(0.0, -0.033, 0.064, 0.417, 0.024, 0.013, m.orange)
        dock = q.elevation(-0.38 if s < 0 else 0.38, -0.245, 0.571)
        dock.plate(0.211, 0.116, 0.036, m.graphite, 0.041)
        for i in range(4):
            dock.box(-0.051 + i * 0.034, 0.0, 0.038, 0.016, 0.049, 0.012, m.honey)
        for j in range(3):
            y = s * 0.361
            m.box(-1.006 + j * 0.147, y, 0.697, 0.061, 0.258, 0.071, m.steel, cut=0.022)
    m.solid(-0.086, 0.0, 0.529, 0.674, 0.508, 0.841, cut=0.117)
    m.solid(0.546, 0.0, 0.521, 0.677, 0.38, 0.688, cut=0.128)
    # Front wheel, forks and suspension. The fairing is closed at the
    # front with a light in a chamfered bronze recess, then a dipped beam.
    p = m.elevation(front, 0.0, r)
    _rim(p, r)
    _guard(p, r, m.hull, 44.0, 181.0)
    m.solid(front, 0.0, 0.319, 0.523, 0.192, 0.638, cut=0.088)
    m.box(0.393, 0.0, 0.237, 0.156, 0.537, 0.117, m.graphite, cut=0.032)
    m.beam((0.386, 0.0, 0.246), (0.647, 0.0, 0.812), 0.142, m.graphite, n=8)
    for s in (-1.0, 1.0):
        m.beam((front, 0.085 * s, r), (0.618, 0.106 * s, 1.152), 0.058, m.steel, n=9)
        m.beam((front, 0.088 * s, r), (0.766, 0.092 * s, 0.646), 0.082, m.graphite, n=10)
        m.beam((0.644, 0.106 * s, 1.094), (0.483, 0.383 * s, 1.142), 0.042, m.graphite, n=7)
        m.beam((0.489, 0.281 * s, 1.133), (0.473, 0.406 * s, 1.146), 0.067, m.tire, n=8)
    m.box(0.636, 0.0, 0.936, 0.229, 0.303, 0.423, m.orange, cut=0.067, segments=2)
    m.box(0.613, 0.0, 1.133, 0.211, 0.361, 0.103, m.graphite, cut=0.051)
    # Printed charge indicators in the bracket beneath the handlebars.
    m.moved(0.572, 0.0, 1.161).pitched(-11.0).plate(0.129, 0.243, 0.023, m.tire, 0.022)
    for j in range(5):
        m.box(0.567, -0.061 + 0.03 * j, 1.189, 0.064, 0.019, 0.017, m.honey if j < 3 else m.steel)
    for s in (-1.0, 1.0):
        g = m.moved(0.489, s * 0.362, 1.165)
        g.cable(
            cubic((0.0, 0.0, -0.026), (-0.083, 0.0, 0.197), (0.064, 0.018, 0.174), (0.077, 0.0, 0.226)),
            0.017,
            m.steel,
            n=6,
        )
        g.section(0.083, 0.0, 0.23).plate(0.113, 0.083, 0.017, m.tire, 0.033)
        g.moved(0.089, 0.0, 0.23, yaw=180.0).section().plate(0.094, 0.065, 0.011, m.steel, 0.023)
    p = m.section(0.732, 0.0, 0.951)
    p.plate(0.268, 0.227, 0.121, m.graphite, 0.054, 0.02)
    p.moved(z=0.107).plate(0.217, 0.113, 0.031, m.white, 0.044)
    m.cable(
        cubic((0.451, -0.307, 1.126), (0.273, -0.327, 0.941), (0.412, -0.208, 0.657), (0.561, -0.054, 0.61)),
        0.024,
        m.tire,
    )
    m.cable(
        cubic((0.398, 0.238, 0.273), (0.396, 0.541, 0.041), (-0.373, 0.19, 0.262), (-0.396, 0.199, 0.501)),
        0.023,
        m.bronze,
    )
    p = m.section(-1.164, 0.0, 0.784)
    p.box(0.0, 0.0, -0.007, 0.611, 0.074, 0.089, m.tire, cut=0.014)
    p.box(0.0, 0.0, -0.047, 0.396, 0.041, 0.036, m.rose, cut=0.011)
    m.solid(0.594, 0.0, 0.922, 0.181, 0.324, 0.445, cut=0.061)


def planter(m):
    """Grafted rain plum in a cast trough, roots turning through a pebble bed."""
    m.solid(0.0, 0.0, 0.292, 1.418, 0.759, 0.591, cut=0.177)
    m.taper(
        0.0,
        0.0,
        0.0,
        1.413,
        0.747,
        0.192,
        ((0.0, 0.11), (0.101, 0.088), (0.491, 0.0), (0.592, 0.009)),
        m.hull,
        n=3,
    )
    m.rim(0.0, 0.0, 0.514, 1.463, 0.771, 0.073, 0.188, 0.089, m.bronze, 3)
    m.rim(0.0, 0.0, 0.154, 1.284, 0.636, 0.049, 0.183, 0.046, m.graphite, 3)
    m.box(0.0, 0.0, 0.575, 1.32, 0.645, 0.06, m.tire, cut=0.177, segments=3)
    p = m.elevation(0.16, -0.347, 0.298)
    p.box(0.0, 0.0, 0.0, 0.439, 0.136, 0.053, m.graphite, cut=0.026)
    p.box(0.0, 0.0, 0.024, 0.362, 0.021, 0.02, m.warm)
    rng = Random(81457)
    for j in range(42):
        x = rng.uniform(-0.548, 0.534)
        y = rng.uniform(-0.231, 0.23)
        peb = m.moved(x, y, 0.588, yaw=rng.uniform(-64.0, 89.0))
        k = rng.uniform(0.045, 0.084)
        peb.drum(0.0, 0.0, 0.016, k, k * 0.773, k * 0.618, m.enamel if j % 3 else m.steel, 7)
    for j in range(4):
        a = j * 90.0 + 15.0
        p = m.moved(-0.054, 0.0, 0.604, yaw=a)
        p.cable(
            cubic((0.012, 0.0, 0.25), (0.083, 0.0, -0.137), (0.146, 0.09, 0.086), (0.308, 0.0, -0.014)),
            lambda t: 0.166 - 0.122 * t,
            m.wood,
            7,
        )
    trunks = cubic((-0.08, 0.0, 0.567), (0.162, 0.0, 0.939), (-0.298, 0.0, 0.973), (-0.092, 0.0, 1.454))
    m.cable(trunks, lambda t: 0.177 - 0.084 * t, m.wood, 9)
    m.solid(-0.091, 0.0, 0.996, 0.216, 0.219, 0.852, cut=0.057)
    for j, (k, tip) in enumerate(
        (
            (3, (0.327, 0.011, 1.172)),
            (5, (-0.397, -0.019, 1.321)),
            (7, (0.357, -0.046, 1.473)),
            (10, (-0.167, 0.053, 1.534)),
            (6, (0.116, -0.053, 1.529)),
            (8, (-0.393, 0.057, 1.547)),
        )
    ):
        x, y, z = tip
        b = trunks[k]
        m.cable(
            cubic(b, add(b, (0.3 * x, 0.0, 0.011)), (x, y, z - 0.13), tip, 8),
            lambda t: 0.091 - 0.057 * t,
            m.wood,
            7,
        )
        nursery.spray(m.moved(*tip), 0.337, 0.403, 433 + j, count=15, blooms=j == 3)
        for n in (-1.0, 1.0):
            p = m.moved(*tip, yaw=90.0 * n)
            stem = (0.113, 0.111 if j % 2 else -0.122, 0.096)
            p.beam((0.0, 0.0, 0.0), stem, 0.035, m.wood, n=6)
            nursery.spray(p.moved(*stem), 0.209, 0.212, 433 + j + 8 * n, count=9, blooms=False)
    for j in (-1.0, 1.0):
        nursery.spray(m.moved(0.477 * j, 0.029, 0.603), 0.234, 0.336, 674 + j, count=8, blooms=False)
        nursery.spray(m.moved(0.286 * j, -0.178, 0.603), 0.169, 0.151, 674 - j, count=6, blooms=True)
        m.elevation(0.501 * j, -0.365, 0.433).drum(0.0, 0.0, 0.0, 0.018, 0.018, 0.049, m.graphite, 7)
        m.box(0.512 * j, -0.348, 0.356, 0.046, 0.051, 0.329, m.bronze, cut=0.017)


CARTS = {"carboy": carboy, "reels": reels, "porter": porter, "trike": trike, "planter": planter}
