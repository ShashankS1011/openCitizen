// Second half: how dense is the cloud at this point, and how much of the sky's light reaches it?
// In: PlaceM, EyeM, Found (from cloud_weather), SunDir, LightM (length along a shadow ray, 0 on the view ray), parameters.
// Out: Extinction (per metre), CloudAlbedo, SkyOpen, Glow (light made here, per metre: lightning inside the cloud).
float Rad = max(length(PlaceM), 1.);
float Alt = Rad - SeaM;
float3 Up = PlaceM / Rad;
float3 Air = float3(Up.x * MapTurn.x + Up.y * MapTurn.y, Up.y * MapTurn.x - Up.x * MapTurn.y, Up.z);
float3 AirM = Air * Rad;
float FarM = length(PlaceM - EyeM);
// Noise finer than a pixel (or than the stride along the ray) only makes grain: fade to coarser mips.
float SeeM = max(max(FarM * PixelRad, StrideM + FarM * StrideRad), LightM * .22);
float Cover = Found.r;
float Build = Found.g;
float Rain = Found.a;
Extinction = 0.;
SkyOpen = 1.;
// Where the clouds are ash, so are their ice and their anvils; white worlds stay as they are.
float3 IceTint = lerp(CloudTint, float3(1., 1., 1.), smoothstep(.3, .7, CloudTint.g));
CloudAlbedo = CloudTint;

float3 Drift = float3(-.62, .47, .21) * (AirTime * 6.);
float4 Broad = SKY_VOLUME(ShapeMap, AirM.yzx / 41300. + .37, clamp(log2(SeeM / 322.), 0., 5.));
float Base = CloudBaseM + (Broad.b - .5) * 520. - 160. * Rain;
float Flat = 1. - smoothstep(.12, .30, Build);
float Deep = smoothstep(.34, .92, Build);
float Thick = lerp(lerp(CloudFairM * .85, CloudFairM * .36, Flat), CloudTowerM, Deep);
// A cloud is tallest over its middle: heaps come to a dome, not to a cliff, and every tower stops at its own height.
float Heave = saturate((Broad.r - .22) * 1.9);
Thick *= lerp(.42 + .74 * smoothstep(.18, .85, Cover), .8 + .3 * Cover, Flat);
Thick *= lerp(.72 + .5 * Heave, lerp(.38, 1.12, Heave), Deep);
// Heads flatten against the warm air above instead of being cut off by the end of the layer.
float RoomM = CloudTopM - Base - 250.;
Thick = Thick < RoomM * .6 ? Thick : RoomM * (1. - .4 * exp(-(Thick / RoomM - .6) / .4));
float Hn = (Alt - Base) / max(60., Thick);

if (Hn > 0. && Hn < 1.2)
{
    float Lod = clamp(log2(SeeM / 92.), 0., 6.);
    float3 At = AirM + Drift;
    // Wind is faster aloft: heaps lean.
    float3 Lean = cross(float3(0., 0., 1.), Air) * (Hn * Thick * .28);
    float4 Shape = SKY_VOLUME(ShapeMap, (At - Lean) / 11800., Lod);
    // The higher up, the more only the big heads count: no crumbs floating over the tops.
    float Crown = smoothstep(.45, 1., Hn);
    float Lumps = lerp(.56, .74, Crown) * Shape.r + lerp(.29, .18, Crown) * Shape.g + lerp(.15, .08, Crown) * Shape.a;
    Lumps = saturate((Lumps - .20) / .58);
    // A great weather system is one thick sheet with rolling tops, and only here and there a tower stands out of it.
    float Sheet = smoothstep(.60, .86, Cover) * smoothstep(.36, .50, Build) * (1. - smoothstep(.78, .95, Build)) * smoothstep(.78, .52, Broad.g);
    Lumps = lerp(Lumps, .56 + .44 * Lumps, Sheet);
    // Flat foot at the condensation level, round heads. Decks stay full to the top.
    // The foot hangs in shallow pouches, some hundred metres across, so an underside is never one smooth sheet.
    float HangM = (1. - saturate((.6 * Shape.g + .4 * Shape.a - .25) * 2.)) * lerp(lerp(95., 190., Deep), 170., Flat);
    float Foot = smoothstep(0., lerp(lerp(.075, .02, Deep), .16, Flat), Hn - HangM / max(60., Thick));
    // (Gone before the end of what is asked for, at 1.2: the highest heads were cut off flat there.)
    float HeadHeap = 1. - .84 * smoothstep(.15, 1.10, Hn) - .42 * smoothstep(.95, 1.17, Hn);
    float HeadDeck = 1. - smoothstep(.62, 1.05, Hn);
    float Anvil = smoothstep(.86, .97, Build);
    float HeadDeep = 1. - .74 * smoothstep(.04, 1., Hn) + Anvil * .55 * smoothstep(.72, .90, Hn) - 1.1 * smoothstep(1., 1.14, Hn);
    float Head = lerp(lerp(lerp(HeadHeap, HeadDeck, Flat), HeadDeep, Deep), HeadDeck, .8 * Sheet);
    // Never quite full: the noise always has its say, so a storm is made of heads and not of a slab.
    float Full = lerp(lerp(lerp(.80, .83, Flat), .84, Deep), .97, Sheet);
    float Bulge = (Broad.g - .5) * .30 * (1. - Flat);
    float Fill = saturate(min(Cover * 1.12, Full) + Bulge * Cover) * Foot * Head;
    float Mass = Lumps - (1. - Fill);
    // Noise lost to coarse mips still covers its share of the sky.
    float Blur = .20 * smoothstep(.5, 4.5, Lod);
    if (Mass > -Blur - .10)
    {
        float Rim = 1. - saturate(Mass * 2.4);
        float LodFine = clamp(log2(SeeM / 34.), 0., 5.);
        float Eat = .5, Knob = 0.;
        if (LodFine < 4.5)
        {
            float3 Curl = (float3(Shape.g, Shape.a, Shape.b) - .5) * 260.;
            float4 Fine = SKY_VOLUME(DetailMap, (At + Curl) / 2170., LodFine);
            // Curdled heads, torn undersides.
            float Heads = 1. - (.64 * Fine.r + .36 * Fine.b);
            float Rags = 1. - Fine.g;
            Eat = lerp(Rags * .9, Heads, saturate(Hn * lerp(5., 14., Deep) - .3));
            Eat = lerp(Eat, .5, smoothstep(3., 4.5, LodFine));
            // The big heads are made of smaller ones all over, not only along their outline.
            Knob = (.62 * Fine.r + .38 * Fine.b - .52) * .30 * lerp(.55, 1., saturate(Hn * 3.)) * (1. - smoothstep(2., 4., LodFine));
            // Close by: the finest curds, some ten metres across.
            if (SeeM < 26.)
            {
                float4 Curds = SKY_VOLUME(DetailMap, (At + Curl) / 431., clamp(log2(SeeM / 6.7), 0., 3.));
                float Near = 1. - smoothstep(12., 26., SeeM);
                float Curd = .6 * Curds.r + .4 * Curds.g - .5;
                Eat -= Curd * .62 * Near;
                Knob += Curd * .13 * Near;
            }
        }
        Mass += Knob * saturate(1.6 - Mass * 2.) - Eat * Rim * CloudErode;
        float Body = saturate((Mass + Blur) / (1. / CloudEdge + 2.2 * Blur));
        // The rim thins out into nothing: a veil of damp air around the solid part, most of it on the lee side and underneath.
        float Haze = saturate((Mass + Blur + .10) / .34);
        Body = max(Body * Body * (3. - 2. * Body), .055 * Haze * Haze * (1. - .6 * saturate(Hn * 2.)) + .02 * Haze);
        // Droplets grow on the way up.
        Extinction = CloudThick * Body * lerp(.55, 1.15, saturate(Hn * 1.4)) * lerp(1., .50, Flat);
        // Far off a pixel holds many small clouds and the gaps between them: let through what the gaps would.
        float Share = saturate(Body * lerp(.55, 1.15, Cover));
        Extinction = lerp(Extinction, -log(1. - .992 * Share) / max(300., Thick * .8), smoothstep(2.4, 5., Lod) * (1. - .6 * Deep));
        // The open sky reaches the tops and the skin; the inside and the foot see little of it.
        float Inside = saturate(Mass * 3.2);
        // Thin parts of a cloud glow from below, the thick middle is dark.
        float Column = saturate(Lumps * 1.15 - .12) * saturate(.35 + .9 * Cover);
        float Under = SkyFoot * lerp(1.65, .62, Column) * (1. - .30 * Deep) * (1. - .35 * saturate(Rain * 1.3));
        SkyOpen = lerp(Under, 1., smoothstep(.0, .85, Hn)) * lerp(1., .62, Inside);
        CloudAlbedo = CloudTint * lerp(1., .955, saturate(Rain * 1.2) * (1. - saturate(Hn * 1.6)));
    }
}

// Ice, high up and thin: long fibres combed out along the wind.
if (Found.b > .08 && abs(Alt - IceM - (Broad.r - .5) * 900.) < 420.)
{
    float Lat = asin(clamp(Air.z, -1., 1.)) * SeaM;
    float Lon = atan2(Air.y, Air.x) * SeaM;
    // Two winds aloft at different heights: each combs its own set of fibres, and they are strong in different places.
    float4 Jet = SKY_VOLUME(ShapeMap, AirM / 163000. + .19, 2.);
    float4 Eddy = SKY_VOLUME(ShapeMap, AirM / 37000. + .57, 1.);
    float2 Bend = float2(Jet.b - .5, Jet.g - .5) * float2(15000., 9000.) + float2(Eddy.b - .5, Eddy.g - .5) * float2(2600., 5000.);
    float2 Flow = float2(Lat + Bend.x, Lon + Bend.y);
    // (By the size of a pixel rather than by the stride: with the stride's a feathered sky came out as soft white ribbons.)
    float IceSee = max(max(FarM * PixelRad * 1.2, SeeM * .35), LightM * .22), LodIce = clamp(log2(IceSee / 74.), 0., 5.);
    float4 Comb = SKY_VOLUME(ShapeMap, float3(Flow.x / 15500., Flow.y / 47000., .31 + Jet.r * .22), LodIce);
    float4 Hair = float4(.5, .5, .5, .5), Tuft = Hair; // the way of the light does not know single hairs
    if (LightM < 260.)
    {
        Hair = SKY_VOLUME(ShapeMap, float3(Flow.x / 5200., Flow.y / 23000., .77 + Eddy.r * .2), clamp(log2(IceSee / 23.), 0., 5.));
        Tuft = SKY_VOLUME(DetailMap, float3((Lat + Bend.x * .6) / 5100., (Lon - Bend.y) / 17000., .4), LodIce);
    }
    // Single hairs, a few hundred metres apart, combed a little across the bundles that they make up.
    float Thread = .5;
    if (LightM < 260.)
        Thread = SKY_VOLUME(ShapeMap, float3((Flow.x + .16 * Flow.y) / 1650., (Flow.y - .16 * Flow.x) / 17000., .13 + Eddy.g * .5), clamp(log2(IceSee / 9.), 0., 6.)).r;
    float Patch = saturate((Eddy.r * .6 + Jet.g * .6 - .38) * 2.6);
    float Strand = saturate((.70 * Comb.r + .30 * (.6 * Hair.r + .4 * Hair.g) - .30) * 2.1);
    Strand = pow(Strand, 1.35) * (.62 + .38 * saturate(Hair.g * 1.9 - .35)) * (.15 + 1.4 * Patch) * (.70 + .6 * Tuft.b) * (1. + 2.6 * (Thread - .45));
    // Not one flat sheet: every bundle of fibres hangs at its own height, thin, and trails off downwards where its crystals fall.
    float HalfM = lerp(95., 210., Comb.g), Off = Alt - IceM - (Broad.r - .5) * 900. - (Comb.b - .5) * 420. - (Hair.b - .5) * 130.;
    float Layer = saturate(1. - (Off > 0. ? Off / (HalfM * .6) : -Off / (HalfM * 1.4))) * min(3.2, 420. / HalfM) * saturate((420. - abs(Alt - IceM - (Broad.r - .5) * 900.)) / 60.);
    // Over a weather system the fibres close up into a milky shield.
    float Shield = smoothstep(.55, .95, Found.b);
    float IceExt = CloudIce * Layer * saturate(Found.b * 1.5 - .12) * lerp(lerp(Strand, .42, smoothstep(3.5, 5., LodIce)), .9 + 1.3 * Strand, Shield);
    float Share = IceExt / max(1.e-7, Extinction + IceExt);
    Extinction += IceExt;
    SkyOpen = lerp(SkyOpen, 1., Share);
    CloudAlbedo = lerp(CloudAlbedo, IceTint, Share);
}

// Below: rain hanging under the cloud in slanted curtains, or on dry worlds dust raised off the ground.
if (ShaftOn > 0. && Rain > .02)
{
    float3 East = cross(float3(0., 0., 1.), Air);
    float ShaftExt = 0.;
    if (DustOn > 0.)
    {
        // A dust storm boils: heaped at its front and top, thickest near the ground.
        float4 Boil = SKY_VOLUME(ShapeMap, (AirM + Drift * 2.6) / 8900., clamp(log2(SeeM / 70.), 0., 5.));
        float4 Puff = SKY_VOLUME(DetailMap, (AirM + Drift * 3.4) / 2900., clamp(log2(SeeM / 45.), 0., 5.));
        // Counted from the desert floor, which on a dry world lies well above the datum.
        float Lift = saturate(1. - (Alt - ShaftFootM) / max(200., (ShaftTopM - ShaftFootM) * (.30 + .85 * Rain)));
        float Heap = .56 * Boil.r + .28 * Boil.g + .16 * Boil.a;
        float Mass = saturate(Rain * 1.25 - .06) * (.35 + .65 * Lift) + Heap - 1.02 + .34 * Lift;
        // Rolls within rolls, eaten out of the skin only.
        Mass -= (.62 * Puff.r + .38 * Puff.b) * .34 * (1. - saturate(Mass * 2.2));
        ShaftExt = RainThick * saturate(Mass * 4.2) * (.35 + .9 * Lift) * smoothstep(0., .10, Lift);
    }
    else if (Hn < .25)
    {
        float FallM = max(0., Base - Alt);
        float3 Post = Air * SeaM + Drift - East * FallM * .35;
        float4 Veil = SKY_VOLUME(ShapeMap, Post / 9300., clamp(log2(SeeM / 73.), 1., 5.));
        // It falls from separate cores, with clear air between them, and in finer strands within each.
        float4 Core = SKY_VOLUME(ShapeMap, Post / 27000. + .43, clamp(log2(SeeM / 210.), 0., 5.));
        float4 Thread = SKY_VOLUME(DetailMap, Post / 2600., clamp(log2(SeeM / 41.), 0., 5.));
        float Curtain = saturate((Rain * 1.1 + .75 * Core.r + .35 * Veil.r - 1.02) * 2.3) * (.55 + .9 * Thread.r * Veil.g + .25 * Veil.b);
        ShaftExt = RainThick * Curtain * (1. - .45 * saturate(FallM / 1700.)) * smoothstep(.25, 0., Hn);
    }
    if (ShaftExt > 0.)
    {
        float Share = ShaftExt / max(1.e-7, Extinction + ShaftExt);
        Extinction += ShaftExt;
        SkyOpen = lerp(SkyOpen, DustOn > 0. ? .62 : lerp(.55, .26, saturate(Cover * Deep * 1.6)), Share);
        CloudAlbedo = lerp(CloudAlbedo, ShaftTint, Share);
    }
}

// From high up the sky's light is that of one hour, but the clouds in sight have many: it goes out past their own sunset.
SkyOpen *= lerp(1., smoothstep(-.12, .45, dot(PlaceM / SeaM, SunDir)), SkyWide);

// Lightning lights its own cloud from within. The length of each vector is the strength of the flash.
Glow = float3(0., 0., 0.);
float2 Bolt = float2(length(FlashA), length(FlashB));
if (Bolt.x + Bolt.y > 0. && Extinction > 0.)
{
    float3 FromA = PlaceM - FlashA / max(Bolt.x, 1.e-6) * (SeaM + CloudBaseM + 2300.);
    float3 FromB = PlaceM - FlashB / max(Bolt.y, 1.e-6) * (SeaM + CloudBaseM + 3400.);
    float2 Gone = float2(length(FromA), length(FromB)) / 1000.;
    float2 Reach = Bolt * exp(-Gone / 2.4) / (1. + Gone * Gone * .8);
    Glow = (float3(.66, .76, 1.) * Reach.x + float3(.80, .78, 1.) * Reach.y) * Extinction * (.35 + .65 * SkyOpen);
}

// Mist in the valleys: a lake of it with a slowly heaving top, thin over the rises, torn at its edge.
if (MistThick > 1.e-7 && Alt < MistTopM + 420. && FarM < 60000.)
{
    // The layer is thin against a step of the march: take its mean over the height that one step covers.
    float StepM = LightM > 0. ? LightM * .3 : (StrideM + FarM * StrideRad) * 6.7;
    float Half = 42. + .75 * StepM * abs(dot(Up, LightM > 0. ? SunDir : (PlaceM - EyeM) / max(FarM, 1.)));
    float4 Roll = SKY_VOLUME(ShapeMap, (AirM + Drift * .7) / 6100., clamp(log2(SeeM / 48.), 0., 5.));
    float Lake = saturate((Broad.r * .7 + Roll.b * .5 - .30) * 2.4);
    float Top = MistTopM + (Roll.r - .55) * 130.;
    float MistExt = MistThick * Lake * smoothstep(Top - 42. + Half, Top - 42. - Half, Alt) * (.55 + .9 * Roll.g) * (1. - smoothstep(38000., 60000., FarM));
    float Share = MistExt / max(1.e-7, Extinction + MistExt);
    Extinction += MistExt;
    SkyOpen = lerp(SkyOpen, lerp(.75, 1., smoothstep(Top - 140., Top, Alt)), Share);
    // (Through this deep air a low sun is orange, and a white mist in it was khaki, like dust. Morning mist is white-grey and warm only towards the
    // sun: it takes more of its light from the sky than the renderer gives it.)
    float SunUp = dot(Up, SunDir);
    float Dawn = PaleMist * smoothstep(-.02, .05, SunUp) * (1. - smoothstep(.10, .32, SunUp)) * (1. - smoothstep(.45, .97, dot((PlaceM - EyeM) / max(FarM, 1.), SunDir)));
    CloudAlbedo = lerp(CloudAlbedo, lerp(float3(.66, .83, 1.), float3(.47, .65, 1.), Dawn), Share);
}

// The renderer lights the whole view with the sky over the camera. Seen from space that would light the night side too.
float Low = sqrt(saturate(1. - (SeaM / Rad) * (SeaM / Rad)));
float Dusk = smoothstep(-.17, .09, dot(Up, SunDir) + Low);
float High = smoothstep(12000., 90000., length(EyeM) - SeaM);
SkyOpen *= lerp(1., Dusk, High);
// A small lit side would glow orange over land that is dark already: from up there a deck takes the slant light as the ground does, and only the sky is left on it.
float Slant = lerp(1., smoothstep(-.12, .30, dot(Up, SunDir) + Low), High);
CloudAlbedo *= lerp(1., Slant, .85);
SkyOpen = saturate(SkyOpen / max(.12, Slant));
