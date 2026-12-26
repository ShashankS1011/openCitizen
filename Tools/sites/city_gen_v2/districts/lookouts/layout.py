"""Sign optional upper public floors immediately before the bridge bearings.

The jobs count these as local geometry for the door and occupant checks.
They are a removable batch in the shared Works manifest. This keeps older
stations, existing stair assets and the individual building recipes intact.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from ...quarters import survey
from ...quarters.publish import KIT, Library, packed
from ...urban_blocks import kit, publish
from ..roadside import fittings

PREFIXES = ("ub49_highwalk_", "ub49_streetlife_deck_", "ub49_foot_foundry_", "ub49_vault_", "ub49_gardenhouse_", "ub49_cracker_", "ub49_shift_", "ub49_plantroom_", "ub49_rainwalk_", "ub49_archivolt_")


def _digest(poses):
    return hashlib.sha256(packed(poses)).hexdigest()


def strip(doc):
    """Remove exactly these poses, including reuses of existing paired rooms."""
    receipt = doc.get("decks")
    keys = {r["id"] for r in doc["parts"] if r["id"].startswith(PREFIXES)}
    if not keys and receipt is None:
        return
    if not keys or not receipt or receipt.get("version") != 1 or "roadside" in doc:
        raise ValueError("Unexpected deck components or removal order")
    start = receipt["first"]
    end = fittings._start(doc)
    if not sum(len(a["placements"]) for a in doc["assemblies"]) <= start < end:
        raise ValueError("Extended decks overlap a building or span")
    poses = doc["placements"]
    batch = poses[start:end]
    if (
        receipt["count"] != len(batch)
        or _digest(batch) != receipt["sha256"]
        or keys != {key for key, _ in batch if key.startswith(PREFIXES)}
        or any(key in keys for key, _ in poses[:start])
    ):
        raise ValueError("Changed signed deck positions")
    del poses[start:end]
    doc["parts"] = [p for p in doc["parts"] if p["id"] not in keys]
    del doc["decks"]


def _place(doc, records, poses):
    if not records or not poses or "decks" in doc or "roadside" in doc:
        raise ValueError("Missing or repeated deck stage")
    first = fittings._start(doc)
    ids = {r["id"] for r in records}
    if (
        len(ids) != len(records)
        or ids.intersection(p["id"] for p in doc["parts"])
        or ids != {key for key, _ in poses if key.startswith(PREFIXES)}
        or any(not r.get("collision_triangles") for r in records)
    ):
        raise ValueError("Unknown, unpaired or duplicate deck model")
    doc["parts"] = sorted([*doc["parts"], *records], key=lambda p: p["id"])
    doc["placements"][first:first] = poses
    doc["decks"] = dict(version=1, first=first, count=len(poses), sha256=_digest(poses))
    return first


def attach(district, data, records, poses):
    """Expand the ordinary library and certify the new run before promotion."""
    doc = fittings._current(district, data)
    start = fittings._street_tail(data, doc["placements"])
    first = _place(doc, records, poses)
    raw = packed(doc)
    with TemporaryDirectory(dir=district.work) as scratch:
        out = Path(scratch) / "meridian_works"
        out.mkdir()
        manifest = out / kit.MANIFEST
        manifest.write_bytes(raw)
        lib = Library(survey.load(), [Path(scratch), district.work, KIT], stairs=True)
        publish.stock(lib)
        old = set(data["block_part_ids"])
        added = {k for k, _ in poses} - old
        if not added <= lib.paired or not {p["id"] for p in records} <= added:
            raise ValueError("Unsigned deck geometry")
        fresh = {
            k: list(data[k])
            for k in (
                "blocks",
                "block_part_ids",
                "required",
                "instances",
                "luminaires",
                "cuts",
            )
        }
        publish.attach(fresh, lib, poses)
        i, n = start + first, len(data["instances"])
        rows = fresh["instances"]
        rows[i:] = rows[n:] + rows[i:n]
        if (
            fresh["package_count"] != data["package_count"] + 2 * len(added)
            or fresh["cuts"][:-1] != data["cuts"][:-1]
            or fresh["cuts"][-1] != data["cuts"][-1] + len(poses)
            or len(rows) != n + len(poses)
        ):
            raise ValueError("Lost deck asset in the active batch")
        fittings._street_tail(fresh, doc["placements"])
        manifest.replace(district.manifest)
    district.assemblies = doc
    data.update(fresh)
    data["works"] = district.works = hashlib.sha256(raw).hexdigest()
    return start + first
