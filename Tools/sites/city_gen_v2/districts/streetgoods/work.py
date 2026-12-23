"""Loose objects left at a shift change or at the rear of a textile shop."""

from math import cos, sin

from ...waterfront_mesh import oval
from .hardware import eye, rag


def _pail(q, body, raised):
    radius = 0.197
    q.lathe(
        [
            (-0.016, 0.146),
            (0.038, 0.151),
            (0.285, 0.186),
            (0.322, radius),
            (0.33, radius),
            (0.331, 0.18),
            (0.303, 0.173),
            (0.034, 0.131),
            (0.009, 0.116),
        ],
        body,
        20,
    )
    for h, r in [(0.029, 0.156), (0.284, 0.192), (0.326, 0.203)]:
        q.ring(0, 0, h, r, r, 0.018, 0.017, q.steel, 20)
    for s in (-1, 1):
        q.section(0.183 * s, 0, 0.261).drum(0, 0, 0, 0.036, 0.036, 0.066, q.graphite, 10)
    # One bail is caught on the tools. The other has dropped clear of the lip.
    wire = q.moved(z=0.261).pitched(43 if raised else -58)
    wire.cable(
        [
            (-0.207, 0, 0),
            (-0.217, 0, 0.095),
            (-0.187, 0, 0.174),
            (-0.126, 0, 0.216),
            (-0.066, 0, 0.231),
            (0.066, 0, 0.231),
            (0.126, 0, 0.216),
            (0.187, 0, 0.174),
            (0.217, 0, 0.095),
            (0.207, 0, 0),
        ],
        0.014,
        q.steel,
        6,
    )
    wire.beam((-0.069, 0, 0.231), (0.069, 0, 0.231), 0.032, q.tire, n=8)
    q.drum(0, 0, 0.147, 0.185, 0.185, 0.327, -1, 10, True)


def _brush(q):
    # The split pad is mounted crosswise to the short telescoping shank.
    q.lathe(
        [(-0.087, 0.022), (0.211, 0.017), (0.236, 0.024), (0.389, 0.022), (0.411, 0.014), (0.582, 0.014)],
        q.steel,
        9,
    )
    q.drum(0, 0, 0.299, 0.029, 0.029, 0.172, q.tire, 9)
    q.drum(0, 0, 0.566, 0.034, 0.034, 0.097, q.orange, 10)
    q.box(0, 0, 0.612, 0.223, 0.061, 0.039, q.graphite, cut=0.023, segments=2)
    for j in (-1, 1):
        for i in range(-6, 7):
            q.beam(
                (0.015 * i, j * 0.012, 0.624),
                (0.019 * i + 0.002 * sin(i), j * 0.018, 0.681 - 0.007 * cos(4 * i + j)),
                0.018,
                q.linen if j > 0 or i % 4 else q.hide,
                n=6,
            )
    for i in range(3):
        q.drum(0, 0, 0.329 + i * 0.018, 0.031, 0.031, 0.007, q.orange, 9)


def _wrench(q):
    q.box(0, 0, 0.269, 0.036, 0.022, 0.684, q.steel, cut=0.009)
    q.box(0, 0, 0.248, 0.056, 0.044, 0.291, q.blue, cut=0.017, segments=2)
    q.elevation(0, 0, 0.601).drum(0, 0, 0, 0.05, 0.046, 0.043, q.steel, 10)
    head = q.elevation(0, 0, 0.617).moved(yaw=-17)
    head.box(0, 0.016, 0, 0.137, 0.051, 0.046, q.steel, cut=0.016)
    head.beam((-0.048, 0.027, 0), (-0.06, 0.087, 0), 0.04, q.steel, depth=0.038)
    head.box(0.029, 0.053, 0, 0.031, 0.067, 0.04, q.graphite, cut=0.009)
    head.beam((-0.037, 0.006, 0.024), (0.024, 0.006, 0.024), 0.022, q.graphite, n=6)
    for i in range(4):
        head.beam((-0.032 + i * 0.013, 0.006, 0.024), (-0.026 + i * 0.013, 0.006, 0.024), 0.027, q.steel, n=6)


def _sprayer(q):
    q.lathe(
        [
            (-0.007, 0.057),
            (0.025, 0.075),
            (0.312, 0.074),
            (0.367, 0.067),
            (0.39, 0.045),
            (0.419, 0.028),
            (0.489, 0.031),
        ],
        q.orange,
        14,
    )
    q.drum(0, 0, 0.458, 0.037, 0.037, 0.073, q.graphite, 10)
    q.drum(0, 0, 0.499, 0.047, 0.047, 0.04, q.steel, 10)
    q.taper(0.019, 0, 0.511, 0.206, 0.071, 0.02, [(0, 0.014), (0.041, 0), (0.079, 0.023)], q.graphite)
    q.section(0.13, 0, 0.551).drum(0, 0, 0, 0.031, 0.031, 0.057, q.orange, 9)
    q.section(0.157, 0, 0.551).drum(0, 0, 0, 0.013, 0.013, 0.011, q.tire, 7)
    q.cable([(0.054, 0, 0.528), (0.062, 0, 0.488), (0.089, 0, 0.462), (0.096, 0, 0.422)], 0.019, q.blue, 6)
    q.solid(0, 0, 0.418, 0.112, 0.076, 0.287, cut=0.026)


def pails(m):
    """Two open pails with weighted tools, wire bails and a wrung-out cloth."""
    left = m.moved(-0.211, 0.239, yaw=-8)
    _pail(left, m.orange, False)
    left.drum(0, 0, 0.091, 0.149, 0.149, 0.025, m.graphite, 18)
    brush = left.moved(-0.058, 0.027, 0.091, yaw=18).pitched(-14)
    wrench = left.moved(0.054, 0.055, 0.078, yaw=-33).pitched(-18)
    _brush(brush)
    _wrench(wrench)
    brush.solid(0, 0, 0.391, 0.043, 0.046, 0.406)
    brush.solid(0, 0, 0.62, 0.209, 0.051, 0.079)
    wrench.solid(0, 0, 0.412, 0.061, 0.042, 0.469)
    right = m.moved(0.197, 0.448, yaw=26)
    _pail(right, m.steel, True)
    right.drum(0, 0, 0.213, 0.163, 0.163, 0.043, m.blue, 18)
    rag(right.moved(0, -0.194, 0.339).pitched(9), 0.167, 0.241, m.blue, m.linen, 0.006)
    _sprayer(right.moved(0.037, 0.011, 0.013, -39))
    right.box(-0.088, 0.022, 0.194, 0.057, 0.127, 0.359, m.tire, cut=0.018)
    right.box(-0.091, 0.022, 0.319, 0.059, 0.132, 0.044, m.hide, cut=0.021)


def _bale(q, fabric, strap, h, d):
    """Padded soft case pinched into two straps, with soft end gussets."""

    def girth(t, fullness, extra=0.0):
        # Keep the bottom flat where compressed by the weight of the case.
        pts = oval(0, 0, t, d * fullness + extra, h * fullness + extra, 16, power=0.57)
        return [
            (t, y * (1 + 0.026 * sin(31 * t + 9 * z)), max(-h - 0.003, z + 0.008 * sin(t * 39 + 7 * y)))
            for y, z, _ in pts
        ]

    sections = [
        (-0.389, 0.72),
        (-0.356, 0.89),
        (-0.304, 1),
        (-0.232, 1.02),
        (-0.208, 0.971),
        (-0.159, 0.963),
        (-0.123, 1.02),
        (0, 1.048),
        (0.131, 1.019),
        (0.163, 0.966),
        (0.21, 0.965),
        (0.234, 1.02),
        (0.311, 0.992),
        (0.359, 0.91),
        (0.389, 0.679),
    ]
    q.loft([girth(x, f) for x, f in sections], fabric)
    for s in (-1, 1):
        # The straps follow the bulges, including the short return under
        # the case. Two thin loops hold the buckle tongues.
        band = [(0.153, 0.983, 0.003), (0.16, 0.974, 0.012), (0.212, 0.974, 0.012), (0.221, 0.987, 0.003)]
        q.loft([girth(s * x, f, t) for x, f, t in band[::s]], strap, caps=False)
        buckle = q.elevation(s * 0.186, -0.979 * d, 0.013)
        buckle.banding(0.093, 0.109, 0.015, 0.031, q.brass, 0.018, 1)
        buckle.box(0, 0, 0.024, 0.019, 0.096, 0.018, q.brass)
        turn = girth(s * 0.306, 0.999, 0.001)
        q.cable([*turn, turn[0]], 0.013, strap, 6)
    eye(q.elevation(0, -d * 1.012, 0.026), 0.232, 0.056, strap, 0.036)
    q.solid(0, 0, -0.002, 0.754, d * 1.94, h * 2.03, cut=0.122)


def _roll(q, r, h, cloth):
    q.drum(0, 0, h / 2, r, r, h, cloth, 14)
    for z in (h * 0.158, h * 0.815):
        q.ring(0, 0, z, r + 0.007, r + 0.007, 0.012, 0.056, q.hide, 14)
        q.box(0, -r - 0.004, z, 0.035, 0.019, 0.045, q.brass)
    q.drum(0, 0, h, 0.067, 0.067, 0.024, q.tire, 12)
    q.ring(0, 0, h + 0.018, 0.069, 0.069, 0.019, 0.028, q.hide, 12)
    q.ring(0, 0, h + 0.001, r, r, 0.021, 0.013, cloth, 14)


def bundles(m):
    """Two lashed sacks and a strapped quiver of unequal textile rolls."""
    _bale(m.moved(-0.307, 0.414, 0.181, -5), m.indigo, m.hide, 0.194, 0.291)
    _bale(m.moved(-0.276, 0.453, 0.544, 5), m.hide, m.tire, 0.181, 0.279)
    # A folded waybill pouch held tight on the upper bag.
    pouch = m.moved(-0.339, 0.432, 0.732, -14)
    pouch.taper(
        0, 0, 0, 0.324, 0.284, 0.049, [(-0.037, 0.021), (0.013, 0), (0.063, 0.007), (0.083, 0.048)], m.indigo
    )
    pouch.box(0, 0, 0.079, 0.054, 0.281, 0.027, m.hide, cut=0.011)
    pouch.box(0, -0.035, 0.087, 0.087, 0.054, 0.028, m.brass, cut=0.009)
    pouch.solid(0, 0, 0.027, 0.281, 0.261, 0.104, cut=0.056)
    tray = m.moved(0.411, 0.46)
    tray.taper(
        0,
        0,
        0,
        0.56,
        0.693,
        0.11,
        [(-0.016, 0.041), (0.051, 0), (0.118, 0.014), (0.16, 0.048)],
        m.graphite,
        n=3,
    )
    tray.solid(0, 0, 0.07, 0.535, 0.66, 0.172, cut=0.089)
    for x, y, r, h, coat in [
        (-0.117, -0.108, 0.129, 0.731, m.linen),
        (0.139, -0.009, 0.122, 0.958, m.indigo),
        (-0.082, 0.177, 0.131, 1.119, m.linen),
    ]:
        roll = tray.moved(x, y, 0.148)
        _roll(roll, r, h, coat)
        if y < -0.10:
            # One loose length has been threaded through the common strap.
            rag(roll.moved(0, -r + 0.006, h + 0.004), 0.113, 0.335, m.linen, m.indigo, 0.005)
        roll.drum(0, 0, h * 0.49, r, r, h, -1, 8, True)
    tie = tray.moved(-0.005, 0.038, yaw=-7)
    tie.ring(0, 0, 0.519, 0.283, 0.302, 0.024, 0.071, m.tire, 20)
    tie.box(0, -0.294, 0.519, 0.107, 0.031, 0.094, m.brass, cut=0.012)
