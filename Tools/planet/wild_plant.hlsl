// The plants of the open country: leaves, needles, bark. Built into M_WildLeaf and M_WildBark by Tools/unreal/build_wild_plants.py.
// Leaves are cut out in the mesh itself, so nothing here is masked: cheap in Nanite, and right for its voxels far away.
//#part surface
// Pigment: scans of real leaves and bark. Every plant is a little its own, and whole groups differ from the next.
float own = frac(Rand*7.13), group = frac(sin(dot(floor(Seat.xy/2600.),float2(12.99,78.23)))*43758.5);
float3 color = Colour.rgb*Tint.rgb*lerp(.86,1.12,own);
#if LEAFY
color *= lerp(float3(1.,1.,1.),float3(1.16,1.03,.74),.55*own*group);
#endif
// The normal is packed in two channels; the third says how much light comes through a leaf, on bark how deep a crack is.
float2 tilt = (Packed.rg*2.-1.)*NormalForce;
Normal = normalize(float3(tilt,sqrt(saturate(1.-dot(tilt,tilt)))));
float level = saturate(dot(Facing,Rise));
#if LEAFY
float glow = saturate(Packed.b);
Through = color*lerp(float3(1.,1.,1.),float3(1.25,1.35,.55),.7)*glow*Tint.a;
Rough = lerp(.62,.44,saturate(level)); // (the upper side of a leaf is waxy)
AO = 1.;
#else
Through = 0.;
AO = lerp(1.,Packed.b,.85);
Rough = lerp(.95,.78,Packed.b);
// Moss and lichen on the foot of a trunk and on what lies level, more where the land is damp.
float moss = saturate(Moss)*saturate(.75*(1.-smoothstep(20.,170.,High))+.8*smoothstep(.35,.8,level))*smoothstep(.30,.62,Packed.b*.6+.4*own+.25*level);
color = lerp(color,float3(.055,.075,.018)*lerp(.8,1.3,own),moss);
Rough = lerp(Rough,.95,moss);
#endif
// Rain darkens what soaks it up and makes leaves shine.
float wet = saturate(SurfaceWater.x)*lerp(.45,1.,level);
#if LEAFY
color *= lerp(1.,.86,wet); Rough = lerp(Rough,.24,wet);
#else
color *= lerp(1.,.62,wet); Rough = lerp(Rough,.48,wet);
#endif
// Dust settles, then snow, on what faces the sky.
float dust = saturate(SurfaceState.y)*smoothstep(.2,.8,level)*(1.-wet);
color = lerp(color,float3(.42,.30,.19),.55*dust);
float snow = saturate(SurfaceWater.y)*smoothstep(.28,.66,level+.22*(Packed.r-.5));
color = lerp(color,float3(.80,.83,.87),snow);
Through *= 1.-.85*snow; Rough = lerp(Rough,.72,snow);
Normal = normalize(lerp(Normal,float3(0.,0.,1.),.7*snow));
// Far off the gaps between leaves are lost, and a wood is darker than its leaves.
float far = smoothstep(15000.,90000.,Dist);
color *= lerp(1.,FarShade,far); Through *= lerp(1.,FarShade,far);
return color;
//#part wind
// The whole plant leans with the wind and swings back at its own pace (long trees slowly), its twigs nod, its leaves tremble.
float3 blow = SurfaceWind.xyz-Rise*dot(SurfaceWind.xyz,Rise);
float force = length(blow), gust = saturate(SurfaceWind.w);
if (force < .05) { return 0.; }
float3 along = blow/force;
float tall = max(100.*Height*Grown,20.), up = clamp(High/tall,0.,1.6), strength = saturate(force/22.);
float phase = 6.2832*Rand+dot(Seat,along)*.0009;
float pace = 6.2832/(.55+.105*sqrt(tall));
float swing = sin(Time*pace-phase)+.45*sin(Time*pace*1.73-2.1*phase);
float lean = tall*Bend*up*up*strength*(.35+.55*gust+.30*swing*(.4+gust));
float3 nod = float3(sin(Time*3.1+WP.x*.013+phase),sin(Time*2.7+WP.y*.015),sin(Time*3.6+WP.z*.017+phase));
float reach = saturate(up)*saturate(length(WP-Seat-Rise*High)/max(.22*tall,15.)); // (out on the branches)
float3 shift = along*lean-Rise*.35*lean*up+nod*(Twig*strength*reach*(.4+gust));
#if LEAFY
float3 leaf = WP*.21;
shift += sin(Time*float3(11.3,9.7,13.1)+leaf.yzx+leaf*1.7)*(Leaf*strength*(.3+.7*gust));
#endif
return shift;
