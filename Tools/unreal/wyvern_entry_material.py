"""Wyvern hot leading edges for import_wyvern_refit.py --entry-only.

UV0.x runs from -1 (aft of underside), through 0 on the bow to +1 on
the upper wake. UV0.y is signed beam in metres. UV1 makes the noise
follow the *distance* along the edge, even on highly swept shoulders.
No scene colour lookup or screen-space mask is needed.
"""
from __future__ import annotations


ENTRY = r"""
float t = abs(Surface.x);
float beam = abs(Surface.y);
float edge = Rake.x;
float cockpit = Eye.x;
float camera = lerp(1., .023+.48*smoothstep(1.18,2.95,beam), cockpit);
float ash = saturate(Flight.y);
float heat = saturate(Flight.x);
float pulse = Clock*(.46+.47*Flight.z);
float exposed = clamp(1. - .175*Flow.x*sign(Surface.y) - .21*Flow.y*sign(Surface.x),.55,1.46);
float ion = saturate(exposed*heat);
float arc = t*6.7;
float convect = arc-pulse*5.0;
float weave = sin(2.7*edge+convect*1.34)*.38+sin(1.1*edge-convect*1.71)*.22;
float filaments = edge + weave*(.025+t*.17) + Flow.x*t*.79;
float2 p = float2(filaments*2.2,convect*.71+weave*.33+2.7*sign(Surface.x)*t);
float3 textures = float3(0.,0.,0.);
[unroll]
for (int i=0; i<3; ++i)
{
    float2 f = frac(p);
    f *= f*(3.-2.*f);
    float2 s = floor(p);
    float4 h = dot(s,float2(.1031,.13787)) + float4(0.,.1031,.13787,.24097);
    h = frac(h);
    h *= h+33.33;
    h *= h+h;
    h = frac(h);
    float2 a = lerp(h.xz,h.yw,f.x);
    textures[i] = lerp(a.x,a.y,f.y);
    p = p*float2(2.77,1.59) + float2(-12.85+weave*.6,51.07);
}
float turbulence = dot(textures,float3(.53,.31,.16));
float gap = max(fwidth(edge)*10.,fwidth(t)*17.);
float lines = lerp(.5+.5*sin(57.*filaments+textures.z*9.),.5,saturate(gap));
float braided = pow(max(0.,lines),4.)*.78 + .53*textures.z;
float tongue = saturate(turbulence*1.82-.58+t*.33);
float lengthFade = 1.-smoothstep(.07, .26+.68*ion, t*(1.58-.87*tongue));
float streaks = lengthFade*lengthFade*(.18+1.06*tongue*tongue)*(.34+.76*braided);
float soft = exp2(-t*(7.+3.*turbulence));
float hot = exp2(-t*(34.-13.*turbulence));
float shock = (hot*.66+soft*.35+streaks*.46)*(.68+.48*turbulence);
float3 orange = float3(1.,.096,.012);
float3 tail = lerp(orange,float3(.51,.063,.31),smoothstep(.28,.84,t));
float3 edgeLight = lerp(float3(1.,.21,.024),float3(1.,.61,.23),ion);
float3 plasma = tail*(soft*.43+streaks*.84)+edgeLight*shock;
plasma += float3(.58,.84,1.)*hot*hot*ion*(.58+braided);
float3 ceramic = float3(1.,.064+.063*ash,.009)*hot*ash*ash;
float3 radiance = plasma*ion*ion*16100. + ceramic*4290.;
float fade = saturate(Depth01)*saturate(Rake.y)*(1.-smoothstep(.75,1.,t));
return radiance*fade*camera*Flow.z;
"""


def build(folder):
    import unreal
    import build_content as tools

    material, path = tools.material_asset(folder, "M_WyvernEntry")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)

    def triple(name, rgb, line):
        param = tools.expr(material, unreal.MaterialExpressionVectorParameter, -1080, line*145)
        param.set_editor_property("parameter_name", name)
        param.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.))
        return name, param, ""

    def coord(name, index):
        param = tools.expr(material, unreal.MaterialExpressionTextureCoordinate, -1080, -420+index*140)
        param.set_editor_property("coordinate_index", index)
        return name, param, ""

    depth = tools.expr(material, unreal.MaterialExpressionDepthFade, -1080, 465)
    depth.set_editor_property("fade_distance_default", 12.)
    kind = unreal.CustomMaterialOutputType
    node = tools.custom_node(material, ENTRY, kind.CMOT_FLOAT3,
                             [coord("Surface", 0), coord("Rake", 1),
                              ("Clock",tools.expr(material,unreal.MaterialExpressionTime,-1080,-145),""),
                              triple("Flight", (.76,.57,.83),0),
                              triple("Flow", (0.,0.,1.),1),
                              triple("Eye", (0.,0.,0.),2),
                              ("Depth01",depth,"")], -520, 300)
    tools.connect_property(node,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    tools.finish(material,path)
    unreal.log(f"[Wyvern Refit] Saved {path}")
