"""Preflight and import only the Meridian Night Lane additive assets.

The offline CLI needs the stock Python standard library. Set
MERIDIAN_NIGHT_LANE_SOURCE when staging a separate kit for an editor
commandlet. No city packages, instances or parent assets are changed.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.util
import json
import math
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import MI_ROOT, import_kit, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import MI_ROOT, import_kit, validate_kit

# Read the same pure module as the generator, without importing numerical
# libraries into the Unreal interpreter.
_spec = importlib.util.spec_from_file_location(
    "night_lane_contract", HERE.parent / "sites/city_gen_v2/nightlane/catalogue.py"
)
cat = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cat)
DEFAULT = HERE.parents[1] / "SourceAssets/generated/loc_kit" / cat.KIT
SOURCE = Path(os.environ.get("MERIDIAN_NIGHT_LANE_SOURCE") or DEFAULT)
FOLDER = cat.FOLDER
STAMP = "nightlane-v1"
OWNER = "NightLane41Parent"
PARENT = "/Game/Materials/PBR/M_SpaceGame_Emissive"
CHILDREN = {name: (MI_ROOT + "/" + parent, rgb, power) for name, parent, rgb, power in cat.SOURCES.values()}
ENTRIES = {p["id"]: p for p in (*cat.pieces(), *cat.words())}
GLAZING = {pid: key for key, v in ENTRIES.items() for pid in v["companions"]}
REQUIRED = ENTRIES.keys() | GLAZING.keys()
SOLID = {key for key, v in ENTRIES.items() if v["collision_bounds_min"] is not None}


def originals(records):
    return {CHILDREN[m][0] if m in CHILDREN else MI_ROOT + "/" + m for r in records for m in r["materials"]}


def check_lights(key, lights, spec):
    seen = set()
    for lamp in lights:
        name = lamp["id"]
        if (
            lamp["kind"] != "rect"
            or name in seen
            or name not in cat.PRIORITY
            or lamp["priority"] != cat.PRIORITY[name]
        ):
            raise ValueError(f"Unexpected fixture {key} / {name}")
        seen.add(name)
        for vector in ("aim", "axis", "point", "colour"):
            v = lamp[vector]
            if len(v) != 3 or not all(math.isfinite(x) for x in v):
                raise ValueError(f"Invalid {vector} on {key}")
        a, u = lamp["aim"], lamp["axis"]
        if (
            abs(math.hypot(*a) - 1.0) > 2.0e-6
            or abs(math.hypot(*u) - 1.0) > 2.0e-6
            or abs(sum(x * y for x, y in zip(a, u))) > 2.0e-6
        ):
            raise ValueError(f"Invalid light frame on {key}")
        if not all(
            lo - 0.081 <= x <= hi + 0.081
            for x, lo, hi in zip(lamp["point"], spec["bounds_min"], spec["bounds_max"])
        ):
            raise ValueError(f"Fixture outside {key}")
        if (
            not 0 < lamp["width_m"] < 10
            or not 0 < lamp["height_m"] < 4
            or not 0 < lamp["lumens"] <= 6800
            or not 0 < lamp["reach_m"] <= 7
            or not all(0.0 <= ch <= 1.0 for ch in lamp["colour"])
        ):
            raise ValueError(f"Invalid lamp profile {key}")
    if len(lights) > 3 or (spec["family"] == "workshop" and "task" not in seen):
        raise ValueError(f"Unexpected lighting load on {key}")


def validate(source, inventory=None):
    records = validate_kit(source, cat.MANIFEST, cat.SCHEMA, FOLDER, r"nl41_[a-z0-9_]+", REQUIRED)
    if {r["id"] for r in records} != REQUIRED:
        raise ValueError("Unlisted Night Lane modules in the staged kit")
    src = (source / "inventory.json").read_bytes()
    if sha256(src).hexdigest() != json.loads((source / cat.MANIFEST).read_bytes())[
        "inventory_sha256"
    ] or json.loads(src) != cat.inventory(records):
        raise ValueError("Night Lane layout and mesh inventory differ")
    for r in records:
        key = r["id"]
        spec = ENTRIES[GLAZING.get(key, key)]
        family = "glazing" if key in GLAZING else spec["family"]
        if r["moving"] or r["family"] != family or r["glass"] != (key in GLAZING):
            raise ValueError("Unexpected module " + key)
        bays = len(cat.BAYS.get(key, ()))
        if r.get("bays", 0) != bays or r["materials"].count(cat.PANE) != int(bays > 0):
            raise ValueError("Invalid sealed-room glazing on " + key)
        if bool(r.get("collision_triangles")) != (key in SOLID) or (source / (key + "_c.glb")).exists() != (
            key in SOLID
        ):
            raise ValueError("Incorrect collision state on " + key)
        for coord in ("bounds_min", "bounds_max"):
            bounds = r[coord]
            if len(bounds) != 3 or not all(
                lo - 0.0001 <= x <= hi + 0.0001
                for x, lo, hi in zip(bounds, spec["bounds_min"], spec["bounds_max"])
            ):
                raise ValueError("Module escaped its reservation " + key)
        if r["glass"]:
            if r["lights"]:
                raise ValueError("Unexpected emitter on glazing")
        else:
            check_lights(key, r["lights"], spec)
    local = {m for r in records for m in r["materials"] if m.startswith("MI_NL41_")}
    if local != set(CHILDREN):
        raise ValueError("Kit-specific material roster changed")
    if inventory is not None and (missing := {Path(x).name for x in originals(records)} - set(inventory)):
        raise ValueError("Missing source materials " + str(sorted(missing)))
    return records


def package(asset):
    return str(asset.get_path_name()).split(".", 1)[0] if asset else ""


def rgb(edit, mi):
    c = edit.get_material_instance_vector_parameter_value(mi, "EmissiveColor")
    return c.r, c.g, c.b


def valid(edit, mi, parent, color, power):
    return (
        mi
        and mi.get_editor_property("parent") == parent
        and all(abs(a - b) < 1.0e-5 for a, b in zip(rgb(edit, mi), color))
        and abs(edit.get_material_instance_scalar_parameter_value(mi, "EmissiveStrength") - power) < 1.0e-4
    )


def prepare(ue, records):
    """Check every original and destination before editing kit-owned assets."""
    assets, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    original = {}
    for path in sorted(originals(records)):
        asset = assets.load_asset(path) if assets.does_asset_exist(path) else None
        if not asset or package(asset) != path:
            raise RuntimeError("Missing original material " + path)
        original[path] = asset
    for name in sorted(REQUIRED | {p + "_c" for p in SOLID}):
        path = FOLDER + "/SM_" + name
        if assets.does_asset_exist(path):
            mesh = assets.load_asset(path)
            if (
                not isinstance(mesh, ue.StaticMesh)
                or package(mesh) != path
                or not str(assets.get_metadata_tag(mesh, "SourceStamp")).startswith(STAMP + "-")
            ):
                raise RuntimeError("Refusing to replace unowned mesh " + path)
    work = []
    for name, (source, color, power) in CHILDREN.items():
        parent = original[source]
        if (
            not isinstance(parent, ue.MaterialInstanceConstant)
            or package(parent.get_editor_property("parent")) != PARENT
            or not max(rgb(edit, parent)) > 0.0
        ):
            raise RuntimeError("Unexpected lamp parent " + source)
        path = MI_ROOT + "/" + name
        mi = None
        if assets.does_asset_exist(path):
            mi = assets.load_asset(path)
            if (
                not isinstance(mi, ue.MaterialInstanceConstant)
                or package(mi) != path
                or str(assets.get_metadata_tag(mi, OWNER)) != source
                or mi.get_editor_property("parent") != parent
            ):
                raise RuntimeError("Unexpected owner of kit material " + path)
        work.append((name, parent, color, power, mi))
    saved = 0
    for name, parent, color, power, mi in work:
        if valid(edit, mi, parent, color, power):
            continue
        if mi is None:
            tools = ue.AssetToolsHelpers.get_asset_tools()
            mi = tools.create_asset(
                name, MI_ROOT, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()
            )
            if not mi or package(mi) != MI_ROOT + "/" + name:
                raise RuntimeError("Cannot create " + name)
            edit.set_material_instance_parent(mi, parent)
        edit.set_material_instance_vector_parameter_value(mi, "EmissiveColor", ue.LinearColor(*color, 1.0))
        edit.set_material_instance_scalar_parameter_value(mi, "EmissiveStrength", power)
        edit.update_material_instance(mi)
        if not valid(edit, mi, parent, color, power):
            raise RuntimeError("Could not verify Night Lane child " + name)
        assets.set_metadata_tag(mi, OWNER, package(parent))
        if not assets.save_loaded_asset(mi, only_if_is_dirty=False):
            raise RuntimeError("Could not save local child " + name)
        saved += 1
    ue.log(f"[NightLane] materials verified={len(work)} saved={saved}")


def trim(ue, mk, mesh):
    """The fabric and individual letters cast shadows but never obstruct a player."""
    system = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    if system.get_simple_collision_count(mesh):
        system.remove_collisions(mesh)
    build = system.get_lod_build_settings(mesh, 0)
    build.set_editor_property("distance_field_resolution_scale", 0.0)
    system.set_lod_build_settings(mesh, 0, build)
    mk._configure_nanite_mesh(mesh, fallback_pct=0.85, apply_changes=False)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("position_precision", 3)
    system.set_nanite_settings(mesh, settings, True)


def verify_installed(ue, records):
    assets = ue.EditorAssetLibrary
    system = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    for rec in records:
        path = FOLDER + "/SM_" + rec["id"]
        mesh = assets.load_asset(path)
        if (
            not mesh
            or package(mesh) != path
            or bool(mesh.get_editor_property("nanite_settings").get_editor_property("enabled"))
            == rec["glass"]
            or str(assets.get_metadata_tag(mesh, "SourceStamp")) != STAMP + "-" + rec["signature"]
        ):
            raise RuntimeError("Stale or missing mesh " + path)
        slots = [
            package(s.get_editor_property("material_interface"))
            for s in mesh.get_editor_property("static_materials")
        ]
        if sorted(slots) != sorted(MI_ROOT + "/" + m for m in rec["materials"]):
            raise RuntimeError("Wrong slot assignment at " + path)
        collision = package(mesh.get_editor_property("complex_collision_mesh"))
        if rec["id"] in SOLID:
            body = mesh.get_editor_property("body_setup")
            if (
                collision != path + "_c"
                or not body
                or body.get_editor_property("collision_trace_flag")
                != ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            ):
                raise RuntimeError("Incorrect paired body on " + path)
        elif collision or system.get_simple_collision_count(mesh) > 0:
            raise RuntimeError("Unexpected collision hull on decorative mesh " + path)
    ue.log(f"[NightLane] verified {len(records)} meshes, {len(SOLID)} collision pairs")


def main():
    try:
        import unreal
    except ImportError:
        arg = argparse.ArgumentParser(description=__doc__)
        arg.add_argument("--source", type=Path, default=SOURCE)
        arg.add_argument(
            "--materials", type=Path, help="Optional stock package list, one name or path per line"
        )
        args = arg.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(v.strip()).stem for v in args.materials.read_text().splitlines()}
        records = validate(args.source, inventory)
        print(
            f"Verified {len(records)} modules, {sum(r['triangles'] for r in records)} triangles, "
            f"{len(SOLID)} body pairs, {len(originals(records))} original materials"
        )
    else:
        records = validate(SOURCE)
        prepare(unreal, records)
        import_kit(unreal, records, SOURCE, FOLDER, STAMP, "NightLane", opaque_overlay=trim)
        verify_installed(unreal, records)


if __name__ == "__main__":
    main()
