"""Metal profiles, cast sills and panel systems shared by the street and tower."""

from __future__ import annotations

from math import atan2, degrees, hypot, sin, cos
import math

from ....world.orbital_decks.parts import Part
from ..chunk_mesh import ChunkMesh
from ..civic.carving import MATERIALS, STONE, VEIN, TILE, NIGHT, AGED, SOLAR as SOLAR, SEAL
from ..harbour.metal import bend


SKINS = MATERIALS + (
    ("MI_PBR_TerracottaPot", (0.612, 0.274, 0.158)),
    ("MI_PBR_CanvasTarp", (0.771, 0.557, 0.37)),
    ("MI_PBR_GlazedCeramicWhite", (0.865, 0.82, 0.729)),
)
CLAY, CLOTH, PORCELAIN = range(len(MATERIALS), len(SKINS))


def start(lot):
    p = Part(ChunkMesh(SKINS))
    p.mesh.lot = lot
    p.mesh.bays = []
    return p


def finish(p, slot):
    """Keep each building to one family of stone, brass, alloy and light.

    Existing Meridian props use a larger palette. Fold compatible slots
    together for the static kit so their draw sections are shared.
    """
    base = p.mesh.lot.design
    edge = STONE if base != "forge" else AGED
    accent = {"cove": p.cobalt, "forge": p.orange, "crest": p.blue}[base]
    aliases = {
        p.stone: SEAL if base == "forge" else edge,
        p.wall: p.hull,
        p.darkport: p.black,
        p.tire: p.graphite,
        p.silver: p.steel,
        p.slate: p.armour,
        p.trim: p.armour,
        p.deck: TILE,
        p.bronze: p.brass if base == "cove" else p.bronze,
        p.wood: p.timber,
        p.sand: edge,
        p.cobalt: accent,
        p.oxide: accent,
        p.orange: accent,
        p.blue: accent,
        p.red: accent,
        p.fabric: p.leaf,
        p.sage: p.leaf,
        p.linen: p.hull,
        p.carpet: p.timber,
        p.wine: accent,
        p.indigo: p.graphite,
        p.warm: p.lit,
        p.amber: p.lit,
        p.white: p.lit,
        p.cyan: p.cyan if base != "forge" else p.white,
        p.beacon: p.beacon,
        p.weathered: p.armour,
        NIGHT: p.graphite,
        VEIN: edge,
        STONE: edge,
    }
    family = p.mesh.lot.family
    if family == "hall":
        aliases.update(
            {
                p.hull: CLAY,
                p.stone: AGED,
                p.armour: p.wood,
                p.steel: p.brass,
                p.blue: p.sage,
                p.timber: p.wood,
                p.cobalt: p.sage,
                p.graphite: p.graphite,
                p.cyan: p.lit,
            }
        )
    elif family == "works":
        aliases.update(
            {
                p.hull: p.graphite,
                p.armour: p.weathered,
                p.stone: SEAL,
                p.timber: p.armour,
                p.brass: p.steel,
                p.oxide: p.oxide,
                p.lit: p.white,
                p.orange: p.bronze,
            }
        )
    elif family == "yard":
        aliases.update(
            {
                p.hull: p.armour,
                p.stone: AGED,
                p.brass: p.steel,
                p.timber: p.graphite,
                p.blue: p.cobalt,
                p.steel: p.hull,
                p.cobalt: p.cobalt,
                p.graphite: p.black,
            }
        )
    elif family == "forge":
        aliases.update(
            {
                p.hull: p.steel,
                p.brass: p.armour,
                p.timber: p.oxide,
                p.wood: p.timber,
                p.stone: AGED,
                p.steel: p.steel,
                p.wall: p.hull,
                p.warm: p.cyan,
                p.white: p.white,
                p.lit: p.white,
            }
        )
    elif family == "crest":
        aliases.update(
            {p.armour: p.blue, p.hull: PORCELAIN, p.cyan: p.cyan, p.brass: p.steel, p.stone: STONE}
        )
    elif family == "keel":
        aliases.update(
            {
                p.brass: p.bronze,
                p.hull: STONE,
                p.cobalt: p.blue,
                p.timber: p.wood,
                p.wood: p.wood,
                p.stone: CLAY,
                p.blue: p.blue,
                p.sage: p.sage,
                p.cyan: p.lit,
                p.linen: p.linen,
            }
        )
    elif family == "loom":
        aliases.update(
            {
                p.orange: p.blue,
                p.oxide: p.blue,
                p.cobalt: p.blue,
                p.blue: p.blue,
                p.wall: p.steel,
                p.brass: p.steel,
                p.stone: p.armour,
                p.hull: p.armour,
                p.timber: p.bronze,
                p.white: p.cyan,
                p.sage: p.fabric,
                p.wine: p.wine,
                p.indigo: p.indigo,
                p.linen: p.linen,
            }
        )
    elif family == "delta":
        aliases.update(
            {
                p.stone: p.hull,
                p.timber: p.cobalt,
                p.blue: p.cobalt,
                p.steel: p.steel,
                p.brass: p.steel,
                p.lit: p.cyan,
                p.cobalt: p.cobalt,
                p.black: p.graphite,
                p.white: p.white,
                p.hull: SEAL,
            }
        )
    return aliases.get(slot, slot)


def pair(p, x=0.0, y=0.0, z=0.0, yaw=0.0):
    for s in (-1.0, 1.0):
        yield p.moved(x * s, y, z, s * yaw, side=s)


def deck(p, x, y, z, w, d, h, slot, cut=0.15, lip=0.034, n=1, solid=False):
    """Press the leading top and bottom edges of a slab."""
    t = min(lip, h * 0.43, w * 0.19, d * 0.19)
    p.taper(x, y, z, w, d, cut, ((0.0, t), (t, 0.0), (h - t, 0.0), (h, t)), slot, solid, n)


def panel(p, x, y, z, w, h, d, slot, r=0.044, solid=False, n=1):
    p.elevation(x, y, z).box(0.0, 0.0, 0.0, w, h, d, slot, solid, cut=r, segments=n)


def edge(p, a, b):
    """Rotate a facade to an arbitrary side of a CCW ground plan."""
    x, y = b[0] - a[0], b[1] - a[1]
    return p.moved((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, yaw=degrees(atan2(y, x))), hypot(x, y)


def turn(p, x, y, z, angle):
    """Inclined tilted fixture around X, in degrees."""
    a = math.radians(angle)
    c, s = cos(a), sin(a)
    return Part(p.mesh, lambda u, v, h: p.pt(x + u, y + v * c - h * s, z + v * s + h * c), p.flip)


def dial(p, x, y, z, r, slot, axis=0):
    """Inlaid compass boss with a cut-out orbit."""
    q = p.elevation(x, y, z).moved(yaw=axis)
    q.drum(0.0, 0.0, 0.0, r, r, 0.197 * r, p.graphite, 20)
    q.ring(0.0, 0.0, 0.117 * r, 0.882 * r, 0.882 * r, 0.066 * r, 0.073 * r, p.brass, 20)
    q.drum(0.0, 0.162 * r, 0.114 * r, 0.272 * r, 0.272 * r, 0.14 * r, slot, 14)
    for j in range(2):
        pts = [
            (r * (u * 0.234 - 0.702), r * (0.076 * sin(0.91 * u) - 0.237 - 0.189 * j), 0.119 * r)
            for u in range(7)
        ]
        bend(q, pts, 0.075 * r, 0.074 * r, p.hull if j else p.brass, along=(0.0, 0.0, 1.0))


def rack(p, w, h, n, *, depth=0.103, rim=0.067, luminous=False, solid=False):
    """Recessed extract grille at the origin of the outward wall."""
    p.box(0.0, 0.0, 0.0, w, 0.062, h, p.black, solid)
    for s in (-1.0, 1.0):
        p.box((w - rim) * 0.5 * s, -0.046, 0.0, rim, depth + 0.044, h, p.armour)
    for j in range(n):
        at = (0.5 - (j + 0.5) / n) * h
        bez = min(h / n * 0.39, 0.082)
        p.box(0.0, -0.019 - depth * 0.5, at, w - 1.25 * rim, depth, bez, p.steel if j % 4 else p.graphite)
    if luminous:
        p.box(w * 0.39, -0.5 * depth - 0.013, h * 0.42, w * 0.136, depth + 0.031, 0.074, p.graphite)
        p.box(w * 0.39, -depth - 0.024, h * 0.42, w * 0.105, 0.038, 0.028, p.lit)


def rail(p, span, height=0.986, warm=False, solid=True, framed=True):
    """An open gallery with retained toe strip and paired standards."""
    if solid:
        p.box(0.0, 0.0, 0.5 * height, span, 0.076, height, -1, True)
    p.box(0.0, 0.0, 0.094, span, 0.109, 0.219, p.graphite)
    n = max(1, math.ceil(span / 2.12))
    for i in range(n + 1):
        x = (i / n - 0.5) * (span - 0.06)
        p.box(x, 0.0, 0.526 * height, 0.059, 0.082, 0.924 * height, p.steel)
    for h in (0.43, 0.76) if framed else (0.58,):
        p.box(0.0, 0.0, h * height, span, 0.043, 0.034, p.armour)
    p.box(0.0, 0.0, height - 0.022, span, 0.121, 0.079, p.timber if warm else p.brass)


def box_wall(p, w, h, pitch, skin, base=0.00, thick=0.069):
    """Tiled west-facing finish, centered in x, starting at the sill."""
    n = max(1, round(w / pitch))
    for j in range(n):
        x = ((j + 0.5) / n - 0.5) * w
        p.box(x, -thick * 0.4, base + 0.5 * h, w / n - 0.031, thick, h, skin)
