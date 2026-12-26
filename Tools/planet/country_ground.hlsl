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

// What stands on the ground, as a picture lying on it: as much longer as the ground is seen flatter, along fixed ways, two at a time, that do not turn
// with the eye (they would swim), by the slope the eye meets and not by the level.
struct FUpright
{
    float3 along0, along1, across0, across1, lift; float into, step0, more;
    void Set(float3 toEye, float3 N, float3 up, float3 axisU, float3 axisV, float tall)
    {
        float2 view = float2(dot(toEye,axisU),dot(toEye,axisV));
        float turn = atan2(view.y,view.x)*(16./3.14159265), first = floor(turn), longer = clamp(log2(tall/max(abs(dot(toEye,N)),.015)),0.,3.);
        into = smoothstep(.15,.85,turn-first); step0 = floor(longer); more = longer-step0; lift = up;
        along0 = axisU*cos(first*(3.14159265/16.))+axisV*sin(first*(3.14159265/16.)); along1 = axisU*cos((first+1.)*(3.14159265/16.))+axisV*sin((first+1.)*(3.14159265/16.));
        across0 = cross(up,along0); across1 = cross(up,along1);
    }
    float At(FPlanetTone Tone, float3 P, float size, float salt)
    {
        float cells = floor(TILE_CM/size+.5), two[2] = {0.,0.};
        [unroll] for (int d=0;d<2;++d)
        {
            float3 along = d==0 ? along0 : along1; float x = dot(P,round(cells*(d==0 ? across0 : across1))); float2 one;
            [unroll] for (int z=0;z<2;++z)
            {
                float part = exp2(-(step0+z)); // (whole numbers of cells round the tile, or a seam runs through the country)
                one[z] = Tone.At(float3(x,dot(P,round(cells*part*along)),dot(P,round(cells*part*lift)))/cells,size,salt+z);
            }
            two[d] = lerp(one.x,one.y,more);
        }
        return lerp(two[0],two[1],into)-.5;
    }
};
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
    float alongU;   // how much of it is laid along u; the rest along v
    float size0, size1, fade; // the two sizes, as powers, and how far into the second

    // Whole-number turns keep the pattern joined from patch to patch: 3-4-5 triangles.
    float2 Turn(float2 p, float which) { return which < .5 ? p : which < 1.5 ? float2(3.*p.x+4.*p.y, 3.*p.y-4.*p.x)*.2 : float2(4.*p.x-3.*p.y, 4.*p.y+3.*p.x)*.2; }
    float2 Back(float2 g, float which) { return which < .5 ? g : which < 1.5 ? float2(3.*g.x-4.*g.y, 3.*g.y+4.*g.x)*.2 : float2(4.*g.x+3.*g.y, 4.*g.y-3.*g.x)*.2; }

    void Side(Texture2D D, Texture2D N, Texture2D A, SamplerState S, float span, float w, float from, float on, float onX, float onY, float3 axis, inout FGrain g)
    {
        float2 uv = float2(from - span*floor(from/span) + on, -rise)/span, dx = float2(onX,-riseX)/span, dy = float2(onY,-riseY)/span;
        g.tint += w*Texture2DSampleGrad(D,S,uv,dx,dy).rgb;
        float2 n = Texture2DSampleGrad(N,S,uv,dx,dy).rg*2.-1.;
        g.lean += w*(axis*n.x - up*n.y);
        float4 a = Texture2DSampleGrad(A,S,uv,dx,dy);
        g.ao += w*a.r; g.rough += w*a.g; g.high += w*a.a;
    }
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
        [branch] if (wall*alongU > .005) { Side(D,N,A,S,span,much*wall*alongU,corner.x,at.x,atX.x,atY.x,axisU,g); }
        [branch] if (wall*(1.-alongU) > .005) { Side(D,N,A,S,span,much*wall*(1.-alongU),corner.y,at.y,atX.y,atY.y,axisV,g); }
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
// (The share of the ground a wood covers as seen from here, at a crown's trunk: the crown's own place on the patch's picture.)
#define CROWN_WOOD Texture2D CrownMap, SamplerState CrownPoints, float2 hereUV, float2 cellUV, float2 mapTexels, float aslantBy,
#define CROWN_STANDS(u,v) saturate(1.30*(1.-exp(-aslantBy*Texture2DSampleLevel(CrownMap,CrownPoints,(saturate(hereUV-float2(u,v)*cellUV)*(mapTexels-1.)+.5)/mapTexels,0.).a)))
#include_crowns
#include_tufts
#include_grain
float far = Dist*.01;
float2 edgeUV = (UV3*(Texels-1.)+.5)/Texels;
float4 finer = Texture2DSample(TDetail,TDetailSampler,edgeUV);
float2 countryUV = (UV3*(CountryTexels-1.)+.5)/CountryTexels;
float4 country = Texture2DSample(TCountry,TDetailSampler,countryUV);
float4 layers = Texture2DSample(TLayers,TDetailSampler,countryUV);
// Past the patch's edge hangs the strip that closes the gap to a coarser neighbour. The pictures end at the edge, and their last row
// drawn down a strip is a fan of straight stripes: there only their broad means count, and the light falls on the drawn face.
float2 past = max(-UV3,UV3-1.);
float strip = step(.00001,max(past.x,past.y))*(1.-step(.9,W.r)); // (the rock skin may lean out over the edge)
[branch] if (strip>.5)
{
    finer = Texture2DSampleLevel(TDetail,TDetailSampler,edgeUV,4.);
    country = Texture2DSampleLevel(TCountry,TDetailSampler,countryUV,3.);
    layers = Texture2DSampleLevel(TLayers,TDetailSampler,countryUV,3.);
}
// Finer pictures of the same patch come in over half a second: what stood there before goes on until then.
[branch] if (Blend<.999)
{
    float2 there = OldWindow.xy+UV3*OldWindow.z; // (a patch that takes the place of a larger one: which part of that one's pictures it covers)
    float2 oldUV = (there*(TexelsOld-1.)+.5)/TexelsOld, oldCountryUV = (there*(CountryTexelsOld-1.)+.5)/CountryTexelsOld;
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
float hangs = (1.-skin)*(1.-smoothstep(.30,.50,abs(dot(drawn,up))))*(1.-smoothstep(.55,.75,dot(drawn,N)));
N = normalize(lerp(N,drawn,max(hangs,strip*(1.-smoothstep(.80,.97,dot(drawn,N))))));
[branch] if (skin>.5) { N = normalize(VN); }
float level = dot(N,up);
float height = UV2.y;
float3 P = Tone.TileF3(fmod(WP.rgb,TILE_CM*.01)*100.+patchM*100.);
// The country's points lie tens of metres apart, and far off the rim of a clearing runs smooth from one to the next. Looked up a little
// aside, by the width of a stand and of a tree, it breaks into tongues, islands and single crowns as the planted one does.
[branch] if (StandOn>.5 && far>1800. && max(skin,strip)<.5)
{
    float3 loose = Tone.TileF3(fmod(WP.rgb,TILE_CM*.08)*12.5+patchM*12.5);
    float2 asideM = 95.*float2(Tone.At(loose,2400.,95.)-.5,Tone.At(loose,2400.,96.)-.5)+58.*float2(Tone.At(P,2600.,97.)-.5,Tone.At(P,2600.,98.)-.5);
    float2 there = saturate(UV3+smoothstep(1800.,4200.,far)*asideM/max(Grid.z*TileM,1.));
    float2 thereUV = (there*(CountryTexels-1.)+.5)/CountryTexels, wideX = ddx(countryUV), wideY = ddy(countryUV);
    float4 other = Texture2DSampleGrad(TCountry,TDetailSampler,thereUV,wideX,wideY);
    country = float4(other.rgb*other.rgb,other.a);
    layers = Texture2DSampleGrad(TLayers,TDetailSampler,thereUV,wideX,wideY);
}

FCountry c;
c.corner = Grid.xy;
c.at = UV3*Grid.z;
c.atX = ddx(c.at); c.atY = ddy(c.at);
c.rise = (GridW + dot(patchM-PatchOffsetM.rgb,Up.rgb))/TileM;
c.riseX = ddx(c.rise); c.riseY = ddy(c.rise);
c.axisU = AxisU.rgb; c.axisV = AxisV.rgb; c.up = up;
// (On the rock skin the face as it is drawn decides: at a broken edge the rounded one leans, and the scan ran down the side in streaks.)
float3 laid = skin>.5 && dot(drawn,drawn)>.5 ? normalize(lerp(N,drawn*(dot(drawn,N)<0. ? -1. : 1.),.75*(1.-smoothstep(60.,220.,far)))) : N;
float2 side = abs(float2(dot(laid,AxisU.rgb),dot(laid,AxisV.rgb)));
// (How steep it is decides, not how squarely it faces one side of the grid: slopes that face a corner used to be painted from above up
// to the upright, and the rock ran down them in streaks. Where a face turns from one side to the other the two cross over.)
c.alongU = smoothstep(-.10,.10,side.y-side.x);
c.wall = smoothstep(.60,.76,sqrt(saturate(1.-dot(laid,up)*dot(laid,up))));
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
    float enters = smoothstep(120.,220.,far);
    [unroll] for (int k=0;k<5;++k)
    {
        float shown = (1.-smoothstep(.14,.40,point1/across[k]))*(1.-smoothstep(5.,14.,across[k]/texelM))*(k<2 ? smoothstep(120.,320.,far) : enters);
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
// Close by too: from metre to metre the shares of sand and stones changed softly, and dry plains wore round spots of one size, light and dark
// by turns. Wind leaves sheets and tongues with a frayed edge, small ones about the great.
[branch] if (Arid>.5 && far<240. && w[1]+w[2]>.02)
{
    float loose = w[1]+w[2], share = w[1]/loose;
    float frayed = .85*(tuftWide-.5)+.55*(tuft-.5)+.35*(Tone.At(P,95.,39.)-.5);
    w[1] = loose*lerp(share,smoothstep(.36,.64,share+frayed),sqrt(saturate(4.*share*(1.-share)))*(1.-smoothstep(120.,240.,far)));
    w[2] = loose-w[1];
}
// Under trees too the floor is no one brown: fern, bilberry and moss stand in patches of the middle sizes, close by of a stride's width.
[branch] if (StandOn>.5 && w[4]>.01)
{
    float beds = lerp((tuftWide*.6+tuft*.4-.5)*.8,sum,smoothstep(120.,260.,far));
    float under = (1.-Arid)*saturate(country.a*1.6)*(.55+.40*smoothstep(-.12,.12,beds));
    // (Close by the ferns themselves stand there, and between them lies brown litter; the green is theirs as far as they are drawn.)
    country.rgb = lerp(country.rgb,float3(.060,.070,.027),lerp(.22,1.,smoothstep(45.,190.,far))*under*w[4]/max(w[0]+w[1]+w[2]+w[3]+w[4]+w[5],.001));
    // (It stays litter: counted as grass it was opened up like a meadow below, and the floor of every wood lay there as bare mud.
    // Where nothing of the litter can be made out any more it reads as low green.)
    float asGreen = under*smoothstep(160.,420.,far); w[3] += asGreen*w[4]; w[4] *= 1.-asGreen;
}
// How light each is beside the others; the patch's own colour is the mean of them.
// (FieldTone.z, dry soil.) Where the land as a whole is no longer green its plants are straw, its soil a dull brown and little creeps over it. With the
// green of a wet meadow in the mean, the mean came out right and the steppe wore pink soil and patches of lime, each with an edge like spilt paint.
float parched = FieldTone.z*(1.-Arid)*(1.-smoothstep(.88,1.06,country.g/max(country.r,.01)))*(1.-smoothstep(.02,.20,country.a));
const float3 hue[6] = {float3(.92,.94,.97),float3(1.08,1.05,1.02),float3(1.65,1.42,1.12),lerp(float3(.80,1.10,.62),float3(1.03,.98,.73),parched),lerp(float3(.78,.60,.44),float3(.90,.76,.56),parched),lerp(float3(.86,.70,.56),float3(.90,.78,.63),parched)};
const float bold[6] = {.97,.72,.55,.66,.72,.62};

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
float ragged = parched>.01 ? .34*(Tone.At(P,38.,38.)-.5)+.22*(Tone.At(P,11.,39.)-.5) : 0.; // (a crust breaks up toward its rim, plate by plate)
float sown = near*w[5]*smoothstep(.62-.22*lush-.06*parched,.74-.18*lush+.16*parched,creep+parched*ragged)*(1.-.55*parched);
float fallen = near*(w[5]-sown)*smoothstep(.50-.14*parched,.66+.08*parched,Tone.At(P,190.,37.)*.6+tuftWide*.4+parched*ragged); // (straw and dead stalks blow together there)
w[3] += .82*sown; w[4] += .60*fallen; w[5] -= .82*sown+.60*fallen;
float mossy = near*w[4]*smoothstep(.54-.10*bed,.70-.12*bed,Tone.At(P,340.,38.)*.55+tuft*.45)*max(lush,.7*bed);
w[3] += .6*mossy; w[4] -= .6*mossy;
float pebble = near*w[5]*smoothstep(.60-.18*parched,.78-.06*parched,Tone.At(P,150.,35.)*.55+tuftWide*.45+parched*ragged);
w[1] += .7*pebble; w[5] -= .7*pebble;

FGrain g[6];
[unroll] for (i=0;i<6;++i) { g[i] = (FGrain)0; }
[branch] if (w[0]>.02) { g[0] = c.Read(TRockD,TRockN,TRockA,TRockDSampler,2.,bold[0]); }
[branch] if (w[1]>.02) { g[1] = c.Read(TStonesD,TStonesN,TStonesA,TRockDSampler,1.,bold[1]); }
[branch] if (w[2]>.02)
{
    g[2] = c.Read(TSandD,TSandN,TSandA,TRockDSampler,1.,bold[2]);
    // (Dry sand is not rippled all over at one strength: the wind lays fields of ripples, and smooth sand between them.)
    float field = smoothstep(.34,.66,.65*Tone.At(P,1700.,40.)+.35*tuftWide), kept = lerp(1.,lerp(.30,.80,field),Arid);
    g[2].lean *= kept; g[2].tint = lerp(lerp(g[2].tint,1.,.6),g[2].tint,kept);
}
[branch] if (w[3]>.02) { g[3] = c.Read(TPlantsD,TPlantsN,TPlantsA,TRockDSampler,1.,bold[3]); }
[branch] if (w[4]>.02) { g[4] = c.Read(TLitterD,TLitterN,TLitterA,TRockDSampler,1.,bold[4]); }
[branch] if (w[5]>.02) { g[5] = c.Read(TSoilD,TSoilN,TSoilA,TRockDSampler,1.,bold[5]); }

// What crept over soil or litter has the colour of moss on just that ground. Measured by the tables above it came out nearly twice as
// green as the brown it lies on, and blue: mint-coloured patches on the floor of every wood.
float3 ownGreen = lerp(hue[3],mean*lerp(float3(1.05,1.24,.62),float3(1.04,1.06,.84),parched),saturate((.82*sown+.6*mossy)/max(w[3],.001)));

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
    color += s*(i==3 ? ownGreen : hue[i])*g[i].tint;
    lean += s*g[i].lean; rough += s*g[i].rough; ao += s*g[i].ao; high += s*g[i].high;
}
color *= country.rgb/max(mean,.05);
// Moss and low green are darker than the bare soil beside them, and a wood's floor is brown with humus and lies in the crowns' shade.
color *= 1.-.42*saturate(.82*sown+.6*mossy);
color *= lerp(1.,float3(.66,.61,.56),litter*(1.-bed)*(1.-layers.r)*(1.-smoothstep(300.,1500.,far)));
float rock = stand[0]/max(all,.0001), sand = stand[2]/max(all,.0001);

// Broad drifts of light and dark that no picture of the patch is fine enough to hold, close by only.
float mottle = Tone.At(P,1900.,31.)*.6+Tone.At(P,430.,32.)*.4-.5;
if (FieldTone.x>.001) { mottle *= 1.-saturate(layers.a*1.2)*smoothstep(.55*Reach.x,Reach.x,far); } // (a field has tufts there, and no blots)
color *= 1.+lerp(.34,.07,sand)*mottle*(1.-smoothstep(300.,1500.,far)); // (on a dune it read as smudges out of focus)
// Bushes past where they stand as plants: dark crowns with a lit side, one tone where they are too small to tell apart. They stand
// where they are planted, about the woods (in dry country all over it); the open heath's own low plants are in the patch's colour. A
// meadow has only its tussocks, soft: drawn like bushes they lay on every field as spots. And the drier swells and damper hollows.
[branch] if (StandOn>.5 && far>120.)
{
    float bushy = saturate(w[3]*.7+w[5]*.35+w[4]*.3)*smoothstep(.25,.75,saturate(.40+.35*lush+1.5*sum))*lerp(1.,.45,Arid)*smoothstep(280.,620.,far);
    float planted = lerp(smoothstep(.02,.30,country.a),1.,Arid);
    float seenBush = 1.-smoothstep(.16,.42,point1/5.);
    float4 round5 = seenBush>.01 ? Tone.AtGrad(wide,520./K,91.) : float4(0.,0.,0.,.5);
    float crown = seenBush>.01 ? round5.w*.62+Tone.At(wide,230./K,92.)*.38 : .5;
    float scrub = planted*bushy*lerp(.30,smoothstep(.55,.68,crown+.16*sum),seenBush);
    color *= 1.+.30*(crown-.5)*(1.-planted)*layers.a*smoothstep(120.,320.,far);
    float sandy = saturate(w[2]*1.4/max(w[0]+w[1]+w[2]+w[3]+w[4]+w[5],.001)), strength = lerp(1.,.15,sandy); // (dunes stay calm)
    float m = clamp(sum,-.5,.5)*2.*strength;
    float3 dry = lerp(float3(1.20,1.10,.84),float3(1.14,1.02,.88),Arid), damp = lerp(float3(.66,.80,.66),float3(.82,.84,.88),Arid);
    color *= lerp(1.,m>0. ? dry : damp,saturate(abs(m))*.85);
    color = lerp(color*(1.-.50*scrub),lerp(color,lerp(float3(.017,.021,.010),float3(.036,.044,.019),saturate(.5+1.6*(crown-.62))),.80*scrub),1.-Arid);
    lean -= round5.xyz*.30*scrub*seenBush*(1.-Arid);
    lean += middleLean*strength;
    // What sand has instead: low ripples of the wind, long across it and bending, in three sizes. Round blotches made it look blurred.
    [branch] if (sandy>.05)
    {
        const float crest[3] = {11.,29.,75.};
        float swing = (Tone.At(wide,260.*(100./K),104.)-.5)*80.*(100./K);
        [unroll] for (int s=0;s<3;++s)
        {
            float shown = sandy*(1.-smoothstep(.12,.34,point1/crest[s]))*smoothstep(120.,260.,far);
            [branch] if (shown>.01)
            {
                float4 one = Tone.WindBed(wide,crest[s]*(100./K),.22,107.+s,swing);
                lean -= shown*.040*one.xyz;
                color *= 1.+shown*.09*(one.w-.5);
            }
        }
    }
}
// Under standing grass the ground lies in its shade.
float blades = layers.a*(1.-litter)*standing;
color *= 1.-.36*blades;
// Where no blade is drawn any more the colour stands for the whole field, and a field is darker than its leaves: they shade one
// another, most of all seen from the side, a little even from straight above.
float aslant = 1.-saturate(abs(dot(normalize(Parameters.CameraVector),up)));
// Measured in the game from 30 m: a real field with its grass, .13; the paint right behind the last blade, .28 and even: a dark round lay about the
// ship wherever it flew. Part of that was the grass, which lost the light of the sky with distance (build_groundcover.py); the rest is taken here:
// the paint begins about as dark as a field is, with its tufts and pale gaps, and eases toward the open country's mean.
float blooming = 1.-smoothstep(.84,1.02,far/max(Reach.x,1.));
float field = saturate(layers.a*1.2)*(1.-litter)*(1.-blooming)*(1.-Arid);
// (FarTuft: where the drawn blades begin to thin out and where the last one stands, and a plant's height, all in metres; 0: none.) Past them single tufts are looked
// for along the view. They are a factor round 1 on the paint: its colour and lightness stay, and beyond the last tuft nothing changes.
float3 tufted = 1.; float tuftShare = 0.;
[branch] if (field>.004 && FarTuft.y>1. && far>FarTuft.x)
{
    float3 toEye = normalize(Parameters.CameraVector); FFarTufts blades;
    blades.Look(c.corner,c.at,float3(dot(toEye,AxisU.rgb),dot(toEye,AxisV.rgb),dot(toEye,N)),TileM,field,FarTuft.z,point1,blades.Lush(c.corner,c.at),far,FarTuft.x,FarTuft.y);
    tuftShare = blades.share;
    tufted = lerp(1.,blades.tone*lerp(TuftLow,TuftHigh,blades.high)/max(lerp(TuftLow,TuftHigh,blades.mean),.001),blades.share*field);
}
[branch] if (field>.004 && FieldTone.x<=.001)
{
    float clumps = smoothstep(.34,.64,Tone.At(P,1900.,31.)*.5+Tone.At(P,610.,33.)*.5);
    float shade = far<2500. ? lerp(.58,.64,saturate(log2(max(far,160.)/160.)/3.97)) : lerp(.64,.74,saturate(log2(far/2500.)/3.58));
    color *= lerp(1.,shade*lerp(1.36,.64,clumps)*lerp(1.06,.94,aslant*aslant),field);
}
// (FieldTone: how light it begins, how far its tufts stand out.) Measured where real grass stands, from 15 and from 30 m: half as light as the paint
// above, and its light and dark lies in the finest spots one can make out, less in each larger size. The paint had two sizes, 19 and 6 m, twice as
// light here as there: dark smears out of focus from the last blade to the horizon.
// A tuft stands up, so on the ground its picture is as much longer as the ground is seen flatter: drawn along fixed ways, two at a time, that do not
// turn with the eye, and by the slope and not the level, or the far side of a valley ran down in streaks. Patches of the turf lie flat. Each size as long as it is some points wide.
[branch] if (field>.004 && FieldTone.x>.001)
{
    float3 toEye = normalize(Parameters.CameraVector);
    float2 view = float2(dot(toEye,AxisU.rgb),dot(toEye,AxisV.rgb));
    float turn = atan2(view.y,view.x)*(16./3.14159265), first = floor(turn), into = smoothstep(.15,.85,turn-first), tufts = 0.;
    float longer = clamp(log2(.5/max(abs(dot(toEye,N)),.015)),0.,3.), step0 = floor(longer), more = longer-step0;
    const float stands[2] = {60.,190.}, bold2[2] = {1.9,1.3};
    [unroll] for (int q=0;q<2;++q)
    {
        float shown = (1.-smoothstep(.22,.60,point1*100./stands[q]))*(1.-tuftShare); // (not both these and the tufts)
        [branch] if (shown>.01)
        {
            float cells = floor(TILE_CM/stands[q]+.5);
            [unroll] for (int d=0;d<2;++d)
            {
                float a = (first+d)*(3.14159265/16.);
                float3 along = AxisU.rgb*cos(a)+AxisV.rgb*sin(a), X = round(cells*cross(up,along));
                float2 one;
                [unroll] for (int z=0;z<2;++z)
                {
                    float part = exp2(-(step0+z)); // (whole numbers of cells round the tile, or a seam runs through the country)
                    one[z] = Tone.At(float3(dot(P,X),dot(P,round(cells*part*along)),dot(P,round(cells*part*up)))/cells,stands[q],141.+4.*q+z);
                }
                tufts += (d==0 ? 1.-into : into)*shown*bold2[q]*(lerp(one.x,one.y,more)-.5);
            }
        }
    }
    const float lies[3] = {520.,1450.,4100.}, much3[3] = {.80,.62,.50};
    [unroll] for (int k=0;k<3;++k)
    {
        float points = point1*100./lies[k], shown = 1.-smoothstep(.20,.55,points);
        [branch] if (shown>.01) { tufts += lerp(.35,1.,smoothstep(.03,.12,points))*shown*much3[k]*(Tone.At(P,lies[k],151.+k)-.5); }
    }
    float shade = far<2500. ? lerp(FieldTone.x,.64,saturate(log2(max(far,160.)/160.)/3.97)) : lerp(.64,.74,saturate(log2(far/2500.)/3.58)); // (evenly by doublings: no ring)
    float3 heads = lerp(float3(.93,1.02,1.03),float3(1.08,1.02,.88),saturate(.5+tufts)); // (the heads are dry and pale, what lies between them green and in the shade)
    color *= lerp(1.,shade*exp(clamp(2.*FieldTone.y*tufts,-1.3,.8)-.05*FieldTone.y)*heads,field);
}
color *= tufted;
// (FieldGrain: how far light and dark of single points stand apart where the last blade ends, x 0: none; how wide a grain is, in picture points; where the blades end, in metres.
// GrainHue: what the paint's red and blue are multiplied by against its green to have the drawn grass's hue, the lightness kept, and how much of that is done.) The groups of blades sink one by one from .70 of the way to their end.
// Beyond, the grain goes by the size a tuft of half a metre has on the screen, one point at 480 m: near grass averaged by twos keeps .62 of its speckle at every doubling (899_05,
// 899_08), and it runs out from two doublings to four (ended after the second one, a smooth strip stood
// before the far woods). Wherever grass is drawn, golden or green: by the paint's colour the dry meadows got none (red to green 1.16 to 1.26 there, 25 December).
float lens = clamp(ResolvedView.ViewSizeAndInvSize.x*abs(ResolvedView.ViewToClip[0][0])/1988.26,.5,2.), ended = FieldGrain.z*lens; // (as far_sward.py has it: a long lens carries the blades farther)
float turf = field;
[branch] if (turf>.004 && FieldGrain.x>.001 && far>.70*ended)
{
    float3 toEye = normalize(Parameters.CameraVector); FFieldGrain grain;
    float comes = turf*smoothstep(.70,.98,far/ended), smaller = max(log2(far/(480.*lens)),0.), slant = abs(dot(toEye,N));
    float3 like = color*float3(GrainHue.x,1.,GrainHue.y), sees = float3(.2126,.7152,.0722);
    color = lerp(color,like*dot(color,sees)/max(dot(like,sees),1e-5),GrainHue.z*comes*(1.-saturate(smaller/3.)));
    // (GrainSun: blades glow when one looks toward the sun, x at most and the narrower the larger y, and lie flat with it behind, z. 0: the paint's own light.)
    float toSun = -dot(toEye,ResolvedView.AtmosphereLightDirection[0].xyz);
    color *= 1.+comes*(GrainSun.x*pow(max(toSun,0.),GrainSun.y)-GrainSun.z*max(-toSun,0.));
    // (Looked at from above a tuft hides less of the next: .23 in 899_06 against .45.)
    float spread = FieldGrain.x*comes*pow(.62,smaller)*(1.-smoothstep(2.,4.,smaller))*lerp(1.,.5,smoothstep(.08,.60,slant));
    [branch] if (spread>.004) { color *= grain.Light(grain.At(c.corner,c.at,float2(dot(toEye,AxisU.rgb),dot(toEye,AxisV.rgb)),slant,far*.001006/(lens*TileM),FieldGrain.y),spread); }
}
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
float gone = StandOn>.5 ? saturate((far/Reach.y-.76)/.24) : smoothstep(.70*Reach.y,Reach.y,far); // (the quarter over which the trees grow fewer)
// Paint that comes in as fast as the trees go is half there among half the trees, and crowns showed on only a quarter to half of the wood (measured from 4,500 m
// at 7 to 9.5 km against trees to 12 km). With Reach.z the painted wood stands whole before the first tree goes, and the trees thin out over it.
if (Reach.z>.01 && StandOn>.5) { gone = smoothstep(Reach.z-.14,Reach.z,far/Reach.y); }
[branch] if (StandOn>.5 && gone<1. && far>250.)
{
    float2 cell = (StandGrid.xy+saturate(UV3)*StandGrid.z)*64.-.5, part = frac(cell);
    int2 at = int2(floor(cell));
    float stand = lerp(lerp(TStanding.Load(int3(at&63,0)).r,TStanding.Load(int3((at+int2(1,0))&63,0)).r,part.x),
        lerp(TStanding.Load(int3((at+int2(0,1))&63,0)).r,TStanding.Load(int3((at+int2(1,1))&63,0)).r,part.x),part.y);
    gone = max(gone,(1.-stand)*smoothstep(250.,600.,far));
}
float woods = country.a*gone;
[branch] if (woods>.004 && StandOn>.5)
{
    // What the trees that really stand there hide of the floor (woodRoof and canopyColour in PlanetSurface.cpp, the same numbers): more the
    // flatter one looks, to some twenty degrees; below that the lit sides of the crowns make up for it (measured in the game: planted woods keep their tone). Each crown by itself while it is wider than some points of the screen, then their share.
    float down = max(abs(dot(normalize(Parameters.CameraVector),up)),.05), aslant0 = min(sqrt(saturate(1.-down*down))/down,2.6);
    float roof = 1.-exp(-country.a*clamp(1.+2.2*sum,.15,2.)*(.45+.27*aslant0));
    // Tree by tree: each has its place, its width, its tone, a lit top and a shaded foot. (One noise cut off at a height was here before: the
    // crowns ran together into flat dark blots with a hard edge, a soldier's coat laid over the country.) Seen aslant a crown is longer on the
    // ground than it is wide: it stands.
    float seen = 1.-smoothstep(1.6,4.5,far*.0011);
    float share = gone*roof;
    if (FarShape.y>.001) { share *= 1.-saturate(FarShape.y*finer.b); } // (water and its banks lie open: the wood ends before them)
    float t = saturate(W.g)*2.;
    float3 dark = t<1. ? lerp(float3(.0095,.0120,.0062),float3(.0118,.0130,.0053),t) : lerp(float3(.0118,.0130,.0053),float3(.0100,.0132,.0048),t-1.);
    float3 pale = t<1. ? lerp(float3(.0160,.0190,.0092),float3(.0196,.0214,.0087),t) : lerp(float3(.0196,.0214,.0087),float3(.0170,.0218,.0078),t-1.);
    float3 mass = lerp(dark,pale,saturate(.5+.8*sum)), leaves = mass;
    [branch] if (seen>.004)
    {
        float tiles = max(round(7.6/TileM),1.);
        float2 whole = floor(c.corner/tiles), q = (c.corner-whole*tiles+c.at)/tiles, base = floor(q);
        float3 fromEye = -Parameters.CameraVector;
        float2 view = float2(dot(fromEye,AxisU.rgb),dot(fromEye,AxisV.rgb)); view /= max(length(view),.001);
        FFarCrowns trees;
        trees.Grow(TCountry,TDetailSampler,UV3,tiles/Grid.zz,CountryTexels.xx,.45+.27*aslant0,int(whole.x+base.x),int(whole.y+base.y),q.x-base.x,q.y-base.y,tiles*TileM,
            view.x,view.y,.7/down,1.+.55*(Tone.At(P,230.,42.)-.5)+.45*(Tone.At(P,95.,43.)-.5),1);
        float top = trees.high, shade = trees.shade;
        float edge = saturate(top/clamp(far*.0011*.35,.05,.5));
        float3 tree = lerp(dark,pale,saturate(.10+1.05*top))*lerp(.62,1.34,trees.lotA)*lerp(1.,lerp(float3(.86,.97,1.08),float3(1.16,1.04,.82),trees.lotB),.7);
        // Between them the ground in their shade; under a closed wood only dusk.
        float dusk = smoothstep(.45,.85,roof);
        color *= 1.-.45*shade*seen*gone*(1.-edge);
        leaves = lerp(mass,lerp(dark*.7,tree,edge),seen);
        share = gone*lerp(roof,max(edge,dusk),seen);
        lean = lerp(lean,(AxisU.rgb*trees.outU+AxisV.rgb*trees.outV)*.85*edge*seen,share);
    }
    [branch] if (seen<=.004) { lean = lerp(lean,0.,share); }
    // Past the last tree a wood is one tone here, where the trees in front of it still show light tops and dark gaps, and it was greyer than they
    // are. Its hue, from above and seen flat, is measured against trees in the same place; its grain is what is left of single crowns when a point of
    // the screen holds several: every size of clump, the wider the weaker, each until it is finer than a point.
    float3 paint = lerp(FarTone.rgb,FarFlat.rgb,saturate((aslant0-.6)/2.));
    [branch] if (FarGrain>.001 && far>900.)
    {
        const float wide[5] = {1300.,2700.,5600.,11600.,24000.}, much[5] = {1.,.62,.40,.27,.19}; // (cm)
        float point1 = far*.11/sqrt(down), n = 0.; float3 tilt = 0.;
        // (FarShape.x: a crown stands. Its grain lay flat on the ground, and from low down it was drawn out sideways into streaks.)
        [branch] if (FarShape.x>.5)
        {
            FUpright crowns; crowns.Set(normalize(Parameters.CameraVector),N,up,AxisU.rgb,AxisV.rgb,.8);
            [unroll] for (int q=0;q<2;++q)
            {
                float shown = much[q]*FarMix.x*(1.-smoothstep(.45,1.3,far*.11/(wide[q]*FarMix.z)));
                [branch] if (shown>.004) { n += 1.15*shown*crowns.At(Tone,P,wide[q],161.+4.*q); }
            }
        }
        // (FarMix: how strong the two finest sizes are, how strong the wide ones, and how much finer than a point a size may still be.)
        [unroll] for (int k=0;k<5;++k)
        {
            float shown = much[k]*(k<2 ? FarMix.x : FarMix.y)*(1.-smoothstep(.45,1.3,point1/(wide[k]*FarMix.z)))*(k<2 && FarShape.x>.5 ? 0. : 1.);
            [branch] if (shown>.004) { float4 one = Tone.AtGrad(P,wide[k],111.+k); n += shown*(one.w-.5); tilt += shown*one.xyz; }
        }
        float grain = FarGrain*(1.-seen);
        paint *= clamp(exp(2.6*grain*n)*(1.-.12*grain),.30,2.2); // (dark gaps are narrower and deeper than light tops)
        lean = lerp(lean,-.55*grain*tilt,share*(1.-seen));
    }
    leaves *= paint;
    color = lerp(color,leaves,share);
    rough = lerp(rough,.92,share);
    ao = lerp(ao,.87,share);
    rock *= 1.-share; sand *= 1.-share;
}
[branch] if (woods>.004 && StandOn<.5)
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
// Rock at the sea is black and slippery as far up as the swell reaches, green with weed at the waterline, and a pale crust of barnacles ends it above.
float reach = 1.15+1.5*Tone.At(P,1900.,71.)+.8*(Tone.At(P,260.,72.)-.5)+.5*(high-.5);
float splash = rock*(1.-Arid)*(1.-smoothstep(.72*reach,1.05*reach,height))*step(-6.,height)*(1.-smoothstep(900.,4000.,far)), weed = splash*(1.-smoothstep(.10,.55*reach,height));
float crust = rock*(1.-Arid)*smoothstep(.80*reach,1.0*reach,height)*(1.-smoothstep(1.1*reach,1.45*reach,height))*step(height,5.)*(1.-smoothstep(200.,900.,far));
color = lerp(color,color*.35+float3(.010,.017,.006),.75*weed);
color *= 1.+.22*crust*smoothstep(.35,.65,Tone.At(P,60.,73.));
shore = max(shore,splash*(1.-.3*weed));
// A tidal flat. The falling water leaves ripples in four sizes, stands in their troughs and in pools, and drains through threads that wind; weed lies in
// torn mats, and shells where the ripples end. (The picture of a patch knows its colours only from metre to metre, which alone looked smeared.)
float tideland = FarShape.z*(1.-Arid)*(1.-smoothstep(.80,1.25,height))*step(-2.5,height)*smoothstep(.9982,.9996,level)*(1.-rock)*(1.-smoothstep(900.,2600.,far));
float tidepool = 0.;
[branch] if (tideland>.01)
{
    const float crest[4] = {6.5,27.,150.,900.}, share[4] = {.42,.30,.30,.32}, rise4[4] = {.50,.30,.12,.05};
    float swing = (Tone.At(P,5200.,141.)-.5)*900., trough = 0.;
    float3 ribs = 0.;
    [unroll] for (int s=0;s<4;++s)
    {
        float shown = (1.-smoothstep(.13,.36,far*.11/crest[s]))*lerp(.25,1.,smoothstep(.36,.58,Tone.At(P,crest[s]*23.,142.+s)));
        [branch] if (shown>.01)
        {
            // (Crests are narrow and the troughs between them wide: the noise folded at its middle.)
            float4 one = Tone.WindBed(P,crest[s],.13,146.+s,swing*min(1.,crest[s]/300.));
            float fold = one.w*2.-1., edge4 = sqrt(fold*fold+.012);
            ribs += shown*rise4[s]*(fold/edge4)*one.xyz; trough += shown*share[s]*(edge4*1.5-.5);
        }
    }
    float basin = Tone.At(P,3300.,151.)*.55+Tone.At(P,870.,152.)*.45, broadly = Tone.At(P,14000.,153.);
    float thread = abs(Tone.At(P+swing,2300.,154.)-.5)+.35*abs(Tone.At(P,520.,155.)-.5);
    thread = (1.-smoothstep(.012,.050,thread))*smoothstep(.42,.60,broadly+.2*(basin-.5));
    float lows = basin+.55*trough+.10*(broadly-.5)-.10*saturate(height);
    tidepool = max(smoothstep(.575,.615,lows),.85*thread)*tideland;
    float dryer = smoothstep(-.10,.16,-trough+.35*(broadly-.5)+.25*saturate(height)-.06);
    // Weed: its edge torn, not blurred, and under it the mud's own colour.
    float green = smoothstep(.92,1.30,country.g/max(country.r,.01)), mat = smoothstep(.44,.56,green+.55*(Tone.At(P,390.,156.)-.5)+.45*(Tone.At(P,105.,157.)-.5));
    float3 mud = lerp(float3(.150,.126,.096),float3(.235,.198,.150),dryer)*lerp(.86,1.12,broadly);
    color = lerp(color,mud*lerp(.92,1.08,Tone.At(P,33.,158.)),tideland*lerp(.55,1.,saturate(4.*green*(1.-green)+green)));
    color = lerp(color,lerp(float3(.034,.043,.014),float3(.082,.090,.030),Tone.At(P,48.,159.)*.6+Tone.At(P,11.,160.)*.4),tideland*mat*.92);
    float shell = smoothstep(.80,.86,Tone.At(P,5.,161.))*smoothstep(.55,.70,Tone.At(P,700.,162.))*(1.-smoothstep(9.,26.,far));
    color = lerp(color,float3(.50,.46,.38),tideland*shell*(1.-mat)*(1.-tidepool));
    lean = lerp(lean,lean*.6+ribs*(1.-.7*mat),tideland);
    shore *= lerp(1.,1.-.62*dryer,tideland);
}
float rain = saturate(SurfaceWater.x);
float dries = Running>.5 ? saturate(rain*1.25-.35*high*(1.-rain)) : rain; // (what stands high dries first)
float damp = saturate(max(shore,dries*(1.-.5*cover)));
color *= lerp(1.,lerp(.52,.80,cover),damp);
rough = lerp(rough,lerp(.42,.30,sand),damp*.8);
color *= lerp(1.,.66,tidepool); rough = lerp(rough,.05,tidepool); lean *= 1.-.95*tidepool;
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

// A river that the mesh is too coarse to carry: the same water in the same place, dark and smooth, from orbit down to where the
// water's own surface takes over.
float river = finer.b*finer.b*(1.-hangs)*(1.-skin)*(1.-cover);
[branch] if (river>.003)
{
    float ruffle = Tone.At(P,900.,95.)*.6+Tone.At(P,260.,96.)*.4;
    color = lerp(color,lerp(float3(.014,.026,.026),float3(.030,.044,.038),ruffle),river);
    rough = lerp(rough,lerp(.10,.26,saturate(ruffle+.3*smoothstep(400.,6000.,far))),river);
    lean *= 1.-river; ao = lerp(ao,1.,river); damp = max(damp,river); sand *= 1.-river;
}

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
