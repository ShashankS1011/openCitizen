"""Validate the six Foundry ground floors, then install after Night Lane.

Ordinary Python performs read-only preflight. In the editor, use the
existing matching collision pairs importer with the installed NL41 and
TieredMaster stock. No materials or layout assets are created here.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from hashlib import sha256
from pathlib import Path


HERE = Path(__file__).resolve().parent
if __package__:
    from .import_meridian_night_lane import check_lights, package
    from .import_orbital_decks import MI_ROOT, import_kit, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_meridian_night_lane import check_lights, package
    from import_orbital_decks import MI_ROOT, import_kit, validate_kit


_spec = importlib.util.spec_from_file_location(
    "tenant_contract", HERE.parent / "sites/city_gen_v2/tenants50/catalogue.py"
)
cat = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cat)
SOURCE = Path(
    os.environ.get("MERIDIAN_TENANTS_SOURCE") or HERE.parents[1] / "SourceAssets/generated/loc_kit" / cat.KIT
)
STAMP = "tenants50-v1"
ENTRIES = {r["id"]: r for r in cat.pieces()}


def validate(source=SOURCE, inventory=None):
    return validate_shops(source, inventory, cat, ENTRIES)


def validate_shops(source, inventory, catalogue, entries):
    """Validate either tenant library against its own signed inventory."""
    rows = validate_kit(
        source, catalogue.MANIFEST, catalogue.SCHEMA, catalogue.FOLDER,
        r"tn50_[a-z]+", entries.keys(), inventory
    )
    if list(entries) != [r["id"] for r in rows]:
        raise ValueError("Unexpected tenant list")
    payload = json.loads((source / catalogue.MANIFEST).read_bytes())
    data = (source / "inventory.json").read_bytes()
    if (payload["inventory_sha256"] != sha256(data).hexdigest()
            or json.loads(data) != catalogue.inventory(rows)):
        raise ValueError("Tenant inventory does not match the fitted rooms")
    for row in rows:
        key = row["id"]
        unit = entries[key]
        if (
            row["path"] != unit["path"]
            or row["family"] != unit["family"]
            or row["glass"]
            or row["moving"]
            or not row.get("collision_triangles")
        ):
            raise ValueError("Missing tenant body or invalid identity " + key)
        if len(row["lights"]) != (3 if unit["doors"] else 2):
            raise ValueError("Incomplete practicals " + key)
        check_lights(key, row["lights"], unit)
        for field in ("bounds_min", "bounds_max"):
            if len(row[field]) != 3 or not all(
                lo - 0.0001 <= x <= hi + 0.0001
                for x, lo, hi in zip(row[field], unit["bounds_min"], unit["bounds_max"], strict=True)
            ):
                raise ValueError("Tenant bounds exceeded " + key)
    return rows


def preflight(ue, rows, *, stamp=STAMP):
    assets = ue.EditorAssetLibrary
    for name in sorted({s for row in rows for s in row["materials"]}):
        target = MI_ROOT + "/" + name
        if not assets.does_asset_exist(target) or package(assets.load_asset(target)) != target:
            raise RuntimeError("Missing tenant stock " + target)
    for row in rows:
        path = row["path"].split(".", 1)[0]
        for target in (path, path + "_c"):
            if not assets.does_asset_exist(target):
                continue
            mesh = assets.load_asset(target)
            if (
                not isinstance(mesh, ue.StaticMesh)
                or package(mesh) != target
                or not str(assets.get_metadata_tag(mesh, "SourceStamp")).startswith(stamp + "-")
            ):
                raise RuntimeError("Occupied tenant name " + target)


def verify_installed(ue, rows, *, stamp=STAMP, label="MeridianTenants"):
    assets = ue.EditorAssetLibrary
    for row in rows:
        path = row["path"].split(".", 1)[0]
        for collision, target in ((False, path), (True, path + "_c")):
            mesh = assets.load_asset(target)
            if (
                package(mesh) != target
                or str(assets.get_metadata_tag(mesh, "SourceStamp")) != stamp + "-" + row["signature"]
            ):
                raise RuntimeError("Missing or stale tenant " + target)
            settings = mesh.get_editor_property("nanite_settings")
            if bool(settings.get_editor_property("enabled")) == collision:
                raise RuntimeError("Wrong Nanite state " + target)
            if collision:
                continue
            names = [
                package(s.get_editor_property("material_interface"))
                for s in mesh.get_editor_property("static_materials")
            ]
            if sorted(names) != sorted(MI_ROOT + "/" + n for n in row["materials"]):
                raise RuntimeError("Wrong tenant material " + target)
            body = mesh.get_editor_property("body_setup")
            if (
                package(mesh.get_editor_property("complex_collision_mesh")) != path + "_c"
                or not body
                or body.get_editor_property("collision_trace_flag")
                != ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            ):
                raise RuntimeError("Incorrect walkable body " + target)
    family = "occupied shops" if all(r["family"] == "workshop" for r in rows) else "shop and service fronts"
    ue.log(f"[{label}] verified {len(rows)} {family} and collision pairs")


def run_editor(ue):
    rows = validate()
    preflight(ue, rows)
    import_kit(ue, rows, SOURCE, cat.FOLDER, STAMP, "MeridianTenants")
    verify_installed(ue, rows)


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=SOURCE)
        parser.add_argument(
            "--materials", type=Path, help="Available UE stock material paths or names, one per line"
        )
        args = parser.parse_args()
        inventory = (
            {Path(q.strip()).stem for q in args.materials.read_text().splitlines()}
            if args.materials
            else None
        )
        data = validate(args.source, inventory)
        print(
            "MeridianTenants", len(data), "body pairs", sum(q["triangles"] for q in data), "visual triangles"
        )
    else:
        run_editor(unreal)
