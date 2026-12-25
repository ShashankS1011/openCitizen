"""Builds /Game/Art/Modular/MeridianWorks/M_MeridianRoof, the flat roofs of Port Meridian (SpaceMeridianStone puts it on)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
FOLDER, NAME = "/Game/Art/Modular/MeridianWorks", "M_MeridianRoof"
MAPS = "/Game/Materials/PBR/Textures/T_PBR_PaintedSteel_"
# The paint of the same steel on upright faces, as in the table of finishes.
WALL = (.150, .128, .118)


def run_editor(ue):
    from build_content import EDIT, connect_property, custom_node, expr, finish, material_asset

    lib, props = ue.EditorAssetLibrary, ue.MaterialProperty
    mat, path = material_asset(FOLDER, NAME)
    mat.set_editor_property("used_with_nanite", True)
    EDIT.set_base_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)

    def scan(tag, kind, y):
        node = expr(mat, ue.MaterialExpressionTextureSample, -900, y)
        texture = lib.load_asset(MAPS + tag)
        if not texture:
            raise RuntimeError("Missing " + MAPS + tag)
        node.set_editor_property("texture", texture)
        node.set_editor_property("sampler_type", kind)
        EDIT.connect_material_expressions(place, "", node, "UVs")
        return node

    local = expr(mat, ue.MaterialExpressionLocalPosition, -1500, 0)
    place = custom_node(mat, "return P.xy/310.;", ue.CustomMaterialOutputType.CMOT_FLOAT2, [("P", local, "")], -1200, 0)
    wall = expr(mat, ue.MaterialExpressionVectorParameter, -900, 700)
    wall.set_editor_property("parameter_name", "PrimaryTint")
    wall.set_editor_property("default_value", ue.LinearColor(*WALL, 1.))
    up = custom_node(mat, "return N.z;", ue.CustomMaterialOutputType.CMOT_FLOAT1,
                     [("N", expr(mat, ue.MaterialExpressionVertexNormalWS, -1500, 300), "")], -1200, 300)
    house = expr(mat, ue.MaterialExpressionScalarParameter, -900, 850)
    house.set_editor_property("parameter_name", "Seed")
    one = ue.CustomMaterialOutputType.CMOT_FLOAT1
    sources = [("P", local, ""), ("Up", up, ""), ("R", house, ""),
               ("Scan", scan("Col", ue.MaterialSamplerType.SAMPLERTYPE_COLOR, 100), "RGB"), ("Wall", wall, "")]
    body = custom_node(mat, (HERE / "meridian_roof.hlsl").read_text(), ue.CustomMaterialOutputType.CMOT_FLOAT3, sources, -400, 0,
                       extra_outputs=(("Gloss", one), ("Shine", one)))
    connect_property(body, "", props.MP_BASE_COLOR)
    connect_property(body, "Gloss", props.MP_ROUGHNESS)
    connect_property(body, "Shine", props.MP_METALLIC)
    finish(mat, path)
    ue.log("[meridian-roof] built " + path)


if __name__ == "__main__":
    import unreal

    run_editor(unreal)
