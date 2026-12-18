"""Carved composite sections shared by the court and its upper orders."""

from math import cos, sin, radians
from ..chunk_mesh import ChunkMesh
from ..waterfront_mesh import rect, oval
from ....world.orbital_decks.parts import PALETTE, Part

MATERIALS = tuple(PALETTE.values()) + (
    ("MI_PBR_LimestoneClad", (0.781, 0.758, 0.711)),
    ("MI_PBR_TravertineMarble", (0.856, 0.836, 0.802)),
    ("MI_PBR_CeramicSlateTile", (0.211, 0.283, 0.334)),
    ("MI_PBR_ArchGlass_CurtainWall", (0.037, 0.085, 0.12)),
    ("MI_PBR_DarkSlateMetal", (0.069, 0.082, 0.102)),
    ("MI_PBR_StainedConcrete", (0.417, 0.405, 0.381)),
    ("MI_PBR_SolarCell", (0.05, 0.095, 0.152)),
    ("MI_PBR_WarmWood", (0.412, 0.257, 0.128)),
    ("MI_PBR_SealedConcrete", (0.681, 0.679, 0.661)),
)
STONE, VEIN, TILE, GLAZE, NIGHT, AGED, SOLAR, CEDAR, SEAL = range(len(PALETTE), len(MATERIALS))


def new():
    return Part(ChunkMesh(MATERIALS))


def arc(m, x, y, h, r, a, b, w, rise, slot, solid=False, n=12):
    """Sector with radial, soffit and cap faces. Positive sweep in degrees."""
    if a >= b or b - a > 360.001:
        raise ValueError("Invalid sector")

    def section(t):
        u, v = cos(radians(t)), sin(radians(t))
        return [
            (x + (r + rad) * u, y + (r + rad) * v, h + dz)
            for rad, dz in (
                (-w * 0.5, -rise * 0.5),
                (-w * 0.5, rise * 0.5),
                (w * 0.5, rise * 0.5),
                (w * 0.5, -rise * 0.5),
            )
        ]

    sections = [section(a + (b - a) * j / n) for j in range(n + 1)]
    m.loft(sections, slot, solid, b - a < 359.99)


def cap(m, x, y, z, r, h, slot, n=16, solid=False, edge=0.043):
    e = min(edge, h * 0.35, r * 0.21)
    levels = ((0.0, r - e), (e, r), (h - e, r), (h, r - e))
    m.loft([oval(x, y, z + v, d, d, n) for v, d in levels], slot, solid)


def plate(m, x, y, z, w, d, h, slot, solid=False, edge=0.066, cut=0.26, n=1):
    """Top-bedded stone with a real mitred arris."""
    b = min(h * 0.45, edge, min(w, d) * 0.199)

    def course(q, t):
        return rect(x, y, z + q, w - 2 * t, d - 2 * t, max(0.018, cut - t), n)

    m.loft([course(0.0, 0.0), course(h - b, 0.0), course(h, b)], slot, solid)


def slab(m, x, y, z, w, d, h, slot, solid=False):
    """Thin inlaid strip. Top is z and the back lies in the supporting bed."""
    m.box(x, y, z - 0.5 * h, w, d, h, slot, solid)


def link(m, pts, r, slot):
    for a, b in zip(pts, pts[1:]):
        m.beam(a, b, r, slot, n=6)


def picket(m, x, y, h, length, slot, solid=False):
    m.box(x, y, h + 0.5 * length, 0.101, 0.127, length, slot, solid, 0.026)
    m.box(x, y, h + 0.038, 0.196, 0.22, 0.123, NIGHT, False, 0.034)
    m.box(x, y, h + length - 0.043, 0.173, 0.169, 0.087, m.brass, False, 0.024)


def shoulder(m, x, y, z, flip=1.0):
    """An internal light seam between the lower and upper flutes."""
    q = m.moved(x, y, z, side=flip)
    q.box(0.0, 0.0, 0.0, 1.03, 1.39, 0.24, m.steel, False, 0.177)
    for y0 in (-0.411, 0.411):
        q.box(0.0, y0, -0.144, 0.971, 0.184, 0.134, m.lit, False, 0.036)


def bind(m, profile, slots=(), solid=False, cap=True):
    """A folded skin, with independent material choice on each exposed shade."""
    if cap:
        m.face(profile[0][::-1], slots[0], solid)
    for a, b in zip(profile, profile[1:]):
        if len(a) != len(b):
            raise ValueError("Cross section change")
        for j in range(len(a)):
            k = (j + 1) % len(a)
            m.face((a[j], a[k], b[k], b[j]), slots[j % len(slots)], solid)
    if cap:
        m.face(profile[-1], slots[0], solid)


def point(angle, radius):
    return (radius * cos(radians(angle)), radius * sin(radians(angle)))
