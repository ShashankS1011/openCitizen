// Snow or sand that the wind has dropped behind a rock (material M_Country_Drift on SM_Country_Drift). The same scans and the same
// colours as the ground round it (country_ground.hlsl), so that only the form tells the two apart.
float3 g = normalize(Geo), across = normalize(AxisY);
float3 along = normalize(AxisX);
float2 m = float2(Unit.x*length(AxisX),Unit.y*length(AxisY)); // metres from the foot of the rock
float3 n = normalize(lerp(Up.rgb,g,saturate(.25+.75*Grown)));
float2 uv = m/lerp(3.8,1.9,Sand)+Lot*7.3;
float3 snowTint = Texture2DSample(TSnowD,TSnowDSampler,uv).rgb/max(Texture2DSampleLevel(TSnowD,TSnowDSampler,float2(.5,.5),14.).rgb,.004);
float3 sandTint = Texture2DSample(TSandD,TSandDSampler,uv).rgb/max(Texture2DSampleLevel(TSandD,TSandDSampler,float2(.5,.5),14.).rgb,.004);
float2 bump = lerp(Texture2DSample(TSnowN,TSnowNSampler,uv).rg,Texture2DSample(TSandN,TSandNSampler,uv).rg,Sand)*2.-1.;
float near = 1.-smoothstep(25.,90.,Dist*.01);
float3 color = lerp(float3(.80,.83,.87)*lerp(1.,clamp(snowTint,.5,1.6),.5*near),Ground.rgb*lerp(1.,clamp(sandTint,.4,1.8),near),Sand);
float wet = saturate(SurfaceWater.x)*Sand;
color *= lerp(1.,.56,wet);
Normal = normalize(n+(along*bump.x+across*bump.y)*lerp(.8,1.,Sand)*near);
Rough = lerp(lerp(.62,.88,Sand),.36,.8*wet);
return max(color,.002);
