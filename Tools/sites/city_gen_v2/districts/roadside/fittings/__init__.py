"""Attach shared sidewalk fixtures to a complete, surveyed Meridian layout.

Call strip() at the start of assembly.remove_crossings, before removing any
other fitted modules. Call install() after the pedestrian graph and restored
approaches have been added in District.integrate. No new lights, scales,
districts or collision proxies for the optional terrace surfacing.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from ....quarters import survey
from ....quarters.publish import KIT, Library, packed, read
from ....urban_blocks import kit, publish
from .. import select
from ... import layers
from . import beds, collection


def _digest(data):
    return hashlib.sha256(packed(data)).hexdigest()


def _start(doc):
    """Spans are strictly the last placements in both sources."""
    poses = doc["placements"]
    bearing = [i for i, (name, _) in enumerate(poses) if name.startswith("ub49_span_")]
    first = len(poses) - len(bearing)
    if bearing != list(range(first, len(poses))) or first < sum(
        len(a["placements"]) for a in doc["assemblies"]
    ):
        raise ValueError("Missing or disordered shared fixture tail")
    return first


def _surfacing(name):
    """Unpaired relief on a measured wall or walking surface."""
    return bool(re.fullmatch(r"ub49_parvis_[1-9][0-9]*_grade|ub49_wallfront_[a-z]+_[a-z]+", name))


def strip(doc):
    """Remove this pass and the layers after it, with both crowns of each bed."""
    layers.strip(doc)
    tag = doc.get("roadside")
    # Overhead lines (districts.washlines) join the same signed batch.
    late = collection.PREFIX, "ub49_wash_"
    keys = {r["id"] for r in doc["parts"] if r["id"].startswith(late) or _surfacing(r["id"])}
    if not tag and not keys:
        return
    if not keys or not tag or tag.get("version") != 1:
        raise ValueError("Orphaned roadside fixtures")
    first = tag["first"]
    end = _start(doc)
    if not sum(len(a["placements"]) for a in doc["assemblies"]) <= first < end:
        raise ValueError("Roadside fittings overlap a local assembly")
    batch = doc["placements"][first:end]
    used = {name for name, _ in batch}
    if (
        len(batch) != tag["count"]
        or _digest(batch) != tag["sha256"]
        or used - set(beds.ANGLES) != keys
        or any(k in keys for k, _ in doc["placements"][:first])
    ):
        raise ValueError("Changed roadside placements")
    del doc["placements"][first:end]
    doc["parts"] = [r for r in doc["parts"] if r["id"] not in keys]
    del doc["roadside"]


def _street_tail(data, poses):
    keys = data["block_part_ids"]
    rows = data["instances"]
    start = len(rows) - len(poses)
    if start < 0 or any(
        [keys[row[0]], row[2:]] != p or row[1] != 0 for row, p in zip(rows[start:], poses, strict=True)
    ):
        raise ValueError("Works placements are not the current layout tail")
    return start


def _attach(data, lib, doc, first, parts, poses):
    """Let normal asset resolution own every package ID and count.

    Preserve the whole original pose prefix. Only the final bearing rows
    follow these street modules and their two unscaled nursery instances.
    """
    start = _street_tail(data, doc["placements"])
    before = data["package_count"]
    additions = set(parts)
    skins = {k for k in additions if _surfacing(k)}
    solids = additions - skins
    if (additions.intersection(data["block_part_ids"]) or
            not solids.issubset(lib.paired) or skins.intersection(lib.paired)):
        raise ValueError("Unpaired or previously attached street fixture")
    expected = {name for name, _ in poses}
    if not additions <= expected or expected - additions - set(beds.ANGLES):
        raise ValueError("Unknown street part or plant")
    absent = expected - set(data["block_part_ids"])
    for key in expected - additions:
        if key in lib.paired or not lib.lookup(key).startswith("/Game/Art/Modular/MeridianGalleries/"):
            raise ValueError("Invalid Nursery alias")
    # Keep a failed validation from appending half a batch to the caller.
    out = {
        k: list(data[k]) for k in ("blocks", "block_part_ids", "required", "instances", "luminaires", "cuts")
    }
    publish.attach(out, lib, poses)
    i = start + first
    n = len(data["instances"])
    out["instances"][i:] = out["instances"][n:] + out["instances"][i:n]
    expected = before + len(absent) + len(solids)
    if (
        out["package_count"] != expected
        or out["cuts"][:-1] != data["cuts"][:-1]
        or out["cuts"][-1] != data["cuts"][-1] + len(poses)
        or len(out["instances"]) != n + len(poses)
        or len(out["luminaires"]) != len(data["luminaires"])
    ):
        raise ValueError("Street instance or package count mismatch")
    return out


def install(district, data, *, nursery=None, reserved=()):
    """Stage, verify and attach just the occupied variants to both manifests."""
    doc = _current(district,data)
    if 'roadside' in doc:
        raise ValueError("Already installed street fittings")
    rows = select(
        data, folders=district.folders, bids=district.rows, reserved=reserved,
        towers={h.bid for h in getattr(district, "towers", ())},
    )
    if not rows:
        return []
    parts, poses, report = collection.compose(data, rows, nursery)
    _append(district,data,doc,parts,poses,report,collection.export)
    return report


def extend(district,data,parts,poses,report,export):
    """Add the terrace furniture to the signed batch immediately before the spans."""
    doc = _current(district,data)
    if doc.get("layers"):
        raise ValueError("Take the late street layers off before extending the roadside pass")
    if "roadside" in doc:
        old = read(district.work/"roadside.json")
        previous = old.pop("sites")
        if old != doc["roadside"]:
            raise ValueError("Changed street survey")
        # Verify the existing signature and placements before extending the batch.
        copy = dict(doc, placements=doc["placements"].copy())
        strip(copy)
        prior = old["count"]
        report = [*previous, *(dict(v,first=v["first"]+prior) for v in report)]
    return _append(district,data,doc,parts,poses,report,export)


def _current(district,data):
    folder = district.manifest.parent
    if (
        folder.resolve() == kit.DEST.resolve()
        or folder != district.work / "meridian_works"
        or folder.is_symlink()
    ):
        raise ValueError("Fit street assets only in a private Works stage")
    doc = read(district.manifest)
    if _digest(doc) != data["works"] or data["works"] != district.works:
        raise ValueError("Staged Works changed before street installation")
    return doc


def _append(district,data,doc,parts,poses,report,export):
    folder = district.manifest.parent
    first = _start(doc)
    start = _street_tail(data,doc["placements"])+first
    with TemporaryDirectory(dir=district.work) as scratch:
        temp = Path(scratch)
        output = temp / "meridian_works"
        output.mkdir()
        records = list(export(output, parts))
        doc["parts"] = sorted([*doc["parts"], *records], key=lambda p: p["id"])
        # Read the exact same gallery aliases and pairable parts as the
        # main Works pass. Nursery substitution is handled at load time.
        manifest = output / kit.MANIFEST
        manifest.write_bytes(packed(doc))
        lib = Library(survey.load(), [temp, district.work, KIT], stairs=True)
        lib.stock("meridian_works", kit.MANIFEST)
        rest = _attach(data, lib, doc, first, parts, poses)
        doc["placements"][first:first] = poses
        begin = doc.get("roadside",{}).get("first",first)
        batch = doc["placements"][begin:first+len(poses)]
        doc["roadside"] = dict(version=1, first=begin, count=len(batch), sha256=_digest(batch))
        _street_tail(rest, doc["placements"])
        _start(doc)
        raw = packed(doc)
        manifest.write_bytes(raw)
        sidecar = temp / "roadside.json"
        sidecar.write_bytes(packed(dict(**doc["roadside"], sites=report)))
        for path in sorted(output.glob("*.glb")):
            path.replace(folder / path.name)
        sidecar.replace(district.work / sidecar.name)
        manifest.replace(district.manifest)
    data.update(rest)
    district.assemblies = doc
    data["works"] = district.works = hashlib.sha256(raw).hexdigest()
    return start
