"""Measure a candidate boulevard recipe from the approved original kits.

    python3 -B -m Tools.sites.city_gen_v2.boulevards.measure --output NEW.json

Review each measured difference before updating either pin. This tool never
alters the reference, changes an approval or installs generated content.
Use publish_quarter_ground --boulevards to replay a reviewed receipt.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from .. import publish_quarter_ground as publish
from .. import publish_plating as plating
from ....unreal import quarter_ground_receipt as receipt


def _fingerprints(files, name):
    visual = files.data[name + ".glb"]
    proxy = files.data[name + "_c.glb"]
    digest = sha256(visual)
    digest.update(proxy)
    return dict(
        visual=sha256(visual).hexdigest(), collision=sha256(proxy).hexdigest(), signature=digest.hexdigest()
    )


def measure(source):
    contract = receipt.read_receipt(publish.RECIPE, expected=receipt.SHA256)
    docs = receipt.checked_kits(source, contract, allow_original=True)
    for folder, spec in contract["manifests"].items():
        receipt._check_file(source / folder / spec["name"], spec["base"])

    prior = {row["id"]: row for row in contract["parts"]}
    chunks = publish._streets(contract, publish.BOULEVARD_TILES)
    # A newly selected tile must reproduce its stock visual *and* collision
    # before it can join this measurement. Never adopt a modified input.
    files = plating._Files()
    extra = publish.BOULEVARD_TILES - publish.TILES
    for row in plating.ground.road_tiles(chunks, files, plated=True, select=extra, district_bridges=True):
        name = row["id"]
        stamp = _fingerprints(files, name)
        for suffix, field in ((".glb", "visual"), ("_c.glb", "collision")):
            receipt._check_file(source / plating.GROUND.name / (name + suffix), stamp[field])
        counts = dict(triangles=row["tris"], collision_triangles=row["collision_tris"])
        prior[name] = dict(
            id=name,
            kit=plating.GROUND.name,
            before=counts,
            base={k: stamp[k] for k in ("visual", "collision")},
            **counts,
            **stamp,
            materials=row["materials"],
        )
        files.data.clear()

    # Only the final version removes the footings under the relocated fixtures.
    chunks = publish._streets(contract, publish.BOULEVARD_TILES, boulevards=True)
    contract["schema"] = "meridian_quarter_ground_v2"
    contract["parts"] = []
    for folder, row, files in publish._meshes(chunks, boulevards=True):
        name = row["id"]
        old = prior.pop(name)
        if folder.name != old["kit"] or row["materials"] != old["materials"]:
            raise ValueError("Changed material slots for " + name)
        part = dict(
            old,
            triangles=plating._size(row),
            collision_triangles=row.get("collision_tris", row.get("collision_triangles")),
            **_fingerprints(files, name),
        )
        publish._pair(None, folder, row, files, part)
        proxy = "identical" if part["collision"] == old["collision"] else "CHANGED"
        print(
            name,
            old["triangles"],
            "->",
            part["triangles"],
            "proxy",
            proxy,
            old["collision_triangles"],
            "->",
            part["collision_triangles"],
            flush=True,
        )
        contract["parts"].append(part)
        parts = docs[folder.name]["modules" if folder == plating.GROUND else "parts"]
        (index,) = (i for i, previous in enumerate(parts) if previous["id"] == name)
        parts[index] = row
    if prior:
        raise ValueError(f"Missing street pairs: {sorted(prior)}")
    for folder in (plating.GROUND, plating.house.KIT):
        data = publish._manifest(folder, docs[folder.name])
        contract["manifests"][folder.name]["sha256"] = sha256(data).hexdigest()
    return (json.dumps(contract, indent=2, allow_nan=False) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=plating.GROUND.parent, help="Original loc_kit")
    parser.add_argument("--output", type=Path, required=True, help="New candidate JSON file")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("Choose a new candidate filename")
    data = measure(args.source)
    with args.output.open("xb") as f:
        f.write(data)
    print("Candidate SHA256", sha256(data).hexdigest())


if __name__ == "__main__":
    main()
