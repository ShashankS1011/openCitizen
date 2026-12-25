"""M_HotAir: the shimmer behind burning engines (import job "hotair"). It adds no light, it only bends the picture behind it.

Carried by the engine's plain cube, its long axis Z down the wake: 5 nozzle radii wide, as long as ASpaceEffects::HotAir says.
"""
from __future__ import annotations

FOLDER, NAME = "/Game/Materials/PBR", "M_HotAir"

# Where the eye's ray comes nearest to the middle of the wake decides how much is bent, the wake's own waves which way.
AIR = r"""
float3 entry = P*.01;
float3 view = -normalize(V);
float3 axisY = cross(AxisZ,AxisX);
float3 d = float3(dot(view,AxisX),dot(view,axisY),dot(view,AxisZ)*Slim);
float3 faces = (.5-sign(d)*entry)/max(abs(d),.00001);
float leaves = min(faces.x,min(faces.y,faces.z));
float s = clamp(-dot(entry.xy,d.xy)/max(dot(d.xy,d.xy),.0001),0.,leaves);
float3 at = entry+d*s;
float t = saturate(at.z+.5);
float r = length(at.xy)/(.13+.30*t);
float much = exp(-r*r*2.2)*saturate(t*9.)*(1.-t)*(1.-t);
float flow = t*5./Slim*1.5-Clock*8.+Seed*40.;
float side = at.x*11.+at.y*14.;
float2 bend = float2(sin(flow*2.1+side)+.6*sin(flow*4.7-side*1.7+1.3), sin(flow*2.9-side*1.2+.7)+.6*sin(flow*5.3+side*1.9));
return float3(bend*much*Much,0.);
"""


def run():
    import unreal
    import build_content as tools

    material, path = tools.material_asset(FOLDER, NAME)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", False)
    ways = [getattr(unreal.RefractionMode, n) for n in dir(unreal.RefractionMode) if n.upper().replace("_", "") == "RM2DOFFSET"]
    material.set_editor_property("refraction_method", ways[0])
    tools.EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)

    def triple(index, rgb, y):
        node = tools.expr(material, unreal.MaterialExpressionPerInstanceCustomData3Vector, -1000, y)
        node.set_editor_property("data_index", index)
        node.set_editor_property("const_default_value", unreal.LinearColor(*rgb, 1.))
        return node

    def number(index, value, y):
        node = tools.expr(material, unreal.MaterialExpressionPerInstanceCustomData, -1000, y)
        node.set_editor_property("data_index", index)
        node.set_editor_property("const_default_value", value)
        return node

    position = tools.expr(material, unreal.MaterialExpressionPreSkinnedPosition, -1300, -300)
    local = tools.expr(material, unreal.MaterialExpressionVertexInterpolator, -1000, -300)
    tools.connect(position, "", local, "VS")
    node = tools.custom_node(material, AIR, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                             [("P", local, ""), ("V", tools.expr(material, unreal.MaterialExpressionCameraVectorWS, -1000, -160), ""),
                              ("AxisX", triple(0, (1., 0., 0.), 0), ""), ("AxisZ", triple(3, (0., 0., 1.), 120), ""),
                              ("Slim", number(6, .2, 240), ""), ("Much", number(7, 0., 360), ""), ("Seed", number(8, 0., 480), ""),
                              ("Clock", tools.expr(material, unreal.MaterialExpressionTime, -1000, 600), "")], -400, 100)
    tools.connect_property(node, "", unreal.MaterialProperty.MP_REFRACTION)
    tools.connect_property(tools.constant(material, 0., 420), "", unreal.MaterialProperty.MP_OPACITY)
    tools.finish(material, path)
    unreal.log(f"[hot air] saved {path}")


if __name__ == "__main__":
    run()
