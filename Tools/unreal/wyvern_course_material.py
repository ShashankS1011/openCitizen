"""Depth-tested Wyvern pace ships and course markers.

UV0 stores linear brightness and opacity per vertex. UV1 stores the
travelling highlight phase and amplitude. There is no scene-colour fetch,
texture, custom depth pass, screen mesh or per-ship texture allocation.
"""
from __future__ import annotations


TRACE = r"""
float intensity = saturate(Emitter.x);
float coverage = saturate(Emitter.y);
float visibility = saturate(State.x);
float nearFade = smoothstep(1400., 3750., DepthCm);
float farFade = 1. - smoothstep(157000., 230000., DepthCm);
float phase = frac(Wave.x - Clock*State.y);
float wave = saturate(Wave.y)*(1.-smoothstep(.0,.3,abs(.5-phase)));
float lum = intensity*intensity;
float3 light = Colour*(.008 + lum*(1.6+.78*wave));
float3 white = float3(.77,.84,1.)*pow(lum,6.)*(.14+.24*wave);
Alpha = saturate(coverage*(.96+.04*wave)*nearFade*farFade*visibility);
return (light+white)*clamp(rcp(max(Eye,.00001)),.01,28000.);
"""


def build(folder):
    import unreal
    import build_content as tools

    material, path = tools.material_asset(folder, "M_WyvernCourse")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    material.set_editor_property("disable_depth_test", False)

    def triple(name, rgb, line):
        param = tools.expr(material, unreal.MaterialExpressionVectorParameter, -1080, line*145)
        param.set_editor_property("parameter_name", name)
        param.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.))
        return name, param, ""

    def coord(name, index):
        param = tools.expr(material, unreal.MaterialExpressionTextureCoordinate, -1080, -420+index*140)
        param.set_editor_property("coordinate_index", index)
        return name, param, ""

    kind = unreal.CustomMaterialOutputType
    node = tools.custom_node(material, TRACE, kind.CMOT_FLOAT3,
                             [coord("Emitter", 0), coord("Wave", 1),
                              ("Clock",tools.expr(material, unreal.MaterialExpressionTime,-1080,-145),""),
                              triple("Colour", (.06,.81,1.),0),
                              triple("State", (1.,.82,0.),1),
                              ("Eye",tools.expr(material,unreal.MaterialExpressionEyeAdaptation,-1080,305),""),
                              ("DepthCm",tools.expr(material,unreal.MaterialExpressionPixelDepth,-1080,448),"")],
                             -520, 300, extra_outputs=(("Alpha", kind.CMOT_FLOAT1),))
    tools.connect_property(node,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    tools.connect_property(node,"Alpha",unreal.MaterialProperty.MP_OPACITY)
    tools.finish(material,path)
    unreal.log(f"[Wyvern Refit] Saved {path}")
