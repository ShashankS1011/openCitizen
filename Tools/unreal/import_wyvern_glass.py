"""The Wyvern's glass without the two sensor lenses that sat on the old, longer nose.

Reads wyvern_refit/wyvern_glass.glb (build_wyvern_refit.py) over SM_wyvern_v7_glass and keeps the materials it had.
"""
from pathlib import Path

import unreal
import import_modular_kits as imk

PATH = "/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_glass"
GLB = Path(__file__).resolve().parents[2]/"SourceAssets/generated/ships_v7/wyvern_refit/wyvern_glass.glb"


def main():
    old = unreal.EditorAssetLibrary.load_asset(PATH)
    looks = {str(s.get_editor_property("material_slot_name")).lower(): s.get_editor_property("material_interface")
             for s in old.get_editor_property("static_materials")}
    was = old.get_bounding_box()
    width = was.max.y-was.min.y
    slots = [s.lower() for s in imk.read_glb_material_slots(GLB)]
    flat = imk.prepare_multimat_glb(GLB, "wyvern_v7_glass", None)
    mesh = imk._import_glb_static_mesh(flat, PATH.rsplit("/", 1)[0]+"/_StagingGlass", PATH)
    for i, slot in enumerate(mesh.get_editor_property("static_materials")):
        name = str(slot.get_editor_property("material_slot_name")).lower()
        look = looks.get(name) or looks.get(slots[i])
        if not look:
            raise ValueError(f"No material for {name} among {sorted(looks)}")
        mesh.set_material(i, look)
    imk._configure_glass_overlay_mesh(mesh)
    box = mesh.get_bounding_box()
    if box.max.x > 960. or abs(box.max.y-box.min.y-width) > 2.:
        raise ValueError(f"The glass moved or still carries the old lenses: {box}")
    if not unreal.EditorAssetLibrary.save_asset(PATH, only_if_is_dirty=False):
        raise RuntimeError(f"Unable to save {PATH}")
    unreal.log(f"[glass] saved {PATH} {len(slots)} slots, to x {box.max.x:.0f} cm")


main()
