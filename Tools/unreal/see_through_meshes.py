"""Small models with glass one looks through, drawn without Nanite.

Nanite cannot draw see-through materials and puts the engine's grey default on such a slot: the bike's windscreen
and the dome of Tycho were grey sheets. Both are small, so the whole mesh leaves Nanite and gets plain levels of
detail in its place. Changes the assets that are there; nothing is imported again.
"""
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_content import ASSETS, see_through  # noqa: E402

for path in ("/Game/Vehicles/Bike/SM_bike", "/Game/Places/tycho/SM_tycho"):
    mesh = ASSETS.load_asset(path)
    if mesh is None:
        raise RuntimeError(f"{path} is missing")
    slots = mesh.get_editor_property("static_materials")
    see_through(mesh)
    if mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
        raise RuntimeError(f"{path} still asks for Nanite")
    if len(mesh.get_editor_property("static_materials")) != len(slots):
        raise RuntimeError(f"{path} lost materials to its levels of detail")
    ASSETS.save_asset(path, only_if_is_dirty=False)
    parts = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    unreal.log(f"[see-through] {path}: {mesh.get_num_lods()} levels, vertices {[parts.get_number_verts(mesh, i) for i in range(mesh.get_num_lods())]}")
