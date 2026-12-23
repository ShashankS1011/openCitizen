// UV0 Key, sRGB Albedo, linear DX NormalTS, linear Response (roughness,
// transmission, relief), TwoSidedSign Side and PerInstanceRandom Seed.
// Opaque, two-sided foliage with tangent-space normals. Return BaseColor.
float lane = min(15.,floor(Key.x*16.));
float s = saturate((frac(Key.x*16.)*128.-16.5)/95.);
float t = saturate((Key.y*2048.-16.5)/2015.);
float petal = step(9.5,lane)*(1.-step(11.5,lane));
float spike = step(13.5,lane);
float stalk = step(11.5,lane)*(1.-spike);
float reed = 1.-spike-petal-stalk;
float pos = lerp(t,saturate((t-.25)*8.),petal+spike);
float back = saturate(-Side)*(reed+petal);
float low = 1.-smoothstep(.045,.48,pos);
float edge = abs(2.*s-1.);
float centre = 1.-smoothstep(.027,.13,edge);
float mature = step(5.5,lane)*(1.-step(9.5,lane));
float fresh = 1.-smoothstep(1.7,2.4,abs(lane-3.));
float farMip = 0.;
#if PIXELSHADER
float2 pixels = fwidth(Key)*2048.;
farMip = smoothstep(16.,52.,max(pixels.x,pixels.y));
#endif
// Stop seams from neighbouring strips bleeding into the subpixel mip.
float3 mean = lerp(float3(.149,.191,.029),float3(.301,.232,.069),mature);
mean = lerp(mean,float3(.191,.232,.033),stalk);
mean = lerp(mean,float3(.441,.291,.105),petal);
mean = lerp(mean,lerp(float3(.106,.035,.011),float3(.370,.211,.057),step(14.5,lane)),spike);
float3 scan = lerp(Albedo,mean,farMip);
float3 detail = lerp(Response,float3(.625+.18*spike,.029,.5),farMip);
float variation = Seed-.5;
float3 leaf = scan*lerp(float3(.416,.647,1.08),float3(.329,.588,1.58),fresh);
leaf *= lerp(float3(1.,1.,1.),float3(1.23,.91,.565),mature);
leaf *= (.69+.31*smoothstep(.04,.71,pos))*(1.-.14*low);
leaf *= (1.+.07*centre-.047*edge+.10*(detail.b-.5));
leaf *= 1.+float3(.16,.11,-.08)*variation;
float3 base = lerp(leaf,scan*float3(.52,.69,.875)*(.73+.27*pos),stalk);
base = lerp(base,scan*(.886+.141*pos),spike);
// The throat and vein fan belong to the actual curved corolla.
if (petal>.5)
{
    float mark = smoothstep(.08,.21,pos)*(1.-smoothstep(.34,.59,pos));
    float stripe = 1.-smoothstep(.095,.325,abs(2.*s-1.));
    float ribs = .5+.5*cos((s-.5)*43.+1.1*sin(6.*pos));
    float lum = dot(scan,float3(.247,.673,.08));
    float3 violet = lerp(float3(.116,.075,.303),float3(.247,.196,.471),step(10.5,lane));
    violet *= float3(1.+.34*variation,1.+.08*variation,1.-.08*variation);
    float3 opening = lerp(violet,float3(.62,.526,.52),mark*(.7+.3*stripe));
    float3 signal = float3(.722,.371,.039);
    base = lerp(opening,signal,mark*stripe*(1.-step(10.5,lane)));
    base *= (.78+.26*pos+.12*ribs*(1.-farMip))*clamp(.51+1.58*lum,.59,1.31);
}
base *= 1.+float3(.14,.09,.16)*back;
base = saturate(base);
float2 bump = NormalTS.xy*(.89-.42*petal+.13*spike)*(1.-farMip);
DetailNormal = normalize(float3(bump,sqrt(saturate(1.-dot(bump,bump)))));
Gloss = clamp(detail.r-.095*petal+.046*back+.04*(.5-detail.b),.385,.936);
Specular = .272+.054*petal-.074*spike;
Ambient = saturate(1.-low*(.38*reed+.14*stalk+.12*petal)+.106*(detail.b-.5));
Diffusion = base*(.213+.34*sqrt(saturate(detail.g))+.186*petal+.043*back)*(1.-.82*spike);
return base;
