"""Import job `beech`: Epic's scanned European beech (free sample content, /Game/EuropeanBeech in the project it is run in) as wild trees of ours, all of it below
/Game/Planet/Wild: seedlings, saplings, seven of the forest from 8 to 33 m, and one that grew up in the open, as wide as it is high. The game takes every
SM_Tree_*beech* it finds there. Pictures first: Tools/assets/pack_beech.py into SourceAssets/generated/beech."""
from pathlib import Path
import sys

import unreal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_wild_plants as wild

lib, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
FROM, PICTURES = "/Game/EuropeanBeech/Geometry/SimpleWind", HERE.parents[1] / "SourceAssets/generated/beech"
MESHES = ["Field_01"] + [f"Forest_{k:02d}" for k in range(3, 9)] + [f"Sapling_{k:02d}" for k in range(1, 5)] + [f"Seedling_{k:02d}" for k in range(1, 4)]


def need(good, what):
    if not good:
        raise RuntimeError("[beech] " + what)


def picture(name, colour, cut):
    path = f"{wild.HOME}/Textures/{name}"
    task = unreal.AssetImportTask()
    for key, value in dict(filename=str(PICTURES / (name + ".png")), destination_path=wild.HOME + "/Textures", destination_name=name, automated=True, replace_existing=True, save=False).items():
        task.set_editor_property(key, value)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    t = lib.load_asset(path)
    need(isinstance(t, unreal.Texture2D), "no picture " + name)
    t.set_editor_property("srgb", colour)
    t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT if colour else unreal.TextureCompressionSettings.TC_MASKS)
    t.set_editor_property("virtual_texture_streaming", False)
    if cut:  # (else a crown thins out with every smaller picture, until bare boughs stand there)
        t.set_editor_property("do_scale_mips_for_alpha_coverage", True)
        t.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0., 0., 0., .38))
    need(lib.save_asset(path, only_if_is_dirty=False), "cannot save " + path)
    return t


masters = {}


def surface(name, leafy, cut):
    colour, packed = picture(f"T_Beech_{name}_Colour", True, cut), picture(f"T_Beech_{name}_Packed", False, False)
    if (leafy, cut) not in masters:
        plain = f"{wild.HOME}/M_WildBark"
        masters[leafy, cut] = lib.load_asset(plain) if not cut and lib.does_asset_exist(plain) else wild.master(leafy, colour, packed, cut)
    path = f"{wild.HOME}/Materials/MI_European_Beech_{name}"
    mine = lib.load_asset(path) if lib.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        path.rsplit("/", 1)[1], wild.HOME + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mine, masters[leafy, cut])
    edit.set_material_instance_texture_parameter_value(mine, "Colour", colour)
    edit.set_material_instance_texture_parameter_value(mine, "Packed", packed)
    for key, value in wild.KINDS["Beech"].items():
        if key == "Tint":
            edit.set_material_instance_vector_parameter_value(mine, key, unreal.LinearColor(*value))
        else:
            edit.set_material_instance_scalar_parameter_value(mine, key, value)
    edit.update_material_instance(mine)
    need(lib.save_asset(path, only_if_is_dirty=False), "cannot save " + path)
    return mine


wear = {"TwoSided": surface("Leaf", True, True), "Decoration": surface("Lichen", False, True), "Tileable": surface("Bough", False, False)}
trunks = {f"{k:02d}": surface(f"Trunk_{k:02d}", False, False) for k in range(1, 7)}
for name in MESHES:
    theirs, path = lib.load_asset(f"{FROM}/SM_EuropeanBeech_{name}"), f"{wild.HOME}/SM_Tree_European_Beech_{name}"
    need(isinstance(theirs, unreal.StaticMesh), "no mesh " + name)
    if lib.does_asset_exist(path):
        need(lib.delete_asset(path), "cannot replace " + path)
    need(lib.duplicate_asset(theirs.get_path_name().split(".")[0], path), "cannot copy " + name)
    mesh, slots = lib.load_asset(path), []
    for s in theirs.static_materials:
        slot = str(s.material_slot_name)
        mine = trunks[s.material_interface.get_name()[-2:]] if slot == "Trunk" else wear.get(slot, wear["Tileable"])  # (the slot for a far card is empty)
        slots.append(unreal.StaticMaterial(material_interface=mine, material_slot_name=s.material_slot_name))
    mesh.set_editor_property("static_materials", slots)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", True)
    # (Voxels take a card for solid, and three quarters of these are cut away: a far crown would turn into a ball. The leaf area kept, as for all cut leaves.)
    settings.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
    mesh.set_editor_property("nanite_settings", settings)
    need(mesh.get_num_nanite_triangles() > 100, name + " has no Nanite mesh")
    need(lib.save_asset(path, only_if_is_dirty=False), "cannot save " + path)
    box = mesh.get_bounding_box()
    unreal.log(f"[beech] {name}: {mesh.get_num_nanite_triangles()} triangles, {(box.max.x - box.min.x) / 100:.1f} x {(box.max.z - box.min.z) / 100:.1f} m")
bad = {k: v for k, v in wild.strangers().items() if "beech" in k.lower()}
need(not bad, "needs what is not cooked: " + str(bad)[:600])
unreal.log(f"[beech] ok, {len(MESHES)} trees")
