"""M_ShipCore: what burns behind the bars of a ship's power plant (wyvern3_machines.py, the paint "Power").
M_ShipDrive: the fire at the end of an engine's throat (build_wyvern3.py, burning, the paint "Burn"): see DRIVE below.

The mesh is one smooth upright cylinder. How far a point of it lies from the middle, as seen from here, tells how much of the bright column
in its heart one looks through: a thin bright line, falling off to a dim glass, with slow clouds that climb in it. The preview draws the
same formula (arm/armview.py). EmissiveStrength is the brightness of the column's heart; SpaceWyvernCores.h sets it in flight.
"""
from __future__ import annotations

FOLDER, NAME = "/Game/Art/Ships/V7/Common", "M_ShipCore"

CORE = """float3 up = normalize(Axis), n = normalize(N);
float3 v = V - up * dot(V, up);
float middle = saturate(dot(n, v / max(length(v), .001)));
float off = 1. - middle * middle;                         // (0 in the middle, 1 at the rim: the square of the distance from the axis)
float z = Place.z;
float climb = .5 + .25 * sin(z * .21 - Time * .62) + .25 * sin(z * .093 - Time * .41 + 1.7);
float wide = lerp(.018, .040, climb);
float column = exp(-off / wide) * lerp(.72, 1., climb);
float glow = .20 * exp(-off * 3.6) * lerp(.80, 1., climb) + .022;
return (lerp(EmissiveColor.rgb, float3(1., 1., 1.), .55) * column + EmissiveColor.rgb * glow) * EmissiveStrength * SeatLevel;"""


# Heat comes with the mesh, 1 in the middle and 0 at the rim. White-hot in the heart, blue round it, nearly out at the wall; and it shivers.
DRIVE = """float h = saturate(Heat);
float angle = dot(Place, float3(0., .043, .051));
float shiver = 1. + .10 * sin(Time * 23. + angle * 5.) * sin(Time * 37. - angle * 3.) + .06 * sin(Time * 71. + angle * 11.);
float heart = pow(h, 3.2), body = pow(h, 1.25);
float3 fire = EmissiveColor.rgb * (.05 + .95 * body) + lerp(EmissiveColor.rgb, float3(1., 1., 1.), .82) * 2.6 * heart;
return fire * shiver * EmissiveStrength * SeatLevel;"""


def build():
    import unreal
    import build_content as tools
    if not unreal.EditorAssetLibrary.does_directory_exist(FOLDER):
        unreal.EditorAssetLibrary.make_directory(FOLDER)
    material, path = tools.material_asset(FOLDER, NAME)
    kinds, out = unreal.CustomMaterialOutputType, unreal.MaterialProperty
    unreal.MaterialEditingLibrary.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE, True)
    axis = tools.expr(material, unreal.MaterialExpressionTransform, -900, 300)
    axis.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
    axis.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    up = tools.expr(material, unreal.MaterialExpressionConstant3Vector, -1100, 300)
    up.set_editor_property("constant", unreal.LinearColor(0., 0., 1., 0.))
    tools.connect(up, "", axis, "")
    colour = tools.expr(material, unreal.MaterialExpressionVectorParameter, -900, 460)
    colour.set_editor_property("parameter_name", "EmissiveColor")
    colour.set_editor_property("default_value", unreal.LinearColor(.62, .82, 1., 1.))
    strength = tools.expr(material, unreal.MaterialExpressionScalarParameter, -900, 640)
    strength.set_editor_property("parameter_name", "EmissiveStrength")
    strength.set_editor_property("default_value", 270.)
    level = tools.expr(material, unreal.MaterialExpressionScalarParameter, -900, 760)     # (SpaceSeatLevel.cpp: less at night)
    level.set_editor_property("parameter_name", "SeatLevel")
    level.set_editor_property("default_value", 1.)
    core = tools.custom_node(material, CORE, kinds.CMOT_FLOAT3,
                             [("N", tools.expr(material, unreal.MaterialExpressionVertexNormalWS, -900, -200), ""), ("V", tools.expr(material, unreal.MaterialExpressionCameraVectorWS, -900, -100), ""),
                              ("Axis", axis, ""), ("Place", tools.expr(material, unreal.MaterialExpressionLocalPosition, -900, 0), ""), ("Time", tools.expr(material, unreal.MaterialExpressionTime, -900, 100), ""),
                              ("EmissiveColor", colour, ""), ("EmissiveStrength", strength, ""), ("SeatLevel", level, "")], -400, 0)
    tools.connect_property(core, "", out.MP_EMISSIVE_COLOR)
    dark = tools.expr(material, unreal.MaterialExpressionConstant3Vector, -400, 300)
    dark.set_editor_property("constant", unreal.LinearColor(.012, .016, .020, 0.))
    tools.connect_property(dark, "", out.MP_BASE_COLOR)
    tools.connect_property(tools.constant(material, .16, 420), "", out.MP_ROUGHNESS)
    tools.finish(material, path)
    unreal.log(f"[core] saved {path}")
    return material



def build_drive():
    import unreal
    import build_content as tools
    if not unreal.EditorAssetLibrary.does_directory_exist(FOLDER):
        unreal.EditorAssetLibrary.make_directory(FOLDER)
    material, path = tools.material_asset(FOLDER, "M_ShipDrive")
    out = unreal.MaterialProperty
    unreal.MaterialEditingLibrary.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_NANITE, True)
    values = []
    for k, (name, usual) in enumerate((("EmissiveStrength", 0.), ("SeatLevel", 1.))):
        node = tools.expr(material, unreal.MaterialExpressionScalarParameter, -900, 500+120*k)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", usual)
        values.append((name, node, ""))
    colour = tools.expr(material, unreal.MaterialExpressionVectorParameter, -900, 320)
    colour.set_editor_property("parameter_name", "EmissiveColor")
    colour.set_editor_property("default_value", unreal.LinearColor(.10, .52, 1., 1.))
    fire = tools.custom_node(material, DRIVE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                             [("Heat", tools.expr(material, unreal.MaterialExpressionVertexColor, -900, -100), "R"), ("Place", tools.expr(material, unreal.MaterialExpressionLocalPosition, -900, 50), ""),
                              ("Time", tools.expr(material, unreal.MaterialExpressionTime, -900, 180), ""), ("EmissiveColor", colour, ""), *values], -400, 0)
    tools.connect_property(fire, "", out.MP_EMISSIVE_COLOR)
    dark = tools.expr(material, unreal.MaterialExpressionConstant3Vector, -400, 300)
    dark.set_editor_property("constant", unreal.LinearColor(.020, .022, .025, 0.))
    tools.connect_property(dark, "", out.MP_BASE_COLOR)
    tools.connect_property(tools.constant(material, .60, 420), "", out.MP_ROUGHNESS)
    tools.finish(material, path)
    unreal.log(f"[drive] saved {path}")
    return material


if __name__ == "__main__":
    # At the head of a round, so that a fault in the graph is known after a minute.
    import ship_shell_material as shell
    shell.compiled(build())
    shell.compiled(build_drive())
