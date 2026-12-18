"""Build the full Arden surface and matching grass groups and leaf cards.

Run after specialize_ground.py. Only Sward41 is installed for the game.
The older generation functions remain available to offline comparisons.
"""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install_flight_ground as flight
import install_walk_ground as walk
import build_groundcover as growth
import specialize_ground as sg

ROOT = "/Game/Planet/Growth"
SOURCES = ("WildGrassVlkhcbxia", "RoughMeadowGrassSkfjj", "WildGrassVczndjqja")
SURFACE = "_Sward41"
# Historical captures only. None of these simplified parents is installed.
FAMILY = {"_Sward27":flight.FIELD, "_SwardInland27":flight.INTERIOR, "_SwardLow27":flight.FOOTHILLS,
          "_SwardWalk27":walk.CONTROL}
# Normalized slant range for the 88-degree, 1920x1080 survey. The same
# smooth functions are used on clump vertices, grass cards and the ground.
OPTICS = r"""
float swardFocal = clamp(ResolvedView.ViewSizeAndInvSize.x*abs(ResolvedView.ViewToClip[0][0])/1988.26,.5,2.);
float swardRange = SWARD_METRES/swardFocal;
// Looking down, the projected area of a field fits into a smaller
// number of groups. Carry the physical cuts farther under the aircraft.
// Use the planted surface, never camera pitch, for both sides of the fade.
float overhead = smoothstep(.30,.64,mu);
float swardFall = smoothstep(76.+50.*overhead,158.+66.*overhead,swardRange);
"""

TRANSFER = r"""
float diagram = 0.;
float meadow = grassOnly;
float3 swardView = normalize(Parameters.CameraVector);
float mu = saturate(abs(dot(swardView,N)));
$OPTICS
float3 bladeNormal = N;
float physical = MeadowView.x>2.5 ? 1. : swardFall;
float swardDistance = 1.-smoothstep(1.75e6,4.7e6,Dist);
float swardAmount = swardDistance*physical*grassOnly*CanopyStrength;
float horizonCards = (1.-smoothstep(.042,.16,mu))*(1.-smoothstep(159.,248.,swardRange));
float imitated = physical*(1.-((MeadowView.x>1.5 && MeadowView.x<2.5) ? .087*horizonCards : 0.));
[branch] if (swardAmount>.00001 && UV0.x>.00001)
{
    float ageBias = saturate((Dist-4000.)*(1./44500.));
    float shadeCover = smoothstep(.27,1.17,UV2.x);
    float seep = smoothstep(.12,.74,eFlow);
    float fieldVar = (.30+1.53*shadeCover)*(1.-.126*seep*(1.-.72*shadeCover));
    float tallMix = saturate(UV0.y);
    float aspect = clamp(UV1.x,.2,1.35);
    float prob = max(0.,UV0.x);
    float depthBias = ageBias*fieldVar*(.264+.736*tallMix)*(prob+.044*shadeCover);
    float grazing = .018+max(.1,mu);
    prob *= grazing/(grazing+.85*depthBias);
    // Unresolved tufts become a porous layer. Transfer optical depth
    // through the diminishing geometry, preserving gaps down to the soil.
    // Directional optical depths fitted to the two-cluster cuts of all
    // 24 Nanite assets, including gaps between the individual crowns.
    float z=aspect*aspect*(rcp(max(.000625,mu*mu))-1.);
    float shortTau=.165*prob*(1.-tallMix)*sqrt(1.+.859*z);
    float tallTau=1.470*prob*tallMix*sqrt(1.+.475*z);
    float2 tau=float2(shortTau,tallTau)*1.442695*MeadowView.y;
    float2 exact=1.-exp2(-tau);
    float2 seen=float2(exact.x*(1.-exact.y),exact.y);
    float through=seen.x+seen.y;
    float weightTall=seen.y/max(.0001,through);
    float3 leanM = (swardView-up*dot(swardView,up))/max(.145,mu);
    float2 shearUV = domIsX ? leanM.zy : (domIsY ? leanM.xz : leanM.xy);
    FGroundProjection shortMap=UVdm;
    FGroundProjection tallMap=UVdf1;
    shortMap.xy += mul(rot37,shearUV)*(.055*aspect);
    tallMap.xy += mul(rot29,shearUV)*(.164*aspect);
    // The dominant-plane basis starts at an integral multiple of 96 m.
    // This smooth warp repeats exactly across patch boundaries. Slope <= .114.
    float2 fieldPhase=abs(2.*frac(UV0d.xy*float2(1./48.,1./96.))-1.);
    float2 meadowCurl=(fieldPhase*fieldPhase*(3.-2.*fieldPhase)-.5)*float2(1.82,3.64);
    shortMap.xy+=float2(meadowCurl.y,-meadowCurl.x);
    tallMap.xy+=meadowCurl;
    float fieldArea=abs(gdxm.x*gdym.y-gdxm.y*gdym.x);
    float fieldPixel=sqrt(fieldArea);
    float fieldFeather=smoothstep(1.8,4.5,fieldArea);
    // At grazing incidence the projected area can be orders of magnitude
    // larger than the view across the stems. Preserve the short axis of
    // the footprint. Keep gradients on both axes so long rays still filter.
    float grassRake=1.-smoothstep(.10,.53,mu);
    float acrossTips=grassRake*smoothstep(.085,.30,fieldPixel);
    float fieldWidth=(1.+.25*fieldFeather)*(1.-.22*acrossTips);
    float4 shortField=TRI_TAP(TCanopyMeadow,shortMap,gdxm*fieldWidth,gdym*fieldWidth,28.8);
    float4 tallField=TRI_TAP(TCanopyPasture,tallMap,gdxf1*fieldWidth,gdyf1*fieldWidth,28.8);
    float vigor=saturate((aspect-.62)*2.25);
    float moisture=saturate(.55-.48*dry+.54*eFlow+.20*hollows+.32*(vigor-.5));
    float3 shortTone=float3(.072656,.086299,.034155)*.841;
    float3 tallTone=float3(.157145,.157074,.074189)*.693;
    float3 pigment=lerp(shortTone,tallTone,weightTall);
    pigment*=lerp(float3(1.10,.90,.78),float3(.73,1.02,.94),moisture);
    float3 toKey=ResolvedView.AtmosphereLightDirection[0].xyz;
    float keyWeight=smoothstep(0.,.30,dot(up,toKey));
    float lightResponse=clamp(1.+.90*keyWeight*dot(swardView,toKey),.45,1.80);
    float stain=clamp(.97+.46*hummocks-.18*hollows-.18*sedge,.54,1.50);
    pigment*=stain*lerp(float3(1.,1.,1.),meadowGrain,.58);
    // A view onto the tips receives more sky light than one into the
    // stems. During handover the remaining geometry still shades the roots.
    float3 stemLight=lerp(float3(1.44,1.40,1.71),float3(1.56,1.51,2.15),smoothstep(.10,.69,mu));
    float fieldRootShade=lerp(.42,1.,smoothstep(100.,202.,swardRange));
    pigment*=.197*lightResponse*float3(1.26,1.,.82)*stemLight*fieldRootShade;
    // The dark roots disappear as the view becomes tangent to the hill.
    // A shallow view sees mostly the sunlit sides of the tall yellow tips.
    float stemEdge=(1.-smoothstep(.034,.105,mu))*smoothstep(80.,160.,swardRange);
    pigment*=lerp(float3(1.,1.,1.),float3(1.27,1.20,1.06),stemEdge);
    pigment*=lerp(1.,.68,saturate(SurfaceWater.x));
    pigment=lerp(pigment,float3(.49,.56,.64),saturate(SurfaceWater.y)*.43);
    // Fine and coarse views of the same projected crowns isolate details
    // near the footprint. The other rotation gives independent soil gaps.
    // All three samples remain anchored to the ground through the descent.
    float lowCrowns=TRI_TAP(TCanopyMeadow,shortMap,gdxm*2.55,gdym*2.55,28.8).x;
    // Keep broader crowns at grazing angles and beyond individual tufts.
    float fieldRake=(1.-smoothstep(.06,.39,mu)*(1.-fieldFeather))*(1.-.29*acrossTips);
    float crownDetail=shortField.x-lowCrowns+.85*fieldRake*(lowCrowns-.464887);
    float crownGain=min(111.,14.5*sqrt(1.+10.5*fieldArea))*fieldWidth*(1.-.12*fieldRake);
    float leafNoise=clamp(crownDetail*crownGain,-2.5,2.5);
    float tallResidual=tallField.w-.26119*tallField.x-.110323;
    float gapNoise=clamp(tallResidual*min(100.,38.*sqrt(1.+5.8*fieldArea))*sqrt(fieldWidth),-2.5,2.5);
    // Keep the two measured variations but break the rows made by repeating
    // the same bright tips and gaps. Rotate their centered, near-unit signals
    // together. Their summed variance is unchanged before clipping.
    // A continuous phase on 32 by 24 metre triangles, with half-row offset.
    // The 96 m projection blocks give exact integer shifts of (3,0), (-2,4).
    float2 grainCell=UV0d.xy*float2(1./32.,1./24.);
    grainCell.x-=.5*grainCell.y;
    int2 grainSite=int2(floor(grainCell)+float2(3.*UV0d.blocks.x-2.*UV0d.blocks.y,4.*UV0d.blocks.y));
    float2 grainUV=frac(grainCell);
    float diagonal=1.-grainUV.x-grainUV.y;
    float3 baryGrain=float3(abs(diagonal),diagonal<0. ? 1.-grainUV.yx : grainUV);
    // Both triangles share the second and third vertices. Hash the integer
    // vertices, never a camera position, patch ID or rounded screen pixel.
    uint grainSeed=asuint(grainSite.x)*0x68e31da5u+asuint(grainSite.y)*0x1b56c4e9u;
    uint3 grainKeys=grainSeed+uint3(diagonal<0. ? 0x8439e28eu : 0u,0x68e31da5u,0x1b56c4e9u);
    grainKeys=(grainKeys^(grainKeys>>16u))*0x7feb352du;
    grainKeys=(grainKeys^(grainKeys>>15u))*0x846ca68bu;
    grainKeys^=grainKeys>>16u;
    float phaseGrain=dot(baryGrain,float3(grainKeys&65535u))*(12.56637061/65536.)-6.28318531;
    float spinSin,spinCos;
    sincos(phaseGrain,spinSin,spinCos);
    // Gap contrast is about 0.85 of crown contrast at these footprints.
    float2 sourceGrain=float2(leafNoise,1.17*gapNoise);
    leafNoise=clamp(dot(sourceGrain,float2(spinCos,spinSin)),-2.5,2.5);
    gapNoise=clamp(dot(sourceGrain,float2(-spinSin,spinCos))*(1./1.17),-2.5,2.5);
    // In a grazing footprint, filtering isotropic crown maps mutes the
    // narrow dimension first. Resolve a second band of the scanned tufts
    // on a long, thin footprint. Select two *fixed* directions, then
    // interpolate their signals. Rotating UVs to face the camera would
    // make the entire hillside slide when the pilot turned.
    float slantBand=(1.-smoothstep(.205,.605,mu))*smoothstep(87.,149.,swardRange)
        *(1.-smoothstep(1.46,3.24,fieldPixel));
    [branch] if (slantBand>.001)
    {
        float2 rayPlane=domIsX ? swardView.zy : (domIsY ? swardView.xz : swardView.xy);
        float sector=atan2(rayPlane.y,rayPlane.x)*(32./3.14159265);
        int adjacent=(int)floor(sector);
        float wSector=frac(sector);
        float2 weightsTips=normalize(float2(1.-wSector,wSector));
        float2 tips=0.;
        [unroll] for(int choice=0;choice<2;++choice)
        {
            // Each sector has its own stationary axes, even at the wrap.
            float az=float((adjacent+choice)&63)*(3.14159265/32.);
            float dirS,dirC;
            sincos(az,dirS,dirC);
            float2x2 braid=float2x2(-2.9*dirS,2.9*dirC,.232*dirC,.232*dirS);
            FGroundProjection upright;
            upright.Set(UV0d.xy,planeD,braid);
            upright.xy+=float2(-meadowCurl.x,meadowCurl.y);
            float2 gxTips=mul(braid,g0xd)*.73;
            float2 gyTips=mul(braid,g0yd)*.73;
            float fine=TRI_TAP(TCanopyMeadow,upright,gxTips,gyTips,28.8).x;
            float broad=TRI_TAP(TCanopyMeadow,upright,2.52*gxTips,2.52*gyTips,28.8).x;
            tips[choice]=fine-.60*broad-.40*.464887;
        }
        // These coefficients describe the measured variance of the
        // residual between the two filtered versions of the crown atlas.
        float tipGain=min(103.,sqrt(111.+698.*fieldArea+76.*fieldArea*fieldArea));
        float focused=clamp(dot(weightsTips,tips)*tipGain,-2.5,2.5);
        float2 blendTips=normalize(float2(1.-.765*slantBand,.765*slantBand));
        leafNoise=clamp(dot(blendTips,float2(leafNoise,focused)),-2.5,2.5);
    }
    // The full mesh reference loses tip contrast above the meadow as
    // more stems fall in one pixel. Match that footprint without reducing
    // the mean coverage, the geometry budget or any underfoot detail.
    float tipFootprint=smoothstep(.34,.77,mu)*
        (.155*smoothstep(230.,460.,swardRange)+.18*smoothstep(725.,1125.,swardRange));
    float grainScale=MeadowView.z*(1.-smoothstep(1.95,4.2,fieldPixel))*(1.-tipFootprint);
    // Modulate only the smaller of covered and exposed fractions. At
    // zero density the soil stays bare, at full closure no hole is cut.
    float averageRay=1.-exp2(-dot(tau,float2(1.,1.))*imitated);
    float gapVariation=clamp(.88*grainScale*gapNoise,-1.,1.);
    averageRay+=min(averageRay,1.-averageRay)*gapVariation;
    // Exposed and shadowed tips. Subtract half the log variance so
    // increasing the local contrast preserves average reflected energy.
    float tipSpread=min(1.65,grainScale*lerp(1.32,1.10,smoothstep(190.,420.,swardRange)));
    float tipVariance=tipSpread*tipSpread*min(1.,3.95/max(.001,fieldArea));
    float glint=clamp(exp2(tipSpread*leafNoise-.346574*tipVariance),.14,4.);
    canopyBlend=saturate(averageRay*swardDistance);
    canopyColour=pigment*(.90+.10*vigor)*glint*CanopyStrength;
    canopyShade=clamp(.94-.33*lerp(.50988,.69618,weightTall)-.09*hollows+.05*vigor+.04*leafNoise*grainScale,.42,1.);
    float2 cant=float2(leafNoise,gapNoise)*(.125*grainScale);
    float3 des=TRI_N_AXIS(domIsX,domIsY,cant)-N;
    bladeNormal=normalize(N+des);
    diagram=through;
}
""".replace("$OPTICS", OPTICS.replace("SWARD_METRES","(.01*Dist)"))


def transform(arden, suffix=SURFACE):
    if suffix == SURFACE:
        if not arden.startswith(sg.TAG):
            raise ValueError("Expected the full Arden ground")
        # Start with the complete scan graph. Small projected footprints
        # keep the original close surface. When pixels become too large,
        # blend directly into the same distant surface as the orbital view.
        start = flight.SCALE + flight.START + """
survey = max(survey,room*smoothstep(.115,.28,pixelMetres));
"""
        parent = sg.replace_once(arden,flight.START,start)
        parent = sg.replace_once(parent,flight.SAFETY,"[branch] "+flight.SAFETY)
    elif suffix in FAMILY:
        parent=(walk.transform(arden,walk.CONTROL) if suffix=="_SwardWalk27"
                else flight.transform(arden,FAMILY[suffix]))
    else:
        raise ValueError("Unknown sward material "+suffix)
    a="float diagram = 0.;"
    b="float litLeaves = canopyBlend*meadow;"
    if parent.count(a)!=1 or parent.count(b)!=1 or parent.index(a)>parent.index(b):
        raise ValueError("Ground canopy section has changed")
    output=parent[:parent.index(a)]+TRANSFER+parent[parent.index(b):]
    # Both the distant early exit and full shader use the same blade normal.
    anchors=("AO = lerp(reliefAO,canopyShade,canopyBlend);",
             "AO = lerp(lerp(AO, reliefAO, survey),canopyShade,canopyBlend);")
    if suffix != SURFACE:
        anchors+=("AO = lerp(lerp(fieldAO,reliefAO,survey),canopyShade,canopyBlend);",)
    for key in anchors:
        output=sg.replace_once(output,key,key+"\nNormal=normalize(lerp(Normal,bladeNormal,canopyBlend));")
    return flight.TAG+suffix[1:]+" from "+sha256(parent.encode()).hexdigest()+"\n"+output


# The clump is an opaque scan group. Move the blade tips to the root plane
# continuously while ground coverage rises. It disappears under the surface
# before the page can be retired. Independent wind and contact remain on
# the close, expanded individual plants.
GROUP_WPO = r"""
float3 offset=GetTranslatedWorldPosition(Parameters)-ResolvedView.TranslatedWorldCameraOrigin;
float3 axis=GetInstanceToWorldDF(Parameters).M[2].xyz;
float mu=abs(dot(normalize(offset),normalize(axis)));
$OPTICS
float fall=(max(0.,Local.z+1.2)*swardFall+34.*smoothstep(.76,1.,swardFall));
return -fall*axis;
""".replace("$OPTICS",OPTICS.replace("SWARD_METRES","(.01*length(offset))"))

# The source Nanite groups show proportionally more of their shaded
# blades from overhead, and more lit tips from a tangent view. Pass the
# exposure term through the existing local plant attributes. The original
# individual plants and the distant terrain use their own response.
GROUP_STEM = growth.STEM_CODE.replace(
    "return float3(h, soil, saturate(Traits.x));",
    """float3 toStem=GetTranslatedWorldPosition(Parameters)-ResolvedView.TranslatedWorldCameraOrigin;
float3 planted=GetInstanceToWorldDF(Parameters).M[2].xyz;
float side=1.-smoothstep(.055,.213,abs(dot(normalize(toStem),normalize(planted))));
return float4(h,soil,saturate(Traits.x),side);""")
GROUP_LEAF = growth.LEAF_CODE.replace(
    "float3 living = Albedo * Chlorophyll;",
    """float3 exposure=lerp(float3(.941,.888,.866),float3(1.19,1.23,1.13),saturate(Life.w));
float3 living = Albedo * Chlorophyll * exposure;""")


def group_response(ue, maps, material):
    leaf=maps.property_input(ue,material,"BASE_COLOR")
    if not isinstance(leaf,ue.MaterialExpressionCustom):
        raise ValueError("Unexpected group leaf shader")
    carries=[x for x in maps.linked(ue,material,leaf)
             if isinstance(x,ue.MaterialExpressionVertexInterpolator)]
    if len(carries)!=1:
        raise ValueError("Expected a single growth interpolator")
    inputs=maps.linked(ue,material,carries[0])
    if len(inputs)!=1 or not isinstance(inputs[0],ue.MaterialExpressionCustom):
        raise ValueError("Unexpected group growth input")
    stem=inputs[0]
    stem_source=stem.get_editor_property("code")
    leaf_source=leaf.get_editor_property("code")
    kind=ue.CustomMaterialOutputType
    if "Life.w" not in GROUP_LEAF or "float4(h," not in GROUP_STEM:
        raise RuntimeError("Could not specialize the group shader")
    if (stem_source==GROUP_STEM and leaf_source==GROUP_LEAF and
            stem.get_editor_property("output_type")==kind.CMOT_FLOAT4):
        return False
    if (stem_source not in (growth.STEM_CODE,GROUP_STEM) or
            leaf_source not in (growth.LEAF_CODE,GROUP_LEAF)):
        raise ValueError("Unknown group response source")
    stem.set_editor_property("output_type",kind.CMOT_FLOAT4)
    stem.set_editor_property("code",GROUP_STEM)
    leaf.set_editor_property("code",GROUP_LEAF)
    return True


def group_material(ue):
    assets=ue.EditorAssetLibrary
    edit=ue.MaterialEditingLibrary
    import plant_maps as maps
    path=ROOT+"/M_Sward27"
    if not assets.does_asset_exist(path):
        if not assets.duplicate_asset(ROOT+"/M_Groundcover",path):
            raise RuntimeError("Cannot create short-stem material")
    material=assets.load_asset(path)
    wpo=maps.property_input(ue,material,"WORLD_POSITION_OFFSET")
    if not isinstance(wpo,ue.MaterialExpressionCustom):
        raise ValueError("Unexpected stem graph layout")
    previous=wpo.get_editor_property("code")
    changed=group_response(ue,maps,material)
    if previous!=GROUP_WPO:
        if previous!=growth.BREEZE_CODE and not previous.startswith("\nfloat3 offset=GetTranslatedWorldPosition(Parameters)"):
            raise ValueError("Unknown stem displacement source")
        wpo.set_editor_property("code",GROUP_WPO)
        changed=True
    if changed:
        edit.recompile_material(material)
        if not assets.save_asset(path,only_if_is_dirty=False):
            raise RuntimeError("Failed to save the clump response")
    for name in SOURCES:
        dest=ROOT+"/MI_Sward27_"+name
        if not assets.does_asset_exist(dest) and not assets.duplicate_asset(ROOT+"/MI_MS_"+name,dest):
            raise RuntimeError("Missing source grass "+name)
        inst=assets.load_asset(dest)
        if inst.get_editor_property("parent")!=material:
            edit.set_material_instance_parent(inst,material)
        # Baked stem groups are brighter than the same individual Nanite
        # plants at 55–110 m. Compensate only the batch material. Rebuild
        # from the unmodified scan so repeated imports do not compound it.
        pigment=tuple(v*gain for v,gain in zip(growth.PLANTS[name][0],(.785,.722,.68)))
        # UE 5.8 updates the instance but returns a constant false. Read
        # the resolved vector back so a misspelled name cannot pass.
        edit.set_material_instance_vector_parameter_value(inst,"Chlorophyll",ue.LinearColor(*pigment,1.))
        observed=edit.get_material_instance_vector_parameter_value(inst,"Chlorophyll")
        rgba=(observed.r,observed.g,observed.b,observed.a)
        if any(abs(a-b)>.00001 for a,b in zip(rgba,(*pigment,1.))):
            raise RuntimeError(f"Group pigment mismatch on {dest} {rgba} vs {pigment}")
        ue.log(f"[Sward] Verified {name} RGB {rgba[:3]}")
        if not assets.save_asset(dest,only_if_is_dirty=False):
            raise RuntimeError("Cannot save "+dest)
    ue.log("[Sward] Verified the three scanned clump materials")


# The proxy spans one Group (up to 96 individual tufts). Each card is a
# tight trapezoid in camera azimuth. All four vertices share its rooted
# frame, inclination, mip choice and threshold phase, even at a tile edge.
CARD_FRAME = r"""
float3x3 axes = (float3x3)GetInstanceToWorldDF(Parameters).M;
float3 before = mul(Local,axes);
float3 foot = GetTranslatedWorldPosition(Parameters)-before;
float3 toCamera = ResolvedView.TranslatedWorldCameraOrigin-foot;
float3 up = normalize(axes[2]);
float3 eye = normalize(toCamera);
float mu = abs(dot(eye,up));
"""

CARD_PLANE = r"""
float2 t=saturate(.5+Local.xy*.01);
float z=lerp(Low.x,Low.y,t.y);
float x=lerp(lerp(Low.z,High.x,t.x),lerp(High.y,High.z,t.x),t.y);
"""

FACE = CARD_FRAME + CARD_PLANE + r"""
// Every vertex has the same rooted view. Once coverage is zero, collapse
// the quad before rasterization. Leave a small guard against roundoff.
if (mu>=.161) return -before;
float3 right=cross(eye,up);
right*=rsqrt(max(.000001,dot(right,right)));
float3 tangent=cross(up,right);
// Preserve the visible footprint of deeper clumps at grazing angles.
// The offset is in plant space and tapers off toward aerial views.
float slant=(Pivot-z)*Slope*(1.-smoothstep(.17,.47,mu));
return (right*x+tangent*slant)*(100.*Config.z)+up*(100.*z*Height)-before;
"""

COORDINATES = CARD_PLANE + r"""
float2 inside=saturate(float2(.5+x/5.5,(1.04-z)/1.16));
float2 uv=(Config.xy+float2(.0625,.125)+inside*float2(.875,.75))/float2(8.,16.);
return float4(uv,floor(Config.y*.25),z);
"""

VISIBILITY = CARD_FRAME + OPTICS.replace("SWARD_METRES","(.01*length(toCamera))") + r"""
float horizonCards=(1.-smoothstep(.042,.16,mu))*(1.-smoothstep(159.,248.,swardRange));
float mip=clamp(log2(max(.001,swardRange*(82./994.13))),0.,5.);
return float3(mip,swardFall*horizonCards,Traits.y);
"""

ORIENTATION = r"""
return normalize(GetInstanceToWorldDF(Parameters).M[2].xyz);
"""
HABITAT = r"""
return float2(Dry+.31*Traits.z-.136-.29*Traits.x,saturate(Traits.x));
"""

MASK = r"""
float alpha=Texture2DSampleLevel(Plants,PlantsSampler,Atlas.xy,Visibility.x).a;
// The crop loses a little area in the coarsest mips. Compensate only for
// the missing edge texels, with coefficients measured from the same bake.
float3 q3=float3(.9994,.9911,.9969);
float3 q4=float3(.8930,.9479,.9249);
float3 q5=float3(.6778,.8949,.8691);
float3 norm=lerp(lerp(q3,q4,saturate(Visibility.x-3.)),q5,saturate(Visibility.x-4.));
float area=Atlas.z<.5?norm.x:(Atlas.z<1.5?norm.y:norm.z);
float coverage=saturate(alpha/area*Calibration.y)*Visibility.y;
float noise=frac(52.9829189*frac(dot(Parameters.SvPosition.xy+5.588238*float(View.StateFrameIndexMod8),
                                     float2(.06711056,.00583715)))+Visibility.z);
return coverage>noise?1.:0.;
"""

# Keep the scan's albedo, transmission, roughness and exposure. The final
# normals follow the measured spread of visible blades in the rooted frame.
CARD_LEAF = r"""
// The coverage mip is area preserving. Keep a little more colour and
// vein detail inside the cutout, whose empty texels use pull-push fill.
float detail=max(.0,Visibility.x-.72);
float3 Albedo=Texture2DSampleLevel(Plants,PlantsSampler,Atlas.xy,detail).rgb;
float4 optics=Texture2DSampleLevel(LightMapData,LightMapDataSampler,Atlas.xy,detail);
float3 up=normalize(PlantUp);
float3 right=normalize(cross(Parameters.CameraVector,up));
float3 flatEye=cross(up,right);
float2 projected=optics.ba*2.-1.;
// Filtering the two measured normal components loses their variance.
// Lifting them to the hemisphere directly would point the entire mipped
// field at the viewer. Reconstruct the visible slope distribution, fit
// to 73 incident directions per species. Use stable patches in the
// original scan. A single slope across a 5 m clump makes a visible slab.
float3 slopes=Atlas.z<.5?float3(1.444,1.583,-.058):
                    (Atlas.z<1.5?float3(1.336,1.035,-.028):float3(1.506,1.844,-.186));
uint2 patchId=(uint2)floor(Atlas.xy*float2(4096./19.,2048./10.));
uint signature=uint(Visibility.z*16777216.) ^ (patchId.x+patchId.y*257u)*0x9e3779b9u;
signature ^= signature>>16; signature*=0x7feb352du;
signature ^= signature>>15; signature*=0x846ca68bu;
signature ^= signature>>16;
float2 seed=float2(signature&65535u,signature>>16)*(2./65535.)-1.;
float2 lean=projected*2.+float2(0.,slopes.z)+slopes.xy*seed*Calibration.z;
Blade=normalize(right*lean.x+up*lean.y+flatEye);
float transmission=Atlas.z<.5?.05514:(Atlas.z<1.5?.21473:.24294);
float3 Packed=float3(optics.rg,transmission);
float3 Chlorophyll=Atlas.z<.5?$SHORT:(Atlas.z<1.5?$MEADOW:$TALL);
Chlorophyll*=Calibration.x;
float normalizedHeight=saturate(Atlas.w*(Atlas.z<.5?2.75:1.16));
float3 Life=float3(normalizedHeight,saturate(Soil.x+.18*normalizedHeight),Soil.y);
""" + growth.LEAF_CODE
for label, plant in zip(("$SHORT", "$MEADOW", "$TALL"), SOURCES):
    CARD_LEAF = CARD_LEAF.replace(label,"float3"+str(growth.PLANTS[plant][0]))


def import_cards(ue):
    """Import RGBA in both maps. Alpha holds optical area or an averaged normal."""
    from import_downloaded_megascans import import_scan_texture
    source=Path(__file__).resolve().parents[2]/"SourceAssets/generated/arden_cards27"
    manifest=json.loads((source/"manifest.json").read_text())
    if (manifest["texture_size"]!=[4096,2048] or manifest["inner"]!=[448,96]
            or manifest["grid"]!=[8,16] or manifest["uv_offset"]!=[.0625,.125]):
        raise ValueError("The proxy UV layout changed")
    digests={v["name"]:v["sha256"] for v in manifest["outputs"]}
    assets=ue.EditorAssetLibrary
    images=[]
    for suffix,kind in (("DA","color"),("L","ormh")):
        name="T_ArdenGrassCards_"+suffix
        src=source/(name+".png")
        raw=src.read_bytes()
        if (sha256(raw).hexdigest()!=digests[src.name] or
                struct.unpack_from(">IIBB",raw,16)!=(4096,2048,8,6)):
            raise RuntimeError("Invalid RGBA8 atlas "+name)
        path=ROOT+"/"+name
        texture=assets.load_asset(path) if assets.does_asset_exist(path) else None
        tag="SpaceGame_SwardSource"
        if texture is None or assets.get_metadata_tag(texture,tag)!=digests[src.name]:
            texture=import_scan_texture(src,ROOT,name,kind,4096)
            assets.set_metadata_tag(texture,tag,digests[src.name])
        texture.set_editor_property("compression_settings",ue.TextureCompressionSettings.TC_BC7)
        texture.set_editor_property("compression_no_alpha",False)
        texture.set_editor_property("mip_gen_settings",ue.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
        texture.set_editor_property("never_stream",True)
        texture.set_editor_property("srgb",kind=="color")
        if texture.get_editor_property("compression_no_alpha") or not assets.save_loaded_asset(
                texture,only_if_is_dirty=False):
            raise RuntimeError("Failed to preserve the atlas channels in "+path)
        images.append(texture)
    return images


def card_material(ue):
    from build_precipitation import water_node
    from build_content import (EDIT, connect, connect_property, constant, custom_node, expr,
                               finish, material_asset)
    primary,details=import_cards(ue)
    kind=ue.CustomMaterialOutputType
    props=ue.MaterialProperty
    sample=ue.MaterialSamplerType
    mat,path=material_asset(ROOT,"M_ArdenCard27")
    mat.set_editor_property("two_sided",True)
    mat.set_editor_property("tangent_space_normal",False)
    mat.set_editor_property("shading_model",ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("blend_mode",ue.BlendMode.BLEND_MASKED)
    mat.set_editor_property("opacity_mask_clip_value",.5)
    EDIT.set_base_material_usage(mat,ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES,True)

    def data(label,offset,vector=False):
        op=(ue.MaterialExpressionPerInstanceCustomData3Vector if vector
            else ue.MaterialExpressionPerInstanceCustomData)
        node=expr(mat,op,-1980,-935+offset*118)
        node.set_editor_property("data_index",offset)
        return (label,node,"")

    def texture(label,image,mode,y):
        node=expr(mat,ue.MaterialExpressionTextureObjectParameter,-865,y)
        node.set_editor_property("parameter_name",label)
        node.set_editor_property("texture",image)
        node.set_editor_property("sampler_type",mode)
        return (label,node,"")

    def varying(label,src,width,pins,y):
        node=custom_node(mat,src,width,pins,-1420,y)
        value=expr(mat,ue.MaterialExpressionVertexInterpolator,-876,y)
        connect(node,"",value,"VS")
        return (label,value,"")

    local=("Local",expr(mat,ue.MaterialExpressionPreSkinnedPosition,-1970,1050),"")
    dry=data("Dry",0)
    traits=data("Traits",1,True)
    config=data("Config",4,True)
    shape=[local,config,data("Low",8,True),data("High",11,True)]
    face=custom_node(mat,FACE,kind.CMOT_FLOAT3,
                     shape+[data("Height",7),data("Slope",14),data("Pivot",15)],-1360,690)
    connect_property(face,"",props.MP_WORLD_POSITION_OFFSET)
    optical=expr(mat,ue.MaterialExpressionVectorParameter,-957,-1160)
    optical.set_editor_property("parameter_name","CardOptics")
    optical.set_editor_property("default_value",ue.LinearColor(.49,.40,1.,1.))
    common=[("Calibration",optical,"RGB"),
            texture("Plants",primary,sample.SAMPLERTYPE_COLOR,-947),
            varying("Atlas",COORDINATES,kind.CMOT_FLOAT4,shape,-627),
            varying("Visibility",VISIBILITY,kind.CMOT_FLOAT3,[local,config,traits],-360)]
    mask=custom_node(mat,MASK,kind.CMOT_FLOAT1,common,-338,-675)
    connect_property(mask,"",props.MP_OPACITY_MASK)
    leaf=custom_node(mat,CARD_LEAF,kind.CMOT_FLOAT3,
                     common+[texture("LightMapData",details,sample.SAMPLERTYPE_LINEAR_COLOR,425),
                             varying("Soil",HABITAT,kind.CMOT_FLOAT2,[dry,traits],-86),
                             varying("PlantUp",ORIENTATION,kind.CMOT_FLOAT3,[local],148),
                             ("SurfaceWater",water_node(mat,771),"")],-299,-239,
                     extra_outputs=(("Diffusion",kind.CMOT_FLOAT3),("Gloss",kind.CMOT_FLOAT1),
                                    ("Ambient",kind.CMOT_FLOAT1),("Blade",kind.CMOT_FLOAT3)))
    for pin,prop in (("",props.MP_BASE_COLOR),("Gloss",props.MP_ROUGHNESS),
                     ("Ambient",props.MP_AMBIENT_OCCLUSION),("Blade",props.MP_NORMAL),
                     ("Diffusion",props.MP_SUBSURFACE_COLOR)):
        connect_property(leaf,pin,prop)
    # The broad unresolved highlight from a clump has lower peak intensity
    # than one wet leaf in the original material.
    connect_property(constant(mat,.23,553),"",props.MP_SPECULAR)
    finish(mat,path)
    ue.log("[Sward] Verified masked leaf cards "+path)


def install_surface(ue):
    """Refresh only the terrain parent, retaining installed grass meshes and cards."""
    flight.install(ue,modes=(SURFACE,),derivative=transform)


def install(ue):
    install_surface(ue)
    group_material(ue)
    card_material(ue)
    ue.log("[Sward] SUCCESS")


if __name__=="__main__":
    import unreal
    install(unreal)
