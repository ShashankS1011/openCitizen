"""Rebuild the optional M_CliffStrata from the live scanned cliff master.

The instance carries its planet-local origin, altitude and the grade of its
contact plane. Reuse the original normal, albedo, height, roughness and AO
bindings. Standalone previews can use transform() without loading Unreal.
"""
from hashlib import sha256
from pathlib import Path
import sys

BASE = "/Game/Planet/Cliffs/M_CliffRock"
DEST = "/Game/Planet/Cliffs/M_CliffStrata"
TAG = "// Grounded outcrop 32\n"
PINS = (("WallSite", 0, 3), ("WallHeight", 3, 1), ("GradeN", 4, 3), ("GradeBias", 7, 1))

FRAME = r"""
// The mesh origin is on a different planet from world zero on Karris.
// Preserve the radial offset independently of both large coordinates.
float3 siteUp = normalize(WallSite + float3(0.,0.,1.e-5));
float3 Pm = .01*mul(GetPositionInstanceSpace(Parameters), (float3x3)GetInstanceToWorldDF(Parameters).M);
float3 surfaceM = WallSite + Pm;
float3 up = normalize(surfaceM + float3(0.,0.,1.e-5));
float3 P = Tone.TileF3(fmod(WallSite, TILE_CM * .01) * 100. + Pm*100.);
float localRise = dot(Pm,siteUp);
float height = WallHeight + localRise + .5*max(0.,dot(Pm,Pm)-localRise*localRise)/max(length(WallSite),1.);
float contact = dot(Pm,GradeN) + GradeBias;
float exposure = smoothstep(-1.5,6.5,contact);
float3 country = surfaceM*.001;
float3 viewDir = normalize(V + float3(0.0, 0.0, 1e-5));
"""

# Use the same orientation and seeds as the survey for both bodies. The
# atmospheric and texture paths remain unchanged. Blocks near the player
# preserve their measured physical scan scale and per-instance offsets.
COUNTRY = r"""
float3 hostColour;
float3 hostFracture;
float hostSeam;
float cliffStrataLedge=0.;
float wallPixel=length(fwidth(gradM));
float fineBand=1.-smoothstep(.64,3.9,wallPixel);
[branch] if (isDesertCliff>.5)
{
    float province=Tone.Noise(country*.019+17.);
    float basin=Tone.Noise(country*.17+province*1.61+43.);
    float fan=Tone.Noise(country*1.27+basin*1.25+85.);
    float warp=Tone.Noise(country*3.6+1.13*fan+31.);
    float crag=Tone.Noise(country*11.+warp*1.4+9.);
    float iron=smoothstep(.16,.75,province*.59+basin*.27+fan*.14);
    float bed=sin(height*.089+fan*5.7+.66*crag);
    float band=saturate(.55*iron+.27*fan+.23*crag+.14*bed);
    float3 oxide=lerp(float3(.127,.052,.029),float3(.433,.148,.057),band);
    float3 strataM=P+up*(height*86.)+float3(7440.,-5260.,2331.)*(crag-.5);
    float4 block=Tone.AtGrad(strataM,11800.,311.);
    float4 split=Tone.AtGrad(strataM+(block.w-.5)*2520.,3170.,317.);
    float joint=1.-smoothstep(.005,.065,abs(split.w-.44));
    float breakLine=1.-smoothstep(.016,.089,abs(block.w-.53+.132*(split.w-.52)));
    hostSeam=saturate(.63*breakLine*smoothstep(.18,.63,split.w)+.73*joint*fineBand);
    hostColour=lerp(oxide,float3(.23,.072,.03),.25+.16*exposure);
    hostFracture=-(.265*split.xyz*fineBand+.195*block.xyz);
    // A dipping weathered contact with broken, finer laminations. Use
    // local height even in a galaxy billions of metres from Arden.
    float section=height*.46+4.6*split.w+7.7*block.w+3.1*fan;
    float4 run=Tone.AtGrad(P+up*(height*305.),1170.,184.);
    float channel=sin(section+.42*run.w);
    float silt=sin(5.65*section+1.87*run.w);
    float thin=1.-smoothstep(.07,.39,wallPixel);
    float rim=(1.-smoothstep(.035,.36,abs(channel+.33)))*fineBand;
    float laminae=(1.-smoothstep(.06,.58,abs(silt-.21)))*thin;
    float patina=smoothstep(.32,.68,.77*run.w+.23*split.w);
    float undercut=smoothstep(.09,.92,steepCliff)*(.64+.36*patina);
    cliffStrataLedge=(channel*.42*fineBand+silt*.28*thin-.54*rim)*undercut;
    hostColour*=lerp(float3(.81,.73,.70),float3(1.18,1.23,1.28),patina*fineBand+.5*(1.-fineBand));
    hostColour*=1.+(.23*rim-.18*laminae+.093*channel*fineBand)*undercut;
    hostFracture-=run.xyz*.11*thin;
}
else
{
    float3 arc=float3(dot(country,float3(.36,.48,-.8)),dot(country,float3(-.8,.60,0.)),
                      dot(country,float3(.48,.64,.60)));
    float weather=Tone.Noise(country*.027+17.5);
    float basin=Tone.Noise(arc*.147+1.21*weather+3.7);
    float ridge=Tone.Noise(country*.71+1.65*basin+53.);
    float grove=Tone.Noise(arc*3.69+1.29*ridge+32.);
    float3 lithology=P-up*height*86.+float3(17800.,-12800.,8200.)*(ridge-.5);
    float4 buttress=Tone.AtGrad(lithology,37100.,226.);
    float4 crag=Tone.AtGrad(lithology+float3(6800.,4380.,-5300.)*(buttress.w-.5),9600.,211.);
    float4 cleft=Tone.AtGrad(lithology+(crag.w-.5)*2710.,2610.,193.);
    float fold=.74*buttress.w+.26*crag.w+.112*(cleft.w-.5);
    float3 plate=float3(arc.x*3.37,arc.z*2.11,arc.y*2.76+height*.0113);
    plate+=(buttress.w-.5)*float3(.78,-.47,1.23)+(crag.w-.5)*float3(-.15,.17,.44);
    float quartz=Tone.Noise(plate+37.88)+.104*(cleft.w-.5);
    float joint=Tone.Noise(float3(arc.x*7.38-arc.y*3.11,arc.y*2.73,
        arc.z*4.11-height*.0062)+(.43*quartz+.87*fold)+16.46);
    float mineral=(buttress.w-.5)*.76+(crag.w-.5)*.68+(quartz-.5)*.51+(joint-.5)*.48;
    float grade=saturate(.37*weather+.32*ridge+.31*grove+.025+.33*mineral);
    float cool=smoothstep(500.,2400.,height);
    float3 shale=lerp(float3(.049,.057,.062),float3(.056,.067,.084),cool);
    float3 granite=lerp(float3(.207,.153,.103),float3(.182,.171,.155),cool);
    hostColour=lerp(shale,granite,smoothstep(.108,.894,grade));
    float channel=1.-smoothstep(.008,.069,abs(crag.w+.21*(cleft.w-.5)-.48));
    float fissure=1.-smoothstep(.002,.071,abs(quartz-.47));
    float lip=1.-smoothstep(.005,.058,abs(quartz-.54));
    float ridgeBreak=smoothstep(.17,.64,joint);
    hostSeam=saturate(.43*channel+.79*fissure*ridgeBreak);
    hostColour*=max(.62,1.+.36*mineral+.29*lip*ridgeBreak-.18*channel);
    float3 relief=(.69*buttress.xyz+.82*crag.xyz)*clamp((fold-.505)/.091,-1.,1.)+.51*cleft.xyz;
    hostFracture=.23*(relief-.84*up*dot(up,relief));
}
"""

# The camera in metres. Preserve the original close scan. Let its mineral
# variation ride on the colour of the surrounding rock at long range.
RESPONSE = r"""
float3 formationDetail = clamp(cRock/max(.0001,ScanMean),.28,2.6);
float groundMatch = smoothstep(31.,510.,Dist*.01);
float3 measured = cRock * RockTint.rgb;
float3 integrated = hostColour * lerp(formationDetail,clamp(scanField,.43,1.87),.54+.19*groundMatch);
integrated *= lerp(1.,.65,hostSeam);
float deposit = saturate((.62-.44*exposure)*smoothstep(-.36,.67,upDot)+.32*hostSeam);
float3 sediment=lerp(float3(.155,.135,.113),float3(.336,.153,.063),isDesertCliff);
integrated=lerp(integrated,sediment*clamp(scanField,.52,1.58),deposit*.41);
cRock=lerp(measured,integrated,lerp(.36,.6,isDesertCliff)+
    (1.-lerp(.36,.6,isDesertCliff))*max(groundMatch,.74*(1.-exposure)));
"""

NORMAL = r"""
float rootBlend=(1.-exposure)*smoothstep(-.45,.65,dot(GradeN,N));
float reliefWeight=lerp(.38,.89,groundMatch);
float3 innerNormal=outN+reliefWeight*(hostFracture-N*dot(hostFracture,N));
float3 coherent=normalize(lerp(innerNormal,GradeN,rootBlend*(.17+.42*groundMatch)));
outN=normalize(lerp(innerNormal,coherent,saturate(1.-.48*hostSeam)));
"""

def only(code, token, value):
    if code.count(token) != 1:
        raise ValueError(f"Expected one cliff expression matching {token[:72]}")
    return code.replace(token, value)


def transform(code, tile_cm):
    """Work from the original calibrated master, never from a previous edit."""
    if code.startswith(TAG):
        raise ValueError("Expected the unmodified cliff parent")
    start = code.index("float3 up = normalize((WP - PlanetCenter.rgb)")
    end = code.index("float3 gradM =", start)
    code = only(code, code[start:end], FRAME.replace("TILE_CM", f"{tile_cm:.1f}"))
    code = only(code, "float3 P = Tone.Tile(Parameters.AbsoluteWorldPosition);", "")
    start = code.index("// Kharis Desert cliffs:")
    end = code.index("// Per-planet archetype tint", start)
    code = only(code, code[start:end], COUNTRY + "\n")
    # Directly capture the master's calibration. A new scan with a
    # different white point should not introduce a tinted seam.
    aux = code[code.index("float blocks = dot(rockMacro * "):]
    target = aux.split("max(dot(", 1)[1].split(", float3(", 1)[0]
    if not target.startswith("float3(") or target.count(",") != 2:
        raise ValueError("Unexpected scan calibration")
    mark = "// Broad geological weathering"
    code = only(code, mark, "float3 ScanMean = "+target+";\nfloat3 scanField=cRock/ScanMean;\n"+mark)
    code = only(code, "cRock *= RockTint.rgb;", RESPONSE)
    code = only(code, "// Airless & volcanic cliff specializations", NORMAL+"\n// Airless & volcanic cliff specializations")
    # Do not give a whole warm face a snowcap because a neighbouring
    # high spur in the same scatter cell was cold.
    code = only(code, "saturate(SnowAmount);", "saturate(SnowAmount)*smoothstep(1760.,2520.,height);")
    return TAG + code


def install(ue):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import build_content as content
    assets, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary

    def node(path):
        mat = assets.load_asset(path)
        expr = edit.get_material_property_input_node(mat, ue.MaterialProperty.MP_BASE_COLOR)
        if not isinstance(expr, ue.MaterialExpressionCustom):
            raise RuntimeError("Unexpected cliff graph " + path)
        return mat, expr

    _, parent = node(BASE)
    old = parent.get_editor_property("code")
    expected = content.fill(content.calibrated_cliff_code())
    if old.strip() != expected.strip():
        raise RuntimeError(f"Cliff parent is out of date {sha256(old.encode()).hexdigest()} vs {sha256(expected.encode()).hexdigest()}")
    code = transform(old, content.TILE_CM)
    if not assets.does_asset_exist(DEST) and not assets.duplicate_asset(BASE, DEST):
        raise RuntimeError("Could not duplicate the scanned cliff material")
    mat, expr = node(DEST)
    names = lambda op: [str(i.get_editor_property("input_name")) for i in op.get_editor_property("inputs")]
    layout = names(parent)
    if not {"CamRel", "Dist", "InstRand", "TRockD", "TRockN", "TRockA", "TGrassD"} <= set(layout):
        raise RuntimeError("Missing scan bindings")
    if names(expr) == layout:
        if expr.get_editor_property("code") != old:
            raise RuntimeError("Unknown cliff expression")
        inputs = list(expr.get_editor_property("inputs"))
        for label, _, _ in PINS:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name",label)
            inputs.append(pin)
        expr.set_editor_property("inputs", inputs)
        for i, (label, offset, width) in enumerate(PINS):
            kind = ue.MaterialExpressionPerInstanceCustomData3Vector if width==3 else ue.MaterialExpressionPerInstanceCustomData
            op = edit.create_material_expression(mat,kind,-950,1750+170*i)
            op.set_editor_property("data_index", offset)
            if not edit.connect_material_expressions(op, "", expr, label):
                raise RuntimeError("Could not connect cliff pin "+label)
    elif not expr.get_editor_property("code").startswith(TAG):
        raise RuntimeError("Refusing to replace an unknown material")
    if names(expr) != layout + [p[0] for p in PINS]:
        raise RuntimeError("Wrong cliff input order")
    expr.set_editor_property("code", code)
    edit.recompile_material(mat)
    if not assets.save_asset(DEST, only_if_is_dirty=False):
        raise RuntimeError("Cannot save cliff material")
    ue.log("[CliffStrata] Saved "+DEST+" "+sha256(code.encode()).hexdigest())


if __name__ == "__main__":
    import unreal
    install(unreal)
