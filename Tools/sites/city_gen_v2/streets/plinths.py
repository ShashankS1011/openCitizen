"""Extract only abandoned street-prop bearings, keeping them for legacy use.

The working-street overlay replaces specific base props. Its signals still
use three supports and a waiting resident stands by a fourth. Never delete
a support on the basis of nominal distance or material alone.
"""

from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
import json
import math

import numpy as np

from .. import build_meridian_next_chunks as ground
from ..next_streetscape import StreetKit, _feet, transform
from ..walkin_survey import read_triangles
from ....world.orbital_decks.parts import Part
from . import plan


KIT = ground.DEFAULT_OUT.parent / "meridian_supports"
MANIFEST = "meridian_supports.json"
SCHEMA = "meridian_supports_v1"
FOLDER = "/Game/Art/Modular/MeridianSupports"
NAME = "mn32_legacy_plinths"

# (ground tile, original bearing, original street instance). These are the
# ONLY solids to leave the active streets. The host station geometry,
# marked approaches, signal bases and retained furniture remain intact.
FREE = (
    (14, 233, 20446),
    (14, 567, 27502),
    (17, 212, 26980),
    (17, 216, 27565),
    (17, 221, 27576),
    (17, 222, 27578),
    (17, 227, 27600),
    (18, 124, 21597),
    (18, 199, 21830),
    (18, 432, 28491),
)


@lru_cache(maxsize=1)
def _survey():
    base = json.loads(plan.OUT.with_name("meridian_next_v2.json").read_bytes())
    overlay = json.loads(plan.OUT.read_bytes())
    removed = {r["host"]: r for r in overlay["streets"] if not r["after"]}
    return base, StreetKit(base), removed


def verified(chunks):
    """Reproduce each original bearing from the registry and host pose."""
    base, kit, removed = _survey()
    for i, j, host in FREE:
        chunk = chunks[i]
        p, q, half, depth = chunk["plinths"][j]
        row = base["instances"][host]
        pid = base["block_part_ids"][row[0]]
        change = removed[host]
        if (
            change["part"] != pid
            or change["before"] != row[2:]
            or chunk["chunk_id"] != f"meridian_next_chunk_{i:02d}"
        ):
            raise ValueError(f"Stale street host {host}")
        _, lo, hi = kit.parts[pid]
        a, b, c, d = _feet(pid, lo, hi)
        xyz = (row[2], row[3], row[4] + lo[2])
        start = transform(xyz, row[5], (a - 0.04, (b + d) * 0.5, 0.0))
        end = transform(xyz, row[5], (c + 0.04, (b + d) * 0.5, 0.0))
        if (
            max(math.dist(start, p), math.dist(end, q)) > 0.002
            or abs(half - round((d - b) * 0.5 + 0.04, 3)) > 0.0001
            or not 0.16 < depth < 0.42
        ):
            raise ValueError(f"Changed ground support {host}")
        yield i, j, p, q, half, depth


def refit(chunks):
    omitted = {(i, j) for i, j, *_ in verified(chunks)}
    affected = {i for i, j in omitted}
    return [
        dict(ch, plinths=[item for j, item in enumerate(ch["plinths"]) if (i, j) not in omitted])
        if i in affected
        else ch
        for i, ch in enumerate(chunks)
    ]


def _boxes(chunks, tile=None):
    mesh = ground.ChunkMesh(
        [
            ("MI_PBR_LimestoneClad", (0.58, 0.60, 0.63)),
            ("MI_BrutalistConcrete_Temperate_Frontier", (0.30, 0.32, 0.36)),
        ]
    )
    for i, j, p, q, half, depth in verified(chunks):
        if tile is not None and i != tile:
            continue
        origin = chunks[i]["origin"] if tile is not None else (0.0, 0.0, 0.0)
        x, y = (tuple(a - b for a, b in zip(point, origin)) for point in (p, q))
        ground._add_box_aligned(mesh, *x, *y, half, depth, 0, 1)
    return mesh


def check_collision(chunks, pid, old, new):
    """Without tolerances, compare the removed face set and the remaining ordered triangles."""
    index = {chunks[i]["chunk_id"]: i for i, _, _ in FREE}
    index["th01_pier"] = 17
    if pid not in index:
        raise ValueError(f"Unrelated collision delta {pid}")
    expect = np.concatenate(list(_boxes(chunks, index[pid]).triangles().values()))
    before, after = read_triangles(old), read_triangles(new)
    if len(before) - len(after) != len(expect):
        raise ValueError(f"Unexpected collision count for {pid}")

    def keys(q):
        return np.ascontiguousarray(q).reshape(-1, 9).view("V36").reshape(-1)

    hit = np.isin(keys(before), keys(expect))
    if not np.array_equal(np.sort(keys(before[hit])), np.sort(keys(expect))) or not np.array_equal(
        after, before[~hit]
    ):
        raise ValueError(f"Unexpected changed triangle for {pid}")


def backup(chunks, directory):
    """Legacy-only companion kit in site metres. Never extend the 46-part ground manifest."""
    part = Part()
    part.mesh = _boxes(chunks)
    (entry,) = part.export(NAME, directory)
    if entry["triangles"] != 10 * len(FREE) or entry["collision_triangles"] != entry["triangles"]:
        raise ValueError("Invalid legacy support mesh")
    sig = sha256((directory / (NAME + ".glb")).read_bytes())
    sig.update((directory / (NAME + "_c.glb")).read_bytes())
    entry.update(signature=sig.hexdigest(), moving=False)
    manifest = dict(schema=SCHEMA, folder=FOLDER, parts=[entry])
    with (directory / MANIFEST).open("wb") as f:
        f.write((json.dumps(manifest, indent=2, allow_nan=False) + "\n").encode())
    return entry
