"""Rolled profiles and directional fittings. Local X points out from the furnace."""

from math import cos, radians, sin

from Tools.world.orbital_decks.parts import SLOTS
from ..chunk_mesh import ChunkMesh
from ..nightlane.metal import Fit, STOCK
from ..waterfront_mesh import rect
from .catalogue import HEAT

METALS = STOCK + tuple((name, values[2]) for name, values in HEAT.items())
ANNEAL, CAST, DRAW, GLASS = range(len(STOCK), len(METALS))
FROST = SLOTS["white"]


def start():
    return Fit(ChunkMesh(METALS))


def stations(p, step=90, offset=0):
    return (p.moved(yaw=offset + a) for a in range(0, 360, step))


def point(r, angle, z):
    a = radians(angle)
    return r * cos(a), r * sin(a), z


def roll(q, profile, slot, n=64, solid=False):
    """Close a circular profile without filling the bore."""
    rows = [*profile, profile[0]]
    q.loft([[point(r, i * 360 / n, z) for i in range(n)] for z, r in rows], slot, solid, False)


def revolve(q, points, slot, solid=False):
    """Vary annular section around an angle. Profile starts outside low.

    Points are (bearing degrees, radial offset, shape) where shape is a
    convex CCW loop of (height, radius). A positive arc proceeds from +X
    towards +Y. Use absolute radii with a zero offset for uncut circles.
    """
    q.loft([[point(dr + r, a, z) for z, r in profile] for a, dr, profile in points], slot, solid)


def arc(q, a, b, inside, outside, base, top, slot, n=6, solid=False):
    cap = [(base, outside), (base, inside), (top, inside), (top, outside)]
    revolve(q, [(a + (b - a) * i / n, 0.0, cap) for i in range(n + 1)], slot, solid)


def haunch(q, rows, slot, solid=False):
    """A radial section described by (x, y, z, tangential width, height, cut)."""
    q.loft(
        [[(x, dy, dz) for dy, dz, _ in rect(y, z, 0, w, h, cut)] for x, y, z, w, h, cut in rows],
        slot,
        solid,
    )


def wheel(q, radius, slot, n=5):
    """Small handwheel in an XY face. Axis along local Z."""
    r = radius
    q.lathe([(-0.22 * r, 0.13 * r), (0.09 * r, 0.17 * r), (0.14 * r, 0.13 * r)], q.steel, 12)
    roll(
        q,
        [
            (-0.055 * r, r),
            (0.048 * r, r),
            (0.092 * r, 0.956 * r),
            (0.073 * r, 0.895 * r),
            (-0.064 * r, 0.884 * r),
            (-0.096 * r, 0.947 * r),
        ],
        slot,
        20,
    )
    for a in stations(q, 360 // n):
        a.beam((0.078 * r, 0.0, -0.071 * r), (0.941 * r, 0.0, 0.0), 0.104 * r, slot, n=6)
    q.drum(0, 0, 0.126 * r, 0.102 * r, 0.102 * r, 0.08 * r, q.black, 6)


def valve(q, scale=1.0):
    """Pressure reducing valve centred on a vertical standpipe."""
    s = scale
    profile = [
        (-0.254, 0.153),
        (-0.195, 0.153),
        (-0.165, 0.112),
        (-0.084, 0.114),
        (-0.034, 0.143),
        (0.041, 0.143),
        (0.089, 0.112),
        (0.17, 0.112),
        (0.186, 0.153),
        (0.254, 0.153),
    ]
    q.lathe([(z * s, r * s) for z, r in profile], q.bronze, 14)
    front = q.section()
    front.lathe(
        [
            (z * s, r * s)
            for z, r in (
                (0.087, 0.077),
                (0.164, 0.078),
                (0.174, 0.101),
                (0.223, 0.101),
                (0.24, 0.051),
                (0.317, 0.049),
            )
        ],
        q.graphite,
        12,
    )
    wheel(front.moved(z=0.322 * s), 0.186 * s, q.red)
    for signed in (-1, 1):
        q.ring(0, 0, signed * 0.202 * s, 0.159 * s, 0.159 * s, 0.024 * s, 0.023 * s, q.steel, 14)


def bolt(q, x=0.0, y=0.0, r=0.021, slot=None):
    q.drum(x, y, 0.18 * r, r, r, 0.57 * r, q.steel if slot is None else slot, 6)
