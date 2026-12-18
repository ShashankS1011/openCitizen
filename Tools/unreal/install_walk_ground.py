"""Optional walkable Arden derivatives of FieldLow24. Run after install_flight_ground.
No graph or texture changes. Request the exact-only comparison with WALK_CONTROL=1.
"""
from hashlib import sha256
from pathlib import Path
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install_flight_ground as flight

OPEN = "_WalkOpen26"
CONTROL = "_WalkControl26"
one = flight.sg.replace_once


def span(code, start, end, replacement):
    if code.count(start) != 1 or code.count(end) != 1:
        raise ValueError("Revalidate the Arden interval between " + start + " and " + end)
    a = code.index(start)
    return code[:a] + replacement + code[code.index(end, a + len(start)):]


def open_country(code):
    # GroundWalk.h checks every vertex and filtered mip. Retain w0s/w0d
    # for ROCK_PAIR in the far survey, which uses a different cutoff.
    for before, after in (
        ("float2 Extra = float2(UV1.y, UV2.x);", "float2 Extra = float2(UV1.y,0.);"),
        ("float rawForestFrac = min(W.r / under, 1.0);", "float rawForestFrac = 0.;"),
        ("float grove = saturate(W.r / max(.001,1.-W.g));", "float grove = 0.;"),
        ("float dryMix = smoothstep(.38,.82,dry);", "float dryMix = 0.;"),
        ("[branch] if (dry > 0.55)", "[branch] if (false)"),
        ("float straw=smoothstep(.38,.82,dry);", "float straw=0.;"),
        ("float secBlend = (Dist < 5000.0 && w0s > 0.06) ? (w0s / (w0d + w0s)) : 0.0;", "float secBlend = 0.;"),
        ("float coverScan = step(.01, ScanProfile.x)*smoothstep(.42,.84,w0d);", "float coverScan = step(.01, ScanProfile.x);"),
        ("float proj=ParallaxAmount*smoothstep(.48,.86,w0d);", "float proj=ParallaxAmount;"),
        ("float cover = saturate(realDetail * lerp(.42,1.,smoothstep(.4,.84,w0d)));", "float cover = saturate(realDetail);"),
        ("float cover=(1.-smoothstep(5800.,16800.,Dist))*lerp(.42,1.,smoothstep(.4,.84,w0d));",
         "float cover=1.-smoothstep(5800.,16800.,Dist);"),
        ("float meadow = MeadowView.x > .01 ? grassOnly : 0.;", "float meadow = 0.;"),
    ):
        code = one(code, before, after)
    return code


def packet(code):
    # Every sample follows the old arithmetic and first crossing rule.
    # Group the independent positions to avoid synchronizing on every tap.
    first = "            [loop] for(int tap=0;tap<16;++tap)"
    last = "            float f = saturate(-error/max(.00001,lastError-error));"
    grouped = """            [loop] for(int tap=0;tap<16;tap+=4)
            {
                float z0=z;
                float z1=z-stride, z2=z1-stride, z3=z2-stride, z4=z3-stride;
                float2 c1=cursor-run*stride, c2=c1-run*stride, c3=c2-run*stride, c4=c3-run*stride;
                float e1=z1-Texture2DSampleLevel(Pack,Fil,c1,mip).a;
                float e2=z2-Texture2DSampleLevel(Pack,Fil,c2,mip).a;
                float e3=z3-Texture2DSampleLevel(Pack,Fil,c3,mip).a;
                float e4=z4-Texture2DSampleLevel(Pack,Fil,c4,mip).a;
                float e0=error;
                lastError=e3<=0. ? e2 : e3;
                error=e3<=0. ? e3 : e4;
                z=e3<=0. ? z3 : z4;
                lastError=e2<=0. ? e1 : lastError;
                error=e2<=0. ? e2 : error;
                z=e2<=0. ? z2 : z;
                lastError=e1<=0. ? e0 : lastError;
                error=e1<=0. ? e1 : error;
                z=e1<=0. ? z1 : z;
                // The initial height can be exactly one. Resolve its
                // zero-width interval after issuing the independent reads.
                lastError=e0<=0. ? 0. : lastError;
                error=e0<=0. ? e0 : error;
                z=e0<=0. ? z0 : z;
                cursor=c4;
                if (error<=0.) break;
            }
"""
    return span(code, first, last, grouped)


def substrate(code):
    # Only when both physical surface scans are present. FBaseScan contributes
    # to the backing below them, with relief weight .23. Estimate this shallow
    # displacement at its measured height and keep the original light probes.
    # The two exposed optical layers still use full first-hit parallax.
    signature = "    void Trace(Texture2D Pack"
    prefix = code[code.index(signature):code.index("            float stride = rcp(")]
    shadow = code[code.index("            float sun = dot(faceN,light);"):code.index("    float3 Vector(")]
    if "horizon=1.-.58*occluded" not in shadow or "    void " in shadow:
        raise ValueError("Revalidate underlay occlusion")
    prefix = prefix.replace("void Trace(", "void Underlay(")
    # Resolve a grazing or magnified underlay with the full crossing search.
    solver = code[code.index("            float stride = rcp("):code.index("            float sun = dot(faceN,light);")]
    solver = one(solver, "float level=lerp(below,above", "level=lerp(below,above")
    solver = "".join("    " + line for line in solver.splitlines(True))
    underlay = prefix + """            float2 span=run*resolution*exp2(-mip);
            float level;
            [branch] if (dot(span,span)>16.)
            {
""" + solver + """            }
            else
            {
                float firstHeight=Texture2DSampleLevel(Pack,Fil,uv,mip).a;
                level=Texture2DSampleLevel(Pack,Fil,uv+run*(firstHeight-scale.z),mip).a;
                uv=uv+run*(level-scale.z);
            }
""" + shadow
    code = one(code, signature, underlay + signature)
    call = "foot.Trace(A,Fil,mapping,dx,dy,shape,u,v,eye,sun,n,relief,distCM,float2(0.,0.));"
    code = one(code, call, call.replace("foot.Trace", "foot.Underlay"))
    # No outcrop can be exposed on this patch. Use the mid-scale mineral
    # response below the distinct full-resolution wear, talus and flow scans.
    # Do not alter a cliff/river derivative, survey or any erosion masks.
    return span(code, "    float macroNoise = Tone.At(P, 26000.0, 50.0);",
                "        float mossNoise = 0.55 * midNoise + 0.45 * Tone.At(P, 950.0, 99.0);",
                """    float midNoise = Tone.At(P, 6200.0, 52.0);
    cRock *= float3(.96,.955,.955) * (.86 + .32*midNoise);
    float greySediment = dot(cRock,float3(.30,.59,.11));
    cRock = lerp(cRock,greySediment*float3(.90,.92,.96),.34*hasErosion);
    {
        float shelfMask=1.;
""")


def transform(arden, suffix=OPEN):
    if suffix not in (OPEN, CONTROL):
        raise ValueError("Unknown walk treatment")
    parent = flight.transform(arden, flight.FOOTHILLS)
    code = packet(open_country(parent))
    if suffix == OPEN:
        code = substrate(code)
    tag = flight.TAG + suffix[1:] + " from " + sha256(parent.encode()).hexdigest() + "\n"
    return tag + code


def install(ue):
    # Compare against the actual FieldLow24 code. In particular, avoid an
    # old wet bed sitting right next to an updated dry bed.
    _, _, arden = flight.sg.graph(ue, flight.sg.ARDEN)
    _, _, current = flight.sg.graph(ue, flight.sg.ARDEN + flight.FOOTHILLS)
    if current != flight.transform(arden, flight.FOOTHILLS):
        raise RuntimeError("Refresh FieldLow24 with install_flight_ground.py first")
    modes = (OPEN, CONTROL) if os.getenv("WALK_CONTROL") == "1" else (OPEN,)
    flight.install(ue, modes, transform)


if __name__ == "__main__":
    import unreal
    install(unreal)
