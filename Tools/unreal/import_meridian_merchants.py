"""Import the optional individual Meridian merchant fixtures.

Run as an Unreal editor commandlet after Night Lane. Ordinary Python
performs a read-only source check. MERIDIAN_MERCHANTS_SOURCE may point at
the standalone accessory directory. The NL41 originals stay unmodified.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import os
import sys


HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import MI_ROOT, import_kit, validate_kit
    from .meridian_steam import install, package
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import MI_ROOT, import_kit, validate_kit
    from meridian_steam import install, package

_spec = importlib.util.spec_from_file_location(
    "merchant_contract", HERE.parent / "sites/city_gen_v2/merchants47/catalogue.py"
)
cat = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cat)
BASE = HERE.parents[1] / "SourceAssets/generated/loc_kit"
SOURCE = Path(os.environ.get("MERIDIAN_MERCHANTS_SOURCE") or BASE / cat.KIT)
HOSTS = Path(os.environ.get("MERIDIAN_MERCHANTS_HOSTS") or BASE / "meridian_night_lane")
STAMP = "mk47-v1"
EXPECTED = {cat.key(k): (host, family) for k, host, family in cat.entries()}
VAPOR = cat.key(cat.VAPOR)


def validate(source=SOURCE, hosts=HOSTS, inventory=None):
    inventory = None if inventory is None else set(inventory) | {cat.STEAM_MI}
    parts = validate_kit(
        source, cat.MANIFEST, cat.SCHEMA, cat.FOLDER, r"mk47_[a-z_]+", EXPECTED.keys(), inventory
    )
    if [r["id"] for r in parts] != list(EXPECTED):
        raise ValueError("Unexpected merchant records or ordering")
    edition = json.loads((source / cat.MANIFEST).read_bytes())
    bindings = {
        k: sha256((hosts / (k + ".glb")).read_bytes()).hexdigest()
        for k in sorted({host for host, family in EXPECTED.values()})
    }
    if edition["hosts"] != bindings:
        raise ValueError("Stale attachment surface")
    for row in parts:
        key = row["id"]
        if (row["host"], row["family"]) != EXPECTED[key] or row["path"] != f"{cat.FOLDER}/SM_{key}.SM_{key}":
            raise ValueError("Unexpected placement metadata for " + key)
        if row["glass"] or row["collision_triangles"] or row["moving"] or row["lights"]:
            raise ValueError("Unexpected proxy on " + key)
        if (key == VAPOR) != (cat.STEAM_MI in row["materials"]):
            raise ValueError("Steam assigned to wrong surface")
        if key == VAPOR and (row["materials"] != [cat.STEAM_MI] or row["triangles"] != 48):
            raise ValueError("Unexpected steam mesh")
    return parts


def configure(ue, mk, mesh):
    """Opaque fixtures use Nanite. The translucent plume needs ordinary raster."""
    if mesh.get_name() == "SM_" + VAPOR:
        mk._configure_glass_overlay_mesh(mesh)
        return
    system = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    if system.get_simple_collision_count(mesh):
        system.remove_collisions(mesh)
    build = system.get_lod_build_settings(mesh, 0)
    build.set_editor_property("distance_field_resolution_scale", 0.0)
    system.set_lod_build_settings(mesh, 0, build)
    mk._configure_nanite_mesh(mesh, fallback_pct=0.85, apply_changes=False)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("position_precision", 5)
    system.set_nanite_settings(mesh, settings, True)


def verify(ue, parts):
    system = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    assets = ue.EditorAssetLibrary
    for row in parts:
        k = row["id"]
        target = cat.FOLDER + "/SM_" + k
        mesh = assets.load_asset(target)
        if (
            not mesh
            or package(mesh) != target
            or str(assets.get_metadata_tag(mesh, "SourceStamp")) != STAMP + "-" + row["signature"]
        ):
            raise RuntimeError("Missing or stale placement " + target)
        settings = mesh.get_editor_property("nanite_settings")
        if bool(settings.get_editor_property("enabled")) != (k != VAPOR) or (
            k != VAPOR and settings.get_editor_property("position_precision") != 5
        ):
            raise RuntimeError("Unexpected Nanite policy " + target)
        if (
            system.get_simple_collision_count(mesh) > 0
            or mesh.get_editor_property("complex_collision_mesh")
            or system.get_lod_build_settings(mesh, 0).get_editor_property("distance_field_resolution_scale")
            != 0.0
        ):
            raise RuntimeError("Unwanted proxy on " + target)
        materials = [
            package(slot.get_editor_property("material_interface"))
            for slot in mesh.get_editor_property("static_materials")
        ]
        if sorted(materials) != sorted(MI_ROOT + "/" + n for n in row["materials"]):
            raise RuntimeError("Wrong material on " + target)
    ue.log(
        f"[MeridianMerchants] verified {len(parts)} attachments, {len(parts) - 1} opaque and one vapor mesh"
    )


def run_editor(ue):
    parts = validate()
    needed = {MI_ROOT + "/" + m for p in parts for m in p["materials"] if m != cat.STEAM_MI}
    needed.update("/Game/Art/Modular/NightLane/SM_" + r["host"] for r in parts)
    if missing := sorted(path for path in needed if not ue.EditorAssetLibrary.does_asset_exist(path)):
        raise RuntimeError("Missing Night Lane dependencies " + str(missing))
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    install(ue, cat.FOLDER, MI_ROOT + "/" + cat.STEAM_MI)
    import_kit(ue, parts, SOURCE, cat.FOLDER, STAMP, "MeridianMerchants", opaque_overlay=configure)
    verify(ue, parts)


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source", type=Path, default=SOURCE)
        cli.add_argument("--hosts", type=Path, default=HOSTS)
        cli.add_argument(
            "--materials", type=Path, help="Stock UE material names or package paths, one per line"
        )
        args = cli.parse_args()
        inventory = (
            None
            if not args.materials
            else {Path(m.strip()).stem for m in args.materials.read_text().splitlines()}
        )
        rows = validate(args.source, args.hosts, inventory)
        print("MeridianMerchants", len(rows), "attachments", sum(r["triangles"] for r in rows), "triangles")
    else:
        run_editor(unreal)
