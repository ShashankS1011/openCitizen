"""Stage the fitted Meridian NEXT road tiles and their Tern House copy.

    python3 -B -m Tools.sites.city_gen_v2.publish_quarter_ground --output PATH
    python3 -B -m Tools.sites.city_gen_v2.publish_quarter_ground --boulevards --output PATH

The original and boulevard receipts are separately pinned. To use the
latter, stage it at WORK/meridian_quarter_ground before district assembly.

Omit --output for a complete in-memory check. --source may point to an
archived loc_kit containing the two original manifests and approved GLB pairs.
The output is an overlay: keep the original assets and their comparison
variants intact. A partial, changed or mixed parent fails before generation.
"""

from __future__ import annotations

import argparse
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from ...unreal import quarter_ground_receipt as receipt
from . import publish_plating as plating
from .districts import fixture_refits
from .quarters import survey


RECIPE = Path(__file__).with_name("districts") / "quarter_ground_v1.json"
TILES = frozenset({14, 17, 19, 21, 22, 23, 25, 26, 27})
BOULEVARD_RECIPE = RECIPE.with_name("quarter_ground_v2.json")
BOULEVARD_TILES = frozenset(range(33))


def _streets(contract, tiles=TILES, *, boulevards=False):
    """Reproduce both sets of plinth edits once, on the original address tape."""
    data = plating.ground.DEFAULT_SPEC.read_bytes()
    if sha256(data).hexdigest() != contract["geometry"]:
        raise ValueError("Meridian road survey changed")
    if [list(v) for v in fixture_refits.BEARINGS] != contract["bearings"]:
        raise ValueError("Changed Meridian bearing list")
    active, _ = survey.instances(survey.load())
    records = fixture_refits.records({87, 112})
    moved = fixture_refits.corrections(active, records)
    # The two planting meshes share one bed. The five closed transfer
    # props on road centrelines have no bearing in the ground tiles.
    retired = {26967: fixture_refits.TREE, 51278: fixture_refits.CROWN,
               **dict.fromkeys((11347, 11356, 11712, 11715, 11724), fixture_refits.CORE)}
    # corrections validates both source names for an olive. Compare the
    # canonical fixture ID in the recipe against the actual retired rows.
    if {i: key for i, key, _, _ in records if not moved[i][1]} != retired:
        raise ValueError("Unexpected removal of an existing street fixture")
    for tile, _, host, _ in fixture_refits.BEARINGS:
        if tile not in tiles or host not in moved:
            raise ValueError(f"Missing street refit for bearing {host}")
    return fixture_refits.unseat(json.loads(data)["chunks"], tiles, boulevards=boulevards)


def _meshes(chunks, *, boulevards=False):
    """The active pier is cut from this very run's visual and collision pair."""
    files = plating._Files()
    if boulevards:
        from .boulevards import road_tiles

        pairs = road_tiles(chunks, files, BOULEVARD_TILES)
    else:
        pairs = ((row, None) for row in plating.ground.road_tiles(
            chunks, files, plated=True, select=TILES, district_bridges=True))
    for row, finish in pairs:
        yield plating.GROUND, row, files
        if row["id"] == plating.quay.TILE:
            terrace = plating.garden.Part()
            plating.quay.build(terrace, files)
            clean = plating._Files()
            pier = plating.piece(terrace, plating.quay.TRIMMED, clean)
            if finish is not None:
                finish.apply(clean, pier, pier=True)
            yield plating.house.KIT, pier, clean
            del terrace, clean
        files.data.clear()


def _pair(output, folder, row, files, expected):
    name = row["id"]
    visual, solid = name + ".glb", name + "_c.glb"
    if (folder.name != expected["kit"] or row["materials"] != expected["materials"]
            or plating._size(row) != expected["triangles"]
            or row.get("collision_tris", row.get("collision_triangles")) != expected["collision_triangles"]
            or set(files.data) != {visual, solid}):
        raise ValueError(f"Changed Meridian ground layout: {name}")
    signature = sha256()
    for filename, slots, count, key in (
        (visual, row["materials"], expected["triangles"], "visual"),
        (solid, None, expected["collision_triangles"], "collision"),
    ):
        data = plating.check_glb(files / filename, slots, count)
        if sha256(data).hexdigest() != expected[key]:
            raise ValueError(f"Unexpected Meridian ground geometry: {filename}")
        signature.update(data)
        plating._stage(output, folder, filename, data)
    if signature.hexdigest() != expected["signature"]:
        raise ValueError(f"Wrong Meridian ground pair: {name}")


def _manifest(folder, doc):
    if folder == plating.GROUND:
        doc["total_triangles"] = sum(map(plating._size, doc["modules"]))
    text = json.dumps(doc, indent=2, allow_nan=False)
    return (text if folder == plating.GROUND else text + "\n").encode()


def _build(source, output, *, boulevards=False):
    recipe = BOULEVARD_RECIPE if boulevards else RECIPE
    expected = receipt.BOULEVARD_SHA256 if boulevards else receipt.SHA256
    contract = receipt.read_receipt(recipe, expected=expected)
    docs = receipt.checked_kits(source, contract, allow_original=True)
    pending = {r["id"]: r for r in contract["parts"]}
    chunks = _streets(contract, BOULEVARD_TILES if boulevards else TILES, boulevards=boulevards)
    for folder, row, files in _meshes(chunks, boulevards=boulevards):
        name = row["id"]
        if name not in pending:
            raise ValueError(f"Unexpected or duplicate street part: {name}")
        _pair(output, folder, row, files, pending.pop(name))
        parts = docs[folder.name]["modules" if folder == plating.GROUND else "parts"]
        index, = (i for i, old in enumerate(parts) if old["id"] == name)
        parts[index] = row
    if pending:
        raise ValueError(f"Missing Meridian ground pairs: {sorted(pending)}")

    for folder in (plating.GROUND, plating.house.KIT):
        doc = docs[folder.name]
        spec = contract["manifests"][folder.name]
        data = _manifest(folder, doc)
        if sha256(data).hexdigest() != spec["sha256"]:
            raise ValueError(f"Changed ground inventory: {folder.name}")
        plating._stage(output, folder, spec["name"], data)
    if output is not None:
        (output / receipt.RECEIPT).write_bytes(recipe.read_bytes())
        return receipt.validate(output)
    return contract["parts"]


def publish(output=None, *, source=None, boulevards=False):
    """Never install or overwrite. Expose the stage only after the last check."""
    source = Path(source) if source is not None else plating.GROUND.parent
    bake = partial(_build, boulevards=True) if boulevards else _build
    if output is None:
        return bake(source, None)
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError(f"Choose a new ground staging path: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".quarter-ground-") as tmp:
        stage = Path(tmp) / "overlay"
        stage.mkdir()
        rows = bake(source, stage)
        stage.rename(output)
        return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Original or fitted loc_kit directory")
    parser.add_argument("--output", type=Path, help="New overlay directory, otherwise dry run")
    parser.add_argument("--verify", type=Path, help="Verify a previously exported stage without rebuilding")
    parser.add_argument("--boulevards", action="store_true", help="Cast all city streets with corrected terrace boundaries")
    args = parser.parse_args()
    if args.verify and (args.source or args.output or args.boulevards):
        parser.error("Use --verify on its own")
    if args.verify:
        digest, rows = receipt.verified(args.verify)
    else:
        rows = publish(args.output, source=args.source, boulevards=args.boulevards)
        digest = receipt.BOULEVARD_SHA256 if args.boulevards else receipt.SHA256
    for r in rows:
        print(r["id"], r["triangles"], "visual", r["collision_triangles"], "physical", r["signature"][:12])
    print(f"Verified {len(rows)} ground pairs, receipt {digest}")


if __name__ == "__main__":
    main()
