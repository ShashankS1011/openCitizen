"""Vertical cuts through the balconies, seated on the original lintels."""

from __future__ import annotations

from . import millwork


def service(step, style, public):
    edge = step.half
    if style == "cistern":
        return [(-edge, -edge + 4.58), (edge - 4.58, edge)]
    if style == "loom":
        return [(edge - 7.99, edge)]
    return [(-19.6, -9.174)] if public else [(-5.822, 5.822)]


def wings(step, style, public):
    """Split the floor in plan. The common room occupies a double bay."""
    lo = -step.half
    cuts = service(step, style, public)
    if public:
        cuts.append((-9.174, 9.174))
    for a, b in sorted(cuts):
        if a > lo:
            yield lo + 0.13, a - 0.13
        lo = b
    if lo < step.half:
        yield lo + 0.13, step.half - 0.13


def cradle(p, width, height, seed, paint):
    """A parked facade-cleaning cradle with a cable drum on each return."""
    offset = height * (0.29 if seed % 3 else 0.687)
    box = p.moved(z=offset)
    box.box(0.0, -2.094, 0.0, width - 0.82, 1.262, 4.64, p.slate, True, cut=0.29)
    box.box(0.0, -2.355, -1.720, width - 0.54, 1.655, 1.514, paint, True, cut=0.193)
    millwork.room(box, 0.0, 0.431, width - 1.164, 2.671, 2.84, seed, trim=p.brass)
    millwork.rail(box, 0.0, -1.137, width - 1.084, 3.146, p.hull)
    box.box(0.0, -2.307, 2.072, width - 0.31, 1.96, 0.474, p.trim, True, cut=0.216)
    for end in (-1, 1):
        # The cable drum sits inside the top beam. One taut line on either side.
        x = end * (width * 0.5 - 1.415)
        hub = p.elevation(x, -2.144, height - 1.258)
        hub.drum(0.0, 0.0, -0.028, 0.745, 0.745, 0.498, p.graphite, n=16, solid=True)
        hub.ring(0.0, 0.0, 0.283, 0.643, 0.643, 0.137, 0.228, p.orange, segments=16)
        hub.drum(0.0, 0.0, 0.338, 0.178, 0.178, 0.296, p.steel, n=10)
        for hand in (-1, 1):
            pivot = x + hand * 0.557
            p.beam(
                (pivot, -2.144, offset + 2.112), (pivot, -2.144, height - 1.23), 0.118, p.steel, n=6
            )
        p.box(
            end * (width * 0.5 - 0.357),
            -2.20,
            height * 0.50,
            0.185,
            0.706,
            height - 0.31,
            paint,
            True,
        )
        p.box(
            end * (width * 0.5 - 0.291), -2.396, height * 0.50, 0.106, 0.332, height - 0.668, p.brass
        )
        box.box(x, -3.075, -1.96, 1.12, 0.298, 0.282, p.black)
        box.box(x, -3.232, -1.96, 0.862, 0.059, 0.162, p.lit)
    for i in range(3):
        z = height * (i + 0.5) / 3.0
        sign = 1 if i % 2 else -1
        p.beam(
            (-sign * width * 0.458, -1.487, z - height / 6.0),
            (sign * width * 0.458, -1.487, z + height / 6.0),
            0.364,
            p.oxide,
            depth=0.194,
        )
    p.box(0.0, -1.87, height - 0.31, width - 0.12, 1.078, 0.433, p.graphite, True)
    p.box(0.0, -2.516, height - 0.27, width - 0.19, 0.62, 0.247, paint)


def flue(p, width, height, seed, paint):
    """A tapered bay for shared stair landings. Fan intake between each pair."""
    body = width - 1.232
    p.box(0.0, -1.776, height * 0.5, body, 0.748, height - 0.78, p.graphite, True, cut=0.127)
    pitch = (height - 1.24) / 4.0
    for i in range(4):
        q = p.moved(z=0.62 + pitch * (i + 0.5))
        if i == 1 + seed % 2:
            millwork.cowl(q, 0.0, 0.0, body - 0.22, pitch - 0.382, 2.315, p.brass, n=8)
        else:
            for hand in (-1, 1):
                win = q.moved(x=body * 0.245 * hand, y=-2.10, yaw=hand * 7.8)
                millwork.room(win, 0.0, 0.0, body * 0.476, pitch - 0.24, 0.284, seed + i + hand)
        q.box(0.0, -2.419, -pitch * 0.5, body, 0.916, 0.37, p.slate, True)
        hand = -1 if i % 2 else 1
        for j in range(3):
            x = hand * (body * 0.41 - j * 0.944)
            q.beam(
                (x, -2.657, -pitch * 0.5 + 0.07),
                (x - 1.41 * hand, -3.139, pitch * 0.5 - 0.19),
                0.172,
                p.bronze if j else paint,
                depth=0.314,
            )
            q.beam(
                (x - 1.41 * hand, -2.116, pitch * 0.5 - 0.19),
                (x - 1.41 * hand, -3.139, pitch * 0.5 - 0.19),
                0.197,
                p.trim,
            )
    for end in (-1, 1):
        x = end * width * 0.435
        p.box(x, -2.102, height * 0.5, 0.657, 1.438, height - 0.283, p.slate, True, cut=0.118)
        p.box(x, -2.863, height * 0.5, 0.371, 0.145, height - 0.918, p.bronze)
        p.box(x, -2.94, height * 0.725, 0.073, 0.082, height * 0.334, p.warm)
    p.box(0.0, -2.42, height - 0.36, width - 0.204, 1.985, 0.477, p.orange, True, cut=0.209)


def riser(p, width, height, seed, paint):
    """Gravity-fed living wall with a fluted header, radial stays and paired returns."""
    for hand in (-1, 1):
        x = hand * (width * 0.5 - 0.40)
        p.drum(x, -1.969, height * 0.5, 0.339, 0.339, height - 0.127, p.steel, n=8, solid=True)
        p.drum(x, -2.332, height * 0.5, 0.108, 0.108, height - 0.382, p.blue, n=6)
    n = 5 if height > 22.0 else 4
    pitch = (height - 1.56) / n
    for i in range(n):
        q = p.moved(z=1.453 + pitch * i)
        q.box(0.0, -1.939, 0.437, width - 0.89, 0.812, 1.702, p.darkport, True, cut=0.187)
        q.box(0.0, -2.164, -0.331, width - 0.223, 1.405, 0.64, paint, True, cut=0.19)
        millwork.grow(q, 0.0, -2.551, -0.089, width - 0.604, seed + 17 * i)
        q.box(0.0, -2.467, 1.143, width - 0.721, 0.509, 0.228, p.steel)
        for sign in (-1, 1):
            x = sign * (width * 0.5 - 0.4)
            q.beam((x, -1.938, 2.473), (x, -2.734, 0.221), 0.189, p.hull, depth=0.207)
            q.beam((x, -2.734, 0.221), (x, -2.734, -0.436), 0.192, p.steel)
    p.box(0.0, -1.985, height - 0.568, width - 0.326, 1.204, 1.062, p.hull, True, cut=0.301)
    p.box(0.0, -2.574, height - 0.518, width - 1.104, 0.094, 0.215, paint)


def mount(p, step, style, paint, seed, public):
    bottom = max(step.foot + 1.678, 16.72)
    top = step.foot + step.height - 0.372
    h = top - bottom
    for a, b in service(step, style, public):
        width = b - a
        q = p.moved(x=(a + b) * 0.5, y=-step.belt, z=bottom)
        for x in (width * 0.5 - 0.326, 0.326 - width * 0.5):
            # Return behind the original rolled coping to the surveyed flat strip.
            q.box(x, -1.529, h * 0.5, 0.514, 0.366, h - 0.167, p.graphite, True)
            for sill in step.floors:
                q.box(x, -0.81, sill - bottom + 1.665, 0.536, 1.678, 1.449, p.slate, True)
        q.box(0.0, -1.905, 0.218, width - 0.163, 1.112, 0.373, p.trim, True)
        if style == "loom":
            cradle(q, width, h, seed, paint)
        elif style == "kiln":
            flue(q, width, h, seed, paint)
        else:
            riser(q, width, h, seed, paint)


def shoulder(p, step, style, paint, side):
    """Weathered glazed landings on the chamfer, between the flats and pipes."""
    from math import atan, degrees, sqrt

    bottom = max(step.foot + 2.1, 16.79)
    s = (bottom - step.foot) / step.height
    # At height z the return satisfies |x|+|y|=a+b-4.5-1.75*s.
    x = side * (step.across - 2.25 - s)
    y = -step.depth + 2.25 + 0.75 * s
    q = p.moved(x, y, bottom, yaw=45.0 * side).pitched(-degrees(atan(1.75 / (sqrt(2) * step.height))))
    height = step.foot + step.height - bottom - 1.67
    q.box(0.0, -0.177, height * 0.5, 4.04, 0.419, height, q.graphite, True, cut=0.111)
    q.box(0.0, -0.593, height * 0.5, 3.681, 0.722, height - 0.22, q.darkport, True, cut=0.153)
    for hand in (-1, 1):
        q.box(
            1.737 * hand, -0.971, height * 0.5, 0.304, 0.803, height - 0.06, q.slate, True, cut=0.085
        )
    pitch = (height - 0.634) / 4.0
    for i in range(4):
        z = 0.317 + (i + 0.5) * pitch
        if i == (1 if side > 0 else 2):
            millwork.cowl(q, 0.0, z, 3.134, pitch - 0.379, 1.102, q.trim, n=6)
        else:
            millwork.room(q, 0.0, z, 3.122, pitch - 0.316, 1.097, i + 5 * side)
        q.box(0.0, -1.134, z - pitch * 0.5, 3.868, 0.804, 0.15, q.steel)
    h = height * (0.793 if style == "kiln" else 0.512)
    start = (height - h) * (0.24 if side < 0 else 0.79)
    q.box(1.781 * side, -1.368, start + 0.5 * h, 0.169, 0.202, h, paint)
    q.box(1.782 * side, -1.473, start + 0.231 * h, 0.076, 0.074, h * 0.393, q.warm)
