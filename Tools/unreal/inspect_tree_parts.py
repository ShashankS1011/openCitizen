"""Import job `treeparts`: reads the engine's own sample trees (Procedural Vegetation Editor) and writes down what
import_country_trees.py needs: the size and lie of every twig, how the finished trees place them, and their materials.
Changes nothing. Results in Saved/treeparts."""
import json
import sys
from pathlib import Path

import unreal

HOMES = ("/Game/Megaplant_Library", "/ProceduralVegetationEditor/SampleAssets/StarterContent")
OUT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())) / "treeparts"
OUT.mkdir(parents=True, exist_ok=True)
lib = unreal.EditorAssetLibrary
report = {"meshes": {}, "materials": {}, "trees": []}
seen = set()


def material(m):
    if not m or m.get_path_name() in seen:
        return
    seen.add(m.get_path_name())
    edit = unreal.MaterialEditingLibrary
    row = {"class": m.get_class().get_name()}
    if isinstance(m, unreal.MaterialInstanceConstant):
        parent = m.get_editor_property("parent")
        row["parent"] = parent.get_path_name() if parent else ""
        row["scalars"] = {str(n): edit.get_material_instance_scalar_parameter_value(m, n) for n in edit.get_scalar_parameter_names(m)}
        row["vectors"] = {str(n): str(edit.get_material_instance_vector_parameter_value(m, n)) for n in edit.get_vector_parameter_names(m)}
        row["switches"] = {str(n): edit.get_material_instance_static_switch_parameter_value(m, n) for n in edit.get_static_switch_parameter_names(m)}
        row["textures"] = {}
        for n in edit.get_texture_parameter_names(m):
            t = edit.get_material_instance_texture_parameter_value(m, n)
            row["textures"][str(n)] = t.get_path_name() if t else ""
        material(parent)
    else:
        for name in ("blend_mode", "shading_model", "two_sided", "used_with_nanite", "used_with_voxels", "used_with_instanced_static_meshes"):
            try:
                row[name] = str(m.get_editor_property(name))
            except Exception as why:
                row[name] = "? " + str(why)[:60]
    report["materials"][m.get_path_name()] = row


for path in [p for home in HOMES for p in sorted(lib.list_assets(home, True))]:
    name = path.split("/")[-1].split(".")[0]
    if "--pictures" in sys.argv and not (name.startswith("T_") and any(w in name for w in ("Heather", "Bilberry", "Fern", "Verbena"))):
        continue  # (a minute instead of twelve)
    if name.startswith(("SKM_", "SK_", "PVE_Sample", "PVE_Preset")) or name.endswith(("_Skeleton", "_Data")):
        continue
    asset = lib.load_asset(path)
    if isinstance(asset, unreal.StaticMesh):
        box = asset.get_bounding_box()
        slots = [str(s.material_interface.get_path_name()) if s.material_interface else "" for s in asset.static_materials]
        report["meshes"][path] = {"min": [box.min.x, box.min.y, box.min.z], "max": [box.max.x, box.max.y, box.max.z],
                                  "tris": asset.get_num_triangles(0), "slots": slots,
                                  "nanite": asset.get_editor_property("nanite_settings").export_text()[:900]}
        for s in asset.static_materials:
            material(s.material_interface)
    elif isinstance(asset, unreal.SkeletalMesh):
        text = asset.get_editor_property("nanite_settings").export_text()
        (OUT / (asset.get_name() + ".txt")).write_text(text)
        report["trees"].append({"path": path, "chars": len(text), "bounds": str(asset.get_bounds()),
                                "slots": [s.material_interface.get_path_name() if s.material_interface else "" for s in asset.materials]})
        for s in asset.materials:
            material(s.material_interface)
    elif isinstance(asset, unreal.Texture2D):
        report.setdefault("textures", {})[path] = [asset.blueprint_get_size_x(), asset.blueprint_get_size_y(), str(asset.get_editor_property("srgb")), str(asset.get_editor_property("compression_settings"))]
        if ("_CA" in name or "_NT" in name) and not (OUT / (asset.get_name() + ".png")).exists():
            task = unreal.AssetExportTask()
            task.object, task.filename = asset, str(OUT / (asset.get_name() + ".png"))
            task.automated, task.replace_identical, task.prompt = True, True, False
            unreal.Exporter.run_asset_export_task(task)
report["static_builder"] = hasattr(unreal, "NaniteAssemblyStaticMeshBuilder")
report["foliage"] = unreal.SystemLibrary.get_console_variable_int_value("r.Nanite.Foliage")
(OUT / ("pictures.json" if "--pictures" in sys.argv else "report.json")).write_text(json.dumps(report, indent=1))
unreal.log(f"[treeparts] {len(report['meshes'])} meshes, {len(report['trees'])} trees, {len(report['materials'])} materials")
