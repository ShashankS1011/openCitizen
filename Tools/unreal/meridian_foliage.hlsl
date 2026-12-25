// One 2048 page holds four 1024 source photographs. The folded meshes
// carry just the occupied parts. Alpha is unnecessary during rendering.
float2 cell = floor(Key*2.);
float2 p = frac(Key*2.);
float wood = cell.x * (1.-cell.y) * (1.-step(.105,p.x));
float autumn = (1.-cell.x)*(1.-cell.y);
float bloom = (1.-cell.x)*cell.y;
float broad = cell.x*cell.y;
float variation = Seed-.5;
float back = saturate(-Side)*(1.-wood);
float farMip = 0.;
#if PIXELSHADER
float2 span = fwidth(Key)*2048.;
farMip = smoothstep(31.,106.,max(span.x,span.y));
#endif
float3 average = lerp(float3(.046,.122,.013),float3(.103,.157,.032),autumn);
average = lerp(average,float3(.034,.077,.025),broad);
average = lerp(average,float3(.493,.214,.016),bloom);
average = lerp(average,float3(.111,.067,.041),wood);
float3 scan = lerp(Albedo,average,farMip);
// The photographs keep their marks and folds; the mean colour is the one of the country outside.
float3 marks = clamp(scan/max(average,.004),.35,2.2);
float3 wanted = lerp(float3(.072,.092,.030),float3(.092,.098,.034),autumn);
float3 color = wanted*marks;
color = lerp(color,float3(.056,.070,.026)*marks,broad);
color = lerp(color,scan*float3(.81,.84,.891),wood);
float3 ray = lerp(float3(.955,.826,.602),float3(.857,1.029,.801),Seed);
color = lerp(color,scan*ray,bloom);
float lean = frac(Seed*7.31);
float3 own = lerp(.86,1.12,Seed)*lerp(float3(1.,1.,1.),float3(1.16,1.03,.74),lean*lean*.7);
color *= lerp(own,1.+variation*float3(.244,.188,-.139),max(bloom,wood));
color += back*float3(.012,.022,.009);
float2 bump = NormalTS.xy*(.906+.197*wood)*(1.-farMip);
DetailNormal = normalize(float3(bump,sqrt(saturate(1.-dot(bump,bump)))));
Gloss = clamp(lerp(Response.g,.655,farMip)*.84+.076-.092*broad+.034*back,.31,.93);
Specular = .25-.065*wood;
Ambient = lerp(saturate(.31+.69*Response.r),.93,farMip);
Diffusion = color*(1.-.96*wood)*lerp(float3(1.18,1.25,.69)*.45,float3(.43,.59,.362),bloom)*(1.-.17*back);
return saturate(color);
