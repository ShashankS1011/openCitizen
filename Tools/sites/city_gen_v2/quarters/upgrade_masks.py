"""Migrate existing Meridian kits without rebuilding or modifying their sources.

    python3 -m Tools.sites.city_gen_v2.quarters.upgrade_masks \
        --stock SourceAssets/generated/loc_kit --work Intermediate/Meridian --out NEW

Pass either source or both. NEW is a separate staging folder, never an
installation. Use --restore on the staged output to reproduce a prior archive.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

from .publish import LAYOUT, STAMP, header, packed, source
from .surface_masks import coat, host
from ....unreal import import_court_city as court, import_meridian_night_lane as lane
from ....unreal import import_meridian_merchants as shops, import_meridian_paving as paving


def _read(path):
    return json.loads(path.read_bytes())


def _pretty(path, doc):
    path.write_bytes((json.dumps(doc, indent=2, allow_nan=False) + "\n").encode())


def _kit(directory, manifest, *, restore, units=False, slabs=False):
    path = directory / manifest
    book = _read(path)
    changes = 0
    for row in book["parts"]:
        key = row["id"]
        if units and not host(key):
            continue
        visual = directory / (key + ".glb")
        if coat(visual, paving=slabs, restore=restore):
            stamp = sha256(visual.read_bytes())
            if row.get("collision_triangles"):
                stamp.update((directory / (key + "_c.glb")).read_bytes())
            row["signature"] = stamp.hexdigest()
            changes += 1
    if slabs:
        path.write_bytes(packed(book))
    else:
        _pretty(path, book)
    print(manifest, changes, "visuals updated", flush=True)
    return changes


def _verify_stock(root):
    court.validate(root / court.KIT.name)
    night = root / lane.DEFAULT.name
    lane.validate(night)
    shops.validate(root / shops.cat.KIT, night)


def _stock(base, out, restore):
    _verify_stock(base)
    for name in (court.KIT.name, lane.DEFAULT.name, shops.cat.KIT):
        shutil.copytree(base / name, out / name)
    houses = _kit(out / court.KIT.name, court.MANIFEST, restore=restore)
    night = out / lane.DEFAULT.name
    tenants = _kit(night, lane.cat.MANIFEST, restore=restore, units=True)
    # These attachments are pinned to the exact visual, not just its bounds.
    path = out / shops.cat.KIT / shops.cat.MANIFEST
    book = _read(path)
    for key in book["hosts"]:
        book["hosts"][key] = sha256((night / (key + ".glb")).read_bytes()).hexdigest()
    _pretty(path, book)
    _verify_stock(out)
    return houses + tenants


def _courts(base, out, restore):
    old = base / paving.KIT.name
    new = out / paving.KIT.name
    layouts = [base / "finished"]
    if (base / "architecture").is_dir():
        layouts.append(base / "architecture")
    parent = source().read_bytes()
    for folder in layouts:
        path = folder / LAYOUT.name
        paving.validate(old, path)
        if (folder / STAMP.name).read_text() != header(parent, path.read_bytes()):
            raise ValueError("Stale or foreign quarter survey " + str(folder))
    shutil.copytree(old, new)
    changes = _kit(new, paving.MANIFEST, restore=restore, slabs=True)
    digest = sha256((new / paving.MANIFEST).read_bytes()).hexdigest()
    for folder in layouts:
        stage = out / folder.name
        stage.mkdir()
        plan = _read(folder / LAYOUT.name)
        plan["paving"] = digest
        raw = packed(plan)
        (stage / LAYOUT.name).write_bytes(raw)
        (stage / STAMP.name).write_text(header(parent, raw))
        paving.validate(new, stage / LAYOUT.name)
    return changes


def stage(out, *, stock=None, work=None, restore=False):
    if stock is None and work is None:
        raise ValueError("Provide the existing stock library or the surveyed work folder")
    # Never edit the signed originals, or merge two separate calibration runs.
    out.mkdir(parents=True)
    count = 0
    if stock is not None:
        count += _stock(stock, out, restore)
    if work is not None:
        count += _courts(work, out, restore)
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--restore", action="store_true", help="Recover the original swatches for archive replay")
    args = parser.parse_args()
    stage(args.out, stock=args.stock, work=args.work, restore=args.restore)
