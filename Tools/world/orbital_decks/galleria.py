"""Refit the V4 terminal from source without touching its original kit.

Existing V4 stairs were decorative and had a continuous overhead plate.
Cut the plate in both render and collision geometry. Keep the arched
pressure shell and balconies. Free the space occupied by duplicated V4
booths so individual, usable furnishings can take their place.
"""
from __future__ import annotations

import json
import struct

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .deck_survey import BASE, mesh
from .reclaim import _part
from .parts import rect

V4 = "orb4_pressurized_galleria_concourse_48m"
MATS = {
    "pearl_hull":"hull","ceramic_warm":"wall","titanium_silver":"steel",
    "slate_armor":"slate","gunmetal_dark":"graphite","obsidian_shutter":"darkport",
    "dark_recess":"black","slate_deck":"deck","gold_foil":"brass","hazard_yellow":"orange",
    "accent_orange":"bronze","accent_blue":"blue","emi_cyan":"cyan","emi_amber":"amber",
    "emi_warm":"warm","ui_screen":"cobalt","signage_plate":"black"
}
TREAD = .338
RISER = .195
COUNT = 26
FOOT_X = COUNT*TREAD*.5
STAIR_Y = 9.974
LANDING_Z = 5.39
CUT_LAST = .741


def _shell(t):
    # Label connected components after welding seam vertices. Only cull
    # whole fixture islands with known clearances, never arbitrary faces.
    _,idx = np.unique(t.reshape((-1,3)).round(4),axis=0,return_inverse=True)
    idx = idx.reshape((-1,3))
    graph = coo_matrix((np.ones(idx.size,dtype=np.uint8),
                       (idx.ravel(),np.roll(idx,-1,axis=1).ravel())))
    n,comp = connected_components(graph,directed=False)
    groups = comp[idx[:,0]]
    # Fold the paired side walls onto the positive half only for testing.
    pts = t.copy()
    pts[:,:,1] = np.abs(pts[:,:,1])
    lo,hi = np.full((n,3),1.e3),np.full((n,3),-1.e3)
    np.minimum.at(lo,groups,pts.min(axis=1))
    np.maximum.at(hi,groups,pts.max(axis=1))
    occupied = (lo[:,1]>6.29)&(lo[:,1]<10.81)&(lo[:,2]<8.12)&(hi[:,2]>.41)
    occupied &= (hi[:,1]<11.43)&(hi[:,2]<9.59)&((hi[:,0]-lo[:,0])<9.6)
    return ~occupied[groups]


def _open(p,t,mat,solid=False):
    # The openings sit inside separate floor plates, so no triangle can
    # cross both apertures. Preserve each untouched triangle verbatim.
    low,high = t.min(axis=1),t.max(axis=1)
    editable = ((low[:,0]<FOOT_X)&(high[:,0]>-FOOT_X)&
                (low[:,2]>4.8)&(high[:,2]<5.51)&
                ((low[:,1]<-8.969)|(high[:,1]>8.969)))
    p.mesh.faces[mat,solid].extend(t[~editable])
    for tri in t[editable]:
        sign = 1. if tri[:,1].mean()>0. else -1.
        poly = tri.astype(np.float64)
        for ax,edge,d in ((0,-sign*FOOT_X,-sign),(0,sign*CUT_LAST,sign),(1,sign*8.969,-sign),
                          (1,sign*11.107,sign)):
            piece,poly = _part(poly,ax,edge,d)
            if len(piece)>2:
                p.face(piece,mat,solid)
            if len(poly)<3:
                break


def _stair(q):
    # The physical nosing, rail and return landing are all at their visible
    # elevations. Final tread ends exactly flush with the balcony.
    z0 = LANDING_Z-RISER*COUNT
    for i in range(COUNT):
        x = FOOT_X-(i+.5)*TREAD
        z = z0+(i+1)*RISER
        q.box(x,STAIR_Y,z-.114,TREAD,1.924,.228,q.slate,True)
        q.box(x,STAIR_Y,z-.016,TREAD,1.891,.031,q.stone)
        q.box(x+.136,STAIR_Y,z+.002,.036,1.858,.008,q.bronze)
        q.box(x+.173,STAIR_Y,z-.086,.009,1.704,.022,q.warm)
    q.box(-FOOT_X-.013,STAIR_Y,5.137,.063,2.094,.466,q.bronze)
    q.box(CUT_LAST+.021,STAIR_Y,5.138,.068,2.09,.459,q.slate)
    q.box(CUT_LAST-.004,STAIR_Y,4.923,.122,1.932,.052,q.white)
    q.box((CUT_LAST-FOOT_X)/2.,8.955,5.152,CUT_LAST+FOOT_X,.1,.472,q.bronze)
    q.box((CUT_LAST-FOOT_X)/2.,11.097,5.152,CUT_LAST+FOOT_X,.1,.472,q.slate)
    for y in (STAIR_Y-.912,STAIR_Y+.912):
        for delta,width,mat in ((-.102,.136,q.graphite),(.553,.036,q.steel),(1.034,.073,q.brass)):
            q.beam((FOOT_X,y,z0+delta),(-FOOT_X,y,LANDING_Z+delta),width,mat,n=8)
        for i in range(0,COUNT+1,2):
            x = FOOT_X-i*TREAD
            z = z0+i*RISER
            q.beam((x,y,z-.081),(x,y,z+1.034),.054,q.steel,n=8)
    # A second balustrade guards the opening on Level 02.
    for y in (8.945,11.064):
        for x in np.linspace(-FOOT_X,CUT_LAST,7):
            q.box(x,y,5.913,.067,.082,1.095,q.steel)
        q.window((CUT_LAST-FOOT_X)*.5,y,5.905,FOOT_X+CUT_LAST,.951)
    for z,w,mat in ((5.423,.059,q.steel),(6.412,.073,q.brass)):
        for y in (8.945,11.064):
            q.box((CUT_LAST-FOOT_X)*.5,y,z,FOOT_X+CUT_LAST,w,w,mat)
        q.box(CUT_LAST,STAIR_Y,z,w,2.091,w,mat)
    q.moved(CUT_LAST,STAIR_Y,yaw=90.).window(.0,.0,5.926,2.055,.958)


def terminal(p):
    folder = BASE/"orbital_v4_specialty_kit"
    spec = next(k for k in json.loads((folder/"orbital_v4_specialty_kit_manifest.json").read_text())
                ["modules"] if k["id"]==V4)
    source = folder/spec["glb"]
    with source.open("rb") as f:
        f.seek(12)
        size,kind = struct.unpack("<II",f.read(8))
        assert kind==0x4E4F534A
        doc = json.loads(f.read(size))
    t = mesh(source)
    preserve = _shell(t)
    offset = 0
    for name,part in zip(spec["materials"],doc["meshes"][0]["primitives"]):
        n = doc["accessors"][part["indices"]]["count"]//3
        s = slice(offset,offset+n)
        surfaces=t[s][preserve[s]]
        if name=="orb4_obsidian_shutter":
            # Replace both opaque balcony inserts. The original posts,
            # handrail and solid balcony collision stay in place.
            lo,hi=np.abs(surfaces).min(axis=1),np.abs(surfaces).max(axis=1)
            pane=(lo[:,1]>6.29)&(hi[:,1]<6.41)&(lo[:,2]>5.53)&(hi[:,2]<6.33)
            if pane.sum()!=24:
                raise RuntimeError("Re-measure balcony inserts")
            surfaces=surfaces[~pane]
            for q in (p,p.moved(yaw=180.)):
                q.elevation().face(rect(.0,5.93,-6.35,43.2,.78),p.glass)
                q.box(.0,6.389,5.537,43.24,.031,.046,p.brass)
                q.box(.0,6.365,6.304,43.24,.082,.021,p.warm)
                q.box(.0,6.295,4.94,43.24,.038,.068,p.warm)
                for j in range(-53,54):
                    q.box(j*.402,6.351,5.72,.175,.005,.017,p.steel)
        _open(p,surfaces,getattr(p,MATS[name.removeprefix("orb4_")]))
        offset += n
    if offset!=len(t) or len(t)!=78968:
        raise RuntimeError("Re-survey updated V4 terminal")
    _open(p,mesh(folder/spec["collision_glb"]),-1,True)
    _stair(p)
    _stair(p.moved(yaw=180.))
    _customs(p.moved(-24.63,0.,.32,-90.))
    # Give the original six hanging screens destinations, deck numbers,
    # accent lighting and a cue to walk upstairs.
    for i,x in enumerate((-10.8,0.,10.8)):
        for side in (-1.,1.):
            q=p.moved(x,yaw=side*90.)
            if side<0.:
                first,second = (("GALLERIA","WELCOME    01"),("SKY  CLUB","MEZZANINE    02"),
                                ("TRANSFERS","RIM  SHUTTLE"))[i]
                tint=p.cyan
            else:
                first,second = (("HANGAR","ARRIVALS    01"),("SKY  CLUB","MEZZANINE    02"),
                                ("GALLERIA","SERVICES    01"))[i]
                tint=p.warm
            q.text(first,0.,-.379,9.913,5.423,.64,p.white)
            q.text(second,0.,-.375,9.164,4.086,.326,tint)
            q.box(0.,-.372,9.491,5.464,.018,.019,tint)
    for q in (p,p.moved(yaw=180.)):
        q.elevation().box(4.823,5.089,-6.068,4.49,.939,.179,p.black,cut=.129)
        q.text("SKY CLUB   02",4.478,5.956,5.088,3.56,.278,p.warm)
        for j in range(4):
            q.box(6.381+j*.129,5.937,5.037+j*.061,.117,.032,.054,p.cyan)
        # A copper lip, recessed downlights and a knee-high padded trim
        # make the back wall useful for waiting without blocking the stairs.
        for i in range(30):
            x=(i-14.5)*1.437
            if x<-4.7 or x>1.4:
                q.box(x,8.676,4.841,1.396,4.224,.141,p.wood,cut=.059)
                q.box(x,8.617,4.768,1.282,4.021,.053,p.timber,cut=.081)
                if i%2==0:
                    q.drum(x,7.11,4.728,.201,.201,.052,p.white,12)
            q.box(x,7.705,4.837,1.398,2.139,.108,p.wood,cut=.048)
        for x in (-21.,-14.,-7.,7.,14.,21.):
            q.box(x,8.621,4.707,.216,4.374,.266,p.hull)
            q.box(x-.281,8.633,4.767,.181,3.967,.154,p.warm)
            q.box(x+.281,8.633,4.767,.181,3.967,.154,p.warm)


def _customs(q):
    """Hangar-side sill, transfer door and pressure wall in one assembly."""
    # The projecting overhead has an unobstructed 60 x 32 m berth in front.
    q.box(.0,.0,11.201,35.76,.613,9.653,q.slate,True)
    q.elevation().box(.0,13.942,.398,34.76,1.776,.315,q.hull,cut=.41)
    for s in (-1.,1.):
        x=s*10.937
        q.box(x,0.,3.198,13.631,.624,6.396,q.slate,True)
        q.elevation().box(x,4.86,.338,13.366,8.625,.301,q.hull,cut=.597)
        q.elevation().box(x,4.212,.47,13.38,6.988,.245,q.trim,cut=.452)
        for j in range(3):
            dx=s*(6.614+4.247*j)
            q.elevation().box(dx,4.076,.614,4.033,6.412,.175,q.wall,cut=.247)
            q.elevation().box(dx,4.144,.72,3.596,5.941,.155,q.steel,cut=.294)
            for i in range(9):
                q.box(dx,-.805,1.587+.356*i,3.079,.053,.089,q.graphite)
            q.box(dx,-.826,6.778,3.324,.153,.18,q.amber)
            q.elevation().box(dx,5.666,.79,3.102,1.481,.189,q.black,cut=.109)
            if j==0:
                q.text("01",dx,-.917,5.633,1.923,.82,q.white)
            else:
                q.text(("DOCK" if j==1 else "OPS"),dx,-.917,5.72,2.618,.413,q.warm)
                q.box(dx,-.943,5.224,2.228,.079,.058,q.blue)
            q.box(dx,-.665,.579,3.544,.389,.26,q.bronze)
            q.box(dx,-.661,.321,3.913,.434,.324,q.black)
        post=s*4.215
        q.box(post,-.297,3.032,.623,1.145,6.064,q.graphite,True)
        q.box(post,-.827,3.235,.524,.164,5.354,q.steel)
        q.box(post,-.943,3.027,.18,.129,4.576,q.cyan)
        q.beam((post,-.737,5.52),(s*2.996,-.737,6.631),.468,q.graphite,.337)
        q.beam((post,-.911,5.593),(s*3.109,-.911,6.628),.114,q.cyan)
        q.box(s*3.745,-.181,.018,.104,2.036,.036,q.orange)
        q.box(s*3.568,-.253,.023,.051,1.876,.041,q.white)
    q.elevation().box(0.,7.831,.271,13.376,2.566,.563,q.trim,cut=.519)
    q.elevation().box(0.,7.831,.557,12.681,2.057,.247,q.steel,cut=.327)
    # Illuminated window strip under the actual port control gantry.
    q.elevation().box(0.,11.297,.395,34.454,3.656,.424,q.darkport,cut=.342)
    for k in range(14):
        x=(k-6.5)*2.344
        q.elevation().box(x,11.288,.588,2.202,3.196,.227,q.trim,cut=.127)
        q.elevation().box(x,11.322,.74,1.984,2.713,.155,q.cobalt,cut=.123)
        q.box(x,-.824,12.553,1.461,.045,.059,q.white)
        for h in range(3):
            q.box(x,-.833,10.4+.407*h,1.853,.096,.115,q.slate)
    q.box(0.,-.653,9.247,33.168,.248,.175,q.blue)
    q.box(0.,-.604,13.264,33.185,.189,.077,q.warm)
