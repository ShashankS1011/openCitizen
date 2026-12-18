"""Compact inland grass treatment for projected Arden patches past the near field.

Insert after the scene's common meadow prelude. Caller owns survey, the
projected plant canopy, diagnostic displays, and the near-field transition.
Input names match specialize_ground.py on a living mode-zero planet.
"""


def declarations():
    return """float3 fieldColor = 0.;
float fieldGrass = 0.;
float3 fieldNormal = N;
float fieldAO = 1.;
float fieldRough = .89;
float fieldSpecular = .30;
float3 fieldEmissive = 0.;
"""


def body():
    return r"""{
    // Physical coverage and the continuous broad pigment survive through
    // the transition. Keep the same snapped, rotated scan coordinates.
    float grove = saturate(W.r / max(.001,1.-W.g));
    fieldGrass = 1.-grove;
    float driftN = Tone.At(P,2400.,0.);
    float driftM = .76+.48*driftN;
    float3 turf = Tone.Field(P,driftN);
    float arid = .5;
    [branch] if (dry>.275) arid=Tone.At(P,1400.,3.);
    float3 green = Tone.Grass(turf,driftN,arid,dry)*BiomeTint.rgb;
    float3 fieldAlbedo=0.;
    float3 leafSlope=0.;
    float turfNear=1.-smoothstep(3500.,9500.,Dist);
    float turfFar=smoothstep(12000.,50000.,Dist);
    float matOcclusion=1.;
    float matRough=.89+.04*grove;
    float3 grassGain=float3(3.03208,4.12737,9.06199);
    float3 rockGain=float3(.23821,.34058,.51120);
    float3 visualLuma=float3(.30,.59,.11);
    float trail=0.;
    [branch] if (fieldGrass>.001)
    {
        float3 d=0.;
        [branch] if (turfNear>.01)
        {
            float2 here=UV0d.Address(float2(2.,2.));
            float2 gx=g0xd*.5;
            float2 gy=g0yd*.5;
            float3 a=Texture2DSampleGrad(TGrassD,TGrassDSampler,here,gx,gy).rgb*grassGain;
            float2 v=Texture2DSampleGrad(TGrassN,TGrassDSampler,here,gx,gy).rg;
            float2 m=Texture2DSampleGrad(TGrassA,TGrassDSampler,here,gx,gy).rg;
            float straw=smoothstep(.38,.82,dry);
            [branch] if(straw>.001)
            {
                float3 b=Texture2DSampleGrad(TDryD,TGrassDSampler,here,gx,gy).rgb*float3(2.30132,3.19418,4.80619);
                a=lerp(a,b,straw);
            }
            d += turfNear*a;
            float2 tilt=v*2.-1.;
            float3 s=(scanU*tilt.x+scanV*tilt.y)*rsqrt(max(.195,1.-dot(tilt,tilt)));
            leafSlope+=(s-N*dot(s,N))*turfNear*fieldGrass;
            matOcclusion*=lerp(1.,max(.2,m.x),.83*turfNear*fieldGrass);
            matRough=lerp(matRough,m.y,.71*turfNear*fieldGrass);
        }
        [branch] if(turfNear<.99 && turfFar<.99)
        {
            d+=TRI_TAP(TGrassD,UVdm,gdxm,gdym,6.).rgb*grassGain*(1.-turfNear);
            [branch] if(Dist<22000.)
            {
                float2 middle=mul(TRI_TAP(TGrassN,UVdm,gdxm,gdym,6.).rg*2.-1.,rot37);
                leafSlope+=(scanU*middle.x+scanV*middle.y)*(1.-turfNear)*(1.-smoothstep(9400.,22000.,Dist))*fieldGrass;
            }
        }
        d*=1.-turfFar;
        [branch] if(turfFar>.01)d+=TRI_COLOR_F(TGrassD,48.)*grassGain*turfFar;
        float3 sward=lerp(1.,d,.85)*green;
        [branch] if(Dist<12000. && grove<.52)
        {
            // Preserve the broad winding trail through the existing grass.
            float bend=(Tone.At(P,7200.,134.)-.5)*3200.;
            float route=Tone.At(P+float3(bend,-bend*.7,bend*.5),9500.,140.)*2.-1.;
            float open=(1.-smoothstep(.18,.52,grove))*(1.-smoothstep(.55,.88,dry));
            float dissolve=open*(1.-smoothstep(5000.,12000.,Dist));
            float mossN=Tone.At(P,260.,147.);
            float pocketN=Tone.At(P,1400.,144.);
            float speck=smoothstep(.58,.84,.62*pocketN+.38*mossN);
            float wornPath=(1.-smoothstep(.018,.062,abs(route)))*dissolve;
            trail=.92*wornPath+.346*speck*dissolve;
            sward*=lerp(1.,float3(.76,1.12,.68),.42*smoothstep(.46,.16,mossN)*(1.-.65*dry)*dissolve);
            sward*=lerp(1.,float3(1.16,1.10,.84),.36*smoothstep(.56,.84,mossN)*dissolve);
            trail=saturate(trail);
            [branch] if(trail>.01)
            {
                float3 soil=TRI_TAP(TBareD,UVdm,gdxm,gdym,1.9).rgb*float3(.38975,.44184,.50578)*driftM;
                soil=lerp(soil*float3(1.16,1.06,.90),dot(soil,visualLuma)*float3(1.18,1.13,1.04),
                          .34+.32*smoothstep(.35,.85,wornPath));
                soil=soil*(.80+.44*mossN)+float3(.032,.030,.025)*smoothstep(.68,.92,mossN);
                sward=lerp(sward,soil,.88*trail);
                matOcclusion*=1.-.038*trail;
            }
        }
        float woven=(Tone.At(P,174.,5.)-.5)*(1.-smoothstep(.42,1.94,groundPixelM));
        sward*=1.+woven*.44*smoothstep(2000.,8500.,Dist);
        float shrub=saturate(.70*hollows+.31*leeShelter+.23*sedge);
        sward*=lerp(float3(1.,1.,1.),float3(.41,.62,.68),shrub);
        sward*=max(.52,1.+.47*hummocks-.21*sedge-.21*hollows)*lerp(1.,meadowGrain,.64);
        float pool=saturate(.65*hollows+.28*leeShelter);
        float3 litter=lerp(float3(.58,.46,.38),float3(.45,.48,.41),pool);
        sward*=lerp(1.,litter,(1.-smoothstep(.012,.094,slopeVal))*(1.-.56*trail));
        fieldAlbedo+=sward*fieldGrass;
    }
    [branch] if(grove>.001)
    {
        float local=1.-smoothstep(2800.,11000.,Dist);
        float3 wood=TRI_TAP(TForestD,UVdm,gdxm,gdym,12.).rgb;
        [branch] if(local>.001)wood=lerp(wood,TRI_TAP(TForestD,UV0d,g0xd,g0yd,2.).rgb,local);
        [branch] if(Dist<22000.)
        {
            float2 tilt=mul(TRI_TAP(TForestN,UVdm,gdxm,gdym,12.).rg*2.-1.,rot37);
            leafSlope+=(scanU*tilt.x+scanV*tilt.y)*grove*(1.-smoothstep(11000.,22000.,Dist));
        }
        fieldAlbedo+=wood*float3(.23565,.24483,.28971)*driftM*grove;
    }
    float3 surfaceNormal=normalize(N+leafSlope);

    // Keep the measured erosion channels. Share one near granite sample
    // between the scree, worn crests and drainage beds in this range.
    float talus=eTalusW*lerp(.42,.94,smoothstep(.010,.068,slopeVal))*(.68+.32*smoothstep(.06,.54,eTalus));
    float wear=eWearW*(.36+.64*smoothstep(.018,.14,slopeVal))*(.66+.154*eWearW);
    float flow=smoothstep(.14,.62,eFlow);
    [branch] if (max(max(talus,wear),flow)>.001)
    {
        float shortStone=1.-smoothstep(3200.,14000.,Dist);
        float farStone=smoothstep(26000.,110000.,Dist);
        float3 granite=0.;
        float3 slope=0.;
        float2 grains=float2(.85,.82);
        [branch] if(farStone<.99)
        {
            float2 here=UVdm.Address(float2(17.5,17.5));
            float2 dx=gdxm/17.5;
            float2 dy=gdym/17.5;
            granite=Texture2DSampleGrad(TRockD,TGrassDSampler,here,dx,dy).rgb*rockGain;
            float2 tilt=mul(Texture2DSampleGrad(TRockN,TGrassDSampler,here,dx,dy).rg*2.-1.,rot37);
            slope=(scanU*tilt.x+scanV*tilt.y)*lerp(1.1,1.60,smoothstep(2200.,8500.,Dist));
            grains=Texture2DSampleGrad(TRockA,TGrassDSampler,here,dx,dy).rg;
        }
        [branch] if(farStone>.01)
        {
            float3 farRGB=TRI_COLOR_F(TRockD,290.)*rockGain;
            float2 tilt130=mul(TRI_TAP(TRockN,UVdf1,gdxf1,gdyf1,130.).rg*2.-1.,rot29);
            float2 tilt290=mul(TRI_TAP(TRockN,UVdf,gdxf,gdyf,290.).rg*2.-1.,rot73);
            float2 tilt=.5*(tilt130+tilt290);
            float3 wide=normalize(N+scanU*tilt.x+scanV*tilt.y);
            granite=lerp(granite,farRGB,farStone);
            slope=lerp(slope,(wide-N)*1.95,farStone);
        }
        float mid=Tone.At(P,6200.,52.);
        float moss=.78*(1.-smoothstep(.38,.82,dry))*smoothstep(.32,.72,.55*mid+.45*Tone.At(P,950.,99.));
        float stoneL=dot(granite,visualLuma);
        granite=lerp(granite,float3(.90,.92,.96)*stoneL,.34)*(.85+.32*mid);
        granite=lerp(granite,green*float3(.70,.84,.50),moss);
        float3 stoneNormal=normalize(N+slope);
        float3 fineRGB=granite;
        float3 fineNormal=stoneNormal;
        float2 fineProps=grains;
        [branch] if(shortStone>.005)
        {
            float2 here=UVdm.Address(float2(1.35,1.35));
            float2 dx=gdxm/1.35;
            float2 dy=gdym/1.35;
            fineRGB=Texture2DSampleGrad(TRockD,TGrassDSampler,here,dx,dy).rgb*rockGain;
            float2 tilt=mul(Texture2DSampleGrad(TRockN,TGrassDSampler,here,dx,dy).rg*2.-1.,rot37);
            fineNormal=N+scanU*tilt.x+scanV*tilt.y;
            fineProps=Texture2DSampleGrad(TRockA,TGrassDSampler,here,dx,dy).rg;
        }
        float3 fine=lerp(granite,fineRGB,shortStone*.80);
        float3 fleck=lerp(fine*float3(.84,.88,.94),dot(fine,visualLuma)*float3(.92,.96,1.02),.30);
        float3 scree=fleck*float3(.95,.96,.96)*lerp(.68,1.24,saturate(fineProps.x*1.15));
        float3 worn=lerp(fine*float3(1.42,1.44,1.48),dot(fine,visualLuma)*float3(1.52,1.54,1.58),.38)*lerp(.76,1.18,saturate(fineProps.x*1.12));
        fieldAlbedo=lerp(lerp(fieldAlbedo,scree,talus),worn,wear);
        float3 debrisN=normalize(lerp(stoneNormal,fineNormal,shortStone*.72));
        float debrisMix=1.-(1.-talus*.90)*(1.-wear*.84);
        surfaceNormal=normalize(lerp(surfaceNormal,debrisN,debrisMix));
        matRough=lerp(lerp(matRough,.95,talus*.90),.54+.24*fineProps.y,wear*.76);
        matOcclusion*=lerp(1.,clamp(fineProps.x*.95,.50,.92),talus*.88)*lerp(1.,clamp(fineProps.x*1.05,.58,1.),wear*.75);
        float channel=smoothstep(.30,.82,eFlow);
        float bank=flow*(1.-channel*.72)*(1.-.88*smoothstep(.24,.62,eTalus-eFlow*.45))*.775;
        float3 bedTint=lerp(float3(.54,.60,.68),float3(.84,.88,.94),dryRunoff);
        float3 wet=fine*bedTint*lerp(.76,1.18,saturate(fineProps.x*1.1));
        float3 sedgeCol=Tone.Grass(turf,driftN,arid,0.)*float3(.36,.90,.32)*BiomeTint.rgb;
        fieldAlbedo=lerp(fieldAlbedo,lerp(wet,sedgeCol,saturate(bank*1.18)),flow*(.58+.256*channel));
        float wetCore=channel*(1.-dryRunoff);
        fieldAlbedo*=1.-.153*flow*wetCore;
        surfaceNormal=normalize(lerp(surfaceNormal,normalize(lerp(debrisN,N,wetCore*.24)),flow*.46));
        float bedRough=lerp(.22-.14*channel,fineProps.y,dryRunoff);
        matRough=lerp(matRough,bedRough,flow*(.64+.224*channel)*(1.-.40*bank));
        matOcclusion*=1.-.44*flow*(.32+.39*channel);
    }

    fieldSpecular=.30;
    [branch] if(ScanProfile.x>.01 && Dist<16800.)
    {
        // A direct, unshifted footprint is exact for the scan plane here.
        float cover=(1.-smoothstep(5800.,16800.,Dist))*lerp(.42,1.,smoothstep(.4,.84,w0d));
        FFootprint grain;
        grain.Trace(TBiomeSurfORM,TGrassDSampler,UV0d,g0xd,g0yd,ScanProfile,scanU,scanV,
                    Parameters.CameraVector,N,N,0.,Dist,float2(0.,0.));
        float3 rgb=Texture2DSampleGrad(TBiomeSurfD,TGrassDSampler,grain.uv,grain.dxUV*.78,grain.dyUV*.78).rgb;
        float3 mean=Texture2DSampleLevel(TBiomeSurfD,TGrassDSampler,grain.uv,grain.referenceMip).rgb;
        float2 slope=Texture2DSampleGrad(TBiomeSurfN,TGrassDSampler,grain.uv,grain.dxUV*.78,grain.dyUV*.78).rg;
        float4 response=Texture2DSampleGrad(TBiomeSurfORM,TGrassDSampler,grain.uv,grain.dxUV,grain.dyUV);
        float3 optics=0.;
        [branch] if(OpticalMaps.x>.5)
            optics=Texture2DSampleGrad(TScanOptics,TGrassDSampler,grain.uv,grain.dxUV,grain.dyUV).rgb-float3(.30,0.,.502);
        float datum=ScanProfile.z;
        float3 surfaceTilt=grain.Vector(slope,N);
        float3 weights=float3(.272,.598,.13);
        float l=max(.012,dot(mean,weights));
        float grit=clamp((dot(rgb,weights)-l)/l,-.74,1.05);
        float3 tint=clamp((rgb+.012)/(mean+.012),.24,2.1);
        [branch] if(LooseProfile.x>.01 && fieldGrass>.01)
        {
            // The loose layer resolves the measured grass blade colour and
            // direction. Its coarser roughness/optics use the measured mip
            // averages of WildGrassPjwgw0 instead of another full scan stack.
            float loose=.52*saturate(fieldGrass*1.30)*(1.-.76*trail);
            float2 span=float2(LooseProfile.x,LooseProfile.x);
            float2 cell=UVdm.Address(span)+float2(.32,.57);
            float2 dx=gdxm*(.78/LooseProfile.x);
            float2 dy=gdym*(.78/LooseProfile.x);
            float3 hay=Texture2DSampleGrad(TLooseD,TGrassDSampler,cell,dx,dy).rgb;
            float2 tilt=Texture2DSampleGrad(TLooseN,TGrassDSampler,cell,dx,dy).rg*2.-1.;
            float3 leaf=(turnU*tilt.x+turnV*tilt.y)*rsqrt(max(.195,1.-dot(tilt,tilt)));
            float3 hayMean=float3(.0809,.0984,.0218);
            float baseLight=dot(hayMean,weights);
            grit=lerp(grit,clamp((dot(hay,weights)-baseLight)/baseLight,-.74,1.05),loose);
            tint=lerp(tint,clamp((hay+.012)/(hayMean+.012),.24,2.1),loose);
            surfaceTilt=lerp(surfaceTilt,leaf-N*dot(leaf,N),loose);
            response=lerp(response,float4(.9084,.8145,0.,.4981),loose);
            datum=lerp(datum,LooseProfile.z,loose);
            optics=lerp(optics,float3(.0072,0.,-.002)*step(.5,OpticalMaps.y),loose);
        }
        float trough=saturate((datum-response.a)*2.9);
        float peak=saturate((response.a-datum)*2.7);
        float gain=clamp(1.+.84*grit+.19*peak-.15*trough-.44*saturate((1.-response.r)*1.22),.22,2.07);
        float3 spectrum=lerp(gain,tint,.21)*clamp(1.+.42*optics.z,.84,1.16);
        fieldAlbedo*=lerp(1.,spectrum,cover);
        fieldSpecular=clamp(.30+cover*optics.x,.028,.88);
        float3 tangent=surfaceNormal-N*dot(surfaceNormal,N);
        float3 bump=normalize(N+surfaceTilt*1.21+.68*tangent);
        surfaceNormal=normalize(lerp(surfaceNormal,bump,cover));
        matRough=lerp(matRough,clamp(response.g+.036*trough-.064*peak-.105*optics.z,.315,.954),.63*cover);
        matOcclusion*=lerp(1.,clamp(response.r*(1.-.36*trough),.18,1.),cover*.86);
    }
    float sheltered=smoothstep(.19,.86,Extra.y)*smoothstep(.045,.62,grove)*(1.-.83*eFlowW)*(1.-smoothstep(6100.,15500.,Dist));
    fieldAlbedo=lerp(fieldAlbedo,fieldAlbedo*float3(.26,.26,.17)+float3(.028,.023,.011),sheltered);
    matRough=lerp(matRough,.862,sheltered*.61);
    [branch] if (max(SurfaceWater.x,SurfaceWater.y)>.003)
    {
        float patch=.5+.28*(driftN-.5);
        float hollow=saturate(.92*patch+.22*eFlowW+.49*(1.-matOcclusion)-.15*eWear);
        float weather=1.-smoothstep(125000.,370000.,Dist);
        float film=SurfaceWater.x*weather*(.7+.30*hollow);
        float puddle=smoothstep(.973,.999,upDot)*smoothstep(.63,.81,hollow+.12*film)*film*(.33-.11*grove);
        fieldAlbedo*=lerp(1.,float3(.59,.635,.666),film);
        matRough=lerp(lerp(matRough,min(matRough,.446+.034*grove),film),.104,puddle);
        surfaceNormal=normalize(lerp(surfaceNormal,N,.20*film+.74*puddle));
        float dusting=SurfaceWater.y*weather*smoothstep(.32,.76,hollow+.27*SurfaceWater.y);
        fieldAlbedo=lerp(fieldAlbedo,float3(.562,.647,.731)*(.67+.34*patch),dusting*.69);
        matRough=lerp(matRough,.74,dusting);
    }
    fieldColor=fieldAlbedo;
    fieldNormal=surfaceNormal;
    fieldRough=matRough;
    fieldAO=matOcclusion;
    fieldEmissive=0.;
}"""


def apply(code):
    """Standalone offline integration. Preserve the existing survey, canopy and debug."""
    first = code.index("float ragged = 0.5;")
    last = code.index("float fromSpace = smoothstep(", first)
    return code[:first] + declarations() + body() + """
float3 color=fieldColor;
float wGrass=fieldGrass;
Normal=fieldNormal;
Rough=fieldRough;
SpecularLevel=fieldSpecular;
AO=fieldAO;
Emissive=fieldEmissive;
""" + code[last:]
