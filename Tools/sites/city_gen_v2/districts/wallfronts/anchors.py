"""Street wall rebates measured once on each installed source model.

All sizes are in site metres. Work in the frame of the actual finish triangles.
The visible face can stand proud of the unadorned collision proxy. Require
uninterrupted support across the whole back of each piece, including angled
returns and the gaps between the reveal of a window and the next downpipe.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import math

import numpy as np
import shapely as s

from ...quarters import existing
from ...urban_blocks.verify.geometry import matrix
from ..rainwalk import clearance

# Stone or exposed structural cladding only. A different material can be
# a flush window, door, switch, enamel panel or even a hidden access cover.
FINISHES=frozenset((
 "ST2_frontier_civic_sandstone_conc",
 "ST2_frontier_civic_plaster_warm",
 "CDI2_Day_ArmoryGunmetal",
 "CDI2_Day_w1_cdi_pearl_limestone",
 "CDI2_Day_LabCeramicWhite",
 "CDI3_Day_CompositeConcrete",
 "CDI3_Day_HabPearlComposite",
 "CDI3_Day_UnderworldConcrete",
 "CDI3_Day_MarineTitanium",
 "CDI2_Day_w1_cdi_brutalist_concrete",
 "CDI_Day_PearlLimestone",
 "CDI_Day_BrutalistConcrete",
 "CDI_Day_ClinicCeramic",
 "CDI_Day_CantinaPlaster",
 "CG1_harbor_port_concrete_brut",
 "ARD_morning_ard_concrete_moss",
))

FAMILIES=("cdi_", "cdi2_", "cdi3_", "st2_", "cg1_", "ard_")
# Deliberately leave roofs, stackable containers, signs, towers with their
# own commissioned ground floors, and the vaulted exhibition piers alone.
SKIP={"cdi3_skybridge_arcade_galleria_28m","cdi3_high_society_embassy_pavilion_32m"}

# Maximum reach below the eave. The bottom is above kerb and nosing trims.
HEEL=0.134
HOOD=0.536
EAVES=0.45              # Reach of an upper coat, always above the ground storey.
HEAD=2.625
SEAT=0.022
EPS=0.00022
REVEAL=0.052
MIN_WIDTH=1.382
MODULE=2.016
HEIGHTS=(4.98,4.12,3.46,3.22,2.992)

@dataclass(frozen=True,order=True)
class Run:
    angle:float
    depth:float
    left:float
    right:float
    foot:float
    height:float
    finish:str

    @property
    def width(self):
        return self.right-self.left

def _groups(path):
    with path.open("rb") as f:
        header=f.read(20)
        doc=json.loads(f.read(int.from_bytes(header[12:16],"little")))
    mats=doc.get("materials",())
    for p,t in zip(doc["meshes"][0]["primitives"],existing.meshes(path),strict=True):
        yield mats[p["material"]]["name"] if "material" in p else "", t

def _planes(name,t):
    # Use vertical faces in the street storey. Ignore the chamfer triangles
    # and fittings, then reconstruct the support from the full mesh below.
    e=t[:,:,2]
    keep=(e.min(1)<1.75)&(e.max(1)>2.94)&(np.ptp(e,axis=1)>1.7)
    sample=t[keep]
    normal=np.cross(sample[:,1]-sample[:,0],sample[:,2]-sample[:,0])
    size=np.linalg.norm(normal,axis=1)
    good=(size>2.5)&(abs(normal[:,2])<size*.00001)
    if not good.any():return
    edges=sample[good]
    angles=np.rad2deg(np.arctan2(normal[good,0],-normal[good,1])).round(3)%360.
    for face,a in zip(edges,angles):
        t=face@matrix(-a)
        d=round(-float(t[:,1].mean()),4)
        # Work on the exterior. Inward faces on deep shafts must not
        # qualify merely because they are made from the same stone.
        if d>=3.92 and np.max(abs(t[:,1]+d))<EPS and np.ptp(t[:,0])>MODULE:
            yield float(a),d,name

def _segments(solid,prisms,foot,height):
    """Remove holes in the backing and intervening relief from a full course."""
    left,_,right,_=solid.bounds
    head=foot+height
    outside=s.difference(s.box(left,foot,right,head),solid)
    blocks=[]
    if not outside.is_empty:
        bounds=s.bounds(s.get_parts(outside))
        blocks.extend(bounds[:,[0,2]])
    for lo,hi in prisms:
        low=(hi[:,2]>=foot-REVEAL)&(lo[:,2]<=foot+HEAD)&(lo[:,1]<=SEAT)&(hi[:,1]>=-HEEL)
        top=(hi[:,2]>=foot+HEAD)&(lo[:,2]<=head+REVEAL)&(lo[:,1]<=SEAT)&(hi[:,1]>=-HOOD)
        stop=(low|top)&(lo[:,0]<right)&(hi[:,0]>left)
        if not stop.any():continue
        spans=np.column_stack((lo[stop,0],hi[stop,0]))
        # Tiny ribs often have thousands of triangles. Collapse bands with
        # the same millimetre endpoints before taking the interval union.
        if len(spans)>200:
            factor=np.array([1000.,-1000.])
            spans=np.unique(np.floor(spans*factor)/factor,axis=0)
        blocks.extend(spans)
    x=left
    for a,b in sorted(map(tuple,blocks)):
        if a>x+MIN_WIDTH+REVEAL*2.:
            yield x+REVEAL,a-REVEAL
        x=max(x,b)
        if x>=right:break
    if right>x+MIN_WIDTH+2.*REVEAL:
        yield x+REVEAL,right-REVEAL

def _wall(visual, physical, angle, depth, finish):
    rot=matrix(-angle)
    wall=visual[0]@rot
    wall[:,:,1]+=depth
    lo,hi=wall.min(1),wall.max(1)
    planar=(lo[:,1]>=-EPS)&(hi[:,1]<=EPS)
    seated=planar & visual[1][finish]
    t=wall[seated]
    normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    facing=normal[:,1]<-1.e-7
    if not facing.any():return
    face=t[facing][:,:,(0,2)]
    support=s.union_all(s.polygons(face))
    interfering=(lo[:,1]<-EPS)|(planar&~seated)
    # A bounding interval of a sloping trim is conservative on purpose.
    prisms=[(lo[interfering],hi[interfering])]
    if physical is not None:
        clip=physical@rot
        clip[:,:,1]+=depth
        lo,hi=clip.min(1),clip.max(1)
        cut=lo[:,1]<-EPS
        prisms.append((lo[cut],hi[cut]))
    for piece in s.get_parts(support):
        l,b,r,t=piece.bounds
        if r-l<MODULE+2.*REVEAL or b>1.56:continue
        # A continuous projecting coping sometimes crosses the lowest row
        # of stones. Use its actual upper edge as the bottom datum.
        sill=b
        for low,high in prisms:
            near=(low[:,1]<=SEAT)&(high[:,1]>=-HEEL)&(high[:,2]>b)&(high[:,2]<=b+.38)
            across=(np.minimum(high[:,0],r)-np.maximum(low[:,0],l))>.68*(r-l)
            if (near&across).any():
                sill=max(sill,float(high[near&across,2].max()))
        foot=max(.226,math.ceil((sill+.065)*1000.)/1000.)
        # Match the low edge of the containing panel, never the midpoint
        # of a large arbitrary free rectangle higher up the wall.
        for height in HEIGHTS:
            if t < foot+height+.045:continue
            spans=list(_segments(piece,prisms,foot,height))
            if not spans:continue
            for a,b in spans:
                a=math.ceil(a*1000.)*.001
                b=math.floor(b*1000.)*.001
                if b-a<MODULE and (len(spans)<2 or r-l<3.10):continue
                if b-a>=MIN_WIDTH and s.covers(piece,s.box(a,foot,b,foot+height)):
                    yield Run(angle,depth,a,b,foot,height,finish)
            break

def silhouette(triangles,height=1.774):
    """Slice the host at eye height. A facing inside a closed room remains hidden."""
    high=triangles[:,:,2]>=height
    cut=triangles[high.any(1)&~high.all(1)]
    tick=cut[:,:,2]>=height
    flank=tick!=np.roll(tick,-1,axis=1)
    a,b=cut[flank],np.roll(cut,-1,axis=1)[flank]
    fraction=(height-a[:,2])/(b[:,2]-a[:,2])
    xy=a[:,:2]+(b[:,:2]-a[:,:2])*fraction[:,None]
    pairs=xy.reshape(-1,2,2)
    return pairs[np.linalg.norm(pairs[:,0]-pairs[:,1],axis=1)>.012]


def measure(assets,key,*,sightlines=None):
    """Inspect each actual visual and body pair once, never instance AABBs."""
    if not key.startswith(FAMILIES) or key in SKIP or key not in assets.files:
        return []
    paths=clearance.parts(assets,key)
    buffers=[]; names=[]; planes=set()
    for f in paths:assets.watch(f)
    for name,t in _groups(paths[0]):
        z=t[:,:,2]
        t=t[(z.min(1)<7.)&(z.max(1)>.08)]
        if not len(t):continue
        buffers.append(t)
        names.append(name)
        if name in FINISHES:planes.update(_planes(name,t))
    if not planes:return []
    labels={name:np.repeat(np.asarray(names)==name,[len(t)for t in buffers]) for name in sorted({q[2]for q in planes})}
    wall=np.concatenate(buffers)
    del buffers
    physical=None
    if len(paths)>1:
        t=np.concatenate(list(existing.meshes(paths[1])))
        physical=t[(t[:,:,2].min(1)<7.)&(t[:,:,2].max(1)>.08)]
    result=sorted({r for param in sorted(planes) for r in _wall((wall,labels),physical,*param)})
    if result and sightlines is not None:
        sightlines[key]=silhouette(wall)
    return result
