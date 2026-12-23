"""Export the authored, unplaced Meridian street modules.

Run with a fresh output directory. No editor, scene files, remote inputs or
existing GLBs are required. The inventory records placement envelopes and
fixtures. The manifest records actual meshes, parts, spans and checksums.
"""

from __future__ import annotations

import argparse
import gc
from hashlib import sha256
import json
from pathlib import Path

from . import catalogue as cat
from . import kit
from ..quarters import surface_masks


def spec():
    yield from cat.pieces()
    yield from cat.words()


def export_one(placement, output):
    key = placement["id"]
    source = kit.build(key)
    parts = source.export(key, output)
    expected = [key, *placement["companions"]]
    if [p["id"] for p in parts] != expected:
        raise ValueError(f"Unexpected overlay list on {key}")
    for record in parts:
        pid = record["id"]
        if bool(record.get("collision_triangles")) != (
            not record["glass"] and placement["collision_bounds_min"] is not None
        ):
            raise ValueError(f"Collision mismatch on {pid}")
        record["family"] = "glazing" if record["glass"] else placement["family"]
        record["moving"] = False
        record["lights"] = [] if record["glass"] else source.lights
        visual = output / (pid + ".glb")
        if surface_masks.host(pid):
            surface_masks.coat(visual)
        signature = sha256(visual.read_bytes())
        if record.get("collision_triangles"):
            signature.update((output / (pid + "_c.glb")).read_bytes())
        record["signature"] = signature.hexdigest()
    return parts


def save_index(directory, parts):
    ids = [pid for rec in spec() for pid in (rec["id"], *rec["companions"])]
    if ids != [p["id"] for p in parts] or len(ids) != len(set(ids)):
        raise ValueError("Expected one entry for every mesh, with glass after its host")
    inventory = json.dumps(cat.inventory(parts), indent=2, allow_nan=False) + "\n"
    manifest = {
        "schema": cat.SCHEMA,
        "folder": cat.FOLDER,
        "inventory_sha256": sha256(inventory.encode("utf8")).hexdigest(),
        "parts": parts,
    }
    (directory / "inventory.json").write_bytes(inventory.encode("utf8"))
    (directory / cat.MANIFEST).write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")


def generate(directory: Path, verbose=False):
    if directory.exists() and any(directory.iterdir()):
        raise ValueError("Publish to a fresh directory, existing material is never removed")
    directory.mkdir(exist_ok=True, parents=True)
    entries = []
    for rec in spec():
        batch = export_one(rec, directory)
        entries.extend(batch)
        if verbose:
            print(f"{rec['id']}  triangles={sum(r['triangles'] for r in batch)}", flush=True)
        gc.collect()
    save_index(directory, entries)
    return entries


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--verbose", action="store_true")
    opts = cli.parse_args()
    parts = generate(opts.output, verbose=opts.verbose)
    print(
        f"{len(parts)} parts, {sum(p['triangles'] for p in parts)} visual triangles, "
        f"{sum(bool(p.get('collision_triangles')) for p in parts)} body pairs, "
        f"{sum(len(p['lights']) for p in parts)} optional emitters"
    )


if __name__ == "__main__":
    main()
