"""Shared stock sections for the rain, ice and vacuum yards.

Authored in metres (forward, right, up). Reflect once for the original
site importer, never per instance. The face winding follows this reflection.
"""

from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
from math import pi
from pathlib import Path
import struct

import numpy as np

from Tools.sites.city_gen_v2.kharis_windworks.clay import Kiln, MATERIALS, METAL
from Tools.sites.city_gen_v2.kharis_windworks.clay import frame, path, point, turn as turn, unit

COATS = {
    "pearl": ("MI_PBR_SCHull_ChalkLight", (0.83, 0.85, 0.87)),
    "ivory": ("MI_PBR_SCHull_AurelianChalk", (0.91, 0.86, 0.75)),
    "gun": ("MI_PBR_ForgedGunmetal", (0.196, 0.239, 0.267)),
    "ridge": ("MI_PBR_SCInt_StructuralRib", (0.315, 0.33, 0.354)),
    "inox": ("MI_PBR_BrushedTitanium", (0.524, 0.562, 0.605)),
    "rubber": ("MI_PBR_DarkMetal", (0.102, 0.122, 0.131)),
    "deck": ("MI_PBR_SCInt_FloorDeckMatte", (0.24, 0.251, 0.27)),
    "orange": ("MI_PBR_IndustrialAmber", (0.875, 0.389, 0.07)),
    "gold": ("MI_PBR_HazardYellow", (0.98, 0.664, 0.11)),
    "verm": ("MI_PBR_AccentRed", (0.746, 0.17, 0.057)),
    "cells": ("MI_PBR_SolarCell", (0.077, 0.147, 0.211)),
    "olive": ("MI_PBR_OliveArmor", (0.34, 0.368, 0.22)),
    "leaf": ("MI_PBR_FoliageGreen", (0.206, 0.37, 0.16)),
    "spark": ("MI_Emissive_Amber", (1.0, 0.581, 0.149)),
    "peep": ("MI_Emissive_BioTeal", (0.323, 0.918, 0.84)),
    "snow": ("MI_BrutalistConcrete_Arctic_Frontier", (0.66, 0.697, 0.723)),
    "ash": ("MI_PBR_ConcreteBrutalist", (0.498, 0.487, 0.455)),
}
LEGACY = np.array([[0.0, -1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
BOTH = (-1, 1)


@contextmanager
def alloy():
    """Kiln checks named stock on each operation. Avoid process-wide registrations."""
    shared = set(COATS).intersection(MATERIALS)
    if shared:
        raise RuntimeError(f"Foundry coat alias in use: {shared}")
    try:
        MATERIALS.update({k: (k, v[1]) for k, v in COATS.items()})
        METAL.update(("gun", "ridge", "inox"))
        yield
    finally:
        for key in COATS:
            MATERIALS.pop(key, None)
        METAL.difference_update(("gun", "ridge", "inox"))


def export(p, name: str, folder: Path):
    """Reuse Kiln's geometry validation. Select real project finishes and lamps."""
    record = p.export(name, folder)
    target = folder / (name + ".glb")
    raw = target.read_bytes()
    end = 20 + struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:end])
    doc["asset"]["generator"] = "SpaceGame Frontier Works"
    for slot, coat in zip(doc["materials"], sorted(p.groups), strict=True):
        if coat in COATS:
            slot["name"] = COATS[coat][0]
    body = json.dumps(doc, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    data = (
        struct.pack("<4sIIII", b"glTF", 2, 20 + len(body) + len(raw) - end, len(body), 0x4E4F534A)
        + body
        + raw[end:]
    )
    target.write_bytes(data)
    record.update(materials=[m["name"] for m in doc["materials"]], signature=sha256(data).hexdigest())
    return record, data


def bake(name, folder, maker, *args):
    with alloy():
        p, hull = Kiln(), Kiln()
        maker(p.place(axes=LEGACY), hull.place(axes=LEGACY), *args)
        record, data = export(p, name, folder)
        if hull.groups:
            proxy, col = export(hull, name + "_c", folder)
            record["collision_triangles"] = proxy["triangles"]
            record["signature"] = sha256(data + col).hexdigest()
    return record


def box(p, xyz, size, coat="gun"):
    """Twelve triangles, also for simple collisions."""
    p.tile(xyz, size, coat, 0.0, 0.0)


def box_between(p, a, b, w, d):
    p.brace(a, b, w, d, "gun", bevel=0.0)


def arc(r, z, a=0.0, b=360.0, n=24):
    t = np.radians(np.linspace(a, b, n + 1))
    return point(r * np.cos(t), r * np.sin(t), z)


def flange(p, xyz, r, w, h, coat, n=24, a=0.0, b=360.0):
    """Open annular web. The bore stays open around existing pipes and hatches."""
    t = np.radians(np.linspace(a, b, n + 1))
    # Traversing the XZ section against the tangent gives an outward winding.
    grid = np.stack(
        [
            point(s * np.cos(t), s * np.sin(t), u)
            for s, u in ((r - w, -h / 2), (r - w, h / 2), (r, h / 2), (r, -h / 2))
        ],
        axis=1,
    )
    q = p.place(xyz)
    cap = b - a < 359.9999
    q.loft(grid, coat, bottom=cap, top=cap, smooth=False)


def strip(p, grid, coat, thickness=0.015, *, trim=None, smooth=True):
    """Solid bent sheet with trimmed returns, both faces, shared vertex normals."""
    g = np.array(grid)
    n = unit(np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0)))
    a, b = g + n * (thickness / 2), g - n * (thickness / 2)
    p.skin(a, coat, smooth=smooth)
    p.skin(b, coat, smooth=smooth, flip=True)
    for x, y in ((a[0], b[0]), (a[:, -1], b[:, -1]), (a[-1, ::-1], b[-1, ::-1]), (a[::-1, 0], b[::-1, 0])):
        p.skin([y, x], trim or coat, smooth=smooth)


def band(p, a, b, r, coat, n=16, bevel=0.006):
    a, b = np.asarray(a), np.asarray(b)
    p.place((a + b) * 0.5, axes=frame(b - a)).disc((0.0, 0.0, 0.0), r, np.linalg.norm(b - a), coat, n, bevel)


def pipe(p, a, b, r, coat, *, bands=(), trim="gun", n=12):
    """Rigid line with positive mechanical joints at measured fractions."""
    a, b = np.asarray(a), np.asarray(b)
    p.rod(a, b, r, coat, n=n)
    q = p.place(a, axes=frame(b - a))
    for t in bands:
        z = t * np.linalg.norm(b - a)
        q.disc((0.0, 0.0, z), r * 1.18, r * 0.64, trim, n, r * 0.045)


def lip(p, pos, size, shell, rim="gun", b=0.012):
    p.tile(pos, size, shell, b * 2, b * 0.65, 1, rim=rim)


def bolt(p, xyz, r=0.016, coat="inox"):
    p.disc(xyz, r, r * 0.7, coat, n=6, b=0.0)


def boss(p, xyz, radius, coat, *, bolts=6, dark="gun", end="inox", n=20):
    """Capped bearing with inset bolt circle. Local +Z points away from the mount."""
    r = radius
    q = p.place(xyz)
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.16 * r, r),
            (0.075 * r, r),
            (0.112 * r, 0.935 * r),
            (0.16 * r, 0.68 * r),
            (0.226 * r, 0.68 * r),
            (0.24 * r, 0.60 * r),
        ],
        coat,
        n=n,
    )
    q.disc((0.0, 0.0, 0.24 * r), 0.51 * r, 0.054 * r, dark, n=n, b=0.0)
    q.disc((0.0, 0.0, 0.29 * r), 0.29 * r, 0.12 * r, end, n=8, b=0.016 * r)
    for t in np.arange(bolts) * (2 * pi / max(bolts, 1)):
        bolt(q, (0.824 * r * np.cos(t), 0.824 * r * np.sin(t), 0.145 * r), 0.062 * r, end)


def knee(p, a, mid, b, r, coat, n=10):
    """Straight pipe with a real constant-width radiused elbow."""
    a, m, b = np.array(a), np.array(mid), np.array(b)
    u, v = a - m, b - m
    fillet = min(3 * r, np.linalg.norm(u) * 0.73, np.linalg.norm(v) * 0.73)
    centres = path(m + unit(u) * fillet, m, m + unit(v) * fillet, n=7)
    p.tube(np.vstack((a, centres, b)), r, coat, n=n)


def joint(p, start, finish, radius, coat="inox", trim="orange", n=16):
    """Swaged pressure socket under a hose."""
    a, b = np.array(start), np.array(finish)
    r, h = radius, np.linalg.norm(a - b)
    p.place(a, axes=frame(b - a)).pot(
        (0.0, 0.0, 0.0),
        [
            (0.0, 1.42 * r),
            (h * 0.18, 1.42 * r),
            (h * 0.29, 1.23 * r),
            (h * 0.75, 1.23 * r),
            (h * 0.82, 1.31 * r),
            (h * 0.9, 1.31 * r),
            (h, 1.05 * r),
        ],
        [coat, coat, trim, coat, coat, coat],
        n=n,
    )


def shell(p, corners, thickness, coat, *, trim=None):
    """One shell panel between two curved rails."""
    strip(p, np.stack(corners, axis=1), coat, thickness, trim=trim)
