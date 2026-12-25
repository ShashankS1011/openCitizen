// Snow or sand that the wind has dropped behind a rock (material M_Country_Drift on SM_Country_Drift). The same scans and the same
// colours as the ground round it (country_ground.hlsl), so that only the form tells the two apart.
float longM = length(AxisX), wideM = length(AxisY), highM = length(AxisZ);
float3 along = longM>.01 ? AxisX/longM : normalize(cross(Up.rgb,abs(Up.x)<.8 ? float3(1.,0.,0.) : float3(0.,1.,0.)));
float3 across = wideM>.01 ? AxisY/wideM : cross(Up.rgb,along);
// The form is a formula (form() in Tools/unreal/build_country_drift.py), so its slope is reckoned here: a mesh made by script has no normals
// of its own, and the whole back came out black. One metre each way, it is drawn out along, across and up.
struct FBack
{
    float At(float2 p)
    {
        float inside = saturate(p.x), rise = saturate((p.x+.12)/.2);
        float crest = rise*rise*(3.-2.*rise)*pow(max(1.-inside,1.e-4),1.15), wide = .5*pow(max(1.-.9*inside,.01),.8);
        float t = (p.y-.045*sin(5.2*inside+.6)*inside)/wide, flank = saturate(abs(t-.10*(1.-saturate(abs(t)))));
        return crest*pow(max(1.-pow(max(flank,1.e-4),1.8),1.e-5),1.2);
    }
};
FBack Back;
float3 g = normalize(cross(along,across)); g *= dot(g,Up.rgb) < 0. ? -1. : 1.;
{
    float2 q = Unit.xy; float d = .012;
    float ax = (Back.At(q+float2(d,0.))-Back.At(q-float2(d,0.)))/(2.*d)*highM/max(longM,.05), ay = (Back.At(q+float2(0.,d))-Back.At(q-float2(0.,d)))/(2.*d)*highM/max(wideM,.05);
    g = normalize(g-along*clamp(ax,-1.4,1.4)-across*clamp(ay,-1.4,1.4));
}
float2 m = float2(Unit.x*(longM>.01 ? longM : 8.),Unit.y*(wideM>.01 ? wideM : 3.)); // metres from the foot of the rock
float3 ground = dot(Ground.rgb,1.)>.02 ? Ground.rgb : lerp(float3(.12,.10,.07),float3(.42,.24,.12),Sand);
float3 n = normalize(lerp(Up.rgb,g,saturate(.25+.75*Grown)));
float2 uv = m/lerp(3.8,1.9,Sand)+Lot*7.3;
float3 snowTint = Texture2DSample(TSnowD,TSnowDSampler,uv).rgb/max(Texture2DSampleLevel(TSnowD,TSnowDSampler,float2(.5,.5),14.).rgb,.004);
float3 sandTint = Texture2DSample(TSandD,TSandDSampler,uv).rgb/max(Texture2DSampleLevel(TSandD,TSandDSampler,float2(.5,.5),14.).rgb,.004);
float2 bump = lerp(Texture2DSample(TSnowN,TSnowNSampler,uv).rg,Texture2DSample(TSandN,TSandNSampler,uv).rg,Sand)*2.-1.;
float near = 1.-smoothstep(25.,90.,Dist*.01);
float3 color = lerp(float3(.80,.83,.87)*lerp(1.,clamp(snowTint,.5,1.6),.5*near),ground*lerp(1.,clamp(sandTint,.4,1.8),near),Sand);
float wet = saturate(SurfaceWater.x)*Sand;
color *= lerp(1.,.56,wet);
Normal = normalize(n+(along*bump.x+across*bump.y)*lerp(.8,1.,Sand)*near);
Rough = lerp(lerp(.62,.88,Sand),.36,.8*wet);
return max(color,.002);
