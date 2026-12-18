"""Project the nearest exposed hard surfaces from the precipitation roof survey.
Built independently so no master building materials or Nanite meshes change.
"""

from pathlib import Path
import sys


EXPOSURE_CODE = r"""
// The survey origin only changes on a basis reset. Position and weather
// noise remain fixed to the ground as the 23 by 23 survey scrolls.
// Absolute world cm have 4 cm steps even on the first planet. In that
// space ddx/ddy usually vanish and leave a grid of dark specks. Move the
// split origin into the view first, and take derivatives of translated cm.
float3 originInView = (SurveyOrigin + PrimaryView.PreViewTranslation.High)
                    + (SurveyResidual + PrimaryView.PreViewTranslation.Low);
float3 translated = Parameters.WorldPosition_CamRelative;
float3 RelCm = translated - originInView;
float3 local = .01 * float3(dot(RelCm, GroundEast), dot(RelCm, GroundNorth), dot(RelCm, GroundUp));
// FindBestAxisVectors uses North = East x Up. That is a reflected
// chart, so find the geometric normal in world axes before projecting.
float3 face = cross(ddx(translated),ddy(translated));
float facing = dot(face,GroundUp) * rsqrt(max(dot(face,face),1.e-18));
float2 offset = local.xy - Survey.xy;
float2 index = offset / Survey.z + 11.;
float weight = 0.;
Alpha = 0.;
Gloss = .62;
if (facing < .38 || dot(offset,offset) > 225.) return 0.;

// Compare heights before filtering. A canopy next to a road should
// produce a soft edge of shelter, not an imaginary ramp to the roof.
float2 blend = smoothstep(.14,.86,frac(index));
int2 corner = int2(floor(index));
[unroll] for (int tap = 0; tap < 4; ++tap)
{
    int2 step2 = int2(tap & 1, tap >> 1);
    float2 top = CoverTexture.Load(int3(corner + step2, 0)).rg;
    float2 f = lerp(1.-blend,blend,float2(step2));
    float dz = local.z - top.r;
    weight += top.g * f.x*f.y * smoothstep(-.37,-.064,dz) * (1.-smoothstep(.14,.54,dz));
}
float facingMask = smoothstep(.38,.92,facing);
float falloff = 1.-smoothstep(8.3,14.8,length(offset));
float exposure = facingMask * falloff * weight;
if (exposure < .005) return 0.;

struct FWaterPatches
{
    float Noise(float2 q)
    {
        float2 t = frac(q);
        t = t*t*(3.-2.*t);
        float2 tile = floor(q);
        float4 x = tile.x + float4(0.,1.,0.,1.);
        float4 y = tile.y + float4(0.,0.,1.,1.);
        float4 h = frac((x*.1031+y*.11369)*.73);
        h *= h + 33.33;
        h = frac((h+h)*h);
        return lerp(lerp(h.x,h.y,t.x),lerp(h.z,h.w,t.x),t.y);
    }
};
FWaterPatches rain;
float2 p = local.xy;
float2 across = float2(p.x*.8+p.y*.6,p.y*.8-p.x*.6);
float cavities = .47 * rain.Noise(p*.82) + .31 * rain.Noise(across*2.75+12.9)
               + .15 * rain.Noise(p*7.8) + .07 * rain.Noise(across*49.);
float puddle = smoothstep(.43,.65,cavities+.094*SurfaceWater.x);
float frost = saturate(SurfaceWater.y);
float snow = frost * (.22 + .78*smoothstep(.21,.66,cavities+.12*frost));
float film = SurfaceWater.x * lerp(.265,.71,puddle);
float amount = max(film,snow*.89);
float iceRatio = snow / max(.001, snow+film);
Alpha = saturate(amount*exposure);
Gloss = lerp(lerp(.21,.043,puddle),.812,iceRatio);
return lerp(float3(.028,.042,.057),float3(.77,.831,.884)*(.91+.09*cavities),iceRatio);
"""


def main():
    import unreal
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_precipitation import FOLDER, water_node
    from build_content import ASSETS, expr, material_asset, custom_node, connect_property, finish
    material, path = material_asset(FOLDER, "M_WeatheredSurfaces", fresh=True)
    material.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)

    def vector(name, y, preset=(0.,0.,0.)):
        node = expr(material, unreal.MaterialExpressionVectorParameter, -950, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(*preset, 1.))
        return node

    tex = expr(material, unreal.MaterialExpressionTextureObjectParameter, -810, -166)
    template = ASSETS.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    if not template:
        raise RuntimeError("Missing default decal texture")
    tex.set_editor_property("parameter_name", "CoverTexture")
    tex.set_editor_property("texture", template)
    kind = "SAMPLERTYPE_COLOR" if template.get_editor_property("srgb") else "SAMPLERTYPE_LINEAR_COLOR"
    tex.set_editor_property("sampler_type", getattr(unreal.MaterialSamplerType, kind))
    inputs = [("SurveyOrigin", vector("SurveyOrigin", -625), ""),
              ("SurveyResidual", vector("SurveyResidual", -390), ""),
              ("CoverTexture", tex, ""),
              ("Survey", vector("Survey", 100, (0.,0.,1.48)), ""),
              ("GroundEast", vector("GroundEast", 280), ""),
              ("GroundNorth", vector("GroundNorth", 460), ""),
              ("GroundUp", vector("GroundUp", 640), ""),
              ("SurfaceWater", water_node(material, 810), "")]
    output = unreal.CustomMaterialOutputType
    shader = custom_node(material, EXPOSURE_CODE, output.CMOT_FLOAT3, inputs, -315, -190,
                         extra_outputs=[("Alpha", output.CMOT_FLOAT1), ("Gloss", output.CMOT_FLOAT1)])
    connect_property(shader, "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(shader, "Alpha", unreal.MaterialProperty.MP_OPACITY)
    connect_property(shader, "Gloss", unreal.MaterialProperty.MP_ROUGHNESS)
    finish(material, path)
    unreal.log(f"[Weather] Built surface survey {path}")


if __name__ == "__main__":
    main()
