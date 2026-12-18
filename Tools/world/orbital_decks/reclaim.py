"""Open two sealed V3 interiors and bolt them onto the new orbital walk.

The archive and its original cooked assets stay untouched. Only cut the
rectangular hatch out of the west pressure wall, line the reveal and add
a glazed shell to the new copy. Positions and the stair profiles come
from the original triangles, including all of their authored hardware.
"""
from __future__ import annotations

import json
import struct
import math

import numpy as np

from .deck_survey import BASE, mesh

VIP = "orb3_galleria_concourse_interior_36m"
DOCK = "orb3_drydock_engineering_interior_28m"
HATCH_Y = -2.61
LEFT = {VIP:-18.4,DOCK:-14.4}
MATERIAL = {
    "orb3_pearl_hull":"hull", "orb3_ceramic_warm":"wall", "orb3_titanium":"steel",
    "orb3_gunmetal":"graphite", "orb3_slate_deck":"deck", "orb3_gold_foil":"brass",
    "orb3_glass_clear":"glass", "orb3_emi_cyan":"cyan", "orb3_emi_warm":"warm",
    "orb3_emi_amber":"amber", "orb3_accent_orange":"orange",
    "orb3_ui_screen":"cobalt", "orb3_signage_plate":"black",
}


def _faces(src,mat,solid,p):
    p.mesh.faces[mat,solid].extend(src)


def _part(poly,axis,edge,direction):
    # Split by a plane. A polygon returned on the outside of the hatch
    # survives the cut, the remainder may be split again.
    outside,inside = [],[]
    prev = poly[-1]
    da = direction*(prev[axis]-edge)
    for curr in poly:
        db = direction*(curr[axis]-edge)
        if (da>0.)!=(db>0.):
            point = prev+(curr-prev)*(da/(da-db))
            outside.append(point)
            inside.append(point)
        (outside if db>0. else inside).append(curr)
        prev,da = curr,db
    return outside,inside


def _cut(p,pid,y):
    folder = BASE/"orbital_v3"
    catalogue = json.loads((folder/"orbital_v3_manifest.json").read_text())
    spec = next(q for q in catalogue["modules"] if q["id"]==pid)
    source = folder/spec["glb"]
    with source.open("rb") as f:
        f.seek(12)
        size,kind = struct.unpack("<II",f.read(8))
        assert kind==0x4E4F534A
        doc = json.loads(f.read(size))
    ts = mesh(source)
    slots = spec["materials"]
    groups = doc["meshes"][0]["primitives"]
    if len(slots)!=len(groups) or len(ts)!=spec["tris"]:
        raise ValueError("Re-survey the upgraded orbital_v3 mesh archive")
    planes = [(0,LEFT[pid]+.774,+1.),(1,y-1.488,-1.),(1,y+1.488,+1.),(2,3.283,+1.)]
    offset = 0
    for slot,group in zip(slots,groups):
        count = doc["accessors"][group["indices"]]["count"]//3
        t = ts[offset:offset+count]
        offset += count
        mat = getattr(p,MATERIAL[slot])
        # Surface display overlays never need their own collision.
        solid = mat not in (p.cyan,p.warm,p.amber,p.cobalt,p.black)
        # The stock viewing rail ran clear through the stair landing.
        # Split it at the first and last post; keep the rest of the stock glass.
        if pid==VIP:
            cut = ((t[:,:,0].max(axis=1)>13.661)&(t[:,:,0].min(axis=1)<16.339)&
                   (t[:,:,1].max(axis=1)>-5.42)&(t[:,:,1].min(axis=1)<-5.30)&
                   (t[:,:,2].min(axis=1)>4.68)&(t[:,:,2].max(axis=1)<5.90))
            for tri in t[cut]:
                for edge,d in ((13.661,-1.),(16.339,1.)):
                    outside,_ = _part(tri.astype(float),0,edge,d)
                    if len(outside)>2:
                        p.face(outside,mat,solid)
            t=t[~cut]
        keep = t[:,:,2].max(axis=1)<=.034
        for axis,edge,direction in planes:
            keep |= np.min(direction*(t[:,:,axis]-edge),axis=1)>=0.
        _faces(t[keep],mat,solid,p)
        for tri in t[~keep]:
            poly = tri.astype(np.float64)
            for axis,edge,direction in planes:
                piece,poly = _part(poly,axis,edge,direction)
                if len(piece)>2:
                    p.face(piece,mat,solid)
                if len(poly)<3:
                    break
    assert offset==len(ts)
    # Cover the cut faces with a deep jamb and sill. Exterior and walk both
    # meet the same threshold cassette, with no second wall in the aperture.
    q = p.moved(LEFT[pid],y)
    for sign in (-1.,1.):
        a = sign*1.525
        q.box(0.,a,1.625,1.074,.173,3.25,p.graphite,True)
        q.box(.432,a,1.562,.234,.154,3.124,p.steel)
        q.box(.568,a,1.687,.051,.097,2.184,p.white)
    q.box(.0,.0,3.343,1.166,3.259,.251,p.slate,True)
    q.box(.557,.0,3.278,.178,3.16,.294,p.steel)
    q.box(.534,.0,3.081,.143,2.467,.057,p.warm)
    q.box(.0,.0,-.069,1.296,2.974,.182,p.deck,True)
    q.box(.306,.0,.024,.086,2.848,.026,p.orange)


def _picture(p,x,y,z,w,h,caption):
    r=p.elevation(x,y,z)
    r.box(0.,0.,-.017,w,h,.097,p.black,cut=.119)
    r.rim(0.,0.,.041,w-.086,h-.086,.027,.103,.022,p.steel)
    for j in range(6):
        d=(-.322+j*.09)*h
        r.box(.0,d,.048,w*.766,h*.009,.012,p.cobalt)
        r.box(-.28*w,d,.055,w*.212,h*.017,.01,p.cyan)
        r.box((.012*j-.08)*w,d,.059,w*(.087+.015*j),h*.013,.013,p.wall)
        r.box(.281*w,d,.059,w*(.12+.017*(j%3)),h*.013,.013,p.amber)
    p.text(caption,x,y-.079,z+.312*h,w*.74,h*.126,p.white)


def open_room(p,industrial):
    _cut(p,DOCK if industrial else VIP,HATCH_Y if industrial else .0)
    if industrial:
        p.box(11.6,-3.989,3.913,1.664,.329,.219,p.slate,True)
        p.box(11.6,-4.301,4.131,1.664,.321,.225,p.slate,True)
        p.box(11.6,-3.848,4.023,1.638,.053,.012,p.amber)
        p.box(11.6,-4.17,4.244,1.638,.053,.012,p.amber)
        for x,w in ((-1.398,24.25),(13.05,1.045)):
            p.window(x,-4.389,4.799,w,.968)
            p.box(x,-4.389,5.292,w,.086,.072,p.orange)
            p.box(x,-4.389,4.29,w,.086,.101,p.steel)
            for y in np.linspace(x-w*.5,x+w*.5,math.ceil(w/2.6)+1):
                p.box(y,-4.39,4.761,.086,.139,1.091,p.slate,True)
        for s in (-1.,1.):
            q = p.moved(s*13.383,yaw=-s*90.)
            _picture(q,-s*1.5,0.,3.306,4.409,2.497,"CONTROL" if s<0. else "RIM  LOCK")
            q.text("STATUS", -s*1.5,-.142,6.261,3.893,.415,p.amber)
        for y in (-6.,-3.,0.,3.,6.):
            p.box(0.,y,10.699,27.399,2.713,.694,p.slate,cut=.431)
            p.box(.0,y,10.961,26.31,1.866,.596,p.hull,cut=.374)
        for x in (-11.,0.,11.):
            p.box(x,-8.726,4.791,4.883,1.42,10.62,p.trim,cut=.321)
            p.box(x,-9.548,5.054,3.266,.842,9.251,p.steel,cut=.193)
            p.box(x,-9.933,6.443,2.633,.271,.303,p.amber)
    else:
        p.box(15.,-4.998,4.514,2.668,.325,.216,p.wall,True)
        p.box(15.,-5.39,4.659,2.668,.474,.087,p.steel,True)
        p.box(15.,-4.872,4.626,2.611,.047,.011,p.bronze)
        for x in (13.661,16.339):
            p.box(x,-5.36,5.279,.094,.113,1.124,p.steel,True)
        q=p.moved(y=-10.298,yaw=180.)
        q.text("DEPARTURES",0.,-.161,8.172,6.228,.593,p.warm)
        for s in (-1.,1.):
            _picture(q,s*8.9,-.096,7.561,5.006,2.794,"DEPARTURES" if s<0. else "ARRIVALS")
        for i in range(6):
            x = (i-2.5)*6.
            p.box(x,-4.847,14.638,5.682,12.663,.66,p.trim,cut=.727)
            p.box(x,-5.39,14.913,5.174,10.553,.514,p.hull,cut=.53)
            p.box(x,-11.721,7.137,5.616,1.836,13.232,p.slate,cut=.514)
            p.box(x,-12.486,8.431,4.323,.959,4.721,p.trim,cut=.195)
            p.box(x,-12.956,9.216,3.78,.14,.288,p.cyan)
    # A raised spine supports the glass and the sill above the service ducts.
    w = 28.8 if industrial else 36.8
    d = 16.8 if industrial else 22.8
    p.taper(0.,0.,-3.41,w+.28,d+.38,1.023,
            [(0.,1.312),(1.448,.0),(2.946,.0)],p.slate,True)
    p.rim(.0,.0,-1.916,w+.46,d+.67,.263,.97,.119,p.warm)
    for j in range(8):
        x=(j-3.5)*w/8
        p.box(x,.0,-3.476,w/8-.409,d-2.435,.719,p.hull,cut=.327)
        p.box(x,.0,-3.766,w/8-.944,d-3.613,.645,p.trim,cut=.51)

