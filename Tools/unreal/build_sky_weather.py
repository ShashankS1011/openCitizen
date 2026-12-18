"""Build the circulation volumes and shader in the Linux editor.

Requires SpaceWeatherEditorTools. Repeatable as an independent import, including
when the older M_Clouds must remain available for an A/B render.
"""

from pathlib import Path
import sys


# Winds are expressed in planet metres, with the Unreal Y flip applied once.
# weatherCoordinates() in PlanetWeather.cpp is also used for the flight model.
CLOUD = r"""
// Work in the translated frame of this view, including in cloud shadows
// and reflection captures. UE constructs the translated sky centre from
// doubles. Reconstructing an absolute position per ray sample throws away
// the low bits of that sample on distant planets.
CloudAlbedo = CloudTint;
if (CloudCoverage <= .0001) return 0.;
float relief = saturate(CloudRelief);
float structure = saturate(ConvectiveBanks) * relief;
// A secondary light ray several hundred metres into a storm samples
// the bulk optical depth. Retain fine erosion at the illuminated edge.
float lightM = MaterialExpressionVolumeSampleShadowSampleDistance(Parameters) * .01;
float shadowLod = structure * smoothstep(215.,710.,lightM);
float3 centre = ResolvedView.SkyPlanetTranslatedWorldCenterAndViewHeight.xyz;
bool skyView = ResolvedView.SkyPlanetTranslatedWorldCenterAndViewHeight.w > 0.;
float3 fromCentre = skyView ? Parameters.WorldPosition_CamRelative - centre : RelativeCm;
float3 eye = skyView ? ResolvedView.TranslatedWorldCameraOrigin - centre : CameraRelativeCm;
float3 skyM = fromCentre * float3(.01, -.01, .01);
float r = max(length(skyM), 1.);
float h = saturate((r - LayerFloorM) / 4250.);
// No water or ice survives past the material's highest falloff.
if (h>=.988 || h<=.0001) return 0.;
float3 up = skyM / r;
// Match planet::weatherFrame. Using the view's game clock lets the
// volume retain one uniform buffer across frames and sky capture faces.
float turn = AirTime * WindMps / max(1000.,CloudRadiusM);
float sine, cosine;
sincos(turn,sine,cosine);
float3 flow = float3(up.x * cosine + up.y * sine,
                     up.y * cosine - up.x * sine, up.z);
float pulse = AirTime * .00186 + WeatherOffset.z * 6.28318531;
float wave = 7.5 * flow.z + 2.1 * flow.x + pulse;
float3 coordinate = float3(flow.xy, flow.z * 1.32) * PressureScale + WeatherOffset;
coordinate += float3(.038 * sin(wave), .045 * cos(wave), .021 * sin(wave + flow.y));
float2 curl = Texture3DSampleLevel(WeatherMap, WeatherMapSampler, coordinate, 0.).ba;
coordinate += .149 * float3(curl - .5, curl.x - curl.y);
float4 pressure = Texture3DSampleLevel(WeatherMap, WeatherMapSampler, coordinate, 0.);
float front = StormOverride;
if (front > 0. && dot(ShowerCentre,ShowerCentre) > .5)
    front *= 1.-smoothstep(66000.,146000.,length(up-ShowerCentre)*CloudRadiusM + (pressure.b-.5)*36000.);
float deck = saturate(pressure.x + (lerp(CloudCoverage,.99,front)-.5)*.96);
float humidity = smoothstep(.235, .765, deck) * smoothstep(.0, .12, CloudCoverage);
float lift = saturate(.55 * pressure.y + .45 * humidity);

// The shower footprint is the unwarped pressure/cell intersection used
// by planet::weatherAt. The lobes and erosion below are free to evolve
// around that column, but cannot open a hole above falling water.
float cellStrength = Texture3DSampleLevel(Shape, ShapeSampler,
    flow * (CloudRadiusM / 26400.) + WeatherOffset, 0.).r;
float core = 0.;
float eyeBank = 0.;
float outflow = 0.;
float3 plumeM = 0.;
float wallLift = 0.;
float downwind = 0.;
// Keep the eye, wrap and direction of rotation on the same pressure
// coordinates as the wind that acts on ships and precipitation below.
if (dot(LowCentre,LowCentre) > .5 && WetClimate > .5)
{
    float3 offset = flow-LowCentre;
    float ring = length(offset)*CloudRadiusM/143000.;
    if (ring < 1.)
    {
        float3 axis = abs(LowCentre.z) > .9999 ? float3(1.,0.,0.) : float3(0.,0.,1.);
        float3 east = normalize(cross(axis,LowCentre));
        float phase = atan2(dot(offset,cross(LowCentre,east)),dot(offset,east)+1.e-8);
        float spin = LowCentre.z >= 0. ? 1. : -1.;
        float azimuth = phase*spin;
        float shear = sin(azimuth - 5.*turn + 1.7*pressure.a + 2.2*ring);
        float outer = smoothstep(.132,.46,ring);
        float radius = ring*(1.+outer*(.148*shear+.16*(pressure.b-.5)));
        float spiralPhase = 10.7*log(1.+radius*3.4) + 3.25*(pressure.b-.5)
                  + 1.02*(cellStrength-.5) - 37.*turn;
        float phi = 2.*azimuth + spiralPhase;
        float secondary = sin(3.*azimuth + 2.*spiralPhase + .61*shear);
        float fraction = 1.-smoothstep(.54,1.,ring);
        float arc = smoothstep(-.49,.89,sin(phi)+.41*secondary-.42*shear);
        float wall = 1.-smoothstep(.137,.46,radius);
        float shield = .24+.65*arc+.73*wall+.39*(cellStrength-.5)-.19*outer*shear;
        float spiral = smoothstep(.044,.096,ring)*saturate(shield);
        // Lean towers with the circulation. The upper outflow spreads
        // back across the rain shield, with feathery tails at the rim.
        float3 tangent = cross(LowCentre,flow)*spin;
        float3 drift = tangent / max(.003,length(tangent));
        float belt = fraction*smoothstep(.041,.14,ring);
        plumeM = belt * h*h * ((1210.+3950.*wall)*drift + 1470.*cross(drift,flow)*spin);
        outflow = belt * saturate(.33 + .51*arc + .26*secondary - .27*shear);
        humidity = lerp(humidity,spiral,fraction);
        lift = lerp(lift,saturate(.86*spiral+.24*cellStrength),fraction);
        // The inner bank leans outward at altitude. Lift and the rain
        // footprint stay locked to the physical pressure field below.
        float wallR = ring - .018*h*h + .024*(cellStrength-.5) + .006*secondary;
        // Convective bursts travel around the wall. Broaden the skirt
        // downshear and pull the inner edge up under the strongest lobes.
        // The deformation goes to zero at sea level. The vertical column,
        // pressure minimum and calm eye remain on the navigation chart.
        float wave5 = sin(5.*azimuth + 11.*ring - 151.*turn + 1.3*secondary);
        float wave9 = cos(9.*azimuth + 21.*ring - 266.*turn + 1.1*wave5);
        float eddies = .51*wave5 + .24*wave9 - .42*shear + .86*(cellStrength-.5);
        downwind = relief*belt*max(0.,-shear);
        wallLift = relief * wall * belt * eddies;
        wallR += relief*h*(.019*eddies-.006*h);
        plumeM += relief*belt*h*(drift*(1290.*eddies)+cross(drift,flow)*spin*(1050.*shear));
        // A large advective displacement across a single updraft
        // stretches 200 m billows into kilometre-long streaks. Bend
        // the high outflow, keep the lower wall nearly vertical.
        plumeM *= lerp(1.,.265+.338*smoothstep(.63,.98,h),structure);
        core = fraction*(1.-smoothstep(.034,.091,wallR));
        eyeBank = fraction*wall*smoothstep(.058,.108,wallR);
    }
}
float convection = smoothstep(.58,.95,humidity) * smoothstep(.42,.81,.64*lift+.36*cellStrength);
float storm = WetClimate * lerp(convection, .93, front);
humidity = lerp(humidity,1.,front);
float rainCover = smoothstep(.04, .81, storm);
float camM = (skyView ? length(Parameters.WorldPosition_CamRelative - ResolvedView.TranslatedWorldCameraOrigin)
                      : CamDistCm) * .01;
float distanceLod = clamp(log2(max(camM, 500.) / 40500.), 0., 4.45);
float orbit = smoothstep(58000., 325000., camM);
float bank = structure * (1.-smoothstep(42200.,125000.,camM));
// A near-tangent ray can travel 60 km in this layer. At the same
// sample budget it covers several times the distance of a vertical
// ray. Filter the small detail volumes along this part of the path
// before conversion to opacity. Never soften the pressure map.
float optics = bank * saturate(CloudOptics);
float3 toEyeM = (eye - fromCentre) * float3(.01,-.01,.01);
float slopeView = abs(dot(up,toEyeM)) / max(1.,camM);
float horizonRay = (1.-smoothstep(.031,.322,slopeView)) * smoothstep(1950.,11750.,camM);
float filterM = optics * max(horizonRay,saturate(lightM/740.));
float3 localM = flow * r - plumeM;
if (relief > .999)
{
    // Depleted lower layers can be discarded before the shape lookups.
    // Keep the thin ice band and the entire footprint of a rain column.
    if (core >= .99995) return 0.;
    if (h<.704 && rainCover<=.0001 && humidity<.009) return 0.;
}

// Rotate a second, low-frequency volume to keep the local repeat out
// of orbital views. Advect fronts along the curled pressure gradient.
float3 swirl = float3(.36*localM.x + .48*localM.y - .80*localM.z,
                      -.8*localM.x + .60*localM.y,
                      .48*localM.x + .64*localM.y + .60*localM.z);
float3 steering = float3(curl.y-.5, .5-curl.x, pressure.y-.5);
float3 frontal = swirl / 183400. + WeatherOffset.zxy + .44 * steering;
float4 mass = Texture3DSampleLevel(Shape, ShapeSampler, frontal, distanceLod*.24);
float3 variation = mass.rag - .5;
float3 shapeUv = localM / 26400. + WeatherOffset;
shapeUv += h * (float3(-.058, .031, .018) + steering*.115) + .305*variation + steering*.19;
// Lateral wind shears young turrets under a common lifting level.
// Avoid the straight pillar obtained by repeating the base-footprint
// vertically. The tangent vanishes smoothly at the wind poles.
float3 drift = cross(float3(.27,-.13,1.),flow);
shapeUv += optics * drift * (.092*h + .17*smoothstep(.26,.76,h) * (.42+mass.g));
float4 cell = Texture3DSampleLevel(Shape, ShapeSampler, shapeUv, distanceLod*.79);
float rounding = .67 * cell.g + .33 * cell.b;
float footprint = .51 * cell.r + .36 * rounding + .13 * cell.a;
float macro = .64*mass.r + .23*mass.g + .13*mass.a;
float field = lerp(footprint, macro, lerp(.18, .76, orbit));
// A front has structure at all scales. Preserve the continent-size
// masses but leave channels of drier air between anvils at orbital range.
float flank = (mass.b-.5)*.43 + (cell.a-.5)*.28;
field += relief*orbit*(.105*flank + .295*(field-.5) + .212*(cellStrength-.5));
float crowns = smoothstep(.34,.72,.47*cell.g + .31*cell.b + .22*cellStrength);
float neck = saturate((lift-.29)*1.69);
// Adjacent cells share rising/drying air on scales larger than a
// single dome. Keep the rain core tied to the weather simulation.
float gathering = .57*(mass.b-.5)+.43*(mass.a-.5)+.34*(cellStrength-.5);
float fair = optics*(1.-rainCover);
field += fair*(.41*gathering + .105*(cellStrength-.51));

// Keep the base of a precipitating column optically thick. Above it,
// individual thermals rise into the inversion, then spread under shear.
// At the edge of a cell the same convection term carves its silhouette,
// so the rain floor doesn't become a second, flat deck over every tower.
float anvil = smoothstep(.49,.82,h);
float towerSeed = dot(float3(cellStrength,cell.r,rounding),float3(.29,.47,.24));
float thermals = smoothstep(.331,.689,towerSeed + (mass.a-.5)*.17 + .071*eyeBank);
float bulge = (rounding-.48)*.46 + (field-.5)*.32;
float towers = smoothstep(.51,.89,lift) * thermals;
float ceiling = .204 + .274*lift + .433*towers + bulge;
ceiling = max(ceiling, rainCover*(.345 + .128*lift + .077*thermals + .148*(field-.5)));
float base = lerp(.041+.092*(1.-humidity),.018,rainCover) + .024*(curl.y-.5) + .044*(.55-field);
// Cumulus turrets have a narrow waist, rounded heads and a turbulent
// inversion. Vary the cap continuously so the cloud tops do not clip
// against one common flat height. Strong rising cells carry an anvil.
float slope = h - ceiling;
float head = 1.-smoothstep(.018,.323,abs(slope+.074));
float updraft = neck*smoothstep(.17,.62,thermals + .21*eyeBank);
ceiling += relief*(.086*(crowns-.43) + .055*(cell.a-.5) + .113*(updraft-.41))
        + .164*wallLift;
ceiling = lerp(ceiling, .861+(ceiling-.861)/(1.+max(0.,ceiling-.861)*10.25), relief);
base = lerp(base,max(.007, base + .051*(mass.g-.45) + .068*(rounding-.44) - .031*updraft),relief);
// The first inversion separates anvil and cirrus. A lumpy cap
// catches the light along cell boundaries, even in the saturated eye wall.
float rim = .56*(cell.g-.5)+.29*(cell.r-.5)+.15*(mass.a-.5);
ceiling += bank * (.238*rim - .065*(1.-crowns) + .058*(thermals-.39));
// Anchor the lower edge near condensation height. In less humid air
// billows form a shallow, wind-swept shelf. Vigorous heads project
// through it under the same upper inversion as the rain front.
base = lerp(base, .061+.082*(1.-humidity)+.029*(mass.g-.5)-.027*gathering, .72*fair);
ceiling += fair * (.238*gathering-.102*(1.-neck)+.068*thermals*head);
float upper = smoothstep(.704,.812,h) * (1.-smoothstep(.874,.988,h));
// No high cirrus lookup in a dry column with no upper outflow.
if (outflow<=0. && downwind<=.125 && (pressure.y<=.33 || CloudCoverage<=.14))
    upper = 0.;
if ((h < base || h > min(1.,ceiling+.173)) && upper < .0001) return 0.;

float boundary = .659 - .25*humidity - .048*lift;
float density = field - boundary - .083*anvil*(1.-thermals);
float nearBank = 1.-smoothstep(24000.,94000.,camM);
density += relief*nearBank*((.093*head-.048*(1.-head))*updraft + .073*(crowns-.56)
                    - .123*anvil*(1.-updraft) + .074*(cell.a-.5));
density += bank*(.142*rim - .048*(1.-thermals)*anvil);
// Break up a broad table of cloud into knots of rising warm air.
// Cloud-base precipitation remains tied to the physical weather field.
float column = smoothstep(.29,.718,.48*cell.g+.39*cell.b+.13*cell.a);
float ram = saturate(.43*neck+.41*thermals+.23*eyeBank);
float budding = (column-.49) * ram * smoothstep(.22,.58,h);
ceiling += optics*(.322*budding-.042*ram);
density += optics*(.259*budding-.029*head*(1.-column));
float scallop = 0.;
float fringe = 0.;
if (shadowLod < 1. && camM < 118000. && h > base && h < ceiling+.173 && density > -.178)
{
    // Domain-warp the billows in the wind and erode the undersides.
    // One tap supplies both surface relief and internal self-shadow.
    float3 fineUv = swirl / 4480. + (cell.agr-.5)*.254 + steering*.19;
    fineUv += float3(.054,-.066,-.113) * sin(pulse + 2.7*h) + variation*anvil*.36;
    float4 fine = Texture3DSampleLevel(Detail, DetailSampler, fineUv, clamp(distanceLod+.07+2.13*filterM,0.,3.));
    float breakup = dot(fine, float4(.48,.29,.15,.08));
    // The leading face catches light in overlapping small domes.
    // Stay in the same turbulent field as the coarser density.
    fringe = (smoothstep(.274,.683,.66*fine.r+.34*fine.g)-.5) * (1.-.83*filterM);
    float liftEdge = optics*fringe*(.26+.74*head);
    ceiling += .206*liftEdge;
    density += .211*liftEdge;
    float ripple = (breakup-.464) * (1. - smoothstep(20500.,118000.,camM)) * (1.-shadowLod);
    ceiling += .302*ripple;
    density += (.451+.117*anvil)*ripple;
    if (relief > 0. && filterM<.986 && shadowLod<.623 && camM<53200. && (density<.255 || abs(h-ceiling)<.18 || h<base+.091))
    {
        // Erode the borders with a second, rotated volume. The interior
        // is thick enough to skip this lookup, including most shadow rays.
        // Stagger wind speed and pitch with altitude, anchored to flow.
        float3 edgeUv = localM.yzx / 1310. + WeatherOffset.xyz;
        edgeUv += (fine.brg-.5)*.293 + (cell.bra-.5)*.628;
        edgeUv += float3(-.174,.137,-.218)*sin(pulse*2.31 + 3.1*h + 1.4*variation.x);
        float4 pores = Texture3DSampleLevel(Detail,DetailSampler,edgeUv,
                                           min(3.,smoothstep(15000.,51800.,camM)*1.75+filterM*2.36));
        float erosion = dot(pores,float4(.495,.288,.164,.053))-.472;
        float comb = min(fine.g-.42, fine.b-.46);
        float reliefWeight = relief*(1.-smoothstep(.05,.986,filterM))*(1.-smoothstep(12400.,53200.,camM))*(1.-smoothstep(.05,.623,shadowLod));
        scallop = reliefWeight*(.83*erosion+.37*comb+.24*(fine.a-.46));
        // Outward curls above the updraft and ragged wisps below it.
        ceiling += (.127+.078*bank)*scallop;
        base = max(.005,base-.047*scallop);
        density += (.354+.209*head)*scallop + .124*reliefWeight*ripple;
    }
}
ceiling = clamp(ceiling,.17,.963);
float foot = smoothstep(base,base+.074-.033*fair,h);
float profile = foot * (1.-smoothstep(ceiling-.128,ceiling+.047,h));
float feather = .047 + .044*orbit - .014*relief*nearBank + .071*filterM;
// The turbulent boundary mixes into clear air over a finite depth.
// A low-density, translucent apron also catches secondary light rays.
feather += fair*(.024+.041*(1.-head));
float damp = density - (1.-profile)*(.286-.086*fair);
float cloud = smoothstep(-feather,feather+.118,damp);
float mist = smoothstep(-.173,-.006,damp)*(1.-smoothstep(-.024,.109,damp));
cloud = lerp(cloud, .04*mist + cloud*(.56+.46*cloud), fair);
cloud *= (.39+.61*lift) * (.54+.94*field);
cloud *= smoothstep(.018, .24, humidity + max(0.,macro-.60)*.36);
float under = 1.-smoothstep(.194,.496,h);
float rainFloor = (.124+.876*under) * (1.-relief*.81*(1.-under));
cloud = max(cloud, rainCover*(.114 + .635*field)*rainFloor) * profile;
cloud *= 1. + relief*(.154*nearBank + .23*updraft*head - .14*orbit);

float cirrus = 0.;
if (upper > 0.)
{
    // Ice follows the shearing tops of fronts. The fixed world-space
    // comb in the earlier material striped entire oceans in one direction.
    float3 wisps = swirl.zxy / 133700. + WeatherOffset + steering*.68;
    wisps += variation*.46 + float3(pressure.y-.5, pressure.x-.5, curl.y-curl.x)*.32;
    float4 ice = Texture3DSampleLevel(Shape, ShapeSampler, wisps, distanceLod*.32);
    float gaps = smoothstep(.38,.75,.72*ice.a + .28*mass.b);
    float stream = smoothstep(.31,.76,ice.b + .43*(ice.a-.5) + .26*(mass.g-.5));
    cirrus = .082 * upper * smoothstep(.32,.82,ice.r) * (.12+.88*gaps)
           * smoothstep(.33,.72,pressure.y) * smoothstep(.14,.52,CloudCoverage);
    cirrus += .126*upper*outflow*stream*(.34+.66*gaps);
    if (relief>0. && (cirrus>.001 || downwind>.125))
    {
        // Shear ice into long fibres perpendicular to the local up
        // direction. A continuous projection avoids seams at the poles.
        float3 jetAxis = normalize(float3(-.24,.093,.966));
        float3 axial = jetAxis*dot(localM,jetAxis);
        float advectS, advectC;
        sincos(-turn*.31,advectS,advectC);
        float3 along = (localM-axial)*advectC + cross(jetAxis,localM)*advectS;
        float3 filamentUv = (axial+.212*along)/15370.;
        filamentUv += (ice.bra-.5)*.135 + steering*.38 + (mass.bgr-.5)*.173;
        float4 veil = Texture3DSampleLevel(Shape,ShapeSampler,filamentUv,distanceLod*.89);
        float strands = smoothstep(.29,.69,.48*veil.a+.52*veil.r+.15*(veil.g-.5));
        cirrus *= lerp(1.,.38+strands,relief);
        cirrus += .034*downwind*upper*strands*stream;
    }
}
// Fade near-horizontal rays at the surface trace cap only.
float tangentFade = lerp(1. - smoothstep(46000., 81500., camM), 1.,
                         smoothstep(4500., 45000., length(eye)*.01 - CloudRadiusM));
float attenuation = lerp(.91,.56,orbit) * tangentFade;
// Preserve bright snow-white summits. Colder, lower albedo in the
// water-bearing cores lets the engine's multiple scattering pick up
// saturated sky bounce without multiplying the directional sunlight.
float shade = saturate((1.-smoothstep(.035,.658,h))*(.39+.53*storm+.16*field)
                      + .17*(1.-head) - .31*scallop);
// In the near field, deepen blue-grey shade inside a lobe, leaving
// the sunlit hairline of water droplets close to the white point.
float interior = smoothstep(.047,.431,cloud)*smoothstep(.028,.265,ceiling-h);
shade = saturate(shade + bank*(.47*interior+.112*(1.-head)-.131*updraft*head));
float iceWeight = saturate(cirrus/max(.0005,cloud+cirrus));
CloudAlbedo = saturate(CloudTint*(1.-relief*(1.-iceWeight)*shade*(float3(.143,.091,.039)+bank*float3(.151,.109,.072))));
// The blue sky illuminates the underside of the anvil. Direct
// scattering and self-shadow are still evaluated by the engine.
float underside = saturate(.21 + .64*interior + .37*under - .53*head - .32*fringe);
float daylight = optics*(1.-iceWeight);
// The first illuminated droplets see the broad blue sky, the interior
// is lit mainly by scattered light. Match the shading field between
// camera, sky capture and secondary rays. Zenith light catches the cap.
float bowl = saturate(.53*under + .48*(1.-head) + .38*interior - .27*fringe);
float opticalDepth = smoothstep(.033,.322,cloud) * smoothstep(-.039,.17,ceiling-h);
float recess = saturate(.31*opticalDepth + .46*bowl + .25*interior + .22*under-.12*updraft*head);
CloudAlbedo *= 1.-daylight*recess*float3(.41,.344,.247);
CloudAlbedo *= 1.-daylight*underside*float3(.238,.114,.026);
CloudAlbedo = lerp(CloudAlbedo,float3(.993,.997,1.),
    daylight * (1.-underside) * saturate(.54*ram+.46*head+.42*fringe));
// VolumetricCloud samples one distant-sky irradiance for the whole view.
// At orbital height this lights the far hemisphere as if it shared the
// observer's sky. Account for local dusk at the height of each cloud.
// Keep its extinction and the sunlit fringe above the geometric horizon.
float highView = smoothstep(9600., 74000., length(eye)*.01 - CloudRadiusM);
float bodyRatio = min(1., CloudRadiusM / r);
float dip = sqrt(saturate(1. - bodyRatio * bodyRatio));
float3 towardsSun = ResolvedView.AtmosphereLightDirection[0].xyz;
float elevation = dot(up, towardsSun * float3(1., -1., 1.));
float dusk = 1.-smoothstep(-.208, .028, elevation + dip);
float night = highView * saturate(CloudNight) * dusk * step(.5,dot(towardsSun,towardsSun));
CloudAlbedo *= lerp(float3(1.,1.,1.), float3(.005,.010,.022), night);
// Limit the optical thickness of one long grazing sample. Over
// several samples a deep column still extinguishes all sunlight.
// No added opacity in a dry column or in the clear eye.
attenuation *= 1. - fair*(.145+.154*(1.-ram));
float sigma = max(0.,(cloud * attenuation + cirrus) * CloudDensity * (1.-core));
return sigma / (1.+filterM*559.*sigma);
"""


def main():
    import os
    import unreal
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_content import ASSETS, EDIT, expr, material_asset, connect_property, connect, custom_node, finish

    folder = "/Game/Planet/Weather"
    ASSETS.make_directory(folder)
    volumes = {}
    for key in ("Pressure", "Billow", "Erosion"):
        if os.environ.get("SPACEGAME_CLOUD_MATERIAL_ONLY") == "1":
            volume = ASSETS.load_asset(f"{folder}/T_Cloud_{key}")
            if not volume:
                raise RuntimeError(f"Missing cloud volume {key}")
            volumes[key] = volume
            continue
        volume = unreal.SpaceWeatherEditorTools.build_cloud_volume(key)
        if not volume or not ASSETS.save_loaded_asset(volume, only_if_is_dirty=False):
            raise RuntimeError(f"Could not write {key} volume")
        unreal.log(f"[Weather] Baked {volume.get_path_name()}")
        volumes[key] = volume

    material, path = material_asset("/Game/Planet", "M_Circulation", fresh=True)
    material.set_editor_property("material_domain", unreal.MaterialDomain.MD_VOLUME)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)

    def scalar(name, value, y):
        node = expr(material, unreal.MaterialExpressionScalarParameter, -960, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", value)
        return node

    def vector(name, value, y):
        node = expr(material, unreal.MaterialExpressionVectorParameter, -980, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(*value, 1.))
        return node

    def texture(name, y):
        node = expr(material, unreal.MaterialExpressionTextureObject, -600, y)
        node.set_editor_property("texture", volumes[name])
        node.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        return node

    # Keep subtracts in the material graph to retain large-world precision
    # before entering float HLSL on distant moons.
    world = expr(material, unreal.MaterialExpressionWorldPosition, -1450, -600)
    camera = expr(material, unreal.MaterialExpressionCameraPositionWS, -1450, -390)
    cam_distance = expr(material, unreal.MaterialExpressionDistance, -1090, -460)
    connect(world, "", cam_distance, "A")
    connect(camera, "", cam_distance, "B")
    relative = world
    camera_relative = camera
    for key, x, y in (("PlanetCenter", -741, -860), ("PlanetCenterLow", -550, -645)):
        local = expr(material, unreal.MaterialExpressionSubtract, x, y)
        connect(relative, "", local, "A")
        high_low = vector(key, (0.,0.,0.), y)
        connect(high_low, "", local, "B")
        camera_local = expr(material, unreal.MaterialExpressionSubtract, x, y-392)
        connect(camera_relative, "", camera_local, "A")
        connect(high_low, "", camera_local, "B")
        camera_relative = camera_local
        relative = local
    inputs = [
        ("RelativeCm", relative, ""), ("CameraRelativeCm", camera_relative, ""), ("CamDistCm", cam_distance, ""),
        ("LayerFloorM", scalar("LayerFloorM", 638950., 676), ""),
        ("WeatherMap", texture("Pressure", -201), ""), ("Shape", texture("Billow", 15), ""),
        ("Detail", texture("Erosion", 240), ""),
        ("AirTime", expr(material, unreal.MaterialExpressionTime, -1040, -372), ""),
        ("WindMps", scalar("WindMps", 13., -200), ""),
        ("WeatherOffset", vector("WeatherOffset", (.26,.48,.046), -62), ""),
        ("CloudCoverage", scalar("CloudCoverage", .50, 140), ""),
        ("CloudDensity", scalar("CloudDensity", .0042, 264), ""),
        ("CloudRadiusM", scalar("CloudRadiusM", 637100., 387), ""),
        ("PressureScale", scalar("PressureScale", 1.92, 513), ""),
        ("WetClimate", scalar("WetClimate", 1., 774), ""),
        ("StormOverride", scalar("StormOverride", 0., 912), ""),
        ("ShowerCentre", vector("ShowerCentre", (0.,0.,0.), 1042), ""),
        ("LowCentre", vector("LowCentre", (0.,0.,0.), 1176), ""),
        ("CloudRelief", scalar("CloudRelief", 1., 1310), ""),
        ("ConvectiveBanks", scalar("ConvectiveBanks", 1., 1415), ""),
        ("CloudOptics", scalar("CloudOptics", 1., 1520), ""),
        ("CloudNight", scalar("CloudNight", 1., 1625), ""),
        ("CloudTint", vector("CloudTint", (.965,.977,.99), -1130), ""),
    ]
    density = custom_node(material, CLOUD, unreal.CustomMaterialOutputType.CMOT_FLOAT1, inputs, -285, -123,
                          extra_outputs=[("CloudAlbedo", unreal.CustomMaterialOutputType.CMOT_FLOAT3)])
    connect_property(density, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    connect_property(density, "CloudAlbedo", unreal.MaterialProperty.MP_BASE_COLOR)
    output = expr(material, unreal.MaterialExpressionVolumetricAdvancedMaterialOutput, 40, 410)
    for prop, value in (("const_phase_g", .68), ("const_phase_g2", -.23), ("const_phase_blend", .27),
                        ("multi_scattering_approximation_octave_count", 2), ("const_multi_scattering_contribution", .66),
                        ("const_multi_scattering_occlusion", .38), ("const_multi_scattering_eccentricity", .48),
                        # The engine ground-bounce path casts five additional density
                        # queries per occupied sample, even over dark water. Use
                        # skylight + multiple scattering for the lower hemisphere.
                        ("ground_contribution", os.environ.get("SPACEGAME_CLOUD_GROUND")=="1")):
        output.set_editor_property(prop, value)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_VOLUMETRIC_CLOUD, True)
    finish(material, path)
    unreal.log(f"[Weather] Saved {path}")


if __name__ == "__main__":
    main()
