"""The outer skin of a ship's canopy: a thin tint, and what the sky and the ground throw back.

The coats on the panes proper (MI_Glass_CanopyClear, M_Wyvern2Canopy) are blended by their opacity, and so was every reflection in
them: at five percent there was nothing to see, and the ships looked open. Here the light of the surface is added in full and only
the view through it is dimmed. The game draws fronts alone, so from the seat this skin is not there.
"""
from __future__ import annotations

FOLDER, NAME = "/Game/Art/Ships/V7/Common", "M_ShipShell"
_made = False


def build():
    global _made
    import unreal
    import build_content as tools
    if _made:
        return unreal.EditorAssetLibrary.load_asset(f"{FOLDER}/{NAME}")

    if not unreal.EditorAssetLibrary.does_directory_exist(FOLDER):
        unreal.EditorAssetLibrary.make_directory(FOLDER)
    material, path = tools.material_asset(FOLDER, NAME)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ALPHA_COMPOSITE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    material.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    material.set_editor_property("two_sided", False)

    def scalar(name, value, y):
        node = tools.expr(material, unreal.MaterialExpressionScalarParameter, -720, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", value)
        return node
    tint = tools.expr(material, unreal.MaterialExpressionVectorParameter, -720, -220)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", unreal.LinearColor(.004, .008, .010, 1.))
    slant = tools.expr(material, unreal.MaterialExpressionFresnel, -720, 420)
    slant.set_editor_property("exponent", 4.)
    slant.set_editor_property("base_reflect_fraction", 0.)
    dim = tools.expr(material, unreal.MaterialExpressionLinearInterpolate, -380, 300)
    tools.connect(scalar("Density", .15, 220), "", dim, "A")
    tools.connect(scalar("Edge", .62, 310), "", dim, "B")
    tools.connect(slant, "", dim, "Alpha")
    out = unreal.MaterialProperty
    tools.connect_property(tint, "", out.MP_BASE_COLOR)
    tools.connect_property(scalar("Metallic", 0., -100), "", out.MP_METALLIC)
    # Coated like a camera's lens: under three percent looked at squarely, so bright clouds do not lie as milk over the seats.
    # At a grazing angle it still mirrors in full, whatever this says.
    tools.connect_property(scalar("Specular", .34, -20), "", out.MP_SPECULAR)
    tools.connect_property(scalar("Roughness", .045, 60), "", out.MP_ROUGHNESS)
    tools.connect_property(dim, "", out.MP_OPACITY)
    tools.finish(material, path)
    _made = True
    unreal.log(f"[shell] saved {path}")
    return material


def compiled(material):
    """How many instructions a pixel costs. A material that does not compile has none, and the game would draw the grey default.
    An editor without graphics counts nothing at all: there only the cook can tell ("Failed to compile Material")."""
    import unreal
    count = unreal.MaterialEditingLibrary.get_statistics(material).num_pixel_shader_instructions
    blind = "-nullrhi" in unreal.SystemLibrary.get_command_line().lower()
    unreal.log(f"[shell] {material.get_name()}: {'not counted, no graphics here' if blind else f'{count} instructions'}")
    if count <= 0 and not blind:
        raise RuntimeError(f"{material.get_name()} does not compile")


if __name__ == "__main__":
    # A job of its own at the head of a round: a fault in the graph of the glass is known after a minute, not after an hour of imports.
    import unreal
    import wyvern2_canopy_material as coat
    where = "/Game/Art/Ships/V7/Wyvern/Second"
    compiled(build())
    coat.build(where)
    compiled(unreal.EditorAssetLibrary.load_asset(f"{where}/{coat.NAME}"))
