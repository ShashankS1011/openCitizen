"""Fabrication primitives in the local metre frame shared by both halls."""

from __future__ import annotations

import math
from collections import defaultdict

import numpy as np

from ....world.orbital_decks.parts import PALETTE, Part
from ..chunk_mesh import ChunkMesh
from ..courtcity.fabric import deck as deck
from ..courtcity.fabric import pair as pair
from ..courtcity.fabric import panel as panel
from ..courtcity.fabric import turn as turn
from ..harbour.metal import bend as bend
from ..harbour.metal import plate as plate
from ..waterfront_mesh import oval as oval
from ..waterfront_mesh import rect as rect

# Use existing physical material sets. These warm and cool families read
# as different places even in deep shade beneath the city rails.
STOCK = tuple(PALETTE.values())
SURFACES = (
    ("MI_PBR_GlazedCeramicWhite", (0.847, 0.817, 0.782)),
    ("MI_PBR_TerracottaPot", (0.674, 0.293, 0.185)),
    ("MI_PBR_CeramicSlateTile", (0.211, 0.278, 0.316)),
    ("MI_PBR_WaterBasin_Opaque", (0.089, 0.28, 0.296)),
    ("MI_PBR_DesertDirt", (0.354, 0.277, 0.189)),
    ("MI_PBR_CanvasTarp", (0.739, 0.537, 0.377)),
    ("MI_PBR_BurlapSack", (0.653, 0.488, 0.337)),
    ("MI_PBR_LimestoneClad", (0.677, 0.661, 0.596)),
    ("MI_PBR_VelvetEmerald", (0.027, 0.286, 0.195)),
    ("MI_Emissive_BioTeal", (0.274, 0.949, 0.864)),
    ("MI_Emissive_Sodium2600K", (1.0, 0.652, 0.348)),
    ("MI_Emissive_Fluorescent5200K", (0.88, 0.954, 1.0)),
    ("MI_PBR_StainedConcrete", (0.239, 0.263, 0.307)),
    ("MI_PBR_BoothVinylCrimson", (0.574, 0.086, 0.137)),
    ("MI_MeridianLeaf", (0.11, 0.281, 0.069)),
    ("MI_MeridianBark", (0.248, 0.184, 0.137)),
)
WHITE, CLAY, TILE, WET, SOIL, AWNING, SACK, ROCK, JADE, TEAL, HONEY, COOL, BASE, BERRY, LEAF, BARK = range(
    len(STOCK), len(STOCK) + len(SURFACES)
)


def start(hall):
    p = Part(ChunkMesh(STOCK + SURFACES))
    p.mesh.hall = hall
    p.mesh.leaf_uv = []
    p.mesh.stem_uv = []
    return p


def alias(p):
    variants = {
        p.graphite: p.black,
        p.tire: p.black,
        p.darkport: p.black,
        p.armour: p.slate,
        p.weathered: p.slate,
        p.trim: p.steel,
        p.silver: p.steel,
        p.wall: WHITE,
        p.white: COOL,
        p.cyan: TEAL,
        p.lit: HONEY,
        p.amber: HONEY,
        p.warm: HONEY,
        p.red: BERRY,
        p.wine: BERRY,
        p.wood: p.timber,
        p.sand: ROCK,
        p.linen: WHITE,
        p.cobalt: p.blue,
        p.beacon: HONEY,
        p.oxide: CLAY,
        p.deck: TILE,
        p.indigo: p.blue,
        p.hull: WHITE,
        p.hide: AWNING,
        p.fabric: JADE,
        p.carpet: p.timber,
        p.woodgrain: p.timber,
    }
    if p.mesh.hall.aviary:
        variants.update({p.bronze: p.brass, AWNING: WHITE, SACK: ROCK})
    else:
        variants.update({p.sage: p.leaf, SACK: AWNING, p.stone: ROCK})
    return variants


def batches(p):
    """Keep each installed material once. The pane never owns the collision."""
    slots = alias(p)
    skin = defaultdict(list)
    glass = []
    shell = []
    for (tag, solid), t in p.mesh.triangles().items():
        if solid:
            shell.append(t)
        if tag == p.glass:
            glass.append(t)
        elif tag >= 0:
            skin[slots.get(tag, tag)].append(t)
    return (
        {m: np.concatenate(ts) for m, ts in sorted(skin.items())},
        np.concatenate(shell),
        (np.concatenate(glass) if glass else np.empty((0, 3, 3), dtype=np.float32)),
    )


def quarter(p, room):
    """Mirrored so the thresholds and the primary paths remain explicit."""
    return p.moved(side=room.sx * room.sy, yaw=180.0 if room.sy < 0 else 0.0)


def radial(p, x, y, t, r=0.0, z=0.0):
    """Local -Y looks outward. Local +X is tangent to the sweep."""
    return p.moved(x, y, z, t + 90.0).moved(y=-r)


def polar(r, t, z):
    a = math.radians(t)
    return r * math.cos(a), r * math.sin(a), z


def revolved(p, profile, material, n=18, solid=False, phase=0.0):
    """Profile is a sequence of (elevation, radius)."""
    p.loft([oval(0.0, 0.0, z, r, r, n, phase) for z, r in profile], material, solid)


def dial(p, r, mat, n=16):
    p.drum(0.0, 0.0, 0.0, r, r, 0.237 * r, p.black, n)
    p.drum(0.0, 0.0, 0.127 * r, 0.871 * r, 0.871 * r, 0.147 * r, mat, n)
    p.ring(0.0, 0.0, 0.197 * r, 0.934 * r, 0.934 * r, 0.096 * r, 0.109 * r, p.brass, n)


def loop(p, r, z, dr, dz, mat, n=24, solid=False):
    """Rolled ring. r is the centre of the section."""
    p.ring(0.0, 0.0, z, r + dr * 0.5, r + dr * 0.5, dr, dz, mat, n, solid)


def sector(p, r0, r1, a, b, z0, z1, mat, n=12, solid=False):
    """A closed annular sector with real ends, no internal walls."""
    if min(r0, r1 - r0, b - a, z1 - z0) <= 0.0:
        raise ValueError("An annulus must have positive thickness")
    far = None
    for j in range(n + 1):
        t = a + (b - a) * j / n
        q = (polar(r1, t, z1), polar(r1, t, z0), polar(r0, t, z0), polar(r0, t, z1))
        if far is None:
            p.face(q[::-1], mat, solid)
        else:
            p.band(far, q, mat, solid)
        far = q
    p.face(far, mat, solid)


def norm(v):
    d = math.sqrt(sum(c * c for c in v))
    if d < 1.0e-8:
        raise ValueError("Coincident path stations")
    return tuple(c / d for c in v)


def dot(a, b):
    return sum(i * j for i, j in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


def along(a, b, s):
    return tuple(u + s * v for u, v in zip(a, b))


def minus(a, b):
    return along(a, b, -1.0)


def tube(p, path, r, skin, n=7, solid=False, axis=None, caps=True):
    """Sweep a soft tube along a spatial arc without rolling about vertical.

    Keep the previous ring's tangent projected onto each new plane. This
    is also used for exposed flumes, so repeated paths share every seam.
    """
    rings = []
    radii = [r] * len(path) if isinstance(r, (int, float)) else r
    if len(radii) != len(path) or min(radii) <= 0.0:
        raise ValueError("Incorrect sweep")
    cyc = [(math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n)]
    first = axis
    for i, (v, radius) in enumerate(zip(path, radii)):
        w = norm(minus(path[min(i + 1, len(path) - 1)], path[max(0, i - 1)]))
        if first is None:
            first = min(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), key=lambda a: abs(dot(a, w)))
        v2 = norm(cross(w, first))
        first = norm(cross(v2, w))
        rings.append([along(along(v, first, radius * ct), v2, radius * st) for ct, st in cyc])
    if skin == BARK:
        if solid or not caps:
            raise ValueError("The stem surface is distinct from its collision trunk")
        from .leaves import stem

        stem(p, rings, path, radii)
    else:
        p.loft(rings, skin, solid, caps)


def ribbon(p, rows, mat, solid=False, *, two_sided=False):
    """Rows of corresponding rails. Maintain diagonal choice across both sides."""
    for front, back in zip(rows, rows[1:]):
        for j in range(len(front) - 1):
            a, b, c, d = front[j], front[j + 1], back[j + 1], back[j]
            p.face((a, b, c), mat, solid)
            p.face((c, d, a), mat, solid)
            if two_sided:
                p.face((c, b, a), mat, solid)
                p.face((a, d, c), mat, solid)


def skin(p, grid, drop, mat, solid=False):
    """A ruled sheet with a continuous rolled edge and a real lower skin."""
    base = [[along(v, (0.0, 0.0, -1.0), drop) for v in row] for row in grid]
    ribbon(p, grid, mat, solid)
    ribbon(p, [k[::-1] for k in base], mat, solid)

    def edge(t):
        return t[0][:-1] + [row[-1] for row in t[:-1]] + t[-1][:0:-1] + [row[0] for row in t[:0:-1]]

    p.band(edge(base), edge(grid), mat, solid)


def habit(p, xscale, yscale):
    """Shape the reach of a living specimen to the trellis in its bed."""
    if min(xscale, yscale) <= 0.0:
        raise ValueError("Invalid growing plane")
    return Part(p.mesh, lambda x, y, z: p.pt(x * xscale, y * yscale, z), p.flip)


def edge_offset(path, offsets, axis=(1.0, 0.0, 0.0)):
    """Mate a flange to a bent spar along the surface normal.

    Translating the entire return in Z would put it inside the web
    on the steep shoulders and coplanar with the web on the approach.
    """
    stations = []
    for j, (a, d) in enumerate(zip(path, offsets, strict=True)):
        tangent = minus(path[min(len(path) - 1, j + 1)], path[max(0, j - 1)])
        stations.append(along(a, norm(cross(axis, tangent)), d))
    return stations


def prolong(points, extension):
    """Carry a capping strip beyond a cut end so the metal faces stay separate."""
    a = list(points)
    for k, adjacent in ((0, 1), (-1, -2)):
        a[k] = along(a[k], norm(minus(a[k], a[adjacent])), extension)
    return a
