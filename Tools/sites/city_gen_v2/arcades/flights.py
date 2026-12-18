"""Preserve the donor tread combs, inclined rails, skirts, edge jewels and panes.

Classify complete connected shapes from the existing galleria, never individual
triangles intersecting a cut. The hash and per-material counts make a changed
donor explicit. The new upper flight turns across the back of the atrium so
there is room for uninterrupted shops and a bridge without a ceiling trap.
"""
import hashlib
import json
import math
import struct
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from .plan import AXIS,FLOOR,TOP,RUN,STEPS,ORIGINAL

SHA="d6ef3d841973055a1e470735d7014fa5c29699a133abbf63facc6aa3b0da220d"
MATERIALS={
 "mk_hazard_yellow":"orange",
 "cdi_pearl_titanium":"steel",
 "cdi_slate_titanium":"slate",
 "cdi_gunmetal_diagrid":"graphite",
 "cdi_dark_recess":"black",
 "cdi_glass_clear":"glass",
 "cdi_emi_warm":"warm",
 "CDI3_Day_EmiSolarCyan":"cyan",
}
FRAGMENTS={"orange":44,"steel":4,"slate":48,"graphite":2,"black":4,"glass":8,"warm":2,"cyan":2}


def components(faces):
    # UV seams on a contiguous tread can have distinct vertex indices.
    xyz=np.ascontiguousarray(faces.reshape(-1,3).round(4),dtype='<f4')
    _,ix=np.unique(xyz.view('V12').ravel(),return_inverse=True)
    n=ix.max()+1
    ix=ix.reshape(-1,3)
    a,b=ix[:,[0,1]].ravel(),ix[:,[1,2]].ravel()
    graph=csr_matrix((np.ones(len(a),dtype='u1'),(a,b)),shape=(n,n))
    _,labels=connected_components(graph,directed=False)
    unique,ind=np.unique(labels[ix[:,0]],return_inverse=True)
    for i in range(len(unique)):
        yield faces[ind==i]


def retained():
    data=ORIGINAL.read_bytes()
    if hashlib.sha256(data).hexdigest()!=SHA:
        raise ValueError("Recheck the escalator wings in the new donor")
    doc=json.loads(data[20:20+struct.unpack_from("<I",data,12)[0]])
    mesh=read_triangles(data)
    results={key:[] for key in FRAGMENTS}
    start=0
    for prim in doc["meshes"][0]["primitives"]:
        count=doc["accessors"][prim["indices"]]["count"]//3
        slot=doc["materials"][prim["material"]]["name"].removeprefix("CDI3_Day_w2_")
        faces=mesh[start:start+count]
        start+=count
        if slot not in MATERIALS:
            continue
        for shape in components(faces):
            a,b=shape.min((0,1)),shape.max((0,1))
            if a[0]<-2.701 or b[0]>2.701 or b[2]>5.95 or a[2]<-.861 or b[1]>2.83 or a[1]<-5.3 or b[2]<0:
                continue
            if slot=="cdi_pearl_titanium" and b[1]-a[1]<6.:
                continue
            results[MATERIALS[slot]].append(shape)
    if {key:len(v) for key,v in results.items()}!=FRAGMENTS:
        raise ValueError("Escalator geometry changed")
    return {k:np.concatenate(v) for k,v in results.items()}


def lower(p):
    for name,faces in retained().items():
        p.mesh.faces[getattr(p,name),False].extend(faces)
    # Exact 22-tread flights. The landing plates and handrails also get
    # simple solids. Keep the 5.5 cm mechanical plate at the foot.
    for x in (-1.35,1.35):
        p.box(x,-4.65,.025,2.44,.90,.06,-1,True)
        for j in range(22):
            y=-4.2+(j+.5)*6./22.
            p.box(x,y,(j+1)*.2-.04,1.92,6./22.+.019,.08,-1,True)
        for d in (-1.,1.):
            u=x+d*1.12
            p.beam((u,-4.718,.53),(u,2.341,4.931),.181,-1,1.276,True)
        p.beam((x,-4.35,-.42),(x,1.95,3.98),2.35,-1,.72,True)
    # Side return closes the narrow gap between paired moving rails.
    p.beam((0.,-4.37,.03),(0.,2.,4.432),.45,p.graphite,.15)
    p.beam((0.,-4.64,.232),(0.,2.284,4.662),.064,p.warm,.018)
    p.beam((0.,-4.66,.50),(0.,2.32,4.92),.29,-1,1.045,True)


def stairs(p):
    tread=RUN/STEPS
    rise=(TOP-FLOOR)/STEPS
    x0=-.5*RUN
    d=1.112
    for j in range(STEPS):
        x=x0+j*tread
        z=FLOOR+(j+1)*rise
        p.box(x+tread*.5,AXIS,z-.109,tread,2*d,.218,p.wood,True)
        p.box(x+tread*.5-.011,AXIS,z-.025,tread+.025,2*d,.05,p.stone)
        p.box(x-.007,AXIS,z-.034,.026,2*d,.042,p.brass)
        for s in (-1.,1.):
            p.box(x-.010,AXIS+s*.807,z-.097,.029,.292,.017,p.lit)
            p.box(x+.035,AXIS+s*.78,z+.0011,.014,.45,.0022,p.bronze)
        if j%3==0:
            p.box(x+tread*.5,AXIS,z-.274,.092,2.43,.198,p.graphite)
    p.beam((x0,AXIS,FLOOR-.235),(-x0,AXIS,TOP-.235),2.23,p.graphite,.23,True)
    for y in (AXIS-d-.038,AXIS+d+.038):
        for h,thick,slot in ((-.052,.166,p.slate),(.095,.098,p.brass),
                              (.14,.026,p.warm),(1.094,.077,p.brass),(1.146,.083,p.wood)):
            p.beam((x0,y,FLOOR+h),(-x0,y,TOP+h),thick,slot,thick)
        p.beam((x0,y,FLOOR+.481),(-x0,y,TOP+.481),.124,-1,1.23,True)
        for i in range(23):
            x=x0+tread*i
            z=FLOOR+rise*i
            p.box(x,y,z+.523,.037,.094,1.14,p.slate if i%4 else p.bronze)
        for j in (0,1):
            x=x0+RUN*j
            z=FLOOR+(TOP-FLOOR)*j
            p.drum(x,y,z+.508,.098,.098,1.28,p.bronze,12)
            p.drum(x,y,z+1.147,.081,.081,.11,p.warm,12)

