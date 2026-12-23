// Loose and set rocks of the open country (material M_Rock_Country): a scan, with what the place has laid on it.
// Moss, dust and snow keep to what faces the sky and to the cracks (the scan's own shading tells where they are); rain darkens
// all but the overhangs. Each stone has a lot of its own, so that no two in a field carry the same.
float3 n = normalize(Nor), g = normalize(Geo);
float open = dot(g,Up.rgb), top = .6*dot(n,Up.rgb)+.4*open, crack = 1.-Orm.r, lot = Lot-.5;
// What lies here is asked of the ground at this very stone, not of the scan and not of the country round about: Here is its moss, its
// sand and its snow, 0..1 (Placed: the stones that know their place). The scans of the north carry the moss of the wood they were
// found in: it stays where moss grows, and elsewhere the rock under it shows.
float mossHere = lerp(Moss.a,Here.x,Placed), sandHere = lerp(Dust.a,max(Here.y,.10),Placed), snowHere = lerp(SnowHere,Here.z,Placed);
float green = smoothstep(.18,.48,(Color.g-Color.b)/max(Color.g,.003))*smoothstep(.70,.95,Color.g/max(Color.r,.003));
float gone = green*Placed*(1.-smoothstep(.10,.55,mossHere+.25*lot));
float3 bared = dot(Color,.3333)*1.45*float3(1.14,1.,.84);
float3 scan = lerp(Color,bared,gone);
float3 color = scan*lerp(Tint.rgb,1.,green*(1.-gone)*Placed);
float light = dot(scan,.3333), rough = saturate(Orm.g*RoughnessScale), ao = Orm.r;

float moss = mossHere*smoothstep(.62-.40*mossHere,1.05-.30*mossHere,top+.50*crack+.55*lot);
color = lerp(color,Moss.rgb*(.55+3.*light),.92*moss);
rough = lerp(rough,.95,moss);

float dust = saturate(sandHere+.6*SurfaceState.y*sandHere);
dust *= smoothstep(.52,1.02,top+.45*crack+.30*lot);
color = lerp(color,Dust.rgb*(.85+.9*light),.88*dust);
rough = lerp(rough,.96,dust);

float lies = saturate(max(snowHere,SurfaceWater.y));
float snow = step(.01,lies)*smoothstep(1.04-.62*lies,1.16-.62*lies,top+.28*crack+.12*lot);
float wet = saturate(SurfaceWater.x)*smoothstep(-.45,.25,open)*(1.-snow);
color *= lerp(1.,lerp(.52,.66,moss),wet);
rough = lerp(rough,lerp(.26,.5,moss),.85*wet);
color = lerp(color,float3(.80,.83,.87),snow);
rough = lerp(rough,.62,snow);
ao = lerp(ao,1.,.7*max(snow,dust));

Normal = normalize(lerp(n,g,saturate(.78*snow+.45*dust+.30*moss)));
Rough = clamp(rough,.08,1.);
AO = ao;
return max(color,.002);
