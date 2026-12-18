"""Import baked Arden patches in UE 5.8. Use --dry-run outside the editor."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import uuid


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "Intermediate/ArdenGrassPatches/manifest.json"
TARGET = "/Game/Planet/GrassPatches"
STAMP = "ArdenGrassPatch"
FALLBACK_FRACTION = .05


def validated_records(manifest):
    """Check the entire handoff before creating or replacing editor assets."""
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    if doc["version"] != 1 or doc["plan"]["pitch_m"] != 1.8 or doc["plan"]["tufts"] != 50:
        raise ValueError("Expected 50 tufts per 1.8 m pitch")
    catalog = json.loads((ROOT / "Content/Data/Planets/megascans_catalog.json").read_text(encoding="utf-8"))
    sources = {grass["asset_path"].split(".")[0] for key, biome in catalog["biomes"].items()
               if key.startswith("arden_") for grass in biome["grass"]}
    records = []
    for record in doc["patches"]:
        source = record["source"]
        if source not in sources:
            raise ValueError(f"Unknown or repeated Arden grass source {source}")
        sources.remove(source)
        label = "SM_Patch_" + source.rsplit("/", 1)[-1][3:]
        if record["target"] != f"{TARGET}/{label}" or record["file"] != label + ".glb":
            raise ValueError(f"Unexpected patch mapping for {source}")
        data = (manifest.parent / record["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != record["sha256"]:
            raise ValueError(f"Outdated or incomplete bake for {source}")
        magic, version, size, n, tag = struct.unpack_from("<4sIII4s", data)
        if (magic, version, size, tag) != (b"glTF", 2, len(data), b"JSON"):
            raise ValueError(f"Invalid GLB for {source}")
        gltf = json.loads(data[20:20+n])
        prim = gltf["meshes"][0]["primitives"][0]
        attrs = prim["attributes"]
        count = gltf["accessors"][prim["indices"]]["count"]
        if (len(record["placements"]) != 50 or sum(x["count"] for x in record["sources"]) != 50
                or count != record["triangles"] * 3 or record["bottom_m"] > 0.
                or set(attrs) != {"POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"}
                or any(gltf["accessors"][i]["count"] != record["vertices"] for i in attrs.values())):
            raise ValueError(f"Patch geometry mismatch for {source}")
        records.append(record)
    if not records:
        raise ValueError("Empty patch manifest")
    return records


def material_slot(mesh):
    slots = mesh.get_editor_property("static_materials")
    if len(slots) != 1:
        raise ValueError(f"{mesh.get_name()} needs exactly one material slot")
    return slots[0].get_editor_property("material_interface")


def source_material(ue, record):
    mesh = ue.EditorAssetLibrary.load_asset(record["source"])
    if not isinstance(mesh, ue.StaticMesh) or not mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
        raise ValueError(f"Missing native Nanite grass mesh {record['source']}")
    material = material_slot(mesh)
    base = material.get_base_material() if hasattr(material, "get_base_material") else material
    if not base or base.get_editor_property("blend_mode") != ue.BlendMode.BLEND_OPAQUE:
        raise ValueError(f"Expected opaque source foliage on {record['source']}")
    return material


def configure(ue, mesh, material):
    subsystem = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    material_slot(mesh)
    mesh.set_material(0, material)
    if subsystem.get_simple_collision_count(mesh):
        subsystem.remove_collisions(mesh)
    build = subsystem.get_lod_build_settings(mesh, 0)
    build.set_editor_property("distance_field_resolution_scale", 0.)
    build.set_editor_property("recompute_normals", False)
    # Both spellings occur in Python bindings of bUseFullPrecisionUVs.
    for field in ("use_full_precision_u_vs", "use_full_precision_uvs"):
        if hasattr(build, field):
            build.set_editor_property(field, True)
            break
    subsystem.set_lod_build_settings(mesh, 0, build)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", True)
    settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
    settings.set_editor_property("fallback_percent_triangles", FALLBACK_FRACTION)
    settings.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
    subsystem.set_nanite_settings(mesh, settings, True)


def verify(ue, mesh, material, record):
    subsystem = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    settings = mesh.get_editor_property("nanite_settings")
    build = subsystem.get_lod_build_settings(mesh, 0)
    if (not settings.get_editor_property("enabled")
            or settings.get_editor_property("shape_preservation") != ue.NaniteShapePreservation.PRESERVE_AREA
            or build.get_editor_property("distance_field_resolution_scale") != 0.
            or subsystem.get_simple_collision_count(mesh) != 0
            or material_slot(mesh) != material):
        raise RuntimeError(f"Invalid foliage settings for {record['target']}")
    box = mesh.get_bounding_box()
    size = [getattr(box.max, axis) - getattr(box.min, axis) for axis in "xyz"]
    # GLB Y-up metres become Unreal Z-up centimetres. The horizontal axes may swap.
    x, y, z = (v * 100. for v in record["size_m"])
    expected = sorted((x, z)) + [y]
    actual = sorted(size[:2]) + [size[2]]
    if any(abs(a-b) > 1. for a, b in zip(expected, actual)) or abs(box.min.z - 100. * record["bottom_m"]) > 1.:
        raise ValueError(f"Patch scale or anchor changed for {record['target']}, size {size} base {box.min.z} cm")
    return dict(mesh=record["target"], material=material.get_path_name(), size_cm=size,
                bottom_cm=box.min.z, nanite=True, preserve_area=True, distance_field_scale=0.,
                triangles=record["triangles"], sources=record["sources"])


def import_patch(ue, folder, record, material):
    assets = ue.EditorAssetLibrary
    target = record["target"]
    stamp = f"1:{record['sha256']}:{material.get_path_name()}"
    if assets.does_asset_exist(target):
        old = assets.load_asset(target)
        previous = assets.get_metadata_tag(old, STAMP)
        if previous == stamp:
            return verify(ue, old, material, record)
        if not previous:
            raise RuntimeError(f"Existing unrelated asset at {target}")
        del old

    # Keep the already working patch until its replacement passes validation.
    # The only transient materials cleaned up belong to this one import task.
    staging = f"{TARGET}/_Build_{uuid.uuid4().hex}"
    assets.make_directory(staging)
    task = ue.AssetImportTask()
    task.set_editor_property("filename", str((folder / record["file"]).resolve()))
    task.set_editor_property("destination_path", staging)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    imported = [assets.load_asset(p) for p in task.get_editor_property("imported_object_paths")]
    meshes = [obj for obj in imported if isinstance(obj, ue.StaticMesh)]
    if len(meshes) != 1:
        raise RuntimeError(f"Expected one imported StaticMesh for {target}")
    mesh = meshes[0]
    configure(ue, mesh, material)
    report = verify(ue, mesh, material, record)
    current = mesh.get_path_name().split(".")[0]
    if assets.does_asset_exist(target) and not assets.delete_asset(target):
        raise RuntimeError(f"Could not replace generated mesh {target}")
    if not assets.rename_asset(current, target):
        raise RuntimeError(f"Could not move {current} to {target}")
    assets.set_metadata_tag(mesh, STAMP, stamp)
    if not assets.save_loaded_asset(mesh, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {target}")
    assets.delete_directory(staging)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--manifest", type=Path, default=MANIFEST)
    cli.add_argument("--dry-run", action="store_true")
    args, _ = cli.parse_known_args()
    records = validated_records(args.manifest)
    if args.dry_run:
        for row in records:
            print(f"{row['source']} -> {row['target']} ({row['triangles']} triangles)")
        return
    import unreal as ue

    materials = [source_material(ue, record) for record in records]
    ue.EditorAssetLibrary.make_directory(TARGET)
    reports = []
    for record, material in zip(records, materials):
        result = import_patch(ue, args.manifest.parent, record, material)
        reports.append(result)
        ue.log(f"[ArdenGrass] {json.dumps(result)}")
    path = ROOT / "Saved/arden_grass_patches.json"
    path.write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    ue.log(f"[ArdenGrass] validated {len(reports)} native patches")


if __name__ == "__main__":
    main()
