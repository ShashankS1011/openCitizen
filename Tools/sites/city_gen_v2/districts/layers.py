"""Signed slices of late street fittings, held between the roadside pass and spans.

A layer may repeat parts which the city already owns. Only its new parts are
exported. Slices sit one after the other, each with its own digest, so the last
one can be taken off and rebuilt without touching the earlier city.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from ..quarters import survey
from ..quarters.publish import KIT, Library, packed, read
from ..urban_blocks import kit, publish

NAMES = ("washlines", "kitchens", "boroughs", "roofs", "wallfronts", "houses", "sides", "roofdecks", "labs", "crescents", "guildhalls", "hoods", "corners", "plazas", "wayside", "rotundas")


def digest(data):
    return hashlib.sha256(packed(data)).hexdigest()


def spans(doc):
    """First row of the bearing tail. Nothing may ever follow the bridges."""
    poses = doc["placements"]
    tail = [i for i, (k, _) in enumerate(poses) if k.startswith("ub49_span_")]
    first = len(poses) - len(tail)
    if tail != list(range(first, len(poses))):
        raise ValueError("Bridges are not the last placements")
    return first


def verify(doc):
    """Every slice is contiguous, unchanged and ends exactly at the bridges."""
    rows = doc.get("layers", [])
    if not rows:
        return spans(doc)
    at = rows[0]["first"]
    road = doc.get("roadside")
    if road and road["first"] + road["count"] != at:
        raise ValueError("Late street layers do not follow the roadside pass")
    for tag in rows:
        batch = doc["placements"][at : at + tag["count"]]
        if tag["first"] != at or len(batch) != tag["count"] or digest(batch) != tag["sha256"]:
            raise ValueError("Changed street layer " + tag["name"])
        at += tag["count"]
    if at != spans(doc):
        raise ValueError("Unsigned placements between a layer and the bridges")
    return at


def strip(doc):
    """Take every layer off again, last first, with the parts it brought."""
    verify(doc)
    for tag in reversed(doc.pop("layers", [])):
        first = tag["first"]
        del doc["placements"][first : first + tag["count"]]
        gone = set(tag["parts"])
        doc["parts"] = [p for p in doc["parts"] if p["id"] not in gone]
        if any(k in gone for k, _ in doc["placements"]):
            raise ValueError("Earlier placements use the parts of layer " + tag["name"])


def current(district, data):
    folder = district.manifest.parent
    if (
        folder.resolve() == kit.DEST.resolve()
        or folder != district.work / "meridian_works"
        or folder.is_symlink()
    ):
        raise ValueError("Fit street assets only in a private Works stage")
    doc = read(district.manifest)
    if digest(doc) != data["works"]:
        raise ValueError("Staged Works changed before this layer")
    verify(doc)
    keys = data["block_part_ids"]
    start = len(data["instances"]) - len(doc["placements"])
    for row, (key, pose) in zip(data["instances"][start:], doc["placements"], strict=True):
        if keys[row[0]] != key or row[1] or row[2:] != pose:
            raise ValueError("Works placements are not the layout tail")
    return doc, start


def trial(data, poses):
    """A disposable layout with the extra instances, for collision surveys only."""
    keys = list(data["block_part_ids"])
    at = {k: i for i, k in enumerate(keys)}
    for k, _ in poses:
        if k not in at:
            at[k] = len(keys)
            keys.append(k)
    rows = [[at[k], 0, *p] for k, p in poses]
    return dict(data, block_part_ids=keys, instances=[*data["instances"], *rows])


def append(district, data, name, poses, export, report):
    """Export the unknown parts, then add the poses to both manifests at once.

    export(folder, keys) yields the part records of exactly those keys.
    """
    if name not in NAMES:
        raise ValueError("Unknown street layer " + name)
    doc, start = current(district, data)
    if any(t["name"] == name for t in doc.get("layers", ())):
        raise ValueError("This layer is already installed: " + name)
    if not poses:
        return None
    first = verify(doc)
    folder = district.manifest.parent
    known = {p["id"] for p in doc["parts"]}
    fresh = sorted({k for k, _ in poses} - set(data["block_part_ids"]) - known)
    with TemporaryDirectory(dir=district.work) as scratch:
        temp = Path(scratch)
        output = temp / "meridian_works"
        output.mkdir()
        records = list(export(output, fresh)) if fresh else []
        if sorted(r["id"] for r in records) != fresh:
            raise ValueError("A layer exported other parts than it uses")
        doc["parts"] = sorted([*doc["parts"], *records], key=lambda p: p["id"])
        manifest = output / kit.MANIFEST
        manifest.write_bytes(packed(doc))
        lib = Library(survey.load(), [temp, district.work, KIT], stairs=True)
        lib.stock("meridian_works", kit.MANIFEST)
        out = {
            k: list(data[k])
            for k in ("blocks", "block_part_ids", "required", "instances", "luminaires", "cuts")
        }
        publish.attach(out, lib, poses)
        i, n = start + first, len(data["instances"])
        out["instances"][i:] = out["instances"][n:] + out["instances"][i:n]
        doc["placements"][first:first] = poses
        tag = dict(name=name, first=first, count=len(poses), sha256=digest(poses), parts=fresh)
        doc["layers"] = [*doc.get("layers", ()), tag]
        verify(doc)
        raw = packed(doc)
        manifest.write_bytes(raw)
        side = temp / f"{name}.json"
        side.write_bytes(packed(dict(tag, sites=report)))
        for path in sorted(output.glob("*.glb")):
            path.replace(folder / path.name)
        side.replace(district.work / side.name)
        manifest.replace(district.manifest)
    data.update(out)
    data["works"] = district.works = hashlib.sha256(raw).hexdigest()
    district.assemblies = doc
    current(district, data)
    return tag
