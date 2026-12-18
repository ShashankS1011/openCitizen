"""Glass nutrient runs suspended from the bows of the public arboretum."""

from __future__ import annotations

from math import cos, radians, sin

from .forms import (
    HONEY,
    TEAL,
    TILE,
    WET,
    WHITE,
    along,
    bend,
    cross,
    loop,
    minus,
    norm,
    radial,
    revolved,
    tube,
)

X = 14.537
Y = 2.891
R = 0.349


def centreline(s):
    """The two sides of the system change pressure at different stations."""
    controls = [
        (-X, Y, 2.107),
        (-X, Y, 2.748),
        (-X + 0.206, 2.827, 3.388),
        (-X + 0.691, 2.518, 3.947),
        (-12.744, 1.969, 4.737 + 0.192 * s),
        (-9.541, 1.165, 4.988 - 0.408 * s),
        (-6.226, 1.414 + 0.511 * s, 5.689 - 0.518 * s),
        (-3.047, 1.704 + 0.337 * s, 6.133 + 0.391 * s),
        (-0.71, 1.174 + 0.216 * s, 6.497 + 0.382 * s),
        (3.071, 1.578 - 0.397 * s, 5.904 - 0.231 * s),
        (6.182, 1.376 - 0.291 * s, 5.087 - 0.317 * s),
        (9.584, 1.688 + 0.416 * s, 4.553 + 0.266 * s),
        (12.69, 1.879, 4.419 + 0.271 * s),
        (X - 0.68, 2.543, 3.941),
        (X - 0.152, 2.791, 3.346),
        (X, Y, 2.761),
        (X, Y, 2.107),
    ]
    # Keep fittings on the control points. Hermite tangents are scaled
    # by the actual distances so the bends have continuous bearings.
    pts = [(x, s * y, z) for x, y, z in controls]

    def direction(j):
        return norm(minus(pts[min(j + 1, len(pts) - 1)], pts[max(j - 1, 0)]))

    steps = 4
    path = []
    for j, (a, b) in enumerate(zip(pts, pts[1:])):
        length = sum(v * v for v in minus(a, b)) ** 0.5
        ta = direction(j)
        tb = direction(j + 1)
        for k in range(steps):
            t = k / steps
            u = 1.0 - t
            path.append(
                tuple(
                    u * u * (1.0 + 2.0 * t) * v
                    + t * t * (1.0 + 2.0 * u) * w
                    + length * (t * u * u * dv - u * t * t * dw)
                    for v, w, dv, dw in zip(a, b, ta, tb)
                )
            )
    return path + [pts[-1]], steps


def section(path, i):
    tangent = norm(minus(path[min(len(path) - 1, i + 1)], path[max(0, i - 1)]))
    side = cross((0.0, 0.0, 1.0), tangent)
    if i < 6 or i >= len(path) - 6:
        # The first and last bearings are vertical.
        a = 8 if i < 6 else -9
        b = 0 if i < 6 else -1
        v = minus(path[a], path[b])
        if i >= 6:
            v = minus(path[b], path[a])
        side = cross((0.0, 0.0, 1.0), v)
    side = norm(side)
    up = norm(cross(tangent, side))
    side = norm(cross(up, tangent))

    def at(t, r=R, dz=0.0):
        a = radians(t)
        return along(along(along(path[i], side, r * cos(a)), up, r * sin(a)), tangent, dz)

    return at


def spool(p, at, index):
    """Machined coupling with the glass inserted between two real lips."""

    def ring(d, r):
        return [at(j * 22.5, r, d) for j in range(16)]

    p.loft(
        [
            ring(d, r)
            for d, r in (
                (-0.135, 0.328),
                (-0.132, 0.402),
                (-0.068, 0.442),
                (0.059, 0.442),
                (0.118, 0.409),
                (0.135, 0.323),
            )
        ],
        WHITE if index % 4 else TILE,
    )
    p.loft([ring(d, 0.452) for d in (-0.031, 0.019)], p.slate)
    if index % 2:
        for k in range(2):
            t = k * 180.0 - 11.0
            p.beam(at(t, 0.44, -0.112), at(t, 0.44, 0.125), 0.092, p.brass, n=6)
    else:
        for k in range(4):
            t = k * 90.0 + 5.0
            p.beam(at(t, 0.443, -0.059), at(t, 0.443, 0.052), 0.047, TEAL, n=6)


def collector(p):
    """A draining sump set against a human-scale flush valve."""
    p.drum(0.0, 0.0, 0.148, 0.723, 0.723, 0.226, TILE, 16)
    revolved(
        p,
        [(0.248, 0.706), (0.489, 0.64), (0.798, 0.562), (1.607, 0.38), (1.963, 0.448), (2.244, 0.46)],
        p.blue,
        18,
    )
    revolved(p, [(0.023, 0.708), (0.749, 0.612), (1.584, 0.423), (2.215, 0.452)], -1, 12, True)
    for z, r, t, m in (
        (0.21, 0.736, 0.063, p.steel),
        (0.586, 0.642, 0.114, p.slate),
        (0.71, 0.608, 0.074, WHITE),
        (1.908, 0.453, 0.124, p.steel),
        (2.098, 0.492, 0.17, TILE),
        (2.197, 0.464, 0.06, p.brass),
    ):
        loop(p, r, z, 0.102, t, m, 16)
    for j in range(6):
        g = radial(p, 0.0, 0.0, 60.0 * j - 32.0)
        bend(g, [(0.0, -0.63, 0.349), (0.0, -0.41, 1.311), (0.0, -0.41, 1.914)], 0.151, 0.117, WHITE)
        g.box(0.0, -0.489, 0.989, 0.091, 0.142, 0.144, p.slate, False, 0.038)
        g.box(0.0, -0.568, 1.002, 0.061, 0.033, 0.083, TEAL)
    g = p.elevation(y=-0.435, z=1.547)
    g.drum(0.0, 0.0, 0.0, 0.273, 0.273, 0.259, p.slate, 18)
    g.drum(0.0, 0.0, 0.118, 0.202, 0.202, 0.144, p.brass, 14)
    g.drum(0.0, 0.0, 0.183, 0.139, 0.139, 0.092, WET, 14)
    loop(g, 0.156, 0.207, 0.032, 0.072, TEAL, 16)
    g.box(0.0, 0.0, 0.242, 0.354, 0.064, 0.036, p.black)


def flow(p, s):
    from .aviary import RIBS, arc, station

    path, stride = centreline(s)
    cuts = [section(path, j) for j in range(len(path))]
    for t in (-1.0, 1.0):
        collector(p.moved(t * X, s * Y, yaw=90.0 * t))
    # One transparent shell with opaque water in the lower third. Light
    # breaks through the real gap above the water. The collars conceal
    # shut-off bulkheads and share no surfaces with the stand-alone glass.
    p.loft([[at(j * 22.5) for j in range(16)] for at in cuts], p.glass, caps=False)
    p.loft([[at(172.0 + j * 19.6, 0.302) for j in range(11)] for at in cuts], WET)
    p.loft([[at(j * 45.0) for j in range(8)] for at in cuts[::2]], -1, True)
    for t in (21.0, 159.0):
        tube(p, [at(t) for at in cuts], 0.028, p.steel, 6)
    tube(p, [at(262.0) for at in cuts], 0.042, p.brass, 6)
    for j in range(1, 16):
        i = j * stride
        if j in (2, 3, 8, 13, 14):
            continue
        at = cuts[i]
        spool(p, at, j)
        if j in (1, 15):
            continue
        x, y, z = path[i]
        bow = min(RIBS, key=lambda v: abs(v - x))
        d = station(bow, y)
        # Copper and silver slings transfer the run into a primary bow.
        for k in (-1.0, 1.0):
            anchor = arc(bow, d + k * 0.079, -0.168)
            p.beam(at(18.0 if k > 0 else 162.0, 0.417), anchor, 0.051, p.slate, n=5)
            p.drum(*anchor, 0.123, 0.123, 0.169, p.brass, 9)
        if j in (5, 7, 9, 11):
            # Lower clamping block doubles as a downlight.
            a, b, c = at(270.0, 0.432)
            p.drum(a, b, c, 0.133, 0.133, 0.156, p.slate, 12)
            p.drum(a, b, c - 0.087, 0.122, 0.122, 0.047, TEAL if s > 0 else HONEY, 12)
    # Discrete sight strips under the colder section. The feed remains
    # identifiable from below without turning the whole tube emissive.
    for j in (4, 6, 9, 11):
        tube(
            p,
            [cut(302.0 if s < 0 else 239.0, 0.347) for cut in cuts[stride * j : stride * (j + 1) + 1]],
            0.024,
            TEAL if s < 0 else WHITE,
            5,
        )


def channels(p):
    flow(p, -1.0)
    flow(p, 1.0)
