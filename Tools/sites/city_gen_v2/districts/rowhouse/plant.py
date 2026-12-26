"""Exchange a generic roof raft for the new building's integral plant.

A hovering collector is collision-free. Prove the old support independently
from clearance. Preserve indices of all other tenants and fittings, including
the ability to recover the exact prior kit when replaying a staged district.
"""

from __future__ import annotations

from functools import lru_cache
from hashlib import sha256

from .....unreal import import_meridian_podia as receiver
from ...quarters.plan import Axis
from ...walkin_survey import read_triangles
from .. import roofscape
from .source import HOST, PREFIX, SOURCE, TOPS

NEW = {PREFIX + k for k in TOPS if k != "kept"}
SIZES = {
    "ub49_roof_" + style + str(i): i
    for i in range(len(roofscape.SIZES))
    for style in roofscape.STYLES
}
TAG = "midrise_mounts"


@lru_cache(maxsize=1)
def supports():
    path = receiver.SOURCE.parents[1] / "loc_kit" / "urban_street_kit" / (HOST + ".glb")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Re-survey midrise roof supports")
    return tuple(roofscape.landings(read_triangles(raw)))


def seated(host, equipment):
    """Identify actual raft footprints on an old upward-facing roof face."""
    name, pose = equipment
    if name not in SIZES:
        return False
    x, y, z, angle = host
    u, v, h, yaw = pose
    if abs(u - x) > 30.0 or abs(v - y) > 30.0:
        return False
    for level, poly in supports():
        if abs(h - z - level) > 0.00002:
            continue
        footprint = roofscape.Seat(SIZES[name], Axis(u, v, yaw), level).footprint()
        if poly.covers(Axis(x, y, angle).local_geometry(footprint)):
            return True
    return False


def integrate(doc, jobs):
    """After uppers.stage and before merging the appended placements."""
    if TAG in doc:
        raise ValueError("The roof fixtures were already replaced")
    swaps = []
    for job in jobs:
        poses = job["placements"]
        # These new assemblies include integral plant. Reuse the address of
        # the old fittings rather than attaching them above the new floor.
        retired = set()
        for j, (key, pose) in enumerate(poses):
            if key not in NEW:
                continue
            hits = [i for i, q in enumerate(poses) if seated(pose, q)]
            if not hits:
                continue
            if len(hits) != 1 or hits[0] >= j:
                raise ValueError("Ambiguous midrise roof mount")
            i = hits[0]
            swaps.append([job["bid"], i, poses[i], poses[j]])
            poses[i] = poses[j]
            retired.add(j)
        if retired:
            job["placements"] = [q for i, q in enumerate(poses) if i not in retired]
    if swaps:
        used = {k for j in jobs for k, _ in j["placements"]}
        first = sum(len(a["placements"]) for a in doc["assemblies"])
        used.update(k for k, _ in doc["placements"][first:])
        absent = {q[2][0] for q in swaps} - used
        pruned = [p for p in doc["parts"] if p["id"] in absent]
        doc["parts"] = [p for p in doc["parts"] if p["id"] not in absent]
        doc[TAG] = dict(swaps=swaps, parts=pruned)
    return len(swaps)


def restore(doc):
    """Before removing the generated appendages, return each occupied slot."""
    if TAG not in doc:
        return
    ledger = doc.pop(TAG)
    by_block = {}
    first = 0
    for a in doc["assemblies"]:
        by_block[a["block"]] = first, a["placements"]
        first += len(a["placements"])
    for bid, i, prior, after in ledger["swaps"]:
        start, poses = by_block[bid]
        if (
            i < 0
            or i >= len(poses)
            or poses[i] != after
            or doc["placements"][start + i] != after
            or after[0] not in NEW
            or not seated(after[1], prior)
        ):
            raise ValueError("Changed midrise equipment assignment")
        poses[i] = prior
        doc["placements"][start + i] = prior
    missing = {q[2][0] for q in ledger["swaps"]} - {p["id"] for p in doc["parts"]}
    if sorted(p["id"] for p in ledger["parts"]) != sorted(missing):
        raise ValueError("Changed midrise equipment inventory")
    doc["parts"].extend(ledger["parts"])
    doc["parts"].sort(key=lambda p: p["id"])


def check(plan):
    """A successful collision sweep alone cannot prove that a roof still exists."""
    names = plan["block_part_ids"]
    rafts = [(names[i], p) for i, _, *p in plan["instances"] if names[i] in SIZES]
    for i, _, *p in plan["instances"]:
        if names[i] in NEW and any(seated(p, raft) for raft in rafts):
            raise ValueError("Unsupported plant above a rebuilt midrise")
