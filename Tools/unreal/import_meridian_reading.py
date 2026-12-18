"""Preflight or import the optional reading-room assets into an independent folder.

Inside the editor set MERIDIAN_READING_SOURCE to select an offline build.
A dry run with --source and --materials validates binaries and all source
materials before upload. Five small child instances share the existing maps.
"""
from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import MI_ROOT, import_kit, validate_kit  # noqa: E402
import shared_pbr_detail as detail  # noqa: E402

DEFAULT = HERE.parents[1]/"SourceAssets/generated/loc_kit/meridian_reading"
SOURCE = Path(os.environ.get("MERIDIAN_READING_SOURCE") or DEFAULT)
FOLDER = "/Game/Art/Modular/MeridianFinishes/Reading"
IDS = ("mr38_fittings", "mr38_crossing", "mr38_launch", "mr38_chairs",
       "mr38_makers", "mr38_returns")

# The canvas scan resolves 82 ends by 86 picks in its full tile. Give
# embroidery a finer pitch than the throws, and the rug a coarser one.
# No edits to master shaders, the five original MIs, their colours or maps.
TILES = {"LinenCream": .126, "VelvetCrimson": .162, "VelvetEmerald": .162,
         "OfficeCarpet": .282, "VelvetNavy": .162}
WEAVES = {"MI_MR38_"+key: ("MI_PBR_"+key, width) for key, width in TILES.items()}
TAG = "MR38WeaveParent"
CHANNELS = ("Col", "Nor", "Disp", "Rough", "AO", "Metal")


def originals(parts):
    return {WEAVES[m][0] if m in WEAVES else m for p in parts for m in p["materials"]}


def validate(directory, inventory=None):
    rows = validate_kit(directory, "meridian_reading_manifest.json", "meridian_reading_v1",
                        FOLDER, "mr38_[a-z]+", set(IDS))
    if tuple(row["id"] for row in rows) != IDS:
        raise ValueError("Expected six reading modules in placement order")
    for row in rows:
        if (row["moving"] or row["glass"] or row.get("collision_triangles")
                or (directory/(row["id"]+"_c.glb")).exists()):
            raise ValueError("Reading must be opaque, static and entirely visual")
    fabric = [m for row in rows for m in row["materials"] if m.startswith("MI_MR38_")]
    if set(fabric) != set(WEAVES) or len(fabric) != 8:
        raise ValueError("Missing, changed or extra reading fabrics")
    if inventory is not None and (missing := originals(rows) - inventory):
        raise ValueError(f"Source materials not present: {sorted(missing)}")
    return rows


def _package(obj):
    return str(obj.get_path_name()).split(".", 1)[0] if obj else ""


def _maps(edit, mi):
    return {k+"Tex": _package(edit.get_material_instance_texture_parameter_value(mi, k+"Tex"))
            for k in CHANNELS}


def _rgb(edit, mi, name):
    colour = edit.get_material_instance_vector_parameter_value(mi, name)
    return colour.r, colour.g, colour.b


def _match(a, b):
    return all(abs(x-y) <= 1.e-5 for x, y in zip(a, b))


def _metric(edit, parent, metres):
    """Solve for the requested physical pitch in the installed triplanar shader."""
    maps = _maps(edit, parent)
    for key in CHANNELS:
        if maps[key+"Tex"] != "/Game/Materials/PBR/Textures/T_PBR_CanvasTarp_"+key:
            raise ValueError("Changed textile source "+_package(parent))
    uv = float(edit.get_material_instance_scalar_parameter_value(parent, "UVScale"))
    if (not math.isfinite(uv) or uv <= .01 or
            edit.get_material_instance_scalar_parameter_value(parent, "UseTriplanar") <= .5):
        raise ValueError("Expected the triplanar canvas scan "+_package(parent))
    size = metres*uv
    xyz, packed, reason = detail.response(_package(parent), maps,
                                          {"PhysicalSizeM": size, "UVScale": uv}, {})
    if packed or reason != "matched":
        raise ValueError("No calibrated canvas response "+_package(parent))
    # Old position-only masters predate ScanResponse. Let that graph
    # keep its original normal and behaviour if it is still installed.
    old = _rgb(edit, parent, "ScanResponse")
    return size, (xyz if old[0] > 0. and old[1] < 0. else old)


def _valid(edit, mi, parent, size, xyz):
    if not mi or mi.get_editor_property("parent") != parent:
        return False
    scalar = edit.get_material_instance_scalar_parameter_value
    inherited = ("UVScale", "UseTriplanar", "NormalStrength", "AlbedoCalibration",
                 "RoughMin", "RoughMax", "RoughBias", "MetallicOverride")
    return (_match((scalar(mi, "PhysicalSizeM"),), (size,)) and
            _match(_rgb(edit, mi, "ScanResponse"), xyz) and
            _match(_rgb(edit, mi, "PrimaryTint"), _rgb(edit, parent, "PrimaryTint")) and
            all(abs(scalar(mi, key)-scalar(parent, key)) <= 1.e-5 for key in inherited) and
            _maps(edit, mi) == _maps(edit, parent))


def prepare(ue, parts):
    """Check all sources and reserve only marked, kit-specific child packages."""
    assets, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    parents = {}
    for name in sorted(originals(parts)):
        path = MI_ROOT+"/"+name
        if not assets.does_asset_exist(path):
            raise RuntimeError("Required material absent: "+path)
        parent = assets.load_asset(path)
        if not parent or _package(parent) != path:
            raise RuntimeError("Invalid material: "+path)
        parents[name] = parent
    work = []
    for name, (base, width) in WEAVES.items():
        parent, path = parents[base], MI_ROOT+"/"+name
        if not isinstance(parent, ue.MaterialInstanceConstant):
            raise RuntimeError("Expected a constant parent: "+base)
        size, xyz = _metric(edit, parent, width)
        mi = None
        if assets.does_asset_exist(path):
            mi = assets.load_asset(path)
            if (not isinstance(mi, ue.MaterialInstanceConstant) or _package(mi) != path or
                    str(assets.get_metadata_tag(mi, TAG)) != _package(parent) or
                    mi.get_editor_property("parent") != parent):
                raise RuntimeError("Refusing to change an unowned asset: "+path)
        work.append((name, parent, size, xyz, mi))
    changed = 0
    for name, parent, size, xyz, mi in work:
        if _valid(edit, mi, parent, size, xyz):
            continue
        if mi is None:
            tools = ue.AssetToolsHelpers.get_asset_tools()
            mi = tools.create_asset(name, MI_ROOT, ue.MaterialInstanceConstant,
                                    ue.MaterialInstanceConstantFactoryNew())
            if not mi or _package(mi) != MI_ROOT+"/"+name:
                raise RuntimeError("Could not create "+name)
            edit.set_material_instance_parent(mi, parent)
        # UE 5.8's MI setters can return false on success. Verify the
        # resulting values, including the original scan and hue, instead.
        edit.set_material_instance_scalar_parameter_value(mi, "PhysicalSizeM", size)
        if not _match(_rgb(edit, mi, "ScanResponse"), xyz):
            edit.set_material_instance_vector_parameter_value(mi, "ScanResponse", ue.LinearColor(*xyz, 1.))
        edit.update_material_instance(mi)
        if not _valid(edit, mi, parent, size, xyz):
            raise RuntimeError("Changed tint, texture or scale: "+name)
        assets.set_metadata_tag(mi, TAG, _package(parent))
        if not assets.save_loaded_asset(mi, only_if_is_dirty=False):
            raise RuntimeError("Cannot save "+name)
        changed += 1
    ue.log(f"[MeridianReading] weave_verified={len(work)} saved={changed}")


def main():
    try:
        import unreal
    except ImportError:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source", type=Path, default=SOURCE)
        cli.add_argument("--materials", type=Path)
        args = cli.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(name.strip()).stem for name in args.materials.read_text().splitlines()}
        parts = validate(args.source, inventory)
        print(f"OK {len(parts)} reading modules, {sum(p['triangles'] for p in parts)} triangles, "
              f"{len(originals(parts))} source materials, {len(WEAVES)} local child instances")
    else:
        parts = validate(SOURCE)
        prepare(unreal, parts)
        import_kit(unreal, parts, SOURCE, FOLDER, "meridian-reading-v2", "MeridianReading")


if __name__ == "__main__":
    main()
