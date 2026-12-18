"""Materials, handed frames and fittings for the two East Foundry courts."""

from __future__ import annotations

import math
from collections import defaultdict

import numpy as np

from ...world.orbital_decks.parts import Part
from .chunk_mesh import ChunkMesh
from .courtcity.fabric import SKINS, PORCELAIN, CLAY, CLOTH, pair, panel
from .civic.carving import STONE, VEIN, TILE, AGED, SEAL
from .harbour.metal import bend
from .waterfront_mesh import oval

# Use the actual brushed, corroded, stone and enamel surfaces deployed
# with the older Meridian plates. There are no diffuse colour imitations.
PALETTE = SKINS + (
    ("MI_PBR_RustyGrate", (0.347, 0.201, 0.139)),
    ("MI_PBR_ForgedGunmetal", (0.144, 0.171, 0.207)),
    ("MI_Emissive_Fluorescent5200K", (0.81, 0.928, 1.0)),
    ("MI_Emissive_Sodium2600K", (1.0, 0.677, 0.346)),
    ("MI_Emissive_BioTeal", (0.196, 0.971, 0.783)),
    ("MI_Emissive_Magenta", (0.982, 0.224, 0.54)),
)
GRATE, IRON, FLUOR, SODIUM, TEAL, ROSE = range(len(SKINS), len(PALETTE))


def start(court):
    root = Part(ChunkMesh(PALETTE))
    root.mesh.lot = court
    root.mesh.bays = []
    return root


def flank(p, court, side):
    """At either mouth +X runs up the stairs, +Y into the wall."""
    return Part(p.mesh, lambda x, y, z: p.pt(side * x, side * court.west * y, z), p.flip != (court.west < 0))


def alias(p):
    base = {
        p.tire: p.black,
        p.silver: p.steel,
        p.trim: p.steel,
        p.warm: p.lit,
        p.amber: p.lit,
        p.weathered: p.armour,
        p.slate: IRON,
        p.red: p.orange,
        p.wall: p.hull,
        p.deck: IRON,
        p.darkport: p.black,
        STONE: AGED,
        VEIN: STONE,
        p.sage: p.leaf,
        p.linen: p.hull,
        p.sand: AGED,
        p.wood: p.timber,
        p.fabric: p.sage,
        p.wine: p.bronze,
        p.indigo: p.cobalt,
    }
    if p.mesh.lot.bath:
        base.update(
            {
                p.darkport: p.graphite,
                p.cyan: TEAL,
                p.hull: PORCELAIN,
                p.trim: p.brass,
                p.white: p.lit,
                p.warm: p.lit,
                p.amber: p.lit,
                p.graphite: IRON,
                p.sand: STONE,
                p.wall: PORCELAIN,
                p.linen: PORCELAIN,
                p.indigo: p.blue,
                p.cobalt: p.blue,
                p.red: CLAY,
                p.orange: CLAY,
                p.wood: p.timber,
                SEAL: AGED,
                p.slate: p.blue,
                VEIN: STONE,
                p.fabric: p.blue,
                p.oxide: p.bronze,
                p.weathered: p.bronze,
            }
        )
    else:
        base.update(
            {
                p.white: FLUOR,
                p.lit: SODIUM,
                p.warm: SODIUM,
                p.amber: SODIUM,
                p.armour: IRON,
                p.slate: IRON,
                SEAL: AGED,
                p.blue: p.cobalt,
                p.brass: p.bronze,
                p.weathered: p.weathered,
                p.tire: IRON,
                p.sage: p.leaf,
                p.indigo: p.cobalt,
                STONE: AGED,
                TILE: IRON,
                CLOTH: p.weathered,
                CLAY: p.oxide,
                VEIN: AGED,
                PORCELAIN: p.hull,
                p.fabric: p.leaf,
            }
        )
    return base


def batches(p):
    lookup = alias(p)
    visible = defaultdict(list)
    solid = []
    for (slot, collide), faces in p.mesh.triangles().items():
        if slot >= 0:
            visible[lookup.get(slot, slot)].append(faces)
        if collide:
            solid.append(faces)
    return {k: np.concatenate(v) for k, v in sorted(visible.items())}, np.concatenate(solid)


def ferrule(p, r, mat, collide=False):
    """A split bearing with retaining ring and four rivets on its outward face."""
    p.drum(0.0, 0.0, 0.0, r, r, 0.47 * r, mat, 14, collide)
    p.ring(0.0, 0.0, 0.253 * r, 0.879 * r, 0.879 * r, 0.135 * r, 0.172 * r, p.steel, 14)
    p.drum(0.0, 0.0, 0.294 * r, 0.415 * r, 0.415 * r, 0.252 * r, p.black, 10)
    for j in range(4):
        q = p.moved(yaw=45.0 + j * 90.0)
        q.drum(0.732 * r, 0.0, 0.321 * r, r * 0.099, r * 0.099, 0.157 * r, p.hull, 6)


def housing(p, w, h, d, mat, trim, light=None):
    """A recessed plate with two raised catches, centred on the mounting plane."""
    panel(p, 0.0, 0.0, 0.0, w, h, d, mat, min(w, h) * 0.149)
    panel(p, 0.0, -d * 0.491, 0.0, w * 0.907, h * 0.839, d * 0.331, trim, min(w, h) * 0.089)
    for sign in (-1.0, 1.0):
        p.box(0.359 * w * sign, -d * 0.643, 0.0, 0.084 * w, d * 0.201, 0.528 * h, p.graphite)
    if light is not None:
        p.box(-w * 0.069, -d * 0.649, 0.067 * h, 0.429 * w, 0.204 * d, 0.172 * h, p.black)
        p.box(-w * 0.109, -d * 0.757, 0.059 * h, 0.291 * w, 0.119 * d, 0.081 * h, light)


def tasklight(p, w, slot, trim):
    """A ribbed, shielded lamp. Centre lies on its rear bearing."""
    p.box(0.0, -0.043, 0.0, w, 0.18, 0.164, trim, cut=0.046)
    p.box(0.0, -0.127, -0.017, w - 0.144, 0.106, 0.119, p.black)
    p.box(0.0, -0.172, -0.027, w - 0.188, 0.118, 0.074, slot, cut=0.026)
    p.box(0.0, -0.171, 0.059, w - 0.091, 0.167, 0.031, trim, cut=0.014)
    for q in pair(p, x=0.5 * w - 0.116):
        q.box(0.0, -0.129, 0.0, 0.041, 0.252, 0.204, p.steel, cut=0.014)


def lamp(p, drop, r, slot):
    """A caged pendant in the bath-house colours. Origin at the ceiling rose."""
    p.drum(0.0, 0.0, 0.0, r * 0.766, r * 0.766, 0.182, p.armour, 12)
    p.drum(0.0, 0.0, -0.46 * drop, 0.024, 0.024, 0.89 * drop, p.brass, 8)
    q = p.moved(z=-drop)
    h = 1.98 * r
    q.loft(
        [
            oval(0.0, 0.0, v * h, rx * r, rx * r, 14)
            for v, rx in (
                (-0.5, 0.612),
                (-0.421, 0.746),
                (-0.124, 1.0),
                (0.129, 0.992),
                (0.38, 0.87),
                (0.5, 0.397),
            )
        ],
        slot,
    )
    q.drum(0.0, 0.0, 0.478 * h, r * 0.768, r * 0.768, 0.168 * h, p.brass, 12)
    q.drum(0.0, 0.0, 0.591 * h, r * 0.469, r * 0.469, 0.19 * h, p.armour, 12)
    q.drum(0.0, 0.0, -0.493 * h, r * 0.761, r * 0.761, 0.151 * h, p.brass, 14)
    q.drum(0.0, 0.0, -0.571 * h, r * 0.63, r * 0.63, 0.039 * h, slot, 14)
    for j in range(6):
        pillar = q.moved(yaw=60.0 * j)
        pts = [
            (rx * r, 0.0, h * t)
            for rx, t in ((0.669, -0.511), (0.961, -0.206), (1.037, 0.0), (0.929, 0.277), (0.697, 0.492))
        ]
        bend(pillar, pts, 0.029, 0.024, p.bronze, along=(0.0, 1.0, 0.0))
    q.ring(0.0, 0.0, -0.081 * h, r * 1.021, r * 1.021, 0.055, 0.032, p.steel, 14)


def duct(p, points, r, mat, along=(0.0, -1.0, 0.0), rounds=10, collide=False):
    """Bent pipe with section axes constrained to one manufacturing plane."""
    bend(p, points, 2 * r, 2 * r, mat, along=along, sides=rounds, solid=collide)


def cooler(p, r, skin, n=10):
    """Recessed fan. Backplate occupies negative depth, grill faces the viewer."""
    q = p.elevation()
    q.drum(0.0, 0.0, 0.0, r, r, 0.19 * r, p.graphite, 24)
    q.ring(0.0, 0.0, 0.133 * r, r, r, 0.112 * r, 0.184 * r, skin, 24)
    q.drum(0.0, 0.0, 0.122 * r, 0.286 * r, 0.286 * r, 0.142 * r, skin, 14)
    q.drum(0.0, 0.0, 0.187 * r, 0.153 * r, 0.153 * r, 0.102 * r, p.black, 12)
    for i in range(n):
        blade = q.moved(yaw=i * 360.0 / n)
        blade.beam(
            (0.263 * r, 0.0, 0.166 * r), (0.811 * r, 0.181 * r, 0.105 * r), 0.153 * r, p.steel, 0.058 * r
        )
    for sign in (-1, 1):
        for j in range(5):
            x = (j + 0.5) * r * 0.181 * sign
            y = math.sqrt((r * 0.947) ** 2 - x * x)
            q.box(x, 0.0, r * 0.221, 0.026, 2 * y, 0.029, p.weathered)
    q.box(0.0, 0.0, r * 0.221, 1.909 * r, 0.042, 0.051, p.steel)
