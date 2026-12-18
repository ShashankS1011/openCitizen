"""Thin transonic and wing-root condensation for the Wyvern.

A single lit, depth-tested draw. UV0 is distance along the flow and across
one curved patch. UV1.x is -1 and +1 for the port and starboard wing and
zero on the pressure cone. UV1.y carries the baked edge and crest profile.
The game supplies airframe-local state only, so sector changes and origin
rebasing never move or reset the pattern.
"""
from __future__ import annotations

CONDENSATION = r"""
float t = saturate(PathUV.x);
float v = PathUV.y;
float wing = abs(LayerUV.x);
float crest = saturate(LayerUV.y);
float angle = v*6.283185307;
float drift = Clock*4.7;
float transverse = sin(angle);
float vertical = cos(angle);
float2 ring = float2((2.9+2.1*t)*transverse+vertical*1.73+Advection.x,
                     t*5.7+1.87*vertical+transverse*.729-drift);
float2 span = float2(v*10.8*LayerUV.x-Advection.x*t,2.17*t-drift*.81);
float2 q = lerp(ring,span,wing);
float2 turbulent = float2(0.,0.);
[unroll] for (int i=0;i<2;++i)
{
    float2 cell = floor(q);
    float2 f = frac(q);
    f = f*f*(3.-2.*f);
    // Four lattice values, interpolated along the streamlines.
    float4 h = dot(cell,float2(.1031,.13787))+float4(0.,.1031,.13787,.24097);
    h = frac(h);
    h *= h+33.33;
    h = frac(h*(h+h));
    float2 a = lerp(h.xz,h.yw,f.x);
    turbulent[i] = lerp(a.x,a.y,f.y);
    q = float2(2.41*q.x+.58*q.y,1.87*q.y-.43*q.x)+float2(37.,-8.17+turbulent[i]);
}
float plume = dot(turbulent,float2(.68,.32));
float eddies = saturate(plume*1.84-.356);
float current = t+.13*(.5-plume);
float start = smoothstep(.0,.23,current);
float end = 1.-smoothstep(.46+.15*State.z,.98,current);
float intensity = start*end*(.18+.81*eddies);
float band = saturate(1.-abs(current-.39-.13*State.z)*6.);
float front = intensity*(.69+band*.31)*(1.+.23*vertical-.31*transverse*Advection.x);
float streak = sin(v*206.+7.51*turbulent.y+3.*t);
streak *= 1.-saturate(fwidth(v)*65.);
float root = smoothstep(.018,.154,current)*(1.-smoothstep(.16,.93,current));
float wisps = root*(.46+.151*streak+.59*eddies)*(.78+LayerUV.x*.31*Advection.x+.14*Advection.y);
float coverage = lerp(front*State.x,wisps*State.y,wing);
float nearFade = smoothstep(80.,434.,DepthCm);
float farFade = 1.-smoothstep(14000.,22800.,DepthCm);
return min(.46,.56*max(.0,coverage)*crest*nearFade*farFade*Soft);
"""


def build(folder):
    import unreal
    import build_content as tools

    material, path = tools.material_asset(folder, "M_WyvernPressure")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    # Non-directional volume lighting shares ambient colour and sunset
    # with the existing condensation trails. The proxy has no highlights.
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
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

    soft = tools.expr(material, unreal.MaterialExpressionDepthFade, -1080, 480)
    soft.set_editor_property("fade_distance_default", 42.)
    node = tools.custom_node(material, CONDENSATION, unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                             [coord("PathUV", 0), coord("LayerUV", 1),
                              ("Clock",tools.expr(material,unreal.MaterialExpressionTime,-1080,-145),""),
                              triple("State", (.825,.53,.21), 0),
                              triple("Advection", (.07,.21,0.), 1),
                              ("DepthCm",tools.expr(material,unreal.MaterialExpressionPixelDepth,-1080,310),""),
                              ("Soft",soft,"")], -520, 300)
    props = unreal.MaterialProperty
    tools.connect_property(triple("Scatter", (.847,.939,.998), 5)[1],"",props.MP_BASE_COLOR)
    tools.connect_property(node,"",props.MP_OPACITY)
    tools.finish(material,path)
    unreal.log(f"[Wyvern Refit] Saved {path}")
