"""Measured sheet-metal profiles between the jambs of Meridian service bays."""

from math import pi, sin


def _leaf(q, points, skin):
    """A folded sheet over a solid back. The returns die into the liner."""
    inside = [(x, -0.069, z) for x, y, z in points]
    outer = [(x, -y, z) for x, y, z in points]
    q.band(inside, outer, q.graphite)
    q.face(outer, skin)


def _fins(q, w, n, slot, *, lean=0.0, arc=0.0, taper=0.0, fill=0.76, start=0.78, end=3.56, lip=0.0):
    # Grade both the rake and the cleft between adjacent blades. Each fold
    # catches light at an angle to the shell behind it.
    dx = (w - abs(lean)) / n
    r = fill * dx * 0.5
    for i in range(n):
        t = (i + 0.5) / n
        x = dx * (i - (n - 1) * 0.5)
        a = x - lean * 0.5
        b = x + lean * 0.5 + taper * x
        high = end - arc * (1.0 - sin(pi * t))
        _leaf(
            q,
            [
                (a - r, 0.095, start + lip),
                (a + r, 0.195, start),
                (b + r, 0.195, high - lip),
                (b - r, 0.095, high),
            ],
            slot,
        )


def _hood(q, w, z, h, slot, slope=0.0):
    a = w / 2
    _leaf(
        q,
        [(-a, 0.213, z), (a, 0.213, z + slope), (a, 0.113, z + slope + h), (-a, 0.113, z + h)],
        slot,
    )


def _sash(q, w, low, high, depth, skin):
    # The frame wraps both ends. Peeking back along the wall reveals the
    # darker side, including on the return of an oblique corner.
    hollow = w - 0.112
    q.box(0, -0.077, (low + high) / 2, hollow, 0.026, high - low, q.black)
    for sign in (-1.0, 1.0):
        q.box(
            sign * (w / 2 - 0.037), -0.13, (low + high) / 2, 0.074, depth, high - low + 0.05, skin
        )
    for z in (low, high):
        q.box(0.0, -0.108, z, hollow, 0.089, 0.052, q.slate)


def _duct(q, w, z, rise, cover):
    """A recessed insulated run below the fins, between two collars."""
    q.box(0.0, -0.111, z, w, 0.085, rise, cover)
    q.box(0.0, -0.158, z + 0.028, w * 0.97, 0.034, 0.062, q.tire)
    for side in (-1.0, 1.0):
        q.box(side * 0.41 * w, -0.131, z, 0.084, 0.132, rise + 0.041, q.graphite)


def _truss(q, w, skin, rail, phase):
    # A real knee at the top and bottom, leaving a visible recess behind
    # the struts. Keep the gussets inside the daylight width.
    lean = min(w * (0.24 + phase * 0.163), w * 0.5 - 0.224)
    _hood(q, w, 0.744, 0.284, q.slate)
    _hood(q, w, 3.229, 0.285, q.slate)
    for side in (-1.0, 1.0):
        p = q.moved(side=side)
        _leaf(
            p,
            [
                (0.042, 0.195, 1.021),
                (0.207, 0.106, 1.021),
                (lean + 0.207, 0.106, 3.237),
                (lean + 0.042, 0.195, 3.237),
            ],
            skin,
        )
        p.box(lean + 0.102, -0.14, 3.14, 0.227, 0.142, 0.193, q.graphite)
        p.box(lean + 0.102, -0.208, 3.176, 0.128, 0.019, 0.049, rail)
    q.box(0.0, -0.13, 1.16, 0.43, 0.154, 0.268, q.graphite)
    for h in (1.108, 1.221):
        q.box(0.0, -0.207, h, 0.261, 0.018, 0.038, skin)
    if w > 2.45:
        span = w * 0.205
        x = w * 0.5 - span * 0.61
        _sash(q.moved(x), span, 1.21, 1.77, 0.126, q.slate)
        for h in (1.34, 1.49, 1.64):
            q.box(x, -0.129, h, span - 0.15, 0.093, 0.06, q.graphite)
        for offset in (-0.081, 0.081):
            q.box(-x + offset, -0.122, 1.91, 0.077, 0.136, 1.84, q.slate)
        for height in (1.172, 2.742):
            q.box(-x, -0.141, height, 0.308, 0.143, 0.085, q.graphite)


def _rain(q, w, skin, rail, phase):
    n = 4 + int(phase * 4)
    height = 1.81 / n
    _sash(q, w, 1.116, 3.038, 0.144, q.slate)
    for j in range(n):
        _hood(
            q,
            w - 0.188,
            1.156 + j * height,
            height * 0.73,
            skin if (j + int(phase * 3)) % 4 == 1 else q.slate,
        )
    _hood(q, w, 3.082, 0.421, q.graphite)
    q.box(-0.19 * w, -0.19, 3.198, 0.36 * w, 0.045, 0.077, rail)
    if w > 1.62:
        _duct(q, w - 0.14, 0.846, 0.244, q.slate)


def _scoop(q, w, skin, rail, phase):
    # Alternating swept inlet cheeks frame a single reveal at the lintel.
    n = max(2, round(w * (0.86 + 0.38 * phase)))
    # Blades tuck into the trailing cheek and flare out on the sill.
    lean = min(1.06, w * 0.326)
    _fins(q, w, n, skin, lean=lean, fill=0.51 + phase * 0.14, start=1.19, end=3.31, lip=0.24)
    _leaf(
        q,
        [
            (-0.5 * w, 0.189, 1.27),
            (-0.5 * w + lean * 0.51, 0.189 - 0.095 * 0.51 / 0.743, 2.391),
            (-0.5 * w + lean * 0.743, 0.094, 3.235),
            (-0.5 * w, 0.189, 3.235),
        ],
        q.graphite,
    )
    _hood(q, w, 0.691, 0.436, q.graphite)
    _hood(q, w, 3.344, 0.212, rail)
    q.box(0.0, -0.191, 0.794, 0.91 * w, 0.034, 0.077, q.slate)
    if w > 1.65:
        a = 0.267 * w
        for i in range(4):
            q.box(a + i * 0.063, -0.194, 0.795, 0.029, 0.042, 0.158, rail)


def _scallop(q, w, skin, rail, phase):
    count = max(3, round(w * (1.89 + 0.77 * phase)))
    _fins(
        q,
        w,
        count,
        skin,
        arc=0.735 + phase * 0.616,
        taper=-0.18,
        fill=0.46,
        start=0.99,
        end=3.11,
        lip=0.087,
    )
    _hood(q, w, 3.163, 0.353, q.graphite)
    q.box(0.0, -0.157, 0.829, w, 0.117, 0.248, q.slate)
    q.box(0.0, -0.182, 3.207, w * 0.882, 0.058, 0.064, rail)
    for i in range(1, count, 2):
        x = (i - (count - 1) * 0.5) * w / count
        q.box(x, -0.112, 1.076, 0.066, 0.077, 0.231, rail)


def _lights(q, w, skin, rail, phase):
    start = 1.483 + phase * 0.312
    _hood(q, w, 0.736, start - 0.816, q.graphite)
    _hood(q, w, 3.141, 0.394, skin)
    _sash(q, w, start, 3.075, 0.139, q.slate)
    _fins(q, w - 0.191, max(3, round(w * 1.78)), rail, fill=0.36, start=start + 0.052, end=3.025)
    if phase < 0.64 and w > 1.89:
        q.box(-0.322 * w, -0.163, 1.043, 0.139, 0.092, 0.377, q.graphite)
        q.box(-0.322 * w, -0.209, 1.161, 0.086, 0.013, 0.048, q.warm)
    else:
        q.box(0.0, -0.186, 0.857, w * 0.81, 0.055, 0.034, q.tire)


def _fold(q, w, skin, rail, phase, light):
    # Opposed acoustic leaves shelter a single folded light well. The two
    # runs break at a displaced joint, one high and one at shoulder level.
    t = w * (0.26 + phase * 0.27)
    x = w / 2
    seam = 1.486 + 0.47 * phase
    for p, width, rise, fall in (
        (q.moved(-x + t * 0.5), t - 0.024, seam, 2.322),
        (q.moved(0.5 * t), w - t - 0.024, 2.322, seam + 0.11),
    ):
        a = width * 0.5
        # Tilt the whole leaf about X. Keeping depth linear in height
        # avoids a diagonal crease across either sloping quadrilateral.
        _leaf(
            p,
            [
                (x, 0.089 + 0.075 * (z - 0.761), z)
                for x, z in ((-a, 0.761), (a, 0.761), (a, fall - 0.177), (-a, rise - 0.177))
            ],
            q.tire,
        )
        _leaf(
            p,
            [
                (x, 0.096 + 0.056 * (3.45 - z), z)
                for x, z in ((-a, rise + 0.056), (a, fall + 0.056), (a, 3.45), (-a, 3.45))
            ],
            skin,
        )
        _leaf(
            p,
            [
                (-a, 0.14, rise - 0.079),
                (a, 0.14, fall - 0.079),
                (a, 0.14, fall - 0.044),
                (-a, 0.14, rise - 0.044),
            ],
            light,
        )
    if w > 1.5:
        q.box(-x + t, -0.139, 2.902, 0.078, 0.135, 0.617, rail)
        for j in range(3):
            q.box(-x + t, -0.183, 2.666 + j * 0.129, 0.163, 0.067, 0.027, q.graphite)
        q.box(-x + t, -0.14, 1.472, 0.065, 0.125, 1.263, q.graphite)


def field(m, width, spec, phase, hand, lit):
    """A bay terminates at a cheek or an equipment jamb, never over a door."""
    if width < 0.174:
        return
    q = m.moved(side=hand)
    skin, rail = getattr(q, spec.skin), getattr(q, spec.rail)
    w = width - 0.088
    if width < 1.25:
        _fins(q, w, 1, q.slate, fill=0.96)
        return
    if spec.profile == "truss":
        _truss(q, w, skin, rail, phase)
    elif spec.profile == "rain":
        _rain(q, w, skin, rail, phase)
    elif spec.profile == "scoop":
        _scoop(q, w, skin, rail, phase)
    elif spec.profile == "fold":
        _fold(q, w, skin, rail, phase, getattr(q, spec.lamp))
    elif spec.profile == "scallop":
        _scallop(q, w, skin, rail, phase)
    elif spec.profile == "lights":
        _lights(q, w, skin, rail, phase)
    else:
        n = max(2, round(w * (1.04 + 0.43 * phase)))
        _fins(q, w, n, skin, taper=-0.16, fill=0.65, start=1.053, end=3.42, lip=0.24)
        _hood(q, w, 0.732, 0.22, q.slate)
        q.box(0.0, -0.115, 0.987, w * 0.89, 0.119, 0.058, rail)
        for i in range(n):
            x = (i + 0.5 - n * 0.5) * w / n
            q.box(x, -0.14, 3.491, 0.082, 0.147, 0.215, rail)
    if lit and spec.profile != "fold":
        q.box(-0.18 * w, -0.118, 3.704, w * 0.55, 0.09, 0.042, getattr(q, spec.lamp))
