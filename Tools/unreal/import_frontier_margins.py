"""Preflight or import the additive Frontier apron and work lights.

Run as an editor Python commandlet. Set FRONTIER_MARGINS_SOURCE to
read the GLBs from a separate temporary kit. No original material,
texture, host mesh, door or Frontier Works asset is changed.
"""

from __future__ import annotations

import argparse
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

DEFAULT = HERE.parents[1] / "SourceAssets/generated/loc_kit/frontier_margins"
SOURCE = Path(os.environ.get("FRONTIER_MARGINS_SOURCE") or DEFAULT)
FOLDER = "/Game/Art/Modular/FrontierMargins"
STAMP = "frontier-margins-v1"
OWNER = "FrontierMarginsParent"
SOLID = {
    "fm01_" + k for k in "tailings fines sill feed reflector crossbeam porter visor collector basin".split()
}
VISUAL = {"fm01_wheelhouse", "fm01_transfer"}
# 2 m wind-cut snow, a 4 x 16 m pair of compacted tracks and a 2 m
# dark mineral scan. Physical traversal distance is encoded in UV0.
SURFACES = "/Game/Materials/Megascans/Surfaces"
SCANS = {
    "MI_PBR_FM_IceTailings": (SURFACES + "/Vesper/MI_MS_FreshWindsweptSnowUehnaazn", (0.716, 0.779, 0.880)),
    "MI_PBR_FM_CompactedIce": (SURFACES + "/Vesper/MI_MS_SnowRoadUexmcaer", (0.187, 0.221, 0.243)),
    "MI_PBR_FM_SinterFines": (SURFACES + "/Cinder/MI_MS_IcelandicFineLavaSandSmtrcjdp", (4.10, 4.40, 4.91)),
}
LIGHTS = {
    "MI_PBR_FM_Guide": (MI_ROOT + "/MI_Emissive_Amber", 1750.0),
    "MI_PBR_FM_Lens": (MI_ROOT + "/MI_Emissive_ClinicWhite4800K", 2580.0),
}
CHILDREN = {**SCANS, **LIGHTS}


def originals(records):
    return {CHILDREN[m][0] if m in CHILDREN else MI_ROOT + "/" + m for r in records for m in r["materials"]}


def validate(source, inventory=None):
    records = validate_kit(
        source, "frontier_margins_manifest.json", "frontier_margins_v1", FOLDER, "fm01_[a-z]+", SOLID | VISUAL
    )
    for r in records:
        key = r["id"]
        if key not in SOLID | VISUAL or r["moving"] or r["glass"] or not 1 <= len(r["materials"]) <= 10:
            raise ValueError("Unexpected Frontier fitting: " + key)
        if bool(r.get("collision_triangles")) != (key in SOLID) or (source / (key + "_c.glb")).exists() != (
            key in SOLID
        ):
            raise ValueError("Wrong Frontier body: " + key)
    used = {m for r in records for m in r["materials"] if m.startswith("MI_PBR_FM_")}
    if used != set(CHILDREN):
        raise ValueError("Missing or changed local materials")
    if inventory is not None and (missing := {p for p in originals(records) if Path(p).name not in inventory}):
        raise ValueError("Original materials absent: " + str(sorted(missing)))
    return records


def package(asset):
    return str(asset.get_path_name()).split(".", 1)[0] if asset else ""


def maps(edit, mi):
    return {
        k: package(edit.get_material_instance_texture_parameter_value(mi, k))
        for k in ("BaseColorMap", "NormalMap", "ORMMap")
    }


def expected_maps(parent_path):
    folder, file = parent_path.rsplit("/", 1)
    prefix = folder + "/Textures/T_" + file.removeprefix("MI_MS_") + "_"
    return {"BaseColorMap": prefix + "BC", "NormalMap": prefix + "N", "ORMMap": prefix + "ORM"}


def rgb(edit, mi, key):
    v = edit.get_material_instance_vector_parameter_value(mi, key)
    return v.r, v.g, v.b


def same(a, b):
    return all(math.isclose(x, y, abs_tol=1.0e-5) for x, y in zip(a, b))


def valid(edit, mi, name, parent):
    if not mi or mi.get_editor_property("parent") != parent:
        return False
    scalar = edit.get_material_instance_scalar_parameter_value
    if name in SCANS:
        return (
            same(rgb(edit, mi, "Tint"), SCANS[name][1])
            and abs(scalar(mi, "UVScale") - 1.0) < 1.0e-5
            and maps(edit, mi) == expected_maps(SCANS[name][0])
            and all(
                abs(scalar(mi, k) - scalar(parent, k)) < 1.0e-5 for k in ("MetallicScale", "RoughnessScale")
            )
        )
    return abs(scalar(mi, "EmissiveStrength") - LIGHTS[name][1]) < 1.0e-4 and same(
        rgb(edit, mi, "EmissiveColor"), rgb(edit, parent, "EmissiveColor")
    )


def prepare(ue, records):
    """Check ownership and texture provenance before creating any sibling."""
    assets, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    originals_by_path = {}
    for path in sorted(originals(records)):
        src = assets.load_asset(path) if assets.does_asset_exist(path) else None
        if not src or package(src) != path:
            raise RuntimeError("Missing Frontier source " + path)
        originals_by_path[path] = src
    work = []
    for name, (source, value) in CHILDREN.items():
        parent = originals_by_path[source]
        master = (
            "/Game/Materials/Megascans/M_MS_Base"
            if name in SCANS
            else "/Game/Materials/PBR/M_SpaceGame_Emissive"
        )
        if (
            not isinstance(parent, ue.MaterialInstanceConstant)
            or package(parent.get_editor_property("parent")) != master
        ):
            raise RuntimeError("Changed Frontier parent: " + source)
        if name in SCANS:
            if maps(edit, parent) != expected_maps(source):
                raise RuntimeError("Changed Frontier scan maps: " + source)
        elif not max(rgb(edit, parent, "EmissiveColor")) > 0.0:
            raise RuntimeError("Missing Frontier lamp colour: " + source)
        key = MI_ROOT + "/" + name
        mi = None
        if assets.does_asset_exist(key):
            mi = assets.load_asset(key)
            if (
                not isinstance(mi, ue.MaterialInstanceConstant)
                or package(mi) != key
                or str(assets.get_metadata_tag(mi, OWNER)) != source
                or mi.get_editor_property("parent") != parent
            ):
                raise RuntimeError("Refusing to modify an unowned material: " + key)
        work.append((name, parent, value, mi))

    saved = 0
    for name, parent, value, mi in work:
        if valid(edit, mi, name, parent):
            continue
        if mi is None:
            tools = ue.AssetToolsHelpers.get_asset_tools()
            mi = tools.create_asset(
                name, MI_ROOT, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()
            )
            if not mi or package(mi) != MI_ROOT + "/" + name:
                raise RuntimeError("Cannot create " + name)
            edit.set_material_instance_parent(mi, parent)
        # Scalar setters in UE 5.8 may return false on an unchanged value.
        # Verify actual material values and inherited maps before saving.
        if name in SCANS:
            edit.set_material_instance_vector_parameter_value(mi, "Tint", ue.LinearColor(*value, 1.0))
            edit.set_material_instance_scalar_parameter_value(mi, "UVScale", 1.0)
        else:
            edit.set_material_instance_scalar_parameter_value(mi, "EmissiveStrength", value)
        edit.update_material_instance(mi)
        if not valid(edit, mi, name, parent):
            raise RuntimeError("Frontier material verification failed: " + name)
        assets.set_metadata_tag(mi, OWNER, package(parent))
        if not assets.save_loaded_asset(mi, only_if_is_dirty=False):
            raise RuntimeError("Cannot save " + name)
        saved += 1
    ue.log(f"[FrontierMargins] local materials verified={len(work)} saved={saved}")


def verify_installed(ue, records):
    """Catch stale cache hits as well as fresh incomplete imports."""
    for rec in records:
        key = FOLDER + "/SM_" + rec["id"]
        mesh = ue.EditorAssetLibrary.load_asset(key)
        if (
            not mesh
            or package(mesh) != key
            or not mesh.get_editor_property("nanite_settings").get_editor_property("enabled")
        ):
            raise RuntimeError("Missing Nanite mesh " + key)
        actual = sorted(
            package(slot.get_editor_property("material_interface"))
            for slot in mesh.get_editor_property("static_materials")
        )
        if actual != sorted(MI_ROOT + "/" + m for m in rec["materials"]):
            raise RuntimeError("Wrong slot assignment on " + key)
        if rec["id"] in SOLID:
            body = mesh.get_editor_property("body_setup")
            if (
                package(mesh.get_editor_property("complex_collision_mesh")) != key + "_c"
                or not body
                or body.get_editor_property("collision_trace_flag")
                != ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            ):
                raise RuntimeError("Missing walkable collision on " + key)
    ue.log(f"[FrontierMargins] verified {len(records)} Nanite modules, {len(SOLID)} body pairs")


def main():
    try:
        import unreal
    except ImportError:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source", type=Path, default=SOURCE)
        cli.add_argument("--materials", type=Path, help="Optional source package list, one package per line")
        args = cli.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(p.strip()).stem for p in args.materials.read_text().splitlines()}
        records = validate(args.source, inventory)
        print(
            f"Verified {len(records)} modules, {sum(r['triangles'] for r in records)} triangles, "
            f"{len(SOLID)} body pairs, {len(originals(records))} source materials"
        )
    else:
        records = validate(SOURCE)
        prepare(unreal, records)
        import_kit(unreal, records, SOURCE, FOLDER, STAMP, "FrontierMargins")
        verify_installed(unreal, records)


if __name__ == "__main__":
    main()
