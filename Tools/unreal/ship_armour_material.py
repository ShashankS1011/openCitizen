"""M_ShipArmour: the paint of the ships built with Tools/blender/ships_v7/armour_kit.py.

The kit writes into the vertex colours what a point has been through: red how far an edge is rubbed, green how much dirt has
settled, blue the tone of this plate among its neighbours. Here that becomes bare metal, dull soot and plates of slightly
different batches, with streaks along the way she flies. The formula is the preview's (paint() in armview.py), the noise comes from
two pictures (Tools/assets/build_ship_wear.py) laid on from three sides in the ship's own space. One instance per paint.
"""
from __future__ import annotations

from pathlib import Path

FOLDER, NAME = "/Game/Art/Ships/V7/Common", "M_ShipArmour"
SOURCE = Path(__file__).resolve().parents[2]/"SourceAssets/generated/ships_v7/wear"
FAR_CM, NEAR_CM = 800., 200.
_made = False

# Far: broad, blotches, streaks. Near: chips, grain, patches. Both stored as value = .25+.5*channel.
PAINT = """float3 raw = saturate(Wear.rgb);
float3 told = lerp(raw / 12.92, pow((raw + .055) / 1.055, 2.4), step(.04045, raw));      // (the mesh builder stores them for a screen)
float rub = told.r, dirt = told.g, shade = told.b;
float3 wide = .25 + .5 * (FarX.rgb * Face.x + FarY.rgb * Face.y + FarZ.rgb * Face.z);
float3 fine = .25 + .5 * (NearX.rgb * Face.x + NearY.rgb * Face.y + NearZ.rgb * Face.z);

float v = 1. + (shade - .5) * Plates;
v *= (.82 + .36 * wide.r) * (.90 + .20 * wide.g) * (1. - .20 * smoothstep(.52, .74, wide.b)) * (1. - Dirt * dirt);

// Rubbed edges: the line breaks up where the noise is low. Metal has no paint to lose, it only turns brighter.
float bare = smoothstep(1.13, 1.27, .75 * pow(rub, 2.6) + .55 * fine.g + .75 * fine.b) * .70;
bare = max(bare, .30 * smoothstep(.655, .685, fine.r));
bare = lerp(bare, .50 * smoothstep(1.35, 1.70, rub + fine.g), Polished) * Worn;

Metallic = saturate(Metal + bare * .75 * (1. - Metal));
Roughness = clamp(Rough - .11 + .16 * wide.g + .10 * smoothstep(.45, .70, wide.b) + .18 * dirt - .16 * bare, .12, 1.);
return lerp(Tint.rgb * v, float3(.230, .225, .220), bare);"""


def build():
    global _made
    import unreal
    import build_content as tools
    path = f"{FOLDER}/{NAME}"
    if _made:
        return unreal.EditorAssetLibrary.load_asset(path)
    if not unreal.EditorAssetLibrary.does_directory_exist(FOLDER):
        unreal.EditorAssetLibrary.make_directory(FOLDER)
    pictures = [tools.import_texture(str(SOURCE/f"{n}.png"), FOLDER, n, "data") for n in ("T_ShipWearFar", "T_ShipWearNear")]
    for picture in pictures:
        # (Three unrelated channels turn to blocks in the usual packing for masks.)
        picture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
        unreal.EditorAssetLibrary.save_loaded_asset(picture)
    material, path = tools.material_asset(FOLDER, NAME)
    kinds, out = unreal.CustomMaterialOutputType, unreal.MaterialProperty
    unreal.MaterialEditingLibrary.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE, True)

    # The ship's own space in cm. What moves by itself (legs, ramp, guns) has its own.
    place = tools.expr(material, unreal.MaterialExpressionLocalPosition, -1900, 0)
    normal = tools.expr(material, unreal.MaterialExpressionVertexNormalWS, -1900, 520)
    turned = tools.expr(material, unreal.MaterialExpressionTransform, -1700, 520)
    turned.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    turned.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    tools.connect(normal, "", turned, "")
    face = tools.custom_node(material, "float3 w = pow(abs(normalize(N)), 8.); return w / (w.x + w.y + w.z);", kinds.CMOT_FLOAT3, [("N", turned, "")], -1450, 520)

    def mask(letters, y):
        node = tools.expr(material, unreal.MaterialExpressionComponentMask, -1650, y)
        for c in "rgba":
            node.set_editor_property(c, c in letters)
        tools.connect(place, "", node, "")
        return node
    x, z = mask("r", -60), mask("b", 60)
    # Seen along X the streaks run down, seen from the side and from above they run fore and aft.
    front = tools.expr(material, unreal.MaterialExpressionAppendVector, -1450, 0)
    tools.connect(z, "", front, "A")
    tools.connect(mask("g", 0), "", front, "B")
    side = tools.expr(material, unreal.MaterialExpressionAppendVector, -1450, 100)
    tools.connect(x, "", side, "A")
    tools.connect(z, "", side, "B")
    flat = mask("rg", 200)
    seen = []
    for i, (title, picture, size) in enumerate((("Far", pictures[0], FAR_CM), ("Near", pictures[1], NEAR_CM))):
        for j, (axis, uv) in enumerate((("X", front), ("Y", side), ("Z", flat))):
            y = -500+(i*3+j)*190
            by = tools.expr(material, unreal.MaterialExpressionDivide, -1200, y)
            by.set_editor_property("const_b", size)
            tools.connect(uv, "", by, "A")
            sample = tools.expr(material, unreal.MaterialExpressionTextureSample, -1000, y)
            sample.set_editor_property("texture", picture)
            sample.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            sample.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            tools.connect(by, "", sample, "UVs")
            seen.append((title+axis, sample, ""))

    def scalar(name, value, y):
        node = tools.expr(material, unreal.MaterialExpressionScalarParameter, -700, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", value)
        return name, node, ""
    tint = tools.expr(material, unreal.MaterialExpressionVectorParameter, -700, -420)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", unreal.LinearColor(.22, .20, .16, 1.))
    wear = tools.expr(material, unreal.MaterialExpressionVertexColor, -700, -220)
    paint = tools.custom_node(material, PAINT, kinds.CMOT_FLOAT3,
                              [("Wear", wear, ""), ("Face", face, ""), ("Tint", tint, ""), *seen, scalar("Rough", .45, 700), scalar("Metal", .3, 780), scalar("Polished", 0., 860),
                               scalar("Worn", 1., 940), scalar("Dirt", .62, 1020), scalar("Plates", .26, 1100)], -300, 0,
                              extra_outputs=(("Metallic", kinds.CMOT_FLOAT1), ("Roughness", kinds.CMOT_FLOAT1)))
    tools.connect_property(paint, "return", out.MP_BASE_COLOR)
    tools.connect_property(paint, "Metallic", out.MP_METALLIC)
    tools.connect_property(paint, "Roughness", out.MP_ROUGHNESS)
    tools.finish(material, path)
    _made = True
    unreal.log(f"[armour] saved {path}")
    return material


if __name__ == "__main__":
    # At the head of a round, so that a fault in the graph is known after a minute.
    import ship_shell_material as shell
    shell.compiled(build())
