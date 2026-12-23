"""Curved fascia sections with open shoulders and an actual luminous underside."""

from math import pi, cos, sin
from .details import crown, disc, ribbon, tube, vent


JOINED = frozenset(("coil", "orbit", "fold", "lantern", "theatre", "fork"))


def profile(form, h, window=False):
    """One side of the opening can open up or overtake the other."""
    reverse = -1.0 if window else 1.0
    if form in ("lyre", "orbit", "petal", "spring", "coil", "airlock"):
        n = 22

        def segment(u):
            a = pi * u
            s = sin(a)
            if form == "lyre":
                z = 2.56 + 0.716 * s**1.51 + 0.153 * sin(2 * a) * reverse
            elif form == "petal":
                z = 2.584 + 0.58 * s - 0.124 * sin(3 * a) ** 2 + 0.057 * sin(5 * a)
            elif form == "spring":
                z = 2.662 + 0.17 * s + 0.226 * reverse * sin(2 * a)
            elif form == "coil":
                z = 2.627 + 0.671 * s
            elif form == "airlock":
                z = 2.554 + 0.592 * s**0.88
            else:
                z = 2.67 + 0.499 * s + 0.055 * sin(3 * a)
            return (-h * cos(a), z)

        return [segment(i / n) for i in range(n + 1)]
    data = {
        "cradle": ((-0.99, 2.57), (-0.59, 2.909), (0.12, 2.909), (0.41, 3.106), (0.88, 3.106)),
        "truss": ((-0.84, 2.684), (-0.624, 3.179), (0.383, 3.179), (0.87, 2.728)),
        "fold": ((-0.773, 2.637), (0.579, 3.22), (0.956, 3.056)),
        "lantern": ((-0.719, 2.843), (-0.401, 2.702), (0.0, 2.971), (0.413, 2.693), (0.728, 2.839)),
        "fork": ((-0.686, 2.72), (0.016, 2.672), (0.444, 3.141), (0.679, 3.141)),
        "theatre": (
            (-0.788, 2.675),
            (-0.687, 2.917),
            (-0.431, 2.917),
            (-0.316, 3.132),
            (0.316, 3.132),
            (0.431, 2.917),
            (0.687, 2.917),
            (0.788, 2.675),
        ),
    }[form]
    return sorted((h * x * reverse, y) for x, y in ((-1.0, 2.57), *data, (1.0, 2.57)))


def arch(room, x, h, window):
    q = room.m.elevation(x, 0.0, 0.0)
    form = room.p.form
    edge = profile(form, h, window)
    crown(q, edge, 3.842, -0.307, 0.022, room.frame)
    ribbon(q, [(u, v - 0.008) for u, v in edge], 0.132, 0.019, 0.088, q.graphite)
    base = 0.154 if form in ("orbit", "coil", "theatre", "lyre") else 0.078
    rim = [(u, v + base) for u, v in edge]
    ribbon(q, rim, 0.06, 0.014, 0.101, room.trim)
    if form in ("truss", "cradle", "fork", "airlock"):
        ribbon(q, [(u, v + 0.218) for u, v in edge], 0.152, 0.02, 0.069, room.top)
        for a, b in zip(edge, edge[1:]):
            if b[0] - a[0] < 0.35:
                continue
            for f in (0.16, 0.5, 0.84):
                u = a[0] + (b[0] - a[0]) * f
                v = a[1] + (b[1] - a[1]) * f + 0.301
                disc(q.moved(u, v, 0.061), 0.029, 0.022, room.trim, 7)
    elif form == "fold":
        for i in range(3):
            ribbon(
                q,
                [(u, v + 0.192 + i * 0.082) for u, v in edge],
                0.044,
                0.016,
                0.048 + 0.015 * i,
                room.top if i else room.trim,
            )
    elif form in ("theatre", "orbit", "lyre", "coil"):
        ribbon(q, [(u, v + 0.257) for u, v in edge], 0.031, 0.018, 0.067, room.trim)
    # A continuous thin source follows the shaped underside of the fascia.
    tube(q, [(u, v + 0.036) for u, v in edge], 0.029, room.tube, 0.093)
    # The rear view is visible on the way out.
    ribbon(q, [(u, v + 0.044) for u, v in edge], 0.082, -0.332, -0.299, room.trim)
    q.box(0.0, 3.647, -0.313, h * 1.774, 0.037, 0.059, room.tube)
    if window:
        p = q.moved(0.0, 3.589, 0.023)
        if form in ("cradle", "airlock", "truss", "fork"):
            for side in (-1.0, 1.0):
                vent(p.moved(x=side * 0.583), 0.343, 0.221, 3, room.frame, room.trim)
        elif form in ("coil", "orbit", "theatre"):
            for side in (-1.0, 1.0):
                for i in range(6):
                    p.box(
                        (0.336 + i * 0.069) * side,
                        0.0,
                        0.041,
                        0.029,
                        0.135 + i * 0.032,
                        0.091,
                        room.trim if i != 2 else room.tube,
                    )
        else:
            for side in (-1.0, 1.0):
                p.box(side * 0.537, 0.0, 0.047, 0.432, 0.044, 0.108, room.trim, cut=0.017)
        room.mark = p.moved(y=0.094)
    else:
        # A single lens lights the entrance from under the highest crossing.
        z = max(2.526, min((v for u, v in edge if abs(u + x - room.x) < 0.38), default=2.744) - 0.143)
        j = room.m.moved(room.x, -0.043, z)
        for side in (-1.0, 1.0):
            j.box(side * 0.188, 0.128, 0.268, 0.047, 0.064, 0.575, q.graphite)
        j.box(0.0, 0.063, 0.031, 0.503, 0.229, 0.105, q.graphite, cut=0.036)
        j.box(0.0, -0.004, -0.024, 0.423, 0.085, 0.034, room.tube, cut=0.017)
        j.fixture("mark", (0.0, -0.007, -0.061), (0.0, -0.27, -1.0), (0.387, 0.061), 228, 2.64, room.tint)


def posts(room):
    q, x = room.m, room.x
    form = room.p.form
    end = x - 0.746
    w = end + 1.876
    q.box(end - w * 0.5, 0.127, 1.944, w, 0.248, 3.859, room.frame, True)
    q.box(end - w * 0.5, 0.001, 1.867, w - 0.087, 0.066, 2.932, room.wall, cut=0.021)
    for side in (-1.0, 1.0):
        if side > 0.0 and form in JOINED:
            continue
        p = q.moved(x + side * 0.759, 0.016)
        p.box(0.0, 0.096, 1.415, 0.156, 0.34, 2.809, q.graphite, True, cut=0.036)
        p.box(0.0, -0.065, 1.359, 0.118, 0.093, 2.642, room.frame, cut=0.023)
        p.box(-0.035 * side, -0.107, 1.548, 0.03, 0.032, 2.277, room.trim, cut=0.008)
        if form in ("truss", "airlock", "cradle", "fork"):
            for i in range(6):
                z = 0.309 + i * 0.385
                p.box(0.015 * side, -0.101, z, 0.084, 0.061, 0.317, room.frame, cut=0.013)
                p.box(0.015 * side, -0.133, z + 0.062, 0.065, 0.027, 0.037, room.trim)
            p.box(0.0, -0.109, 2.483, 0.101, 0.061, 0.141, room.tube, cut=0.018)
        elif form in ("coil", "orbit", "spring", "petal"):
            p.beam((0.024 * side, -0.112, 0.321), (0.024 * side, -0.112, 2.624), 0.04, room.tube, n=8)
            for z in (0.336, 0.512, 2.452, 2.607):
                p.box(0.0, -0.084, z, 0.137, 0.113, 0.052, room.trim, cut=0.023)
        else:
            for i in range(3):
                p.box(0.009 * side, -0.085, 0.451 + i * 0.125, 0.121, 0.079, 0.071, room.trim, cut=0.019)
            p.box(0.015 * side, -0.091, 2.024, 0.071, 0.073, 0.837, room.top, cut=0.02)
            p.box(0.015 * side, -0.122, 2.024, 0.028, 0.024, 0.722, room.tube)
        p.box(0.0, 0.03, 0.179, 0.169, 0.379, 0.277, room.trim, cut=0.023)
    # A rebate behind the turn of the door reveals carries cables home.
    q.box(end - w * 0.51, 0.283, 1.845, w - 0.067, 0.113, 3.619, q.graphite)
    q.box(end - w * 0.51, 0.353, 1.873, w - 0.119, 0.058, 2.761, room.trim)
    f = q.elevation(end - w * 0.49, -0.033, 1.303)
    f.plate(0.156, 0.418, 0.046, q.tire, 0.047)
    f.box(0.0, 0.071, 0.045, 0.079, 0.095, 0.026, room.tube, cut=0.019)
    for i in range(3):
        f.box(0.0, -0.022 - i * 0.041, 0.045, 0.091, 0.016, 0.021, q.steel)


def reveal(room):
    from . import ceilings, transoms

    posts(room)
    room.m.box(0.0, 0.069, 3.827, 3.636, 0.247, 0.126, room.frame)
    if room.p.form in JOINED:
        arch(room, 0.0, 1.811, False)
        room.mark = room.m.elevation(1.037, -0.023, 3.698)
    else:
        arch(room, room.x, 0.757, False)
        arch(room, 0.932, 0.86, True)
        room.m.box(0.042, 0.124, 3.524, 0.133, 0.267, 0.673, room.frame)
    room.m.solid(0.0, 0.105, 3.506, 3.694, 0.263, 0.992)

    # A shallow recessed light washes merchandise from under the upper return.
    q = room.m.moved(0.933, 0.349, 2.668 + (0.108 if room.p.sill > 0.72 else 0.0))
    for x in (-0.48, 0.48):
        q.box(x, -0.112, 0.046, 0.051, 0.317, 0.081, room.trim)
        q.box(x, -0.025, 0.376, 0.044, 0.046, 0.693, room.frame)
    q.box(0.0, 0.012, 0.019, 1.212, 0.223, 0.122, q.graphite, cut=0.038)
    q.box(0.0, 0.007, -0.043, 1.086, 0.155, 0.036, room.lens, cut=0.032)
    q.fixture("window", (0.0, 0.0, -0.084), (0.0, -0.094, -1.0), (0.961, 0.124), 784, 2.81, room.spill)
    ceilings.build(room)
    transoms.build(room)
