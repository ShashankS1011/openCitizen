// First, cheap half of the cloud material: is there any weather here at all, and which? (UE: conservative density)
// Shared with the offline renderer, which defines SKY_VOLUME and SKY_CUBE its own way.
// In: PlaceM (from the planet's centre, planet axes), EyeM, LightM, MapTurn and the parameters. Out: Found (cover, build, ice, rain),
// .x > 0 where something may be.
float Rad = max(length(PlaceM), 1.);
float Alt = Rad - SeaM;
float3 Up = PlaceM / Rad;
float3 Air = float3(Up.x * MapTurn.x + Up.y * MapTurn.y, Up.y * MapTurn.x - Up.x * MapTurn.y, Up.z);
Found = float4(0., 0., 0., 0.);
if (Alt < CloudTopM && Alt > -900.)
{
    float FarM = length(PlaceM - EyeM);
    // Near by the map only says what kind of sky this is, the shapes are the noise's. From orbit the map is the picture.
    float MapLod = max(lerp(1.2, 0., smoothstep(80000., 300000., FarM)), min(6., log2(max(1., FarM * PixelRad / 1100.))));
    // A texel of the map is a kilometre or two: stir the lookup so its grid never shows.
    float4 Stir = SKY_VOLUME(ShapeMap, Air * (SeaM / 23700.), 0.);
    float4 Fret = SKY_VOLUME(ShapeMap, Air * (SeaM / 7900.) + .61, 1.);
    float4 Map = SKY_CUBE(WeatherMap, Air + ((float3(Stir.b, Stir.r, Stir.g) - .5) * 2600. + (float3(Fret.g, Fret.b, Fret.r) - .5) * 1100.) / SeaM, MapLod + MapSoft);
    Map.r *= CoverScale;
    Map.ba *= min(1., CoverScale);
    // Weather asked for by the story: a rain front over one place.
    float Front = StormOverride;
    if (Front > 0. && dot(ShowerCentre, ShowerCentre) > .5)
        Front *= 1. - smoothstep(52000., 118000., length(Up - ShowerCentre) * SeaM + (Stir.b - .5) * 40000.);
    Map = lerp(Map, float4(.95, .70 + .3 * (Stir.r - .5), .5, .85), Front);
    float Deep = smoothstep(.34, .92, Map.g);
    float Roof = min(CloudTopM, CloudBaseM + 620. + lerp(CloudFairM * (.55 + .9 * smoothstep(.06, .36, Map.g)), CloudTowerM * 1.2, Deep));
    float Body = step(CloudBaseM - 420., Alt) * step(Alt, Roof) * step(.02, Map.r);
    float Ice = step(abs(Alt - IceM), 1150.) * step(.03, Map.b);
    float Shaft = ShaftOn * step(Alt, ShaftTopM) * step(.02, Map.a);
    // Morning mist lies in the low ground near the viewer, up to one height above the sea. Counted from well above it, so that
    // the long strides through empty air are over before the thin layer begins.
    float Mist = step(1.e-7, MistThick) * step(Alt, MistTopM + 420.) * step(FarM, 60000.);
    if (Body + Ice + Shaft + Mist > 0.)
        Found = float4(max(Map.r, .0005), Map.g, Map.b, Map.a);
}
