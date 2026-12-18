"""Build optional open-pasture derivatives of SwardWalk27.

Requires the same Arden sources as install_sward.py. Each material is
valid only on a certified Walk patch under its live camera bounds.
"""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install_sward_plateau as plateau

one=plateau.one
sward=plateau.sward
flight=plateau.flight
STEP="_SwardStep31"
FOOT="_SwardFoot31"
RISE="_SwardRise31"
BOUNDS={STEP:(0.,2100.),FOOT:(0.,3500.),RISE:(1650.,10500.)}
SOURCE="_SwardWalk27"


def share(code):
    # A Walk patch has continuous grass, no forest, sand, snow or exposed
    # rock, and slopeVal below .016. Both bodies evaluate the exact same
    # patch colour, moss, trail shape and pockets even when they give
    # different weights to their textures. Evaluate those fields once.
    phase="""float unifiedDrift=Tone.At(P,2400.,0.);
float3 unifiedTurf=Tone.Field(P,unifiedDrift);
float unifiedArid=.5;
[branch] if (dry>.275) unifiedArid=Tone.At(P,1400.,3.);
float unifiedBend=(Tone.At(P,7200.,134.)-.5)*3200.;
float unifiedTrail=Tone.At(P+float3(unifiedBend,-unifiedBend*.7,unifiedBend*.5),9500.,140.)*2.-1.;
float unifiedMoss=Tone.At(P,260.,147.);
float unifiedPocket=Tone.At(P,1400.,144.);
"""
    for old,new in [
        ("float driftN = Tone.At(P,2400.,0.);","float driftN = unifiedDrift;"),
        ("float3 turf = Tone.Field(P,driftN);","float3 turf = unifiedTurf;"),
        ("[branch] if (dry>.275) arid=Tone.At(P,1400.,3.);","arid=unifiedArid;"),
        ("float bend=(Tone.At(P,7200.,134.)-.5)*3200.;","float bend=unifiedBend;"),
        ("float route=Tone.At(P+float3(bend,-bend*.7,bend*.5),9500.,140.)*2.-1.;","float route=unifiedTrail;"),
        ("float mossN=Tone.At(P,260.,147.);","float mossN=unifiedMoss;"),
        ("float pocketN=Tone.At(P,1400.,144.);","float pocketN=unifiedPocket;"),
        ("float sharedDrift = Tone.At(P,2400.,0.);","float sharedDrift = unifiedDrift;"),
        ("sharedTurf = Tone.Field(P,sharedDrift);","sharedTurf = unifiedTurf;"),
        ("sharedArid = Tone.At(P,1400.,3.);","sharedArid = unifiedArid;"),
        ("float meadowMossN = Tone.At(P, 260.0, 147.0);","float meadowMossN = unifiedMoss;"),
        ("float trailW = (Tone.At(P, 7200.0, 134.0) - 0.5) * 3200.0;","float trailW = unifiedBend;"),
        ("float trailN = Tone.At(P + float3(trailW, -trailW * 0.7, trailW * 0.5), 9500.0, 140.0) * 2.0 - 1.0;","float trailN = unifiedTrail;"),
        ("float pocketMacro = Tone.At(P, 1400.0, 144.0);","float pocketMacro = unifiedPocket;"),
    ]:
        code=one(code,old,new)
    return one(code,"float3 fieldColor = 0.;",phase+"float3 fieldColor = 0.;")


def transform(arden, suffix):
    if suffix not in BOUNDS:
        raise ValueError("Unknown Sward close derivative")
    parent=sward.transform(arden,SOURCE)
    low,high=BOUNDS[suffix]
    code=one(parent,sward.TRANSFER,"SWARD_TRANSFER")
    code=one(code,"survey = max(survey,room*smoothstep(.115,.28,pixelMetres)*(1.-plain));",
             "survey = 0.;")
    if suffix!=STEP:
        code=share(code)
    code=plateau.air.fold(code,low,high)
    code=plateau.prehash(code)
    code=one(code,"SWARD_TRANSFER",sward.TRANSFER if suffix==RISE else
             "float meadow = grassOnly;\nfloat3 bladeNormal = N;")
    return flight.TAG+suffix[1:]+" from "+sha256(parent.encode()).hexdigest()+"\n"+code


def install(ue):
    _,_,arden=flight.sg.graph(ue, flight.sg.ARDEN)
    _,_,walk=flight.sg.graph(ue, flight.sg.ARDEN+SOURCE)
    if walk!=sward.transform(arden,SOURCE):
        raise RuntimeError("Rebuild SwardWalk27 before installing the close slopes")
    flight.install(ue,tuple(BOUNDS),transform)


if __name__=="__main__":
    import unreal
    install(unreal)
