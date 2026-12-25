"""Whole outcrops (Tools/assets/build_outcrops.py) for /Game/Planet/Rocks. Import job `outcrops`.

They wear the rock scan of the open ground, laid by the same measure as its relief; in the game each takes the ground's own colour
through M_Rock_Country (PlanetActor.cpp, DressRock). They can be climbed: collision is the mesh Nanite falls back to.
"""
from pathlib import Path
import json
import struct
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_content as content
import import_modular_kits as kits

SOURCE = Path(__file__).resolve().parents[2] / "SourceAssets/generated/outcrops"
TARGET = "/Game/Planet/Rocks"
KEEP = {"block_a": 1., "block_b": 1., "block_c": 1., "block_d": 1., "crag_a": .03, "crag_b": .04, "crag_c": .06, "crag_d": .10, "crag_e": .20,
        "crag_f": .03, "crag_g": .04, "crag_h": .06, "crag_i": .10, "crag_j": .20,
        "foot_a": .06, "foot_b": .08, "foot_c": .05}  # share of the triangles kept for walking on


def look():
    """An instance of the scans' shared material, with the pictures of the ground's rock."""
    assets, path = ue.EditorAssetLibrary, TARGET + "/MI_Crag"
    made = assets.load_asset(path) if assets.does_asset_exist(path) else ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_Crag", TARGET, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    edit = ue.MaterialEditingLibrary
    edit.set_material_instance_parent(made, assets.load_asset("/Game/Materials/Megascans/M_MS_Base"))
    for name, tag in (("BaseColorMap", "D"), ("NormalMap", "N"), ("ORMMap", "A")):
        picture = assets.load_asset("/Game/Planet/Ground/T_Rock_" + tag)
        edit.set_material_instance_texture_parameter_value(made, name, picture)
        if not picture or made.get_texture_parameter_value(name) != picture:
            raise RuntimeError("no picture for " + name)
    assets.save_loaded_asset(made, only_if_is_dirty=False)
    return made


def main():
    assets, skin = ue.EditorAssetLibrary, look()
    for name, keep in KEEP.items():
        source = SOURCE / (name + ".glb")
        with source.open("rb") as file:
            file.seek(12)
            head = json.loads(file.read(struct.unpack("<I4s", file.read(8))[0]))
        box, count = head["accessors"][0], head["accessors"][-1]["count"] // 3
        mesh = content.import_mesh(str(source), TARGET + "/_Staging")
        if len(mesh.get_editor_property("static_materials")) != 1:
            raise ValueError(name + " needs one material slot")
        mesh.set_material(0, skin)
        mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        kits._configure_nanite_mesh(mesh, fallback_pct=keep)
        real = mesh.get_bounding_box()
        for axis, k in (("x", 0), ("y", 2), ("z", 1)):
            low, high = 100. * box["min"][k], 100. * box["max"][k]
            if abs(getattr(real.min, axis) - low) > 2. or abs(getattr(real.max, axis) - high) > 2.:
                raise ValueError(f"{name}: {axis} runs from {getattr(real.min, axis):.0f} to {getattr(real.max, axis):.0f}, not {low:.0f} to {high:.0f} cm")
        if not ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).has_vertex_colors(mesh):
            raise ValueError(name + " lost its vertex colours, and with them the turf on its ledges")
        content.move_asset(mesh, TARGET + "/SM_" + name)
        if not assets.save_loaded_asset(mesh, only_if_is_dirty=False):
            raise RuntimeError(name + " was not saved")
        ue.log(f"[outcrops] {name}: {count} triangles, {mesh.get_num_triangles(0)} to walk on")


if __name__ == "__main__":
    main()
