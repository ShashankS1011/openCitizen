"""Rolled bar, beveled steel and interrupted rings in orthogonal shop frames."""

from math import cos, sin, radians, hypot
from ..harbour.metal import plate

AMBER = (1.0, 0.369, 0.093)
OPAL = (0.955, 0.681, 0.434)
PINK = (1.0, 0.066, 0.233)
ICE = (0.082, 0.457, 1.0)
JADE = (0.045, 1.0, 0.701)
IRIS = (0.46, 0.109, 1.0)


def xy(r, deg):
    angle = radians(deg)
    return r * cos(angle), r * sin(angle)


def spoke(m, angle, r=0.0, z=0.0):
    """Local X follows the ring, positive Y points radially inward."""
    return m.moved(*xy(r, angle), z, yaw=angle + 90.0)


def bevel(low, high, z, h, cut=0.0):
    """Order in r,z gives a positive oriented cap along the advancing tangent."""
    f = z + h
    a, b = low, high
    if cut < 0.0001:
        return [(a, z), (a, f), (b, f), (b, z)]
    v = min(cut, (high - low) * 0.414, h * 0.415)
    return [(a, z + v), (a, f - v), (a + v, f), (b - v, f), (b, f - v), (b, z + v), (b - v, z), (a + v, z)]


def bend(m, profile, start, end, n, mat, *, slope=0.0, body=False):
    """Roll a clockwise radial profile. Positive rise runs from start to end."""
    if start >= end or n < 1:
        raise ValueError((start, end, n))
    path = []
    for i in range(n + 1):
        x, y = xy(1.0, start + (end - start) * i / n)
        path.append([(x * r, y * r, z + slope * i / n) for r, z in profile])
    loop = end - start > 359.9999 and abs(slope) < 1.0e-8
    if loop:
        path[-1] = path[0]
    m.loft(path, mat, body, not loop)


def course(m, inner, outer, z, h, a, b, n, mat, cut=0.0, *, rise=0.0, body=False):
    bend(m, bevel(inner, outer, z, h, cut), a, b, n, mat, slope=rise, body=body)


def disk(m, r1, r2, z, h, mat, n=48, cut=0.0):
    course(m, r1, r2, z, h, 0.0, 360.0, n, mat, cut)


def rail(m, r, z, a, b, n, diameter, slot, *, rise=0.0, sides=7):
    points = [(*xy(r, a + (b - a) * i / n), z + rise * i / n) for i in range(n + 1)]
    circle = abs(b - a) >= 359.9999 and abs(rise) < 1.0e-8
    if circle:
        m.ring(0.0, 0.0, z, r + diameter * 0.5, r + diameter * 0.5, diameter, diameter, slot, n)
    else:
        m.cable(points, diameter, slot, sides)


def cord(m, a, b, sag, w, slot, n=12, *, sides=6, bias=0.0):
    """Parabolic fall between eyes, with an optional transverse belly."""
    x, y, z = a
    u, v, h = b
    d = max(hypot(u - x, v - y), 0.001)
    points = []
    for j in range(n + 1):
        t = j / n
        s = 4.0 * t * (1.0 - t)
        points.append(
            (
                x + t * (u - x) + bias * (v - y) * s / d,
                y + t * (v - y) - bias * (u - x) * s / d,
                z + t * (h - z) - s * sag,
            )
        )
    m.cable(points, w, slot, sides)


def pad(m, w, d, h, slot, cut=0.071, edge=0.019, n=2):
    """A wide radius case with rolled edges at top and foot."""
    r = min(cut, min(w, d) * 0.461)
    b = min(h * 0.426, r * 0.612, edge)
    m.taper(0.0, 0.0, 0.0, w, d, r, [(0.0, b), (b, 0.0), (h - b, 0.0), (h, b)], slot, n=n)


def button(m, r, mat):
    m.drum(0.0, 0.0, 0.0, r, r, 0.483 * r, mat, 8)
    m.drum(0.0, 0.0, 0.249 * r, 0.465 * r, 0.465 * r, 0.313 * r, m.tire, 6)


def slit(m, h, w, material, frame=None):
    """An inset lens in its own non-luminous shoe, facing local +Z."""
    if frame is None:
        frame = m.bronze
    m.box(0.0, 0.0, 0.021, w, h, 0.052, frame, cut=min(w, h) * 0.321, segments=2)
    m.box(0.0, 0.0, 0.048, w * 0.807, h * 0.771, 0.022, material, cut=min(w, h) * 0.258, segments=2)


def stair(m, w, d, z0, z1, thickness=0.174):
    """A smooth load surface between visible treads. Run points along +Y."""
    plate(
        m.section(),
        [(0.0, z0 - thickness), (d, z1 - thickness), (d, z1), (0.0, z0)],
        -0.5 * w,
        0.5 * w,
        -1,
        True,
    )


def strip(m, w, y, z, depth, slot):
    m.box(0.0, y, z, w, depth, 0.012, slot)


def spot(m, key, point, size, flux, reach, colour):
    m.fixture(key, point, (0.0, 0.0, -1.0), size, flux, reach, colour)


def braid(m, a, b, sag=0.44):
    """Three cables enter a split gland at their common mounting points."""
    for i, k in enumerate((-1.0, 1.0, 0.0)):
        cord(
            m,
            a,
            b,
            sag + i * 0.091,
            0.058 if i == 0 else 0.031,
            (m.graphite, m.bronze, m.tire)[i],
            n=14,
            bias=k * 0.095,
        )


def horn(q, r, light):
    q.lathe(
        [
            (-0.16 * r, 0.52 * r),
            (-0.11 * r, 0.97 * r),
            (0.05 * r, r),
            (0.101 * r, 0.73 * r),
            (0.18 * r, 0.66 * r),
        ],
        q.graphite,
        14,
    )
    q.ring(0.0, 0.0, 0.126 * r, 0.87 * r, 0.87 * r, 0.153 * r, 0.092 * r, q.brass, 14)
    q.drum(0.0, 0.0, 0.192 * r, 0.583 * r, 0.583 * r, 0.049 * r, light, 14)
