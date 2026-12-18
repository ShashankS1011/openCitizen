"""Wyvern windscreen fittings, under-glass bus and tactile window controls.

All positions are in hull metres, +X forward, +Y port, +Z up. Switches
use their display's frame, with the cap extending along local +X.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from .build_wyvern_refit import PALETTE, YARD, crest, mfd_frame
    from .wyvern_ink import engrave
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
else:
    from build_wyvern_refit import PALETTE, YARD, crest, mfd_frame
    from wyvern_ink import engrave
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring

OUTPUT = YARD / "wyvern_shade"
X, Y, Z = np.eye(3)
DASH_UP = .067
DASH_WIDTH = .243
DASH_DEPTH = .027
# Panel-local coordinates, measured from the centre of the live glass.
POINTER_X = .012
POINTER_Y = .015
POINTER_Z = .124
POINTER_TRAVEL = .139
SELECTOR = .022
PRESS = .016


def _sun(m, centre, right, top, front, radius, paint):
    """Circular solar sensor logo. Break the rays away from its centre."""
    m.face(disc(centre,front,radius*.52,16),paint,front)
    for i in range(8):
        angle = math.radians(45.*i)
        q = right*math.cos(angle)+top*math.sin(angle)
        b = centre+radius*.76*q
        c = centre+radius*q
        m.beam(b,c,radius*.127,.00046,paint,front)


def _heat(m, centre, right, top, front, paint):
    for k in (-1.,0.,1.):
        c = centre+right*k*.009
        path = [c+right*.0013*math.sin(t*math.pi)+top*.009*t for t in np.linspace(-1.,1.,9)]
        for a,b in zip(path,path[1:]):
            m.beam(a,b,.00135,.00058,paint,front)
        m.face([c+right*x+top*y for x,y in ((-.0031,.009),(.0031,.009),(-.0007,.013))],paint,front)
    m.beam(centre-top*.013-right*.015,centre-top*.013+right*.015,.0018,.0006,paint,front)


def tint():
    """Three detents, opaque knurled edge and a slotted light conductor."""
    m = Mesh()
    def edge(x,r):
        return disc(X*x,X,r,36)
    m.loft([edge(-.006,.017),edge(.002,.0205),edge(.014,.0205),edge(.017,.018)],"Carbon")
    for i in range(22):
        angle = math.tau*i/22.
        q = Y*math.cos(angle)+Z*math.sin(angle)
        m.beam(q*.0203+X*.004,q*.0203+X*.014,.002,.0021,
               "Slate" if i%2 else "Keel",q,.0005)
    m.loft([edge(.015,.018),edge(.017,.018),edge(.018,.017)],"Bronze")
    m.pipe(X*.018,X*.019,.0155,"Seal",30)
    m.box(X*.0195,(.012,.031,.005),"Slate",.004,.001,(Y,Z,X))
    m.box(X*.0215,(.009,.028,.001),"Keel",.003,.0003,(Y,Z,X))
    for i in range(3):
        z = -.010+i*.0033
        m.beam(X*.022+Z*z-Y*.003,X*.022+Z*z+Y*.003,.0008,.00066,"Steel",X)
    m.box(X*.022+Z*.009,(.0028,.0092,.0008),"Cool",.0006,.0002,(Y,Z,X))
    m.box(X*.018+Z*.016,(.0035,.0064,.001),"Cool",.0003,.0002,(Y,Z,X))
    return m


def demist():
    """Concave momentary defrost switch with an incandescent trace."""
    m = Mesh()
    basis = (Y,Z,X)
    m.box(X*.003,(.051,.039,.016),"Carbon",.008,.002,basis)
    m.box(X*.011,(.047,.036,.006),"Copper",.007,.002,basis)
    m.box(X*.014,(.040,.034,.002),"Keel",.005,.0007,basis)
    for sign in (-1.,1.):
        for t in range(4):
            q = X*.0155+Y*(.0175*sign)+Z*(-.0075+t*.005)
            m.beam(q-Y*.00115,q+Y*.00115,.0015,.0009,"Steel",X)
    _heat(m,X*PRESS,Y,Z,X,"Cool")
    return m


def _shoulder(m,s):
    """Mount outside the handle, level with the upper display."""
    p,right,top,front = mfd_frame(s)
    axis = (right,top,front)
    centre = p - right*s*DASH_WIDTH + top*DASH_UP + front*DASH_DEPTH
    def at(x,y,d):
        return centre+right*x*s+top*y+front*d
    def pad(x,y,d,w,h,b,colour,clip=.004,edge=.001):
        m.box(at(x,y,d),(w,h,b),colour,clip,edge,axis)

    # A narrow blade clips under the OUTSIDE edge of each display.
    # Leave the laminated glass, the grip and its three mounting blocks free.
    pad(.023,.0,-.052,.103,.079,.052,"Carbon",.018,.004)
    pad(0.,-.009,-.023,.079,.099,.035,"Keel",.015,.0032)
    pad(0.,-.008,-.0065,.076,.095,.012,"Steel",.016,.0027)
    pad(0.,-.008,-.001,.073,.092,.003,"Seal",.015,.001)
    for k in (-1.,1.):
        m.keeper(at(.030*k,-.043,.0007),front,.003,"Bronze")
        pad(.028*k,.021,.0001,.0011,.007,.00085,"Wave",.0004,.0002)
    if s>0:
        m.pipe(at(0.,0.,-.003),at(0.,0.,.002),.0236,"Keel",36)
        m.sleeve([disc(at(0.,0.,d),front,.023,36) for d in (.001,.004)],
                 [disc(at(0.,0.,d),front,.0219,36) for d in (.001,.004)],"Steel")
        for a in range(-90,91,15):
            v = math.radians(a)
            q = right*math.sin(v)+top*math.cos(v)
            m.beam(centre+front*.002+q*.0235,centre+front*.002+q*.0255,
                   .0012,.001,"Steel",front)
        engrave(m,"A",at(0.,.030,.002),right,top,.0079,"Lamp",16.)
        _sun(m,at(.03,.001,.003),right,top,front,.0054,"Lamp")
        m.sleeve([disc(at(-.03,.001,d),front,.004,14) for d in (.0005,.002)],
                 [disc(at(-.03,.001,d),front,.0027,14) for d in (.0005,.002)],"Lamp")
    else:
        pad(0.,0.,-.001,.061,.049,.008,"Steel",.009,.001)
        pad(0.,0.,.002,.057,.045,.005,"Seal",.009,.001)
    engrave(m,"TINT" if s>0 else "HEAT",at(0.,-.036,.001),right,top,.0083,"Lamp",15.,.24)
    pad(0.,-.047,.0008,.038,.001,.0006,"Wave",.00025,.00015)


def witness():
    """Fine moving index inset into the top of each display rim."""
    m = Mesh()
    m.box(X*.0008,(.008,.013,.0013),"Seal",.002,.0004,(Y,Z,X))
    m.box(X*.0016,(.006,.012,.0008),"Bronze",.002,.0003,(Y,Z,X))
    m.box(X*.0021,(.0021,.010,.0007),"Cool",.0009,.0002,(Y,Z,X))
    for side in (-1.,1.):
        m.face([Y*x+Z*y*side+X*.00251 for x,y in ((-.002,.006),(.002,.006),(.0,.004))],"Ceramic",X)
    return m


def trim():
    m = Mesh()
    for s in (-1.,1.):
        _shoulder(m,s)
    return m


def build(output=OUTPUT):
    report = {
        "palette": PALETTE, "meshes": {},
        "index_origin_m": [POINTER_X,POINTER_Y,POINTER_Z],
        "index_travel_m": POINTER_TRAVEL,
        "port_mount_m": [DASH_DEPTH,DASH_WIDTH,DASH_UP],
        "contact_m": [SELECTOR,PRESS],
    }
    for suffix,make in (("eyebrow",trim),("tint",tint),("demist",demist),("witness",witness)):
        doc = Glb()
        name = "wyvern_"+suffix
        stats = make().add_to(doc,name,PALETTE)
        filename = name+".glb"
        doc.write(output/filename)
        stats.update(filename=filename,triangles=doc.triangles(),slots=len(doc.slots))
        report["meshes"][suffix] = stats
        print(f"{filename}  {stats['triangles']:,} triangles  {stats['slots']} slots")
    (output/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    build(parser.parse_args().output)

