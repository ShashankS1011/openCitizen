// The woods beyond the single trees: clumps of merged crowns (make_far_woods.py). Built into M_FarWood by Tools/unreal/import_far_woods.py.
// Colour, light and dark are those of wild_plant.hlsl with far = 1 and already lie in the points: root of eight times the colour, and in alpha how high in its
// tree a point is. Only what changes with the weather is done here, by the same numbers.
float3 color = Baked.rgb*Baked.rgb*.125;
float up = Share, roof = smoothstep(.12,.90,up), level = saturate(dot(Facing,Rise));
// (Two pieces of one form side by side are not to be told by their colour.)
color *= lerp(.90,1.10,frac(Rand*5.31));
Through = color*float3(1.175,1.245,.685)*(.48*.30*roof);
Rough = lerp(.62,.44,level);
float wet = saturate(SurfaceWater.x)*lerp(.45,1.,level);
color *= lerp(1.,.86,wet); Rough = lerp(Rough,.24,wet);
float dust = saturate(SurfaceState.y)*smoothstep(.2,.8,level)*(1.-wet);
color = lerp(color,float3(.42,.30,.19),.55*dust);
float snow = saturate(SurfaceWater.y)*smoothstep(.28,.66,level);
color = lerp(color,float3(.80,.83,.87),snow);
Through *= 1.-.85*snow; Rough = lerp(Rough,.72,snow);
return color;
