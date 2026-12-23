// Decorative basins are part of the solid Nanite retaining wall. Resolve
// the shallow tile bed analytically, then let Unreal shade the wet surface.
// Key repeats every four metres. Use integral frequencies so that adjacent
// faces with different whole-tile origins meet without a travelling seam.
float2 q = Key + float2(Variant, .37*Variant);
float tick = Seconds * (1./256.);
float rain = saturate(SurfaceWater.w);
float rangeM = max(0.,DepthCm)*.01;
float footprint = max(.0008, .00085 * rangeM);
#if PIXELSHADER
footprint = max(footprint,4.*max(length(ddx(Key)),length(ddy(Key))));
#endif
float grain = 1.-smoothstep(.008,.063,footprint);
float broad = 1.-smoothstep(.07,.49,footprint);
float2 tau = float2(6.2831853,6.2831853);
float2 p = tau * frac(float2(dot(q,float2(3.,5.)),dot(q,float2(-7.,4.))) + tick*float2(257.,-347.));
float2 a = sin(p);
float2 b = sin(tau * frac(float2(dot(q,float2(11.,-9.)),dot(q,float2(5.,17.))) +
                          tick*float2(-427.,523.) + a*.095));
float2 slope = (a.x*float2(.0065,.0108) + a.y*float2(-.0095,.0054))*broad;
slope += (b.x*float2(.0102,-.0084) + b.y*float2(.0029,.0097))*grain;
slope *= .78+rain*.68;

// Stagger individual impacts. Each wave decays inside its own cell
// before the sampling position can cross a boundary.
float2 splash = q*9.;
float2 id = floor(frac(floor(splash)/9.)*9.+.5);
float3 hash = frac((id.xyx + float3(13.3,11.7,4.2))*float3(.1617,.1331,.1873));
hash += dot(hash,hash.yzx + 17.71);
float3 rnd = frac((hash.xxy+hash.yzz)*hash.zyx);
float2 v = frac(splash)-(.36+.28*rnd.xy);
float r = length(v);
float age = frac(tick*(330.+floor(115.*rnd.y))+rnd.z);
float ridge = (r-.33*age)*36.;
float amplitude = exp2(-ridge*ridge*.68)*smoothstep(.0,.08,age)*(1.-smoothstep(.35,.94,age));
float radial = ridge*amplitude*rain*.127*grain;
slope += v * (radial/max(.011,r));

// Snell's law (air to water). Work in the actual surface tangents,
// including at grazing incidence and on the far side of the planet.
float3 n = normalize(float3(-slope,1.));
float3 eye = EyeTangent*rsqrt(max(dot(EyeTangent,EyeTangent),.0001));
float3 ray = refract(-eye,n,.7502);
float depth = .255;
float travel = depth/max(.5,-ray.z);
float2 bed = (Key*4. + ray.xy*travel);
float2 tile = bed*5.;
float2 cell = floor(tile);
float2 band = .5 - abs(frac(tile)-.5);
float aa = clamp(footprint*3.5,.002,.24);
float seam = (1.-smoothstep(.008-aa,.008+aa,min(band.x,band.y)))*grain;
float2 index = floor(frac(cell/20.)*20.+.5);
float3 salt = frac(index.xyx*float3(.11369,.18737,.10819));
salt += dot(salt,salt.zyx+19.17);
float pick = frac((salt.x+salt.y)*salt.z);
float glaze = (.69+.56*pick);
float3 porcelain = float3(.18,.337,.309)*lerp(.96,glaze,grain);
porcelain = lerp(porcelain,float3(.025,.055,.051),.77*seam);
float converge = max(0.,1.-abs(b.x+.56*a.y-.47*b.y));
porcelain *= 1.+(.45*converge*converge*converge-.11)*grain;
float3 throughWater = exp2(-float3(10.8,6.5,6.1)*(travel+depth));
float3 diffuse = float3(.0055,.024,.028)+porcelain*throughWater;
float3 surface = lerp(float3(.008,.037,.044),diffuse,broad);
WaterNormal = n;
Rough = .084 + .047*rain + .025*(1.-grain) + abs(radial)*.25;
return surface;
