// The ground of the open country, from boot height to orbit (material M_PlanetGround_Country).
//
// Every patch brings pictures of itself: which way it faces and its snow (TDetail), its colour from
// above and the share of trees (TCountry), and what lies there: rock, stones, sand, plants, the rest
// bare soil (TLayers). The scans only give those colours their grain. A scan is drawn at a size that
// grows with the distance, four times larger for every four times farther, two sizes at once and
// crossing over; so there is grain a pixel wide everywhere and no scan is ever seen as a grid.
//
// Scans are laid along the planet's own patch grid (whole tiles to a patch), and on steep ground along
// its walls, with height as the other direction. Nothing here needs an absolute position.

struct FGrain
{
    float3 tint;   // the scan's colour over its own mean
    float3 lean;   // how it turns the normal, in planet axes
    float ao, rough, high;
};

struct FCountry
{
    float2 at;      // the place on the patch grid, in tiles of the finest size, from the patch's corner
    float2 corner;  // the patch's corner in the same tiles, a whole number
    float2 atX, atY;
    float rise, riseX, riseY; // height in the same tiles
    float3 axisU, axisV, up;
    float wall;     // share of the wall projection
    float alongU;   // which of the two walls: 1 along u, 0 along v
    float size0, size1, fade; // the two sizes, as powers, and how far into the second

    // Whole-number turns keep the pattern joined from patch to patch: 3-4-5 triangles.
    float2 Turn(float2 p, float which) { return which < .5 ? p : which < 1.5 ? float2(3.*p.x+4.*p.y, 3.*p.y-4.*p.x)*.2 : float2(4.*p.x-3.*p.y, 4.*p.y+3.*p.x)*.2; }
    float2 Back(float2 g, float which) { return which < .5 ? g : which < 1.5 ? float2(3.*g.x-4.*g.y, 3.*g.y+4.*g.x)*.2 : float2(4.*g.x+3.*g.y, 4.*g.y-3.*g.x)*.2; }

    void Tap(Texture2D D, Texture2D N, Texture2D A, SamplerState S, float size, float much, float tiles, inout FGrain g)
    {
        float span = exp2(2.*size)*tiles;
        float third = fmod(size+.5,3.);
        float which = third < 1. ? 0. : third < 2. ? 1. : 2.;
        [branch] if (wall < .995)
        {
            // (A turned place is a fifth of a whole number, so five spans can be cut off exactly.)
            float2 near = corner - 5.*span*floor(corner/(5.*span)) + at;
            float2 uv = Turn(near,which)/span, dx = Turn(atX,which)/span, dy = Turn(atY,which)/span;
            float w = much*(1.-wall);
            g.tint += w*Texture2DSampleGrad(D,S,uv,dx,dy).rgb;
            float2 n = Back(Texture2DSampleGrad(N,S,uv,dx,dy).rg*2.-1.,which);
            g.lean += w*(axisU*n.x+axisV*n.y);
            float4 a = Texture2DSampleGrad(A,S,uv,dx,dy);
            g.ao += w*a.r; g.rough += w*a.g; g.high += w*a.a;
        }
        [branch] if (wall > .005)
        {
            float from = alongU > .5 ? corner.x : corner.y;
            float2 uv = float2(from - span*floor(from/span) + (alongU > .5 ? at.x : at.y), -rise)/span;
            float2 dx = float2(alongU > .5 ? atX.x : atX.y, -riseX)/span, dy = float2(alongU > .5 ? atY.x : atY.y, -riseY)/span;
            float w = much*wall;
            g.tint += w*Texture2DSampleGrad(D,S,uv,dx,dy).rgb;
            float2 n = Texture2DSampleGrad(N,S,uv,dx,dy).rg*2.-1.;
            g.lean += w*((alongU > .5 ? axisU : axisV)*n.x - up*n.y);
            float4 a = Texture2DSampleGrad(A,S,uv,dx,dy);
            g.ao += w*a.r; g.rough += w*a.g; g.high += w*a.a;
        }
    }
    // bold: how much of the scan's contrast is left at four times the size (a blade of grass is no hill, a crack in rock is one).
    FGrain Read(Texture2D D, Texture2D N, Texture2D A, SamplerState S, float tiles, float bold)
    {
        FGrain g = (FGrain)0;
        [branch] if (fade < .995) { Tap(D,N,A,S,size0,1.-fade,tiles,g); }
        [branch] if (fade > .005) { Tap(D,N,A,S,size1,fade,tiles,g); }
        float3 mean = Texture2DSampleLevel(D,S,float2(.5,.5),14.).rgb;
        float keep = lerp(pow(bold,size0),pow(bold,size1),fade);
        g.tint = lerp(1.,clamp(g.tint/max(mean,.004),.12,3.2),keep);
        g.lean *= keep;
        g.ao = lerp(1.,g.ao,keep);
        return g;
    }
};

#include_running
float far = Dist*.01;
float2 edgeUV = (UV3*(Texels-1.)+.5)/Texels;
float4 finer = Texture2DSample(TDetail,TDetailSampler,edgeUV);
float2 countryUV = (UV3*(CountryTexels-1.)+.5)/CountryTexels;
float4 country = Texture2DSample(TCountry,TDetailSampler,countryUV);
float4 layers = Texture2DSample(TLayers,TDetailSampler,countryUV);
// Past the patch's edge hangs the strip that closes the gap to a coarser neighbour. The pictures end at the edge, and their last row
// drawn down a strip is a fan of straight stripes: there only their broad means count, and the light falls on the drawn face.
float2 past = max(-UV3,UV3-1.);
float strip = step(.00001,max(past.x,past.y));
[branch] if (strip>.5)
{
    finer = Texture2DSampleLevel(TDetail,TDetailSampler,edgeUV,4.);
    country = Texture2DSampleLevel(TCountry,TDetailSampler,countryUV,3.);
    layers = Texture2DSampleLevel(TLayers,TDetailSampler,countryUV,3.);
}
// Finer pictures of the same patch come in over half a second: what stood there before goes on until then.
[branch] if (Blend<.999)
{
    float2 oldUV = (UV3*(TexelsOld-1.)+.5)/TexelsOld, oldCountryUV = (UV3*(CountryTexelsOld-1.)+.5)/CountryTexelsOld;
    finer = lerp(Texture2DSampleLevel(TDetailOld,TDetailSampler,oldUV,strip>.5 ? 4. : 0.),finer,Blend);
    country = lerp(Texture2DSampleLevel(TCountryOld,TDetailSampler,oldCountryUV,strip>.5 ? 3. : 0.),country,Blend);
    layers = lerp(Texture2DSampleLevel(TLayersOld,TDetailSampler,oldCountryUV,strip>.5 ? 3. : 0.),layers,Blend);
}
country.rgb *= country.rgb;

float2 slant = (finer.rg*255.-128.)/127.;
float3 N = normalize(East.rgb*slant.x+North.rgb*slant.y+Up.rgb*sqrt(saturate(1.-dot(slant,slant))));
float3 patchM = PatchOffsetM.rgb + .01*GetPositionPrimitiveSpace(Parameters);
float3 up = normalize(WP.rgb+patchM);
// Where a patch meets a coarser one across a step, a strip hangs from its edge. It carries the picture of the flat ground above:
// known by the drawn face standing upright while the picture says level, and then drawn as the bare rock of a broken edge.
// (Taken from the place beside the camera: far from the middle of the world the place on the patch is only known by rounded steps.)
float3 besideM = .01*GetTranslatedWorldPosition(Parameters);
float3 drawn = cross(ddx(besideM),ddy(besideM));
drawn = dot(drawn,drawn)>0. ? normalize(drawn) : N;
drawn *= dot(drawn,N)<0. ? -1. : 1.;
float skin = step(.9,W.r); // the rock of a steep face, drawn as a body of its own (PlanetCliff.h)
strip *= 1.-skin;
float hangs = (1.-skin)*(1.-smoothstep(.30,.50,abs(dot(drawn,up))))*(1.-smoothstep(.55,.75,dot(drawn,N)));
N = normalize(lerp(N,drawn,max(hangs,strip*(1.-smoothstep(.80,.97,dot(drawn,N))))));
[branch] if (skin>.5) { N = normalize(VN); }
float level = dot(N,up);
float height = UV2.y;
float3 P = Tone.TileF3(fmod(WP.rgb,TILE_CM*.01)*100.+patchM*100.);

FCountry c;
c.corner = Grid.xy;
c.at = UV3*Grid.z;
c.atX = ddx(c.at); c.atY = ddy(c.at);
c.rise = (GridW + dot(patchM-PatchOffsetM.rgb,Up.rgb))/TileM;
c.riseX = ddx(c.rise); c.riseY = ddy(c.rise);
c.axisU = AxisU.rgb; c.axisV = AxisV.rgb; c.up = up;
float2 side = abs(float2(dot(N,AxisU.rgb),dot(N,AxisV.rgb)));
c.alongU = side.y >= side.x ? 1. : 0.;
c.wall = smoothstep(.62,.80,max(side.x,side.y));
c.wall = Probe>3.5 ? 1. : c.wall; // (Probe draws one part of the ground bare, to find a fault; the game leaves it at nought)
float size = clamp(.5*log2(max(far,.01)/4.5),0.,6.);
c.size0 = floor(size);
c.size1 = min(c.size0+1.,6.);
c.fade = smoothstep(.15,.85,size-c.size0);

// What lies here. The trees' litter covers soil and plants under them.
float snow = finer.a*(1.-hangs);
layers = lerp(layers,float4(1.,0.,0.,0.),hangs);
country.a *= 1.-hangs;
country.rgb *= lerp(1.,.72,hangs);
float hollow3 = 0.;
[branch] if (skin>.5)
{
    // Rock on what is steep; on ledges and at the foot what lies on the ground round about, so that sand, moss and grass are where the
    // place has them; scree where stones came to rest. The picture seen from above knows only one of all these to a wall.
    float own = smoothstep(.02,.25,W.b), rubble = UV1.y;
    float4 roundabout = Texture2DSampleLevel(TLayers,TDetailSampler,countryUV,4.5), hueAbout = Texture2DSampleLevel(TCountry,TDetailSampler,countryUV,4.5);
    hueAbout.rgb *= hueAbout.rgb;
    float fray = Tone.At(P,150.,73.)*.6+Tone.At(P,40.,74.)*.4-.5;
    float steepRock = 1.-smoothstep(.66,.84,level+.22*fray);
    float3 along = float3((c.corner-2000.*floor(c.corner/2000.)+c.at)*TileM*100.,height*7.);
    along -= TILE_CM*floor(along/TILE_CM);
    float streak = smoothstep(.50,.74,Tone.At(along,190.,71.)*.6+Tone.At(along,70.,72.)*.4)*lerp(.55,1.,UV0.x);
    float t = saturate(UV1.x+.16*fray)*2.;
    float3 stone = t<1. ? lerp(float3(.36,.145,.072),float3(.46,.215,.108),t) : lerp(float3(.46,.215,.108),float3(.58,.35,.205),t-1.);
    stone = lerp(country.rgb*lerp(.78,1.22,saturate(UV1.x)),lerp(stone,country.rgb,.30),Arid);
    stone *= 1.-lerp(.22,.42,Arid)*streak;
    float4 lies = float4(roundabout.r*.35,roundabout.g+roundabout.r*.35,roundabout.b,roundabout.a);
    lies = lerp(lies,float4(1.,0.,0.,0.),steepRock);
    float stones = saturate(rubble*1.25-.25+.5*fray*rubble);
    lies = lerp(lies,lerp(float4(.12,.80,.08*roundabout.b,.10*roundabout.a),float4(.06,.46,.44,0.),Arid),stones); // (the stones themselves are meshes: gravel and sand between them)
    float3 tone = lerp(hueAbout.rgb,stone,saturate(steepRock+.75*stones));
    layers = lerp(layers,lies,own);
    country.rgb = lerp(country.rgb,tone,own);
    country.a *= 1.-own*steepRock;
    snow *= lerp(1.,smoothstep(.45,.80,level),own);
    hollow3 = own*UV0.y;
}
// (Its edge frays: it lies where the wind drops it, not under the last twig.)
float tuft = Tone.At(P,260.,33.), tuftWide = Tone.At(P,900.,34.);
float litter = smoothstep(.10,.75,country.a+Humus*(1.-Arid)*country.a*.8*(tuft*.4+tuftWide*.6-.42))*.94;
float bed = Humus*(1.-Arid)*litter*(1.-layers.r);
float w[6];
w[0] = layers.r; w[1] = layers.g; w[2] = layers.b;
w[3] = layers.a*(1.-litter);
w[4] = (layers.a+saturate(1.-dot(layers,1.)))*litter;
w[5] = saturate(1.-dot(layers,1.))*(1.-litter);
// A wood makes its own ground, on river sand and gravel too: needles, leaves and what became of them, dark and brown.
w[4] += bed*(layers.b+.6*layers.g); w[2] *= 1.-bed; w[1] *= 1.-.6*bed;
country.rgb = lerp(country.rgb,lerp(float3(.052,.038,.025),float3(.092,.066,.041),tuftWide)*lerp(.8,1.2,tuft),.88*bed);
// The middle sizes, from a bush to a hillside: too fine for the picture of a patch far off, too coarse for the scans. Each is drawn
// where neither has it, and only while it is wider than a few points of the screen; so land stays land from 200 m to 20 km.
const float K = 8.; // (the same noise in a cube 25 km wide)
float point1 = far*.0011, sum = 0.;
float3 middleLean = 0., wide = 0.;
[branch] if (StandOn>.5 && far>120.)
{
    wide = Tone.TileF3(fmod(WP.rgb,TILE_CM*.01*K)*(100./K)+patchM*(100./K));
    float texelM = TileM*Grid.z/max(CountryTexels-1.,1.);
    const float across[5] = {7.,17.,41.,100.,240.};
    [unroll] for (int k=0;k<5;++k)
    {
        float shown = (1.-smoothstep(.14,.40,point1/across[k]))*(1.-smoothstep(5.,14.,across[k]/texelM))*(k<2 ? smoothstep(120.,320.,far) : 1.);
        [branch] if (shown>.01)
        {
            float4 one = Tone.AtGrad(wide,across[k]*(100./K),81.+k);
            sum += shown*(one.w-.5)*(k<2 ? .34 : .62);
            middleLean -= shown*one.xyz*(k<2 ? .07 : .05);
        }
    }
    // Where one kind of ground gives way to another the edge breaks into tongues and islands; it does not blur.
    float green = w[3]+w[5], share = w[3]/max(green,.001);
    share = lerp(share,smoothstep(.34,.66,share+1.1*sum),sqrt(saturate(4.*share*(1.-share))));
    w[3] = green*share; w[5] = green*(1.-share);
    float loose = w[1]+w[2]; share = w[1]/max(loose,.001);
    share = lerp(share,smoothstep(.34,.66,share-1.1*sum),sqrt(saturate(4.*share*(1.-share))));
    w[1] = loose*share; w[2] = loose*(1.-share);
}
// How light each is beside the others; the patch's own colour is the mean of them.
const float3 hue[6] = {float3(.92,.94,.97),float3(1.08,1.05,1.02),float3(1.65,1.42,1.12),float3(.80,1.10,.62),float3(.78,.60,.44),float3(.86,.70,.56)};
const float bold[6] = {.97,.72,.55,.66,.55,.62};

float3 mean = 0.;
int i;
[unroll] for (i=0;i<6;++i) { mean += w[i]*hue[i]; }
mean /= max(w[0]+w[1]+w[2]+w[3]+w[4]+w[5],.001);

// Where the grass itself stands (as far as it is drawn) one looks between its blades: dead stalks, soil and moss, some pebbles.
// The green there is the blades'. Farther off, where none are drawn, the plants' own colour takes over.
float standing = (1.-smoothstep(.55,1.,far/max(Reach.x,1.)))*(1.-Arid);
float opened = standing*w[3]*smoothstep(.30,.62,tuft*.6+tuftWide*.4);
w[5] += .62*opened; w[4] += .22*opened; w[3] -= .84*opened;
// No soil of a living world lies bare for long: moss and low green creep over it from the damp side, dry stalks and leaves
// gather in its hollows, small stones wash out on its ribs. In patches of a hand to some metres, soft toward the bare core.
float near = (1.-Arid)*(1.-smoothstep(90.,260.,far))*(1.-smoothstep(.08,.35,layers.b)*(1.-bed)); // (nothing creeps over a beach)
float lush = saturate(country.a*.5+layers.a*.9+.9*(country.g/max(country.r,.01)-.72));
float creep = Tone.At(P,120.,36.)*.30+tuft*.34+tuftWide*.36;
float sown = near*w[5]*smoothstep(.62-.22*lush,.74-.18*lush,creep);
float fallen = near*(w[5]-sown)*smoothstep(.50,.66,Tone.At(P,190.,37.)*.6+tuftWide*.4);
w[3] += .82*sown; w[4] += .60*fallen; w[5] -= .82*sown+.60*fallen;
float mossy = near*w[4]*smoothstep(.54-.10*bed,.70-.12*bed,Tone.At(P,340.,38.)*.55+tuft*.45)*max(lush,.7*bed);
w[3] += .6*mossy; w[4] -= .6*mossy;
float pebble = near*w[5]*smoothstep(.60,.78,Tone.At(P,150.,35.)*.55+tuftWide*.45);
w[1] += .7*pebble; w[5] -= .7*pebble;

FGrain g[6];
[unroll] for (i=0;i<6;++i) { g[i] = (FGrain)0; }
[branch] if (w[0]>.02) { g[0] = c.Read(TRockD,TRockN,TRockA,TRockDSampler,2.,bold[0]); }
[branch] if (w[1]>.02) { g[1] = c.Read(TStonesD,TStonesN,TStonesA,TRockDSampler,1.,bold[1]); }
[branch] if (w[2]>.02) { g[2] = c.Read(TSandD,TSandN,TSandA,TRockDSampler,1.,bold[2]); }
[branch] if (w[3]>.02) { g[3] = c.Read(TPlantsD,TPlantsN,TPlantsA,TRockDSampler,1.,bold[3]); }
[branch] if (w[4]>.02) { g[4] = c.Read(TLitterD,TLitterN,TLitterA,TRockDSampler,1.,bold[4]); }
[branch] if (w[5]>.02) { g[5] = c.Read(TSoilD,TSoilN,TSoilA,TRockDSampler,1.,bold[5]); }

// The higher grain of two neighbours wins: stones stand out of sand, grass stands over soil.
float top = 0.;
float stand[6];
[unroll] for (i=0;i<6;++i) { stand[i] = w[i]>.02 ? w[i]+.55*g[i].high*smoothstep(.02,.2,w[i]) : 0.; top = max(top,stand[i]); }
float all = 0.;
float depth = lerp(.16,.6,smoothstep(1.,4.,size));
[unroll] for (i=0;i<6;++i) { stand[i] = w[i]>.02 ? max(stand[i]-top+depth,0.) : 0.; all += stand[i]; }
float3 color = 0., lean = 0.;
float rough = 0., ao = 0., high = 0.;
[unroll] for (i=0;i<6;++i)
{
    float s = stand[i]/max(all,.0001);
    color += s*hue[i]*g[i].tint;
    lean += s*g[i].lean; rough += s*g[i].rough; ao += s*g[i].ao; high += s*g[i].high;
}
color *= country.rgb/max(mean,.05);
// Moss and low green are darker than the bare soil beside them, and a wood's floor is brown with humus and lies in the crowns' shade.
color *= 1.-.42*saturate(.82*sown+.6*mossy);
color *= lerp(1.,float3(.66,.61,.56),litter*(1.-bed)*(1.-layers.r)*(1.-smoothstep(300.,1500.,far)));
float rock = stand[0]/max(all,.0001), sand = stand[2]/max(all,.0001);

// Broad drifts of light and dark that no picture of the patch is fine enough to hold, close by only.
float mottle = Tone.At(P,1900.,31.)*.6+Tone.At(P,430.,32.)*.4-.5;
color *= 1.+.34*mottle*(1.-smoothstep(300.,1500.,far));
// Bushes and tussocks past where they stand as plants: dark crowns with light between, denser where it is damp; one tone where they are
// too small to tell apart. And the drier swells and damper hollows of the middle sizes.
[branch] if (StandOn>.5 && far>120.)
{
    float bushy = saturate(w[3]*.7+w[5]*.35+w[4]*.3)*smoothstep(.25,.75,saturate(.40+.35*lush+1.5*sum))*lerp(1.,.45,Arid)*smoothstep(280.,620.,far);
    float seenBush = 1.-smoothstep(.16,.42,point1/5.);
    float crown = seenBush>.01 ? Tone.At(wide,520./K,91.)*.62+Tone.At(wide,230./K,92.)*.38 : .5;
    float scrub = bushy*lerp(.30,smoothstep(.55,.68,crown+.16*sum),seenBush);
    float strength = lerp(1.,.45,saturate(w[2]*1.4)); // (dunes stay calm)
    float m = clamp(sum,-.5,.5)*2.*strength;
    float3 dry = lerp(float3(1.20,1.10,.84),float3(1.14,1.02,.88),Arid), damp = lerp(float3(.66,.80,.66),float3(.82,.84,.88),Arid);
    color *= lerp(1.,m>0. ? dry : damp,saturate(abs(m))*.85);
    color *= 1.-.50*scrub;
    lean += middleLean*strength;
}
// Under standing grass the ground lies in its shade.
float blades = layers.a*(1.-litter)*standing;
color *= 1.-.36*blades;
// Where no blade is drawn any more the colour stands for the whole field, and a field is darker than its leaves: they shade one
// another, most of all seen from the side, a little even from straight above.
float aslant = 1.-saturate(abs(dot(normalize(Parameters.CameraVector),up)));
color *= 1.-layers.a*(1.-litter)*(1.-standing)*(1.-Arid)*lerp(.14,.44,aslant*aslant);
// Bare rock: beds of unlike stone where it was laid down, stains, and in moist country lichen and moss on what faces up.
[branch] if (rock>.02)
{
    float seenRock = rock*(1.-smoothstep(500.,2500.,far));
    float bedCm = height*100.+160.*(Tone.At(P,1900.,61.)-.5);
    float beds = Tone.At(float3(bedCm-TILE_CM*floor(bedCm/TILE_CM),0.,0.),310.,62.)*.6+Tone.At(float3(bedCm-TILE_CM*floor(bedCm/TILE_CM),0.,0.),85.,63.)*.4;
    float stain = Tone.At(P,520.,64.);
    color *= lerp(1.,(1.+lerp(.22,.62,Arid)*(beds-.5))*(1.+.30*(stain-.5)),seenRock);
    float lichen = smoothstep(.60,.74,Tone.At(P,90.,65.)*.6+Tone.At(P,24.,66.)*.4)*(1.-smoothstep(25.,90.,far));
    color = lerp(color,float3(.30,.31,.25),.45*lichen*seenRock*(1.-Arid));
    float moss = smoothstep(.56,.72,Tone.At(P,340.,67.)*.6+(1.-high)*.4)*smoothstep(.55,.85,level)*country.g/max(country.r,.01);
    color = lerp(color,float3(.052,.068,.020),.75*saturate(moss)*seenRock*(1.-Arid)*smoothstep(.35,.75,1.-abs(2.*rock-1.)*.6));
}

// The woods past the last tree that is drawn as one: crowns, their light tops and dark gaps.
// (Nearer too, where none stand yet or never will be drawn: the ship may be faster than the planting. PlanetCountryGround.inl keeps the map.)
float gone = smoothstep(.70*Reach.y,Reach.y,far);
[branch] if (StandOn>.5 && far<Reach.y && far>250.)
{
    float2 cell = (StandGrid.xy+saturate(UV3)*StandGrid.z)*64.-.5, part = frac(cell);
    int2 at = int2(floor(cell));
    float stand = lerp(lerp(TStanding.Load(int3(at&63,0)).r,TStanding.Load(int3((at+int2(1,0))&63,0)).r,part.x),
        lerp(TStanding.Load(int3((at+int2(0,1))&63,0)).r,TStanding.Load(int3((at+int2(1,1))&63,0)).r,part.x),part.y);
    gone = max(gone,(1.-stand)*smoothstep(250.,600.,far));
}
float woods = country.a*gone;
[branch] if (woods>.004)
{
    float footprint = far*.0011;
    float4 crown = Tone.AtGrad(P,1150.,41.);
    float4 clump = Tone.AtGrad(P,5200.,42.);
    float seen = 1.-smoothstep(3.,9.,footprint);
    float seenClump = 1.-smoothstep(14.,42.,footprint);
    float tops = .5+(crown.w-.5)*seen+.8*(clump.w-.5)*seenClump;
    float t = saturate(W.g)*2.;
    float3 dark = t<1. ? lerp(float3(.016,.030,.014),float3(.026,.052,.013),t) : lerp(float3(.026,.052,.013),float3(.017,.044,.009),t-1.);
    float3 pale = t<1. ? lerp(float3(.030,.045,.018),float3(.056,.084,.022),t) : lerp(float3(.056,.084,.022),float3(.034,.066,.014),t-1.);
    float closed = smoothstep(.30,.62,country.a*.8+.45*(tops-.5)+.12);
    float share = lerp(woods,gone*closed,seenClump);
    color = lerp(color,lerp(dark,pale,saturate(tops)),share);
    lean = lerp(lean,-(.55*crown.xyz*seen+.5*clump.xyz*seenClump),share);
    rough = lerp(rough,.92,share);
    ao = lerp(ao,.62+.38*saturate(tops*1.3),share);
    rock *= 1.-share; sand *= 1.-share;
}

// Snow, what fell long ago and what is falling now: it stays off steep faces and fills the low places.
float fresh = saturate(SurfaceWater.y)*smoothstep(.70,.86,level);
float cover = saturate(max(snow,fresh));
float drift = Tone.At(P,2300.,51.)*.6+Tone.At(P,600.,52.)*.4;
cover = smoothstep(.36,.64,cover+.40*(drift-.5)*(1.-smoothstep(2000.,9000.,far))+.30*(.5-high)*(1.-smoothstep(60.,400.,far)))*step(.004,cover);
[branch] if (cover>.004)
{
    FGrain s = c.Read(TSnowD,TSnowN,TSnowA,TRockDSampler,2.,.6);
    color = lerp(color,float3(.80,.83,.87)*lerp(1.,s.tint,.5)*(.95+.1*drift),cover);
    lean = lerp(lean,s.lean*.8,cover);
    rough = lerp(rough,.62,cover);
    ao = lerp(ao,lerp(1.,s.ao,.5),cover);
    rock *= 1.-cover; sand *= 1.-cover;
}

// Wet ground: beside rivers and in the wash of the sea, and after rain, with water standing in the low grain.
float bank = (WA*255.-128.)*.02;
float shore = max(1.-smoothstep(.02,.45,bank),(1.-smoothstep(.15,.9,height))*sand*(1.-Arid));
float rain = saturate(SurfaceWater.x);
float dries = Running>.5 ? saturate(rain*1.25-.35*high*(1.-rain)) : rain; // (what stands high dries first)
float damp = saturate(max(shore,dries*(1.-.5*cover)));
color *= lerp(1.,lerp(.52,.80,cover),damp);
rough = lerp(rough,lerp(.42,.30,sand),damp*.8);
// Puddles fill from the lowest grain up and drain last where it is level; between showers dust settles on what faces the sky.
float hollow = .55*(1.-high)+.45*(1.-Tone.At(P,520.,53.));
// (In a downpour they grow together on level ground. After it the ground dries from its high grain down, and the pools last.)
float stands = saturate(SurfaceState.x), pour = Running*smoothstep(.55,1.,rain);
float pool = max(.6*rain,stands)*smoothstep(lerp(.980,.965,pour),.996,level)*(1.-smoothstep(25.,140.,far))*(1.-cover);
pool = smoothstep(.78-(.42+.24*pour)*pool,.88-(.42+.24*pour)*pool,hollow)*step(.01,pool);
color *= lerp(1.,.62,pool);
// (Falling drops break the skin: what it shows is smeared, and under a storm there is little to show. The mirror still holds the open sky.)
float struck = Running*smoothstep(0.,.6,saturate(SurfaceWater.w)), storm = Running*saturate(SurfaceState.z);
rough = lerp(rough,lerp(.05,.32,struck),pool);
// Water running off the slopes into them, along the fall of the drawn face.
float4 runs = 0.; float3 runLean = 0.;
[branch] if (rain>.02 && Running>.5 && far<110. && cover<.95)
{
    FRill rill;
    float3 down = N*dot(N,up)-up; // (up, laid into the face and turned about: it points down the fall)
    float steep = length(down)/max(level,.05);
    if (c.wall > .5)
    {
        // On a wall: along it and down it.
        float along = (c.alongU > .5 ? c.at.x+c.corner.x-2000.*floor(c.corner.x/2000.) : c.at.y+c.corner.y-2000.*floor(c.corner.y/2000.))*TileM;
        runs = rill.Run(float2(along,-c.rise*TileM),float2(0.,1.),min(steep,3.),high,rain,View.GameTime,far);
        runLean = (c.alongU > .5 ? AxisU.rgb : AxisV.rgb)*runs.y-up*runs.z;
    }
    else
    {
        float2 fall = float2(dot(down,AxisU.rgb),dot(down,AxisV.rgb));
        fall /= max(length(fall),1.e-4);
        runs = rill.Run((c.corner-2000.*floor(c.corner/2000.)+c.at)*TileM,fall,steep,high,rain,View.GameTime,far);
        runLean = AxisU.rgb*runs.y+AxisV.rgb*runs.z;
    }
    runs *= 1.-cover; runs.x *= 1.-pool;
    float wetted = saturate(runs.x/.3); runs.x = saturate((runs.x-.3)/.7); // (the damp margin, and the water itself)
    color = color*lerp(1.,.80,wetted)*lerp(1.,.78,runs.x)+.11*runs.w;
    rough = lerp(lerp(rough,rough*.75,wetted),lerp(.06,.22,struck),runs.x*(1.-.6*runs.w));
}
float dust = saturate(SurfaceState.y)*smoothstep(.45,.85,level)*(1.-damp)*(1.-cover)*(.55+.45*high);
// (On a green world that is a paler bloom on bare soil and stone; leaves and grass shed it, and a wood keeps its floor dark.)
dust *= lerp((1.-saturate(country.a*1.4))*(1.-.85*layers.a)*.5,1.,Arid);
color = lerp(color,lerp(color*1.15+.02,float3(.47,.31,.18),Arid),.55*dust);
rough = lerp(rough,.95,dust);
lean *= 1.-.9*max(pool,runs.x);
lean += runLean*runs.x;

#include_way

float strong = lerp(1.25,1.,saturate(size));
Normal = normalize(N+lean*strong-N*dot(lean*strong,N)*.6);
AO = saturate(ao*(1.-.6*hollow3));
Rough = clamp(rough,.05,1.);
SpecularLevel = lerp(.34,.24,sand);
// Far off the grain is finer than a pixel and only its mirror is left, a white sheen at flat angles. Real ground shades it away.
SpecularLevel *= lerp(1.,.12,smoothstep(12.,140.,far)*(1.-damp)*(1.-pool)*(1.-cover));
SpecularLevel *= 1.-.65*storm*max(max(pool,runs.x),.6*damp);
Emissive = 0.;
[branch] if (Probe>.5 && Probe<3.5)
{
    // 1 the colour alone, 2 which way it faces beside the drawn face and (blue) how wrong the place on the patch is, 3 shade, roughness and share of the wall: lit as level ground.
    color = Probe<1.5 ? color : Probe<2.5 ? float3(saturate(dot(Normal,drawn)),saturate(dot(N,drawn)),saturate(length(ddx(patchM)-ddx(besideM))/max(length(ddx(besideM)),1.e-5))) : float3(AO,Rough,c.wall);
    Normal = up; AO = 1.; Rough = .9;
}
return max(color,.002);
