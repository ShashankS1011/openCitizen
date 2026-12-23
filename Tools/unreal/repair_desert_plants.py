"""Import job `quiver`: two faults in the older desert plants.

The quiver tree's mask picture says what is leaf (white) and what is bark (black); it was taken for a cut-out, so its trunk was
never drawn. Now nothing is cut, and the picture says where light comes through. The didelta bush was the green of a wet garden:
now dusty and grey-green. Each is done once; a tag on the material remembers it."""
from pathlib import Path
import sys

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_content as content

lib, edit, prop = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
COVER, TAG = "/Game/Planet/Cover/", "DesertRepair"


def through(material, channel, make):
    """Puts something between a channel and what feeds it now."""
    before = edit.get_material_property_input_node(material, channel)
    if not before:
        raise RuntimeError(f"[quiver] nothing feeds {channel} of {material.get_name()}")
    content.connect_property(make(before, edit.get_material_property_input_node_output_name(material, channel)), "", channel)


def once(name, work):
    material = lib.load_asset(COVER + name)
    if not material:
        raise RuntimeError("[quiver] no " + name)
    if lib.get_metadata_tag(material, TAG) != "1":
        work(material)
        edit.recompile_material(material)
        lib.set_metadata_tag(material, TAG, "1")
        if not lib.save_asset(COVER + name, only_if_is_dirty=False):
            raise RuntimeError("[quiver] cannot save " + name)
    unreal.log(f"[quiver] {name}: {material.get_editor_property('blend_mode')}")


def trunk(material):
    leaf = content.texture_sample(material, lib.load_asset(COVER + "T_quiver_tree_02_mask"), "gray", 1500)

    def make(before, pin):
        both = content.expr(material, unreal.MaterialExpressionMultiply, -200, 1450)
        content.connect(before, pin, both, "A")
        content.connect(leaf, "R", both, "B")
        return both

    through(material, prop.MP_SUBSURFACE_COLOR, make)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)


def dusty(material):
    for y, channel in ((1500, prop.MP_BASE_COLOR), (1700, prop.MP_SUBSURFACE_COLOR)):
        through(material, channel, lambda before, pin: content.custom_node(
            material, "float g = dot(Was,float3(.30,.59,.11)); return lerp(Was,g.xxx*float3(1.16,1.10,.82),.68)*1.25;",
            unreal.CustomMaterialOutputType.CMOT_FLOAT3, [("Was", before, pin)], -200, y))


once("M_quiver_tree_02", trunk)
once("M_didelta_spinosa", dusty)
