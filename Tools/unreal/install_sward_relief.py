"""Optional pressure and texture-latency experiment for Step and Foot only.

Install after install_sward_close.py. Requires the exact same open meadow
certificate, complete pair of physical scans, optics and camera bounds.
"""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install_sward_close as close

flight = close.flight
one = close.one
SOURCES = {"_SwardReliefStep31": close.STEP, "_SwardReliefFoot31": close.FOOT}


def pasture(code):
    # DXC retained both dormant forest and moss searches in the all-grass
    # parents. The existing Walk proof has zero tree, rock, snow and sand
    # weights. It does not rule out talus or streams. Keep all of those.
    for old, new in (
        ("float wForest = min(forestFracWarped * rest, max(rest - wSand, 0.0));",
         "float wForest = 0.;"),
        ("float wGrass = saturate(1.0 - wForest - wRock - wSand - wSnow);",
         "float wGrass = 1.;"),
        ("float underTrees = smoothstep(.19,.86,Extra.y) * smoothstep(.045,.62,wForest);",
         "float underTrees = 0.;"),
        # PlanetActor checks Ready for both profiles and optics before
        # assigning the only permitted original parent, SwardWalk27.
        ("float coverScan = step(.01, ScanProfile.x);","float coverScan = 1.;"),
        ("if (ScanProfile.x>.01 && (1.>0.))","if (true)"),
        ("if(ScanProfile.x>.01 && (1.>0.))","if(true)"),
        ("if (wGrass>0. && LooseProfile.x>=.01 && slopeVal<.205)","if (true)"),
        ("if(LooseProfile.x>.01 && fieldGrass>.01)","if(fieldGrass>.01)"),
        ("OpticalMaps.x,UV0d","1.,UV0d"),
        ("OpticalMaps.y,UVdm","1.,UVdm"),
        ("if(OpticalMaps.x>.5)","if(true)"),
        ("step(.5,OpticalMaps.y)","1."),
    ):
        code=one(code,old,new)
    return code


# Each triplet stores the immediately preceding error, current error and
# sampled depth. The function is associative even if multiple crossings
# are present. Reducing in a tree shortens the dependent select chain.
PICK = """    float3 EarlierHit(float3 left, float3 right)
    {
        return left.y<=0. ? left : right;
    }
"""


def traversal():
    # 9, 7 and 8 steps are scheduling hints, never a termination criterion.
    # A separate initial sample preserves the height==1 boundary. Keep
    # exactly the original recursive addresses and depths, including their
    # floating-point rounding, followed by both original refinements.
    body = ["float2 c0=start;", "float z0=1.;",
            "float e0=1.-Texture2DSampleLevel(Pack,Fil,c0,mip).a;"]
    for i in range(1,10):
        body += [f"float2 c{i}=c{i-1}-run*stride;",f"float z{i}=z{i-1}-stride;"]
        read=f"z{i}-Texture2DSampleLevel(Pack,Fil,c{i},mip).a"
        if i<8:
            body.append(f"float e{i}={read};")
        else:
            body += [f"float e{i}=0.;", f"if (launch>={i}) e{i}={read};"]
    return "".join("            "+line+"\n" for line in body)+"""
            float3 pair01=EarlierHit(float3(0.,e0,z0),float3(e0,e1,z1));
            float3 pair23=EarlierHit(float3(e1,e2,z2),float3(e2,e3,z3));
            float3 pair45=EarlierHit(float3(e3,e4,z4),float3(e4,e5,z5));
            float3 pair67=EarlierHit(float3(e5,e6,z6),float3(e6,e7,z7));
            float3 front=EarlierHit(EarlierHit(pair01,pair23),EarlierHit(pair45,pair67));
            float3 back=launch==9 ? EarlierHit(float3(e7,e8,z8),float3(e8,e9,z9)) : float3(e7,e8,z8);
            float3 best=launch==7 ? front : EarlierHit(front,back);
            float lastError=best.x, error=best.y, z=best.z;
            [branch] if (error>0.)
            {
                float2 cursor=launch==7 ? c7 : (launch==8 ? c8 : c9);
                [loop] for (int tap=launch;tap<16;tap+=2)
                {
                    float2 a=cursor-run*stride;
                    float2 b=a-run*stride;
                    float za=z-stride, zb=za-stride;
                    float ea=za-Texture2DSampleLevel(Pack,Fil,a,mip).a;
                    float eb=zb-Texture2DSampleLevel(Pack,Fil,b,mip).a;
                    lastError=ea<=0. ? error : ea;
                    error=ea<=0. ? ea : eb;
                    z=ea<=0. ? za : zb;
                    cursor=b;
                    if (error<=0.) break;
                }
            }
"""


def grouped(code):
    head = "    void Trace(Texture2D Pack"
    code=one(code,head,PICK+head)
    code=one(code,"float weight, float distanceCm, float2 phase)",
             "float weight, float distanceCm, float2 phase, int launch=8)")
    code=one(code,"foot.Trace(A,Fil,mapping,dx,dy,shape,u,v,eye,sun,n,relief,distCM,float2(0.,0.));",
             "foot.Trace(A,Fil,mapping,dx,dy,shape,u,v,eye,sun,n,relief,distCM,float2(0.,0.),shape.x==2. ? 9 : 7);")
    start="            float2 cursor = start;"
    end="            float f = saturate(-error/max(.00001,lastError-error));"
    return close.sward.walk.span(code,start,end,traversal())


def transform(arden,suffix):
    if suffix not in SOURCES:
        raise ValueError("Unknown relief derivative")
    parent=close.transform(arden,SOURCES[suffix])
    code=grouped(pasture(parent))
    return flight.TAG+suffix[1:]+" from "+sha256(parent.encode()).hexdigest()+"\n"+code


def install(ue):
    _,_,arden=flight.sg.graph(ue,flight.sg.ARDEN)
    for parent in SOURCES.values():
        _,_,current=flight.sg.graph(ue,flight.sg.ARDEN+parent)
        if current!=close.transform(arden,parent):
            raise RuntimeError("Rebuild the corresponding close surface before "+parent)
    flight.install(ue,tuple(SOURCES),transform)


if __name__=="__main__":
    import unreal
    install(unreal)
