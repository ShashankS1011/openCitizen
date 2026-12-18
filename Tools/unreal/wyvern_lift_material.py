"""Soft, translucent eddies for Wyvern wing condensation and downwash.

A single lit material covers dust, kicked-up spray and wing vapour. The
lighting volume and scene fog set brightness in shadow, sunlight and storms.
Use import_wyvern_refit.py --lift-only to build this material and the drives.
"""
from __future__ import annotations


# Alpha in the body, quickening shear toward the rim. Only the outer billows
# are ragged. A smooth centreline keeps a banked condensation ribbon continuous.
MASK = r"""
struct FWakeField
{
    float hash2(float2 p)
    {
        float3 q = frac(float3(p.xyx)*float3(.1031,.11369,.13787));
        q += dot(q, q.zxy + 19.19);
        return frac((q.y+q.x)*q.z);
    }
    float sample2(float2 p)
    {
        float2 i=floor(p);
        float2 f=frac(p);
        f=f*f*(3.0-2.0*f);
        float a=lerp(hash2(i), hash2(i+float2(1,0)), f.x);
        float b=lerp(hash2(i+float2(0,1)), hash2(i+1), f.x);
        return lerp(a,b,f.y);
    }
};
FWakeField motion;
float2 st = MapUV * 2.0 - 1.0;
float radiusSq = dot(st,st);
float2 swirl = float2(-st.y, st.x);
float2 p = st*2.55 + swirl*(Time01*(.15+1.6*radiusSq));
p+=float2(Phase*32.71,Phase*15.31 + Time01*1.22);
float n0 = motion.sample2(p);
float n1 = motion.sample2(float2(p.y,-p.x)*2.33 + n0 + Time01*.48);
float n2 = motion.sample2(p*6.18 - n1*.67 - Time01*.37);
float n = n0*.55 + n1*.29 + n2*.16;
float edge = 1.0 - smoothstep(.49,1.0,radiusSq);
float body = (1.0 - radiusSq)*.96 + (n-.54)*lerp(.57,1.86,Flurry);
float alpha = smoothstep(.13,1.04,body)*lerp(.72,1.25,n);
return saturate(Alpha01*edge*alpha*Soft);
"""


def build(folder):
    import unreal
    import build_content as tools

    material, path = tools.material_asset(folder,"M_WyvernMist")
    material.set_editor_property("blend_mode",unreal.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("shading_model",unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    # Default lighting on a fresh translucent material is volumetric
    # non-directional, so the proxy card never acts like a reflective plane.
    material.set_editor_property("two_sided", True)
    tools.EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)

    def input_float(index, default):
        node=tools.expr(material,unreal.MaterialExpressionPerInstanceCustomData,-1050,140*(index-1))
        node.set_editor_property("data_index", index)
        node.set_editor_property("const_default_value", default)
        return node

    tint=tools.expr(material,unreal.MaterialExpressionPerInstanceCustomData3Vector,-1050,-140)
    tint.set_editor_property("data_index",0)
    tint.set_editor_property("const_default_value",unreal.LinearColor(.55,.62,.72,1.))
    fade=tools.expr(material,unreal.MaterialExpressionDepthFade,-1050,840)
    fade.set_editor_property("fade_distance_default",39.)
    opacity=tools.custom_node(material, MASK, unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                              [("MapUV",tools.expr(material,unreal.MaterialExpressionTextureCoordinate,-1050,120),""),
                               ("Alpha01",input_float(3,.25),""),
                               ("Phase",input_float(4,.73),""),
                               ("Time01",input_float(5,.4),""),
                               ("Flurry",input_float(6,.75),""),
                               ("Soft",fade,"")],-480,300)
    props=unreal.MaterialProperty
    tools.connect_property(tint,"",props.MP_BASE_COLOR)
    tools.connect_property(opacity,"",props.MP_OPACITY)
    tools.finish(material,path)
    unreal.log(f"[Wyvern Refit] Saved {path}")

