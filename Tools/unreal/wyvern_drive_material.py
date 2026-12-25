"""Build the Wyvern exhaust volume with import_wyvern_refit.py --exhaust-only.

The volume is carried by the engine's plain cube. Evaluate the field in
nozzle coordinates to keep its bright rings inside the machined iris at all
view angles. The visible length and transverse scales come from the ship.
"""
from __future__ import annotations


# Use the camera direction for the current eye. CPU camera coordinates would
# trail the nozzle by a frame during high-speed manoeuvres. One front face
# per ray, so even overlapping jets do not draw their back shell twice.
EXHAUST = r"""
float3 entry = P * float3(.04, .04, .01);
float3 view = -normalize(V);
float3 axisY = cross(AxisZ,AxisX);
float3 d = float3(dot(view,AxisX), dot(view,axisY)*Shape.x, dot(view,AxisZ)*Shape.y);
float3 faceDist = (float3(2.,2.,.5) - sign(d)*entry) / max(abs(d),.000001);
float travel = min(min(faceDist.x,faceDist.y),min(faceDist.z, Depth01*Shape.z));
// Clip to the widest part of the shear layer before integration. Oblique
// rays would otherwise oversample vacuum and miss the luminous annulus.
float a = max(dot(d.xy,d.xy),.000001);
float b = dot(d.xy,entry.xy);
// Sleeve=0 preserves the common lift and auxiliary engine profile. Only
// the player's two main drives acquire an upstream, luminous throat.
// Level is what the eye gets, Thrust what she burns (0: an older game sends none). The shape goes by the second, or it changed at dusk.
float burns = Thrust > 0. ? Thrust : Level;
float mainFlow = saturate(Sleeve*16.);
float vacuum = saturate(1.018-Air*5.95);
vacuum = mainFlow*vacuum*vacuum*(3.-2.*vacuum);
float confined = mainFlow-vacuum;
float c = dot(entry.xy,entry.xy)-1.8-1.38*vacuum;
float hit = b*b-a*c;
if (hit <= .0) return float3(0.,0.,0.);
float root = sqrt(hit);
float start = max(.0,(-b-root)/a);
float chord = min(travel,(-b+root)/a)-start;
if (chord < .002) return float3(0.,0.,0.);

float angle = Seed*6.2831853;
float drift = Clock*3.75 + angle;
float flicker = .952+.038*cos(drift*4.6)+.025*cos(drift*8.4);
float coherence = lerp(.18+.82*Air,1.11-.91*vacuum,mainFlow)*(.5+.5*burns);
float spread = lerp(.34*(1.-Air),.055+1.05*vacuum,mainFlow);
float exitScale = 1./max(1.-Sleeve,.05);
float stepSize = chord / 16.;
float3 ray = entry + d*(start+stepSize*.5);
float4 sum = float4(0.,0.,0.,0.);
[unroll]
for (int k = 0; k < 16; ++k)
{
    float offset = ray.z+.5-Sleeve;
    float t = saturate(offset*exitScale);
    float z = offset/Shape.y;
    float2 q = ray.xy;
    float wave = cos(z*2.7-drift);
    float shear = sin(z*4.6-drift*1.66+1.7);
    float randomEdge = sin(q.x*21.+q.y*15. + drift*1.7+z*3.) * sin(q.y*17.-q.x*11.+z*5.1-drift);
    q += float2(wave+.44*shear,shear-.21*wave) * t*(.028+.038*t);
    float r = length(q);
    // (Streaks along the flow in the main drives. Patches looked like clouds in the nozzle by day.)
    float way = atan2(q.y,q.x);
    float streak = sin(way*13.+z*.9-drift*.7)*sin(way*22.-z*1.4+drift*1.1)*saturate(r*2.2);
    randomEdge = lerp(randomEdge,streak,.85*mainFlow);
    float local = r + (.024+.058*t)*(wave*.43+shear*.35+randomEdge*(1.-.5*mainFlow));
    float end = (1.-t)*(1.-t);
    float front = saturate(z*3.1);
    float cell = cos((z+.14)*3.38/(1.+.185*Burn) + (2.28+.56*confined)*local + .21*wave);
    float contract = coherence * (.19-.12*t)*cell;
    float width = .776-.36*t + spread*t + contract + .052*t*shear;
    float u = local/max(width,.1);
    float base = saturate(1.-u*u);
    float core = saturate(1.-5.4*u*u);
    float strength = .824 - (.471+.142*confined)*coherence*cell;
    float halo = saturate(1.-r*r*(.573-.248*vacuum));
    float cooling = saturate(1.74-z);
    float beforeLip = saturate(-z*.64);
    float throat = mainFlow*saturate(1.-z*1.9)*saturate((1.-beforeLip)*3.04);
    float radius = .768-.194*front+.097*beforeLip+.52*t*vacuum;
    float ringDistance = (local-radius)*(3.8+1.9*mainFlow);
    float ring = saturate(1.-ringDistance*ringDistance);
    float h = (q.x*q.x-q.y*q.y)/max(r*r,.001);
    float g = 2.*h*h-1.;
    float petalsOn = 1.-(.49-.15*mainFlow)*(2.*g*g-1.);
    // Before the lip nothing burns outside it: from above, fire lay on the upper petals.
    float lip = 1.-saturate(-z*4.)*saturate((local-.80)*10.);
    float blue = end*front;
    sum.x += blue*strength*strength*core*core*(1.-(.61-.41*mainFlow)*cooling)*(1.+.44*vacuum) + throat*core*.28;
    sum.y += lip*(blue+.5*throat)*strength*base*base*(.94+randomEdge*.146+vacuum*(.10*petalsOn-.10));
    sum.z += lip*end*(.06+.94*front)*halo*halo*(.85+.37*shear+.14*randomEdge);
    sum.w += lip*petalsOn*ring*ring*ring*end*((.053+.947*cooling)*(.321-.14*beforeLip)+.217*throat+.56*vacuum*t);
    ray += d*stepSize;
}
sum *= stepSize;
float3 hot = float3(.32+.28*Burn+.16*mainFlow,.86+.12*confined+.19*vacuum,1.)*sum.x;
float3 body = float3(.013+.030*vacuum,.25-.030*vacuum,.72)*sum.y;
// (A thin blue breath: at a fifth of the violet it was, or that is the first thing one sees at night.)
float3 edge = float3(.012+.03*vacuum,.030,.075)*sum.z*(.25-.095*mainFlow);
float3 petals = float3(.063+.10*vacuum+.081*Coil,.59-.08*vacuum,.95)*sum.w*1.18;
// (In space, idling, she was a dark navy hole where the old cone had glowed: more light for a small fire there, and no less green.)
float3 light = (hot+body+edge+petals)*(.5+.5*burns+.8*vacuum*(1.-burns)*(1.-burns))*(1.+.25*mainFlow);
// Each ship her own fire: 1 the Shrike's, bluer; 2 the Kestrel's, paler.
light *= Tone > 1.5 ? float3(1.6,1.10,.98) : Tone > .5 ? float3(.62,.80,1.10) : float3(1.,1.,1.);
light = lerp(light, light.bgr*float3(1.,.51,.34), Amber);
return min(float3(2.9,3.2,4.),light)*Level*flicker*13800.;
"""


def build(folder):
    import unreal
    import build_content as tools

    material, path = tools.material_asset(folder, "M_WyvernExhaust")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", False)
    tools.EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)

    def triple(index, rgb):
        node = tools.expr(material, unreal.MaterialExpressionPerInstanceCustomData3Vector, -1080, index*70)
        node.set_editor_property("data_index", index)
        node.set_editor_property("const_default_value", unreal.LinearColor(*rgb, 1.))
        return node

    def number(index, val):
        node = tools.expr(material, unreal.MaterialExpressionPerInstanceCustomData, -1080, 620+(index-9)*148)
        node.set_editor_property("data_index", index)
        node.set_editor_property("const_default_value", val)
        return node

    position = tools.expr(material, unreal.MaterialExpressionPreSkinnedPosition, -1350, -310)
    local = tools.expr(material, unreal.MaterialExpressionVertexInterpolator, -1080, -310)
    tools.connect(position, "", local, "VS")
    fade = tools.expr(material, unreal.MaterialExpressionDepthFade, -1080, 1400)
    fade.set_editor_property("fade_distance_default", 2100.)
    node = tools.custom_node(material, EXHAUST, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                             [("P",local,""),
                              ("V",tools.expr(material,unreal.MaterialExpressionCameraVectorWS,-1080,-158),""),
                              ("AxisX",triple(0, (1.,0.,0.)),""),
                              ("AxisZ",triple(3, (0.,0.,1.)),""),
                              ("Shape",triple(6, (1.,.14,32.)),""),
                              ("Level",number(9,.76),""),
                              ("Burn",number(10,0.),""),
                              ("Air",number(11,1.),""),
                              ("Seed",number(12,.7),""),
                              ("Amber",number(13,0.),""),
                              ("Sleeve",number(14,0.),""),
                              ("Coil",number(15,0.),""),
                              ("Thrust",number(16,0.),""),
                              ("Tone",number(17,0.),""),
                              ("Clock",tools.expr(material,unreal.MaterialExpressionTime,-1080,1650),""),
                              ("Depth01",fade,"")], -510, 300)
    tools.connect_property(node,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    tools.finish(material,path)
    unreal.log(f"[Wyvern Refit] Saved {path}")
