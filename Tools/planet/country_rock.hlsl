// Loose and set rocks of the open country (material M_Rock_Country): a scan, with what the place has laid on it.
// Moss, dust and snow keep to what faces the sky and to the cracks (the scan's own shading tells where they are); rain darkens
// all but the overhangs. Each stone has a lot of its own, so that no two in a field carry the same.
float3 n = normalize(Nor), g = normalize(Geo);
float open = dot(g,Up.rgb), top = .6*dot(n,Up.rgb)+.4*open, crack = 1.-Orm.r, lot = Lot-.5;
// What lies here is asked of the ground at this very stone, not of the scan and not of the country round about: Here is its moss, its
// sand and its snow, 0..1 (Placed: the stones that know their place). The scans of the north carry the moss of the wood they were
// found in: it stays where moss grows, and elsewhere the rock under it shows.
float mossHere = lerp(Moss.a,Here.x,Placed), sandHere = lerp(Dust.a,max(Here.y,.10),Placed), snowHere = lerp(SnowHere,Here.z<1.5 ? Here.z : 0.,Placed);
float green = smoothstep(.18,.48,(Color.g-Color.b)/max(Color.g,.003))*smoothstep(.70,.95,Color.g/max(Color.r,.003));
float gone = green*Placed*(1.-smoothstep(.10,.55,mossHere+.25*lot));
float3 bared = dot(Color,.3333)*1.45*float3(1.14,1.,.84);
float3 scan = lerp(Color,bared,gone);
float3 color = scan*lerp(Tint.rgb,1.,green*(1.-gone)*Placed);
// What moss leaves bare is the bedrock of this place, light and dark as the scan has it. (The tint is reckoned from the scan's mean,
// its moss with it: on rock without moss it would come out blue.)
// Hue is the ground's own colour at this very stone. From afar the stones of a wall also wear what the ground paints there: the same scan at
// the same sizes (country_ground.hlsl), running on from stone to stone, in place of their own; else a wall set with them looks laid of bricks.
float hue = floor(Hue+.5), away = smoothstep(35.,320.,Dist*.01);
// (A scan the size of a table, set up as high as a house, shows its squares to who stands before it: there the finer picture takes over.)
float before = 1.-smoothstep(1.5,9.,Dist*.01);
float3 here = float3(fmod(hue,256.),fmod(floor(hue/256.),256.),floor(hue/65536.))/255.;
here = lerp(Stone.rgb,here*here,step(1.,hue));
float3 worn = 1.;
[branch] if (Placed*Stone.a>.5)
{
    float3 e = normalize(cross(abs(Up.z)<.98 ? float3(0.,0.,1.) : float3(1.,0.,0.),Up.rgb)), q = float3(dot(World,e),dot(World,cross(Up.rgb,e)),dot(World,Up.rgb))*.01;
    float3 to = abs(float3(dot(g,e),dot(g,cross(Up.rgb,e)),open)); to = pow(to,4.); to /= to.x+to.y+to.z;
    float size = clamp(.5*log2(max(Dist*.01,.01)/4.5),-1.,5.), low = floor(size), across = smoothstep(.15,.85,size-low);
    float3 mean = max(Texture2DSampleLevel(RockD,RockDSampler,float2(.5,.5),14.).rgb,.004), sum = 0.;
    [unroll] for (int k=0;k<2;++k)
    {
        float power = min(low+k,5.), span = 4.*exp2(2.*power), lod = log2(max(Dist*.01*.0013/span*2048.,1.)), much = k ? across : 1.-across;
        float3 tap = to.x*Texture2DSampleLevel(RockD,RockDSampler,float2(q.y,-q.z)/span,lod).rgb+to.y*Texture2DSampleLevel(RockD,RockDSampler,float2(q.x,-q.z)/span,lod).rgb
                   +to.z*Texture2DSampleLevel(RockD,RockDSampler,q.xy/span,lod).rgb;
        sum += much*lerp(1.,clamp(tap/mean,.12,3.2),pow(.97,power));
    }
    worn = lerp(1.,sum,lerp(lerp(.35,.85,before),1.,away));
}
// (The scan has its own shade in its picture and gets the scene's on top: its darks are lifted, or a piece is always darker than the wall it sits in.)
float grain = 1.10*pow(clamp(dot(Color,.3333)/max(OwnLight,.02),.22,2.3),lerp(.72,.48,before));
float3 bedrock = here*worn*lerp(grain,lerp(1.,grain,.35),away)*lerp(1.,lerp(.92,1.08,Lot),1.-away);
color = lerp(color,bedrock,Stone.a*Placed*lerp(lerp(.94*(1.-green),1.,gone),1.,away));
float light = dot(scan,.3333), rough = saturate(Orm.g*RoughnessScale), ao = Orm.r;

float moss = mossHere*smoothstep(.62-.40*mossHere,1.05-.30*mossHere,top+.50*crack+.55*lot);
color = lerp(color,Moss.rgb*(.55+3.*light),.92*moss);
rough = lerp(rough,.95,moss);

float dust = saturate(sandHere+.6*SurfaceState.y*sandHere);
dust *= smoothstep(.52,1.02,top+.45*crack+.30*lot);
color = lerp(color,Dust.rgb*(.85+.9*light),.88*dust);
rough = lerp(rough,.96,dust);

// A whole outcrop (Tools/assets/build_outcrops.py; Scan: 0 on those, and Marks 1 less what it found: hollow, ledge, foot) has places of its own.
[branch] if (Placed*(1.-Scan)>.5)
{
    float3 e = normalize(cross(abs(Up.z)<.98 ? float3(0.,0.,1.) : float3(1.,0.,0.),Up.rgb)), pole = cross(Up.rgb,e), q = float3(dot(World,e),dot(World,pole),dot(World,Up.rgb))*.01;
    float2 flatly = abs(dot(g,e)) > abs(dot(g,pole)) ? q.yz : q.xz; if (open > .7) flatly = q.xy;
    float mean = max(dot(Texture2DSampleLevel(RockD,RockDSampler,float2(.5,.5),14.).rgb,.3333),.004), far = Dist*.0000065;
    float broad = dot(Texture2DSampleLevel(RockD,RockDSampler,flatly/23.,log2(max(far/23.*2048.,8.))).rgb,.3333)/mean-1., spots = dot(Texture2DSampleLevel(RockD,RockDSampler,flatly/2.1,log2(max(far/2.1*2048.,1.))).rgb,.3333)/mean-1.;
    // Dark and damp where it comes out of the ground and in what never sees the sun.
    float damp = saturate(1.-Marks.b+.5*broad);
    color *= lerp(1.,float3(.50,.54,.52),.85*max(damp*damp,.6*(1.-Marks.r)*(1.-Marks.r)));
    rough = lerp(rough,.62,.5*damp);
    // Lichen in crusts on the tops and on the side the weather comes from, grey-green with some rust in it; none where it drips.
    float lichen = smoothstep(.10,.55,.75*dot(g,pole*sign(Up.z+.0001))+.55*open+.9*broad)*smoothstep(-.10,.22,spots+.35*broad)*(1.-damp)*Marks.r*smoothstep(.02,.20,mossHere);
    float3 crust = lerp(float3(.215,.225,.165),float3(.30,.19,.065),smoothstep(.18,.40,spots-.5*broad));
    color = lerp(color,crust*(.55+2.2*light),.62*lichen);
    rough = lerp(rough,.96,lichen);
    // Ledges and gullies hold soil, and on it grows what grows below: they wear the ground's own colour, with an edge of tufts.
    float held = smoothstep(.30,.62,1.-Marks.g+.45*spots+.15*lot)*smoothstep(.45,.75,open);
    color = lerp(color,Dust.rgb*(.62+.5*smoothstep(-.4,.5,spots)),.96*held);
    rough = lerp(rough,.95,held);
}

float lies = saturate(max(snowHere,SurfaceWater.y));
float snow = step(.01,lies)*smoothstep(1.04-.62*lies,1.16-.62*lies,top+.28*crack+.12*lot);
float wet = saturate(SurfaceWater.x)*smoothstep(-.45,.25,open)*(1.-snow);
// A stone at the sea: Here.z tells how high its foot stands over the water (20 and more: metres and 20; there is no snow there). Black and slippery
// as far up as the swell reaches, with weed at the waterline, like the rock of the shore beside it (country_ground.hlsl).
[branch] if (Placed*Here.z>1.5)
{
    float above = Here.z-20.+dot(Rise,Up.rgb)*.01, reach = 1.5+.9*(lot+.5*(crack-.4));
    float splash = 1.-smoothstep(.72*reach,1.05*reach,above), weed = splash*(1.-smoothstep(.10,.55*reach,above));
    color = lerp(color,color*.35+float3(.010,.017,.006),.75*weed);
    wet = max(wet,splash*(1.-.3*weed));
}
color *= lerp(1.,lerp(.52,.66,moss),wet);
rough = lerp(rough,lerp(.26,.5,moss),.85*wet);
color = lerp(color,float3(.80,.83,.87),snow);
rough = lerp(rough,.62,snow);
ao = lerp(ao,1.,.7*max(snow,dust));

Normal = normalize(lerp(n,g,saturate(.78*snow+.45*dust+.30*moss)));
Rough = clamp(rough,.08,1.);
AO = ao;
return max(color,.002);
