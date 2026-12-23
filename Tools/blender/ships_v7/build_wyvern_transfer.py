"""P01 chair releases and foot controls for the Wyvern.

All dimensions are millimetres with +X forward, +Y port, +Z up. The
paired release housings mount on the swivel spindle. Both pedal boards
rotate about the measured ankle, so the heel, boot and slide bearings
share one transform at every steering input. See SpaceWyvernTransfer.h.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .build_wyvern_refit import PALETTE, YARD, crest, mark
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
else:
    import wyvern_panelwork as pw
    from build_wyvern_refit import PALETTE, YARD, crest, mark
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring

OUTPUT = YARD / "wyvern_transfer"
X, Y, Z = np.eye(3)
PRESS = np.array([107.4, 341.5, 707.8])
STROKE = 7.8
ANKLE = np.array([7301., 160., 140.])
BEARING = np.array([60., 0., -114.])
TILT = 13.86
TRAVEL = 47.
LIFT = -8.1
SWING = -3.62


def slide(u):
    """Ankle pivot and tangent frame for a shoe pushed forward by u."""
    pitch = np.radians(TILT+SWING*u)
    tangent = X*np.cos(pitch)+Z*np.sin(pitch)
    return ANKLE+TRAVEL*u*X+LIFT*u*Z, np.array([tangent, Y, np.cross(tangent, Y)])


def pin(u):
    p, axes = slide(u)
    return p+BEARING@axes


def braces():
    """Pair of cast nose pieces fitted over the ends of the armrests."""
    m = Mesh()
    for s in [-1., 1.]:
        n = s*Y
        mid = PRESS[1]*n
        # A low return at the bottom clears both sticks as the carriage
        # comes to its forward stop. Only the switch itself protrudes.
        m.loft([ring(mid+x*X+z*Z, X, Y, w, d, r) for z,x,w,d,r in
                [(646.,78.,67.,86.,9.),(656.,82.,78.,100.,10.),
                 (679.,85.,110.,106.,9.)]],"Keel")
        c = mid+PRESS[0]*X
        m.sleeve([ring(mid+85.*X+z*Z,X,Y,110.,106.,9.) for z in (679.,685.)],
                 [ring(c+z*Z,X,Y,51.8,89.,6.) for z in (679.,685.)],"Keel","Seal")
        outer = [(685.,73.,108.),(692.,73.,108.),(694.,70.,105.)]
        m.sleeve([ring(c+z*Z,X,Y,w,h,10.) for z,w,h in outer],
                 [ring(c+z*Z,X,Y,51.8,89.,6.) for z,_,_ in outer],"Slate","Seal")
        m.sleeve([ring(c+z*Z,X,Y,54.,91.2,6.) for z in (693.9,694.4)],
                 [ring(c+z*Z,X,Y,51.7,89.,6.) for z in (693.9,694.4)],"Steel","Seal")
        # A resilient thumb rest and a folded leather seam where the
        # support meets the pre-existing pad. Keep the inside edge low.
        m.loft([ring(mid+x*X+z*Z,Y,Z,w,h,5.2) for x,z,w,h in
                [(14.,691.,92.,16.),(28.,692.,99.,16.),
                 (56.,691.,99.,15.),(69.,689.,98.,12.),(74.,688.,94.,10.)]],"Seal")
        for side in (-1.,1.):
            a = c+side*49.7*Y+694.*Z
            for j in (-1.,1.):
                m.keeper(a+X*20.7*j,Z,2.42,"Steel",10)
            m.box(a,(25.,3.5,.84),"Copper",1.,.2)
            # Machined inserts on both sides catch light when seen
            # through the open door. The outer plate is serialised.
            p = mid+side*53.1*Y+84.*X+677.*Z
            m.box(p,(67.,3.,14.),"Slate",1.2,.43)
            m.box(p+1.52*side*Y,(52.,.84,10.),"Seal",.33,.17)
            pw.sign(m,"lift",p+2.12*side*Y,-side*X,Z,7.6,"Ceramic",.08)
            for j in (-1.,1.):
                m.keeper(p+side*1.5*Y+j*29.8*X,side*Y,2.06,"Steel",10)
        # Two amber alignment lines frame the moving telltale.
        pw.arrows(m,c+29.3*X+694.2*Z,X,Y,6.8,2,"Ceramic")
        for j in (-1.,1.):
            m.beam(c+29.6*X+Y*24.*j+694.21*Z,c+29.6*X+Y*36.*j+694.21*Z,
                   3.,.69,"Copper",Z,.21)
    return m


def paddle():
    """One floating top. Its own origin is the fingertip contact plane."""
    m = Mesh()
    m.loft([ring(z*Z,X,Y,w,d,r) for z,w,d,r in
            [(-17.6,43.,80.,4.),(-14.,48.8,86.3,5.),(-4.,48.8,86.3,5.),
             (-2.,46.,84.,5.),(-1.,43.,82.,5.)]],"Keel")
    # The exposed band disappears inside the bezel at full compression.
    m.loft([ring(z*Z,X,Y,49.2,86.8,5.) for z in (-11.,-7.)],"Copper",cap=False)
    m.box((.6,0.,-.952),(31.,80.,.58),"Seal",3.9,.22)
    for i in range(-3,4):
        x = .54+i*4.25
        m.box((x,0.,-.5),(2.73,74.-1.2*abs(i),1.),"Carbon",1.,.36)
    # The lens, moulded as part of the key, remains visible just beyond
    # the fingertips. Dynamic material follows the switch, not the seat.
    for i in (-1.,1.):
        p = 19.7*X+i*13.1*Y
        m.box(p-1.28*Z,(3.55,22.,1.9),"Lock",1.21,.39)
        m.box(-19.36*X+i*31.*Y-1.08*Z,(4.,9.6,1.72),"Copper",1.34,.32)
    return m



def footwell():
    """Two inclined roller tracks, a central gauge and deck plates."""
    m = Mesh()
    a,b = pin(-1.),pin(1.)
    rail = norm(b-a)
    top = np.cross(rail,Y)
    origin = (a+b)*.5
    for s in (-1.,1.):
        mid = ANKLE[1]*s*Y
        p = mid+7377.*X+4.5*Z
        # Wedge heads extend onto the deck lip, 6 mm above the well.
        m.box(p,(357.,205.,9.1),"Keel",16.,1.4)
        m.box(p+3.9*Z,(340.,192.,4.6),"Slate",13.,.89)
        m.box(p+5.53*Z,(322.,155.,3.32),"Seal",11.,.8)
        for i in range(10):
            m.box(p+Z*7.12+X*(102.-i*24.),(14.,139.,2.),"Keel",4.,.69)
        for side in (-1.,1.):
            n = side*Y
            for dx in (-155.,155.):
                m.keeper(p+6.2*Z+X*dx+89.*n,Z,4.7,"Steel",12)
            c = origin+mid-ANKLE[1]*Y+90.*n
            # The projected path of the ankle bearing deviates by under
            # a quarter millimetre from the straight inclined slot.
            m.sleeve([ring(c+n*d,rail,top,w,h,8.1) for d,w,h in
                      [(-8.,129.,37.),(5.,129.,37.),(7.,125.,33.)]],
                     [ring(c+n*d,rail,top,109.,22.2,8.3) for d in (-8.,5.,7.)],"Slate","Seal")
            m.sleeve([ring(c+n*d,rail,top,114.,26.,9.4) for d in (6.7,7.32)],
                     [ring(c+n*d,rail,top,109.,22.2,8.3) for d in (6.7,7.32)],"Steel")
            # Two triangulated feet and the central web support the slot.
            q = c-14.5*top
            for end in (-1.,1.):
                r = q+rail*51.4*end
                m.box((r[0],r[1],(9.+r[2])*.5),(16.,12.,max(r[2]-6.,3.)),"Keel",2.,1.)
            m.loft([ring((x,c[1],(8.+z)*.5),Y,Z,6.,z-8.,1.) for x,z in
                    ((q[0]-52.,q[2]+19.),(q[0]+52.,q[2]-13.))],"Keel")
            m.box(c+top*18.6,(85.,8.,1.05),"Seal",2.,.32,(rail,Y,top))
            for i in range(-4,5):
                m.box(c+top*19.13+rail*9.6*i,(2.5,7. if i%2==0 else 3.8,.65),
                      "Copper" if i in (-4,0,4) else "Steel",.78,.21,(rail,Y,top))
        # Two dark tie plates with copper edge highlights beneath the
        # projecting boot tips. Keep the treads free at full extension.
        for dx in (-152.,152.):
            k = p+dx*X+7.1*Z
            m.box(k,(14.,139.,1.6),"Slate",2.,.47)
            for j in (-1.,1.):
                m.box(k+j*56.*Y+Z*.89,(5.7,21.,.65),"Copper",.94,.19)
    # Service cover between the linkages. Readable in the gap left by
    # both legs when inspecting the two direction indicators in flight.
    o = origin-Y*ANKLE[1]
    m.box((7382.,0.,8.),(336.,111.,16.),"Keel",13.,2.)
    m.box((7382.,0.,16.),(313.,101.,7.),"Slate",13.,1.4)
    m.loft([ring((x,0.,(z+13.)*.5),Y,Z,w,z-13.,4.) for x,z,w in
            ((7244.,23.,67.),(7263.,49.,84.),(7319.,88.,93.),
             (7449.,45.,93.),(7509.,34.,75.),(7527.,22.,67.))],"Keel")
    c = o+top*21.93
    axes = (rail,Y,top)
    m.box(c,(123.,87.,7.3),"Seal",7.,1.,axes)
    m.box(c+3.86*top,(116.,78.,2.4),"Slate",6.,.65,axes)
    m.box(c+4.96*top,(104.,63.,1.32),"Keel",3.8,.4,axes)
    pw.sign(m,"turn",c+top*5.87-rail*32.,-Y,rail,20.,"Ceramic")
    crest(m,c+rail*31.4+top*6.45,-Y,rail,32.,"Steel","Copper")
    for s in (-1.,1.):
        m.box(c+32.8*Y*s+5.86*top,(62.,2.7,1.42),"Cool",.96,.42,axes)
        for n in (-1.,1.):
            m.keeper(c+Y*33.3*s+n*rail*50.+top*5.05,top,3.37,"Steel",10)
        for i in range(3):
            q = c+Y*s*(5.+i*6.4)+top*6.3
            for d in [-1.,1.]:
                m.beam(q+3.4*s*Y,q-1.3*s*Y+7.8*d*rail,2.56,.72,"Copper",top,.22)
    for x in (7224.,7540.):
        for y in (-36.,36.):
            m.keeper(np.array([x,y,16.]),Z,5.12,"Steel",12)
    return m


def pedal():
    """One replaceable pad. Its transverse pivot follows the ankle."""
    m = Mesh()
    c = BEARING
    # Leaf pair and an axle in the through-slot. The nut and bronze
    # keeper outside each rail witness the opposite travel of each pad.
    m.pipe(c-Y*95.,c+Y*95.,8.9,"Steel",16)
    for s in (-1.,1.):
        n = Y*s
        m.loft([disc(c+n*d,n,r,16) for d,r in
                [(79.,9.57),(97.65,9.57),(99.55,12.),(100.4,12.),(101.2,11.1)]],"Copper")
        m.keeper(c+n*101.26,n,6.46,"Steel",12)
        k = c+55.*n
        m.box(k+13.*Z,(35.,22.,25.),"Keel",6.,1.4)
        m.loft([disc(k+n*d,n,r,14) for d,r in [(-11.,12.),(11.,12.),(13.,9.7)]],"Seal")
        m.pipe(c+23.*n,c+42.*n,11.6,"Slate",14)
    # The heel and ball of the pilot boot have different sole thickness.
    # A slight step in the rubber locates the foot without trapping it.
    m.loft([ring((x,0.,z),Y,Z,w,h,r) for x,z,w,h,r in
            ((-68.,-91.,92.,9.,3.),(-57.,-91.5,119.,12.,4.),
             (11.,-93.,129.,14.,4.),(51.,-95.,143.,14.,4.),
             (173.,-95.,156.,14.,4.),(197.,-94.,151.,13.,4.),
             (211.,-92.,123.,9.,3.))],"Slate")
    for x,w,d,z in [(-7.,95.,108.,-80.58),(125.,148.,143.,-83.22)]:
        m.box((x,0.,z-4.1),(w,d,5.),"Seal",10.,1.21)
        rows = 7 if x<0. else 10
        for i in range(rows):
            px = x+w*.893*(i/(rows-1)-.5)
            for s in (-1.,1.):
                a = px*X+Y*s*3.+Z*(z-1.3)
                m.beam(a,a+7.*X+Y*s*(d*.46-4.),7.,2.6,"Carbon",Z,.79)
    for s in (-1.,1.):
        # Raised edge protection shields the pin behind the tread.
        a = np.array([120.,75.6*s,-89.4])
        m.box(a,(117.,5.8,11.6),"Keel",2.2,.87)
        for j in (-1.,1.):
            m.box(a+46.*j*X+Z*6.,(19.,5.,1.1),"Copper",.9,.37)
        m.keeper(np.array([40.,56.6*s,-86.6]),Z,3.64,"Steel",10)
        p = np.array([-61.,41.*s,-84.9])
        m.box(p,(9.,27.,4.7),"Copper",2.,.77)
    m.box((205.,0.,-86.),(11.,126.,6.1),"Keel",3.2,.78)
    m.box((205.,0.,-82.8),(5.4,101.,1.26),"Copper",2.2,.39)
    return m


def build(output=OUTPUT):
    report = {"palette": PALETTE, "meshes": {}, "switch_mm": PRESS.tolist(),
              "switch_stroke_mm": STROKE, "ankle_mm": ANKLE.tolist(), "pitch_deg": TILT,
              "travel_mm": TRAVEL, "rise_mm": LIFT, "tilt_deg": SWING, "bearing_mm": BEARING.tolist()}
    parts = (("braces",braces()),("paddle",paddle()),("footwell",footwell()),("pedal",pedal()))
    for suffix,geo in parts:
        doc = Glb()
        name = "wyvern_"+suffix
        for key,triangles in geo.groups.items():
            geo.groups[key] = list(np.asarray(triangles)*.001)
        stats = geo.add_to(doc,name,PALETTE)
        filename = name+".glb"
        doc.write(output/filename)
        stats.update(filename=filename,triangles=doc.triangles(),slots=len(doc.slots))
        report["meshes"][suffix] = stats
        print(f"{filename}  {stats['triangles']:,} triangles  {stats['slots']} slots")
    (output/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    build(parser.parse_args().output)
