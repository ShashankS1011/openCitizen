"""A braked pump cradle and a cook's cart between lunch runs."""

from math import sin, cos, tau

from ...nightlane.metal import cubic
from ...waterfront_mesh import oval
from .hardware import eye, rag


def _wheel(q, r, coat, n):
    # Tyre with a radiused shoulder. The wheel centre is a little below
    # nominal radius so it always bears on the uneven pavement.
    tire = q.elevation(z=r - 0.013)
    section = [(-0.43, 0.83), (-0.31, 0.99), (0.23, 1.0), (0.37, 0.94), (0.41, 0.79)]
    tire.lathe([(u * r, v * r) for u, v in section], q.tire, n)
    tire.drum(0, 0, r * 0.402, r * 0.649, r * 0.649, r * 0.107, coat, n)
    tire.lathe([(r * 0.43, r * 0.39), (r * 0.516, r * 0.31), (r * 0.55, r * 0.24)], q.graphite, 8)
    tire.drum(0, 0, r * 0.555, r * 0.179, r * 0.179, r * 0.042, q.steel, 6)
    q.box(0, r * 0.33, r * 1.25, r * 0.79, r * 0.64, r * 1.107, q.graphite, cut=r * 0.11)


def _capsule(q):
    # Guide shoes and two independent hoop straps lock the load to the deck.
    g = q.section(-0.162, 0, 0.923)
    g.lathe(
        [
            (-0.787, 0.224),
            (-0.762, 0.287),
            (-0.69, 0.354),
            (-0.592, 0.39),
            (-0.46, 0.402),
            (0.46, 0.402),
            (0.59, 0.391),
            (0.689, 0.359),
            (0.762, 0.285),
            (0.786, 0.203),
        ],
        q.cobalt,
        24,
    )
    g.drum(0, 0, 0, 0.399, 0.399, 1.425, -1, 12, True)
    for s in (-1, 1):
        x = 0.441 * s
        g.ring(0, 0, x, 0.429, 0.429, 0.041, 0.124, q.tire, 22)
        g.ring(0, 0, x, 0.44, 0.44, 0.024, 0.072, q.orange, 22)
        g.ring(0, 0, s * 0.678, 0.379, 0.379, 0.057, 0.041, q.steel, 20)
        end = g.moved(z=s * 0.748).pitched(90 - 90 * s)
        end.lathe([(-0.011, 0.306), (0.021, 0.292), (0.039, 0.222), (0.05, 0.209)], q.graphite, 20)
        end.ring(0, 0, 0.055, 0.161, 0.161, 0.034, 0.037, q.orange, 18)
        end.drum(0, 0, 0.069, 0.106, 0.106, 0.086, q.tire, 12)
        end.drum(0, 0, 0.112, 0.058, 0.058, 0.026, q.steel, 8)
        for a in range(5):
            pin = end.moved(0.181 * cos(tau * a / 5), 0.181 * sin(tau * a / 5), 0.048)
            pin.drum(0, 0, 0.007, 0.014, 0.014, 0.025, q.steel, 6)
        shoe = q.moved(x - 0.162)
        shoe.box(0, 0, 0.464, 0.174, 0.83, 0.133, q.tire, cut=0.044)
        shoe.solid(0, 0, 0.489, 0.147, 0.812, 0.192, cut=0.042)
        for yaw in (0, 180):
            f = shoe.moved(yaw=yaw)
            f.beam((0, -0.31, 0.43), (0, -0.418, 0.804), 0.132, q.graphite, 0.097)
            f.box(0, -0.396, 0.768, 0.168, 0.125, 0.164, q.orange, cut=0.029)
            f.elevation(0, -0.446, 0.781).drum(0, 0, 0.017, 0.048, 0.048, 0.033, q.tire, 10)
            f.box(0, -0.462, 0.683, 0.081, 0.059, 0.162, q.steel, cut=0.019)
    # Transport isolator recessed between two folded handles.
    ring = q.moved(-0.162, 0, 1.316)
    ring.lathe([(-0.035, 0.144), (0.034, 0.144), (0.061, 0.097), (0.084, 0.097)], q.graphite, 16)
    ring.drum(0, 0, 0.091, 0.088, 0.088, 0.037, q.orange, 12)
    ring.box(0, 0, 0.115, 0.145, 0.046, 0.041, q.tire, cut=0.018)
    for s in (-1, 1):
        eye(ring.moved(0.194 * s, 0, -0.017, 90), 0.264, 0.154, q.steel, 0.035)
    # A pressure gauge with a metal rim, a pointer and an isolation line.
    gauge = q.elevation(-0.219, -0.377, 1.003).pitched(-12)
    gauge.drum(0, 0, 0.027, 0.132, 0.132, 0.102, q.graphite, 14)
    gauge.drum(0, 0, 0.078, 0.109, 0.109, 0.014, q.tire, 14)
    gauge.ring(0, 0, 0.084, 0.124, 0.124, 0.018, 0.029, q.steel, 14)
    for j in range(7):
        gauge.moved(yaw=25 * j + 10).box(0.087, 0, 0.087, 0.024, 0.009, 0.009, q.orange if j < 2 else q.steel)
    gauge.moved(yaw=61).box(0.026, 0, 0.094, 0.116, 0.011, 0.013, q.arc)
    q.elevation(-0.009, -0.393, 1.021).drum(0, 0, 0.002, 0.039, 0.039, 0.052, q.steel, 8)
    q.cable(
        cubic(
            (-0.009, -0.376, 1.021), (0.07, -0.478, 1.003), (0.029, -0.476, 0.577), (-0.044, -0.405, 0.435), 6
        ),
        0.037,
        q.tire,
        6,
    )


def _drawbar(q):
    # Low hinge, twin sprung levers and a slack brake lead.
    for yaw in (0, 180):
        f = q.moved(yaw=yaw)
        x = 1 if yaw == 0 else -1
        f.beam((x * 0.806, -0.239, 0.362), (x * 0.806, -0.239, 0.594), 0.104, q.graphite)
        f.elevation(x * 0.806, -0.242, 0.577).drum(0, 0, 0, 0.105, 0.105, 0.177, q.orange, 12)
        f.beam((x * 0.806, -0.243, 0.574), (x * 0.98, -0.243, 1.392), 0.065, q.steel, n=8)
        f.beam((x * 0.806, -0.243, 0.574), (x * 0.868, -0.243, 0.869), 0.101, q.graphite, n=8)
        f.elevation(x * 0.806, -0.319, 0.577).drum(0, 0, 0.02, 0.043, 0.043, 0.038, q.steel, 6)
    q.cable(
        [
            (0.959, -0.244, 1.29),
            (0.999, -0.244, 1.465),
            (1.026, -0.212, 1.511),
            (1.026, -0.16, 1.531),
            (1.026, 0.16, 1.531),
            (1.026, 0.212, 1.511),
            (0.999, 0.244, 1.465),
            (0.959, 0.244, 1.29),
        ],
        0.053,
        q.graphite,
        8,
    )
    q.beam((1.026, -0.171, 1.531), (1.026, 0.171, 1.531), 0.077, q.tire, n=10)
    q.cable(
        cubic((0.839, -0.223, 0.388), (0.766, -0.462, 0.826), (1.064, -0.416, 0.734), (0.957, -0.088, 1.34)),
        0.026,
        q.tire,
        6,
    )
    dash = q.section(0.974, 0, 1.346).pitched(-18)
    dash.plate(0.543, 0.163, 0.051, q.orange, 0.048)
    dash.box(-0.059, 0, 0.052, 0.338, 0.106, 0.015, q.tire, cut=0.027)
    for j in range(4):
        dash.box(-0.168 + j * 0.062, -0.023 + j * 0.007, 0.061, 0.046, 0.031 + j * 0.014, 0.01, q.arc)
    dash.drum(0.167, 0, 0.067, 0.044, 0.044, 0.054, q.graphite, 10)
    q.beam((0.806, 0, 0.405), (1.004, 0, 1.521), 0.449, -1, 0.094, True)


def haul(m):
    """A rotary compressor lashed to a short-wheelbase dock dolly."""
    loaded(m, _capsule)


def loaded(m, cargo):
    """Common powered frame. The top is 449 mm above the paving."""
    q = m.moved(y=0.54)
    for yaw in (0, 180):
        side = q.moved(yaw=yaw)
        for x in (-0.749, 0.749):
            tire = side.moved(x, -0.386)
            _wheel(tire, 0.188, q.orange, 12)
            tire.solid(0, 0.046, 0.153, 0.341, 0.216, 0.334, cut=0.059)
        side.box(0, -0.472, 0.364, 1.966, 0.093, 0.119, q.orange, cut=0.036)
        side.box(0, -0.506, 0.362, 0.741, 0.039, 0.094, q.graphite, cut=0.017)
        side.box(0, -0.519, 0.368, 0.372, 0.019, 0.032, q.arc)
        for s in (-1, 1):
            side.elevation(0.292 * s, -0.513, 0.364).drum(0, 0, 0.006, 0.021, 0.021, 0.019, q.steel, 6)
    q.taper(
        0,
        0,
        0,
        2.101,
        0.979,
        0.121,
        [(0.23, 0.088), (0.322, 0.024), (0.417, 0), (0.449, 0.036)],
        q.graphite,
        n=3,
    )
    q.solid(0, 0, 0.333, 2.065, 0.99, 0.221, cut=0.11)
    cargo(q)
    _drawbar(q)


def _urn(q):
    q.lathe(
        [(-0.013, 0.156), (0.052, 0.148), (0.113, 0.205), (0.333, 0.208), (0.366, 0.192), (0.388, 0.145)],
        q.blue,
        18,
    )
    q.ring(0, 0, 0.101, 0.214, 0.214, 0.023, 0.029, q.brass, 18)
    q.lathe([(0.381, 0.181), (0.411, 0.171), (0.457, 0.098), (0.465, 0.042)], q.brass, 16)
    eye(q.moved(z=0.453), 0.136, 0.064, q.tire)
    for s in (-1, 1):
        eye(q.moved(s * 0.19, 0, 0.292, s * 90).elevation(), 0.146, 0.077, q.tire)
    q.elevation(0, -0.189, 0.157).drum(0, 0, 0.067, 0.034, 0.034, 0.164, q.brass, 9)
    q.drum(0, -0.312, 0.147, 0.025, 0.025, 0.121, q.brass, 8)
    q.box(0, -0.281, 0.217, 0.029, 0.104, 0.033, q.tire, cut=0.009)
    q.drum(0, 0, 0.223, 0.197, 0.197, 0.476, -1, 9, True)


def _stack(q, number):
    # Nested porcelain bowls, the top one open with a glazed inner wall.
    for i in range(number):
        pot = q.moved(z=i * 0.042)
        # Only the lowest bowl shows its foot. Only the top one shows
        # its interior. The other rim returns end inside the next bowl.
        profile = [(-0.005, 0.071), (0.025, 0.076)] if i == 0 else [(0.065, 0.115)]
        profile.extend([(0.082, 0.122), (0.11, 0.126)])
        if i == 0:
            pot.face(oval(0, 0, -0.005, 0.071, 0.071, 12)[::-1], q.hull)
        if i + 1 == number:
            profile.extend([(0.116, 0.12), (0.105, 0.11), (0.039, 0.066), (0.025, 0.052)])
            pot.face(oval(0, 0, 0.025, 0.052, 0.052, 12), q.hull)
        else:
            profile.append((0.115, 0.111))
        pot.lathe(profile, q.hull, 12, caps=False)
        pot.lathe([(0.085, 0.121), (0.094, 0.129), (0.101, 0.122)], q.blue, 12, caps=False)


def trolley(m):
    """The upper rail carries a tea urn, a lidded hamper and serving bowls."""
    q = catering(m)
    _tea(q)


def catering(m, paint=None):
    """Serving cart with insulated under-counter storage and folding handles."""
    q = m.moved(y=0.42)
    paint = q.blue if paint is None else paint
    for yaw in (0, 180):
        f = q.moved(yaw=yaw)
        for x in (-0.462, 0.462):
            wheel = f.moved(x, -0.303)
            _wheel(wheel, 0.102, q.brass, 12)
            wheel.solid(0, 0.017, 0.104, 0.157, 0.102, 0.232, cut=0.027)
            f.drum(x, -0.283, 0.489, 0.027, 0.027, 0.652, q.brass, 8)
            f.drum(x, -0.283, 0.291, 0.044, 0.044, 0.113, paint, 8)
        f.box(0, -0.323, 0.386, 1.033, 0.026, 0.043, q.brass, cut=0.012)
    for z in (0.22, 0.816):
        q.taper(
            0,
            0,
            z,
            1.181,
            0.702,
            0.126,
            [(-0.08, 0.049), (-0.044, 0), (0.012, 0), (0.022, 0.012)],
            paint,
            n=3,
        )
        q.box(0, 0, z + 0.024, 1.112, 0.644, 0.021, q.timber, cut=0.083, segments=3)
        q.rim(0, 0, z + 0.008, 1.177, 0.696, 0.024, 0.124, 0.038, q.brass, 3)
    # Two insulated containers are braced against the guard rail underneath.
    for j in (-1, 1):
        case = q.moved(j * 0.233, 0, 0.25, j * 2)
        case.taper(
            0, 0, 0, 0.434, 0.504, 0.078, [(-0.008, 0.034), (0.044, 0), (0.34, 0), (0.39, 0.04)], q.graphite
        )
        case.box(0, 0, 0.362, 0.447, 0.51, 0.052, paint, cut=0.071, segments=2)
        eye(case.elevation(0, -0.244, 0.274), 0.201, 0.046, q.brass)
    q.cable(
        [
            (0.464, -0.283, 0.799),
            (0.649, -0.283, 1.003),
            (0.67, -0.253, 1.038),
            (0.677, -0.179, 1.051),
            (0.677, 0.179, 1.051),
            (0.67, 0.253, 1.038),
            (0.649, 0.283, 1.003),
            (0.464, 0.283, 0.799),
        ],
        0.039,
        q.brass,
        8,
    )
    q.beam((0.677, -0.18, 1.051), (0.677, 0.18, 1.051), 0.055, q.tire, n=8)
    q.solid(0, 0, 0.508, 1.132, 0.682, 0.686, cut=0.107)
    q.solid(0.572, 0, 0.93, 0.171, 0.556, 0.242, cut=0.053)
    return q


def _tea(q):
    _urn(q.moved(-0.281, 0.053, 0.848, yaw=-9))
    tray = q.moved(0.221, 0.117, 0.849, yaw=-3)
    tray.taper(0, 0, 0, 0.48, 0.333, 0.101, [(-0.006, 0.017), (0.16, 0), (0.183, 0.014)], q.timber, n=3)
    tray.box(0, 0, 0.182, 0.491, 0.338, 0.044, q.hull, cut=0.093, segments=3)
    eye(tray.moved(z=0.203), 0.142, 0.052, q.brass)
    for x in (-0.15, 0.15):
        tray.box(x, 0, 0.086, 0.043, 0.339, 0.177, q.brass)
    _stack(q.moved(0.107, -0.191, 0.849), 3)
    _stack(q.moved(0.374, -0.193, 0.849), 5)
    q.solid(0.246, -0.012, 0.969, 0.489, 0.572, 0.276, cut=0.057)
    rail = q.elevation(-0.298, -0.334, 0.803)
    eye(rail, 0.436, 0.042, q.brass, 0.025)
    rag(q.moved(-0.301, -0.376, 0.801), 0.267, 0.344, q.hull, q.blue, 0.006)
