"""Gives M_SpaceGame_Emissive the parameter "SeatLevel" (one as it stands): SpaceSeatLevel.cpp turns a ship's own lamps down with it at night.

The paints of the ships write EmissiveStrength from a dozen places; this multiplies whatever they have written. tiered_materials.py builds the
same graph afresh. Safe to run twice.
"""
from __future__ import annotations

import unreal

PATH = "/Game/Materials/PBR/M_SpaceGame_Emissive"


def run():
    edit, out = unreal.MaterialEditingLibrary, unreal.MaterialProperty.MP_EMISSIVE_COLOR
    material = unreal.load_asset(PATH)
    if material is None:
        raise RuntimeError(f"missing {PATH}")
    if "SeatLevel" in [str(name) for name in edit.get_scalar_parameter_names(material)]:
        unreal.log("[seat level] is in the material already")
        return
    before, pin = edit.get_material_property_input_node(material, out), str(edit.get_material_property_input_node_output_name(material, out))
    if before is None:
        raise RuntimeError("the light paint has no light")
    level = edit.create_material_expression(material, unreal.MaterialExpressionScalarParameter, 20, 180)
    level.set_editor_property("parameter_name", "SeatLevel")
    level.set_editor_property("default_value", 1.)
    both = edit.create_material_expression(material, unreal.MaterialExpressionMultiply, 200, 60)
    if not (edit.connect_material_expressions(before, pin, both, "A") and edit.connect_material_expressions(level, "", both, "B")
            and edit.connect_material_property(both, "", out)):
        raise RuntimeError("SeatLevel could not be connected")
    edit.recompile_material(material)
    if not unreal.EditorAssetLibrary.save_asset(PATH, only_if_is_dirty=False):
        raise RuntimeError(f"could not save {PATH}")
    unreal.log(f"[seat level] saved {PATH}")


if __name__ == "__main__":
    run()
