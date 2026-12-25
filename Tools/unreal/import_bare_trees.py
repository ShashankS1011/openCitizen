"""Import job `baretrees`: dead standing and fallen trees of the wild kinds: the trunk and boughs of a Megaplant without its twigs, as SM_<name>_dead beside
the living ones. Needs import_country_trees.py's trees (materials and pictures of the bark); makes nothing that is not below /Game/Planet/Wild."""
from pathlib import Path
import sys

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_wild_plants as wild

lib = unreal.EditorAssetLibrary
YES = unreal.GeometryScriptOutcomePins.SUCCESS
KINDS = ("Tree_Norway_Spruce_01_A", "Tree_Norway_Spruce_01_B", "Tree_Norway_Spruce_01_C", "Tree_English_Oak_Forest_01_A", "Tree_English_Oak_Forest_01_B",
         "Tree_Hornbeam_01_A", "Tree_Hornbeam_01_B", "Tree_Hornbeam_01_C")
found = {}
for path in lib.list_assets("/Game/Megaplant_Library", True):
    name = path.split("/")[-1].split(".")[0]
    if name in KINDS and isinstance(lib.load_asset(path), unreal.SkeletalMesh):
        found[name] = path
unreal.log("[bare] found " + ", ".join(sorted(found)))
if not found:
    raise RuntimeError("[bare] none of the trees is in the library")
made = 0
for name, path in sorted(found.items()):
    tree, out, shape = lib.load_asset(path), f"{wild.HOME}/SM_{name}_dead", unreal.DynamicMesh()
    _, result = unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(tree, shape, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    if result != YES or shape.get_triangle_count() < 500:
        raise RuntimeError("[bare] no trunk from " + name)
    if lib.does_asset_exist(out) and not lib.delete_asset(out):
        raise RuntimeError("[bare] cannot replace " + out)
    how = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    how.set_editor_property("enable_collision", False)
    mesh, result = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(shape, out, how)
    if result != YES or not mesh:
        raise RuntimeError("[bare] no mesh for " + name)
    slots = []
    for s in tree.materials:
        path_of = f"{wild.HOME}/Materials/{s.material_interface.get_name()}"
        if not lib.does_asset_exist(path_of):
            raise RuntimeError("[bare] missing " + path_of + ": run the job trees first")
        slots.append(unreal.StaticMaterial(material_interface=lib.load_asset(path_of), material_slot_name=s.material_slot_name))
    mesh.set_editor_property("static_materials", slots)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", True)
    settings.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
    mesh.set_editor_property("nanite_settings", settings)
    if not lib.save_asset(out, only_if_is_dirty=False):
        raise RuntimeError("[bare] cannot save " + out)
    box = mesh.get_bounding_box()
    unreal.log(f"[bare] {name}: {shape.get_triangle_count()} triangles, {(box.max.x - box.min.x) / 100:.1f} x {(box.max.z - box.min.z) / 100:.1f} m, slots {[s.material_slot_name for s in tree.materials]}")
    made += 1
unreal.log(f"[bare] ok, {made} assets saved")
