#!/usr/bin/env python3
"""Build the fitted Wyvern cabin, soft goods and under-berth drawers.

The same V7 bulkheads, hinge and workbench are retained. No geometry is
flattened from screenshots. Dimensions are hull metres in the yard frame,
+Y port. Run with Python and NumPy, then import with --hab-only.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from . import build_wyvern_cabin as cabin
    from .build_wyvern_refit import PALETTE, YARD, crest, mark
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
else:
    import build_wyvern_cabin as cabin
    from build_wyvern_refit import PALETTE, YARD, crest, mark
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring

X, Y, Z = np.eye(3)
OUTPUT = YARD / "wyvern_hab"
TEXTILES = {
    "Canvas": ("8f9ea2", .83, 0.),
    "Flax": ("ebd7b3", .82, 0.),
    "Clay": ("a44a2e", .76, 0.),
    "Oilskin": ("225665", .68, 0.),
    "Web": ("1a2834", .72, 0.),
}
PAINT = ("Keel", "Slate", "Wave", "Ceramic", "Copper", "Seal", "Steel", "Bronze")
HAB_PALETTE = {
    **{"Hab" + p: PALETTE[p] for p in PAINT},
    **TEXTILES,
    **{p: PALETTE[p] for p in ("Amber", "Cool", "Lamp", "Drive", "Lock")},
}
DRAWER_X = (2.03, 3.07)
DRAWER_FACE = -.95
DRAWER_Z = .183
DRAWER_STROKE = .194


def _grid(m, mesh, paint, front=True):
    """Rectangular fabric charts. A shared edge stays welded across fold creases."""
    if not front:
        mesh = mesh[::-1]
    a, b, c, d = mesh[:-1, :-1], mesh[1:, :-1], mesh[1:, 1:], mesh[:-1, 1:]
    m.groups[paint].extend(np.stack((a,b,c),axis=2).reshape(-1,3,3))
    m.groups[paint].extend(np.stack((a,c,d),axis=2).reshape(-1,3,3))


def _perimeter(mesh):
    return np.concatenate([mesh[:-1,0],mesh[-1,:-1],mesh[:0:-1,-1],mesh[0,:0:-1]])


def _cord(m, points, radius, paint, closed=False, segments=5):
    """Cut a length of piping or a wire along a smooth 3D curve."""
    path = np.asarray(points)
    tangent = np.roll(path,-1,axis=0) - np.roll(path,1,axis=0)
    if not closed:
        tangent[0] = path[1]-path[0]
        tangent[-1] = path[-1]-path[-2]
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    axis = norm(np.cross(tangent[0], Z if abs(tangent[0,2]) < .95 else X))
    angles = np.arange(segments)*(math.tau/segments)
    rings = []
    for p, t in zip(path,tangent):
        side = norm(np.cross(t,axis))
        axis = np.cross(side,t)
        rings.append(p + radius * (np.outer(np.cos(angles), axis) + np.outer(np.sin(angles),side)))
    loops = rings + ([rings[0]] if closed else [])
    _grid(m,np.array([np.concatenate((r,r[:1])) for r in loops]),paint,False)
    if not closed:
        m.face(rings[0],paint,-tangent[0])
        m.face(rings[-1],paint,tangent[-1])


def _soft(m, top, bottom, paint):
    _grid(m,top,paint)
    _grid(m,bottom,paint,False)
    upper, lower = _perimeter(top), _perimeter(bottom)
    _grid(m,np.stack((np.vstack((lower,lower[0])),np.vstack((upper,upper[0]))),axis=1),paint)


def _pillow(m):
    # A boxed pillowcase, weighted and creased from both hems. The original
    # square cushion remains inside the outline. The rail can close in front.
    u,v = np.meshgrid(np.linspace(-1,1,27),np.linspace(-1,1,33),indexing="ij")
    x = 3.221 + u*.225*(1.-.069*v**8) + .0047*np.sin(11.*v+.8*u)
    y = -1.553 + v*.338*(1.-.065*u**8) + .0045*np.sin(7.*u-3*v)
    air = (1-u**8)*(1-v**8)
    edge = .610 + .0067*np.sin(6*v+3*u) + .008*u
    creases = .009*np.sin(21*v-6*u+.4*np.sin(8.*v))*u**4 + .0085*np.sin(27.*v+4*u)*u**6
    creases += .0112*np.sin(19*u+8*v)*v**4
    dent = .038*np.exp(-7.*((u+.21)**2+(v-.16)**2))
    hood = edge + .016 + .088*air**.45 + creases - dent
    hem = edge - .017 - .069*air**.48 - creases*.48
    top = np.stack((x,y,hood),axis=2)
    bottom = np.stack((x,y,hem),axis=2)
    _soft(m,top,bottom,"Flax")
    seam = _perimeter((top + bottom)*.5)
    _cord(m,seam,.0041,"Oilskin",True)
    # Folded top seam. Subtle paired lines, following the same wrinkles.
    _cord(m,top[2] + Z*.001,.002,"Canvas")
    _cord(m,top[3] + Z*.001,.0017,"Canvas")


def _linen(m):
    # Bottom fitted sheet. Feather gently at the edge so it meets the hull lip.
    u,v = np.meshgrid(np.linspace(-1,1,32),np.linspace(-1,1,19),indexing="ij")
    x = 2.622 + .84*u
    y = -1.55 + .399*v
    tucks = np.cos(18.*u+v*3)*.005 + .004*np.sin(8*v-15*u)
    top = np.stack((x,y,.548+tucks*(.165+.835*v**6)),axis=2)
    bottom = np.stack((x-.006*u,y-.002*v,np.full_like(x,.431)),axis=2)
    _soft(m,top,bottom,"Canvas")
    _cord(m,top[-9:,-1] - Z*.012,.0037,"Web")
    _pillow(m)

    # The bedroll runs across the bunk. Retain a full overhang at the aisle
    # edge and a tucked, curved fold at the pillow end. Compressed vertical
    # seams interrupt the ridges. A second layer forms the turned-over cuff.
    u,v = np.meshgrid(np.linspace(-1,1,55),np.linspace(-1,1,37),indexing="ij")
    x = 2.334 + .537*u + .046*np.sin(2.1*v+1.)*(.51+.5*u) + .012*np.sin(6*v+u)
    y = -1.552 + .407*v + .002*np.sin(9.*u) + .001*np.cos(24.*u+v)
    rib = 4.*math.pi*(u-.035*np.cos(v*3.)+.043*v)
    puffs = .028*(.5-.5*np.cos(rib))**.39
    folds = .009*np.sin(14.*u-3.*v) + .007*np.cos(19.*v+3.*u)*u**2
    folds += .006*np.sin(21.*u+7.*v)*v**2 + .0025*np.sin(32.*u-2.*v)
    seams = sum(np.exp(-((u-q)/.031)**2) for q in (-.74,-.26,.26,.74))
    hood = .611 + folds + puffs - .035*v**24 - .023*u**12 - .016*seams
    base = .546 - .093*v**32 - .047*u**8
    top = np.stack((x,y,hood),axis=2)
    bottom = np.stack((x-.004*u,y+.001*v,base),axis=2)
    _soft(m,top,bottom,"Clay")
    seam = _perimeter(top*.73+bottom*.27)
    _cord(m,seam,.0033,"Flax",True)
    for i in (7,20,34):
        _cord(m,top[i]+Z*.0007,.0017,"Clay")
    # Two border stripes woven around the cuff and a dark cord at its turn.
    cuff = top[-12:] + Z*.028 + Y*v[-12:,:,None]*.0015
    border = np.linspace(-1,1,len(cuff))[:,None]
    cuff[:,:,2] += .014*(1.-border**4)
    _soft(m,cuff,cuff-Z*.048,"Oilskin")
    for idx,height in ((2,.006),(4,.002)):
        _cord(m,cuff[idx]+Z*.0009,height,"Flax",segments=6)
    _cord(m,cuff[0]-Z*.012,.004,"Web")


def _jacket(m):
    """The watch jacket is rolled at the waist with one sleeve folded over."""
    origin = np.array((2.214,-1.558,.646))
    a = .065
    r = -X*math.cos(a) - Y*math.sin(a)
    f = X*math.sin(a) - Y*math.cos(a)
    pt = lambda x,y,z: origin + x*r + y*f + z*Z
    u,v = np.meshgrid(np.linspace(-1,1,24),np.linspace(-1,1,27),indexing="ij")
    x = .195*u*(1.-.113*v**6+.043*np.sin(4.*v))
    y = .232*v*(1.-.118*u**8) + .007*np.sin(5*u+.5*v)
    wrinkles = .004*np.sin(15.*u-5*v) + .006*np.sin(13.*v+4.*u)*u**4
    z = .062 + .038*(1.-u**6)*(1.-v**6) + wrinkles
    top = origin + x[:,:,None]*r + y[:,:,None]*f + z[:,:,None]*Z
    bottom = top - (z+.036-.019*u**8-.017*v**4)[:,:,None]*Z
    _soft(m,top,bottom,"Oilskin")
    # Split ribbed collar. Each lapel has an outer canvas band and a flash
    # of high-visibility lining inside the neck. No flat head-on cap.
    arch = np.linspace(-1.14,math.pi+1.14,29)
    band = []
    for t,rad in ((0.,.088),(.72,.085),(1.,.082),(1.06,.075),(.79,.067),(.0,.064)):
        band.append([pt(rad*math.cos(a),.159 + rad*.724*math.sin(a),
                        .076 + t*(.072+.02*math.sin(a))) for a in arch])
    band = np.array(band)
    for i,paint in enumerate(("Web","Clay","Flax","Web","Web")):
        _grid(m,band[i:i+2],paint,False)
    for idx in (0,-1):
        m.face(band[:,idx],"Web")
    _cord(m,band[2],.002,"Flax")
    # Exposed zip track with a folded satin placket and a looped pull.
    zip_line = top[11,1:21] + .006*Z
    _cord(m,zip_line,.006,"Web",segments=8)
    _cord(m,zip_line+.005*Z,.0019,"Bronze")
    for i in (3,8,13,17):
        p = zip_line[i] - r*.021
        m.pipe(p-Z*.003,p+Z*.006,.006,"Bronze",10)
    tab = ring(zip_line[-1]+Z*.008-f*.016,r,f,.017,.039,.007)
    _cord(m,tab,.0029,"Bronze",True,6)
    # Chest ID pocket and the embroidered maker's wings.
    pocket = pt(.088,.072,.108)
    m.plate(ring(pocket,r,f,.114,.096,.013),Z,.026,"Web",.004)
    m.plate(ring(pocket+.001*Z,r,f,.104,.086,.01),Z,.006,"Oilskin",.003)
    m.plate(ring(pocket+.006*Z+.022*f,r,f,.11,.032,.006),Z,.009,"Canvas",.003)
    mark(m,"W 07",pocket+.007*Z+.022*f,r,f,.019,"Seal",.158)
    crest(m,pocket+.004*Z-.015*f,r,f,.063,"Flax","Clay")
    for s in (-1.,1.):
        m.plate(ring(pt(.131*s,.157,.096),r,f,.063,.041,.011),Z,.026,"Web",.004)
        m.pipe(pt(.117*s,.161,.096),pt(.117*s,.161,.101),.008,"Bronze")
    # Curved cuffs with real seams at elbows and a captive strap.
    for sign in (-1.,1.):
        if sign < 0.:
            pairs = [(-.134,.15,.044,.069),(-.21,.119,.031,.078),
                     (-.235,.018,.023,.078),(-.216,-.032,.064,.067),
                     (-.162,-.043,.115,.067),(-.088,.004,.131,.06),(-.035,.059,.135,.051)]
        else:
            pairs = [(.146,.148,.039,.068),(.218,.12,.024,.074),
                     (.242,.014,.018,.077),(.234,-.114,.022,.071),
                     (.198,-.166,.081,.068),(.142,-.166,.109,.061),(.064,-.136,.124,.054),
                     (-.073,-.137,.119,.053)]
        raw = np.asarray(pairs)
        offset = np.linspace(0.,len(raw)-1,3*(len(raw)-1)+1)
        # Cardinal spline. Repeated endpoints keep the knitted cuff flat.
        expanded = np.vstack((raw[:1],raw,raw[-1:]))
        sections = []
        for h in offset:
            k = min(len(raw)-2,int(h))
            t = h-k
            b,c,d,e = expanded[k:k+4]
            sections.append(.5*(2*c+(d-b)*t+(2*b-5*c+4*d-e)*t*t+(3*c-3*d+e-b)*t*t*t))
        span = np.array(sections)
        normal = np.gradient(span,axis=0)
        rings = []
        for j,(x,y,z,rad) in enumerate(span):
            axis = norm(r*normal[j,0]+f*normal[j,1])
            side = np.cross(Z,axis)
            if j >= len(span)-3:
                rad *= .88
            arc = np.arange(18)*math.tau/18.
            ripples = 1.+.076*np.cos(1.93*j+3.*arc)+.025*np.sin(7.*arc+.82*j)
            rings.append(pt(x,y,z) + rad * (np.outer(np.cos(arc)*ripples,side)
                                           + np.outer(.77*np.sin(arc)*ripples,Z)))
        rings = np.array(rings)
        loop = np.concatenate((rings,rings[:,:1]),axis=1)
        for i in range(len(rings)-1):
            fabric = "Web" if i >= len(rings)-4 else "Clay" if i in (4,5) else "Oilskin"
            _grid(m,loop[i:i+2],fabric,False)
        # Ribbed inner knit and unlit recessed cuff. Use the true last
        # tangent, including on the diagonally tucked sleeve.
        centre = rings[-1].mean(axis=0)
        cuff = np.array([loop[-1],centre+(loop[-1]-centre)*.71 + axis*.003,
                         centre+(loop[-1]-centre)*.63 - axis*.018])
        _grid(m,cuff,"Web",False)
        m.face(cuff[-1,:-1],"Seal",axis)
        for s in (1,2):
            _cord(m,rings[-s],.0019,"Web",True)
        m.face(rings[0],"Oilskin",rings[0].mean(axis=0)-rings[1].mean(axis=0))
        for i in (4,6,-4):
            _cord(m,rings[i],.0024,"Flax",True)
        _cord(m,rings[:,6],.0019,"Canvas")
        _cord(m,rings[:,7],.0017,"Web")
        # A quick-release band fitted to the actual arm section.
        belt = (loop[5]*.62+loop[4]*.38,loop[5]*.62+loop[6]*.38)
        belt = np.array([l+(l-l.mean(axis=0))*.077 for l in belt])
        _grid(m,belt,"Web",False)
        latch = belt[:,4:6].mean(axis=(0,1))
        _cord(m,ring(latch+Z*.005,r,f,.037,.032,.006),.0033,"Bronze",True)



def _postcard(m):
    """Hand-painted Arden skyline clipped to a return grille."""
    angle = .091
    u, v = -X*math.cos(angle)+Z*math.sin(angle), X*math.sin(angle)+Z*math.cos(angle)
    p = np.array((2.194,-1.647,1.075))
    m.plate(ring(p,u,v,.293,.182,.005),Y,.005,"Ceramic",.001)
    q = p + .013*v + .001*Y
    m.face(ring(q,u,v,.267,.128),"Wave",Y)
    m.face(disc(q-.054*u+.016*v+.0006*Y,Y,.038,22),"Copper",Y)
    levels = ((.015,.012,.026,.021,.024,.005,.028,.052,.039,.025,.017,.03,.025),
              (-.017,-.009,.012,.015,.027,.014,.009,-.008,.002,.014,.004,.021,.01),
              (-.028,-.018,-.009,-.014,-.025,-.028,-.018,-.009,.007,-.01,-.023,-.008,.012))
    for i,(line,tint) in enumerate(zip(levels,("Ceramic","Slate","Keel"))):
        at = q+Y*(.0012+.00046*i)
        points = np.linspace(-.133,.133,len(line))
        for k in range(len(line)-1):
            l,r = at+u*points[k],at+u*points[k+1]
            m.face((l+v*line[k],r+v*line[k+1],r-v*.064,l-v*.064),tint,Y)
    for j,(x,h) in enumerate(((.073,.032),(.083,.041),(.102,.053),(.113,.039),(.123,.033))):
        c = q+x*u+Y*.003-v*.042
        m.face(ring(c+v*h*.5,u,v,.007,h),"Seal",Y)
        m.face(ring(c+v*(h-.003)+Y*.0004,u,v,.004,.004),"Lamp",Y)
    mark(m,"ARDEN",p-.066*v-.077*u+Y*.001,u,v,.018,"Keel",.149)
    for i in range(5):
        centre = p-.065*v + (.037+.015*i)*u+Y*.001
        m.face(ring(centre,u,v,.007,.012),"Copper" if i == 4 else "Slate",Y)
    # Travel ticket partially tucked into the rim. The two round catches
    # stand proud of the pin board, with a physical boss behind each.
    q = np.array((2.396,-1.657,1.099))
    a = -.183
    u,v = -X*math.cos(a)+Z*math.sin(a), X*math.sin(a)+Z*math.cos(a)
    m.plate(ring(q,u,v,.095,.159,.005),Y,.004,"Flax",.001)
    m.face(ring(q+Y*.001+v*.038,u,v,.093,.045),"Copper",Y)
    mark(m,"07",q+Y*.002+v*.038,u,v,.028,"Seal",.137)
    mark(m,"HOLD",q+Y*.002-v*.004,u,v,.015,"Keel",.128)
    for i in range(12):
        c = q + u*(i-5.5)*.0062 - v*.044 + Y*.001
        m.face(ring(c,u,v,.0018*(1+i%3),.028),"Seal",Y)
    for x,z in ((2.31,1.156),(2.404,1.151),(2.074,1.121)):
        c = np.array((x,-1.645,z))
        m.pipe(c-Y*.076,c-Y*.009,.008,"Bronze",10)
        m.pipe(c-Y*.012,c+Y*.005,.012,"Steel" if x<2.32 else "Wave",12)


def _keepsakes(m):
    panel = cabin._panel
    # Half-height fabric pads line the bulkhead. A thin brass strip catches
    # light above them. Leave both the book shelf and the pillow clear.
    for i in range(5):
        a = np.array((1.994+.298*i,-1.738,.902))
        shell = ((-.006,.293,.145),(.017,.292,.143),(.038,.26,.128))
        m.loft([ring(a+Y*s,-X,Z,w,h,.019) for s,w,h in shell],"Web")
        frame = ring(a+Y*.04,-X,Z,.225,.104,.029)
        _cord(m,frame,.0027,"Canvas",True)
        for side in (-1.,1.):
            m.keeper(a+Y*.04+X*(side*.063),Y,.006,"Bronze")
    panel(m,(2.595,-1.71,.991),1.49,.022,.068,"Bronze",.004,.001,-X)
    _postcard(m)
    # Two travel charts rolled and secured to the high shelf.
    p = np.array((1.754,-1.566,1.254))
    for j in range(2):
        at = p + Y*((j-.5)*.15)
        m.pipe(at-X*.103,at+X*.109,.05,"Canvas" if not j else "Oilskin",20)
        for a in (-.087,.072):
            m.pipe(at+X*a,at+X*(a+.017),.055,"Web",18)
            m.box(at+X*(a+.009)-Z*.041,(.028,.118,.034),"Seal",.007,.002)
        for k in range(4):
            c = at+X*(.105+k*.0018)
            m.pipe(c,c+.004*X,.042-k*.009,("Flax","Keel","Flax","Bronze")[k],18)
    # Decanter clamp, cap ribs and a small steel loop. Original hull flask
    # is dimensioned at 98 mm diameter, flaring to 102 mm at the grip.
    at = np.array((3.24,-1.527,1.047))
    for z in (-.044,.066):
        m.pipe(at+Z*z,at+Z*(z+.008),.052,"Bronze",18)
    for i in range(12):
        angle=math.tau*i/12.
        c = at+(X*math.cos(angle)+Y*math.sin(angle))*.038
        m.pipe(c+Z*.137,c+Z*.147,.0023,"Steel",6)
    loop = [at-Y*.018-X*(.035+.039*math.sin(t))+Z*(.046+.053*math.cos(t))
            for t in np.linspace(0.,math.pi,12)]
    _cord(m,loop,.005,"Bronze",segments=7)
    # Lamp guard and portrait watch light underneath the overhead housing.
    a = np.array((3.147,-1.506,1.49))
    for x in (-.192,-.14,-.087,-.034,.021,.054):
        m.pipe(a+X*x,a+X*(x+.006),.046,"Bronze",18)
    panel(m,(2.413,-1.552,1.529),.732,.061,.173,"Keel",.012,.003,-X)
    m.box((2.413,-1.603,1.495),(.665,.061,.016),"Steel",.006,.003)
    m.box((2.413,-1.603,1.485),(.591,.044,.006),"Drive",.005,.002)
    for x in (2.12,2.707):
        m.pipe((x,-1.577,1.529),(x,-1.768,1.529),.024,"Bronze",14)
    # Padded garnishes across the face, a separate locking channel for
    # each moving tray. Hatches, moving leaves and handles remain clear.
    for x in DRAWER_X:
        a = np.array((x,-.975,DRAWER_Z))
        panel(m,a,.846,.209,.062,"Keel",.032,.007,-X)
        panel(m,a+Y*.009,.764,.171,.016,"Seal",.025,.003,-X)
        for s in (-1.,1.):
            m.keeper(a+X*(s*.397)+Y*.001,Y,.012,"Bronze")
    p = np.array((2.55,-.961,.383))
    panel(m,p,1.935,.102,.069,"Keel",.016,.005,-X)
    for side in (-1.,1.):
        a = p + X*(.556*side)
        panel(m,a+Y*.004,.686,.058,.021,"Slate",.011,.004,-X)
        panel(m,a+Y*.007,.618,.012,.009,"Lamp",.004,.002,-X)
        for s in (-1.,1.):
            m.keeper(a+Y*.003+X*(.322*s),Y,.007)
    p += .012*Y
    panel(m,p,.319,.069,.018,"Seal",.01,.003,-X)
    mark(m,"STOWAGE",p+.002*Y,-X,Z,.032,"Ceramic",.145)
    # Protect the exposed handwheel with an annular chrome shroud. It sits
    # proud of the original frame, centred on the existing valve shaft.
    c = np.array((2.59,-.981,1.91))
    m.sleeve([disc(c+Y*a,Y,.133,30) for a in (-.061,.014)],
             [disc(c+Y*a,Y,.117,30) for a in (-.061,.014)],"Keel","Steel")
    for i in range(5):
        t = 2.*math.pi*i/5.
        m.keeper(c+Y*.015+.125*(X*math.sin(t)+Z*math.cos(t)),Y,.0056,"Bronze")
    a = np.array((2.014,-.968,2.041))
    panel(m,a,.657,.141,.049,"Keel",.018,.006,-X)
    panel(m,a+Y*.005,.505,.099,.011,"Seal",.016,.003,-X)
    for i in range(15):
        panel(m,a+Y*.008+X*((i-7)*.031),.018,.077,.01,"Slate",.005,.002,-X)
    for s in (-1.,1.):
        m.keeper(a+Y*.002+X*(s*.291),Y,.017,"Bronze")


def _berth_reader(m):
    """New face for the angled V7 berth junction display."""
    a = math.radians(32.)
    r = -X*math.cos(a)-Y*math.sin(a)
    n = np.cross(r,Z)
    p = np.array((1.9167,-.9379,1.222))+n*.049
    panel = cabin._panel
    panel(m,p,.402,.461,.05,"Keel",.031,.006,r)
    panel(m,p+n*.007,.375,.424,.012,"Slate",.024,.004,r)
    panel(m,p+n*.011,.337,.337,.008,"Seal",.012,.002,r)
    for s in (-1.,1.):
        for t in (-1.,1.):
            m.keeper(p+n*.009+r*(s*.159)+Z*(t*.188),n,.008,"Bronze")
    for i in range(8):
        c = p+n*.01+Z*.188+r*((i-3.5)*.032)
        panel(m,c,.021,.011,.009,"Cool" if i<2 else "Seal",.003,.001,r)
    mark(m,"CABIN",p+n*.011-Z*.19,r,Z,.024,"Ceramic",.136)
    # Local station coordinates in centimetres must agree with SpaceWyvernCabin.
    return p+n*.014




def _workshop(m):
    """A fitted diagnostic panel entirely behind the stowed work surface."""
    r = -X
    p = np.array((.573,-1.154,.927))
    panel = cabin._panel
    # Recessed anodised plate. Keep the outer quarter-turn catches clear
    # of the sliding hinge covers and the latch wheels on the original frame.
    panel(m,p+Y*.002,.6,.347,.012,"Keel",.027,.003,r)
    panel(m,p+Y*.006,.567,.301,.007,"Seal",.024,.002,r)
    for sign in (-1.,1.):
        anchor = p+r*(.268*sign)
        for side in (-1.,1.):
            m.keeper(anchor+Z*(side*.134)+Y*.009,Y,.007,"Bronze")
        anchor = p+X*(.349*sign)
        panel(m,anchor+Y*.003,.084,.355,.082,"Slate",.008,.003,r)
        for j in range(8):
            c = anchor+Z*((j-3.5)*.033)+Y*.007
            panel(m,c,.057,.022,.012,"Keel",.004,.001,r)
            panel(m,c+Y*.004,.043,.008,.006,"Steel" if j>1 else "Copper",.002,.001,r)
    # Analogue circuit tester with an arced dial, two leads, a selector
    # and a positive lock around the wrist bar.
    a = p + .183*r+.022*Y
    panel(m,a,.13,.214,.017,"Wave",.019,.005,r)
    panel(m,a+Y*.005,.114,.188,.009,"Seal",.012,.003,r)
    c = a+.009*Y+.042*Z
    m.pipe(c-Y*.007,c,.054,"Steel",18)
    m.pipe(c,c+Y*.002,.049,"Keel",22)
    for j in range(15):
        angle = (j-7)*.248
        d = r*math.sin(angle)+Z*math.cos(angle)
        mark_len = .011 if j%3==1 else .006
        m.beam(c+Y*.003+d*(.045-mark_len),c+Y*.003+d*.045,.003,.001,
               "Copper" if j>11 else "Ceramic",Y)
    m.beam(c+.004*Y+Z*-.009,c+.004*Y+Z*.024+r*.018,.002,.001,"Copper",Y)
    m.pipe(c+Y*.003,c+Y*.007,.006,"Bronze",10)
    c = a-.045*Z+.008*Y
    m.pipe(c,c+.008*Y,.028,"Slate",12)
    m.pipe(c,c+.011*Y,.022,"Keel",12)
    panel(m,c+.012*Y+Z*.012,.004,.018,.002,"Ceramic",.001,.0005,r)
    for s in (-1.,1.):
        mount = c+r*(s*.032)-Z*.045
        m.pipe(mount-Y*.013,mount+Y*.007,.009,"Bronze",12)
        end = p+(.055+.032*s)*r+.031*Y-Z*.086
        _cord(m,[mount,mount-Z*.016+.006*Y,mount-Z*.034-.007*r,
                 (mount+end)*.5-.04*Z,end-.027*Z+r*.012,end-.015*Z,end],
              .0036,"Copper" if s>0. else "Slate",segments=7)
        m.pipe(end,end+Z*.135,.009,"Wave" if s>0. else "Copper",10)
        m.pipe(end+Z*.132,end+.159*Z,.006,"Seal",8)
        m.pipe(end+Z*.153,end+.176*Z,.004,"Steel",8)
        m.pipe(end+Z*.069,end+Z*.075,.012,"Bronze",10)
    # Ratchet with a socket wheel and a slanted selector.
    b = p -.026*r+.025*Y
    m.pipe(b-.106*Z,b+.074*Z,.008,"Steel",10)
    m.pipe(b-.108*Z,b-.009*Z,.014,"Wave",12)
    for j in range(5):
        v = b-Z*(.024+.016*j)
        m.pipe(v,v+.004*Z,.015,"Seal",10)
    c = b+.081*Z
    m.sleeve([disc(c+Y*j,Y,.029,16) for j in (-.014,.012)],
             [disc(c+Y*j,Y,.017,16) for j in (-.014,.012)],"Steel","Keel")
    m.pipe(c-.013*Y,c+.011*Y,.014,"Bronze",6)
    m.pipe(c+.01*Y,c+.017*Y,.006,"Seal",8)
    # Two forged open wrenches with separate jaws and different lengths.
    for j in range(2):
        a = p-r*(.118+j*.092)+Y*.024
        length = .095-.021*j
        m.beam(a-Z*length,a+Z*length,.017,.009,"Steel",Y,.002)
        for s in (-1.,1.):
            c = a + Z*(length*s)
            d = s*(Z*.85+r*.526)
            side = np.cross(d,Y)
            m.pipe(c-.008*Y,c+.008*Y,.019,"Steel",13)
            for k in (-1.,1.):
                edge = c+side*k*.016
                m.beam(edge,edge+d*.029,.01,.016,"Steel",Y,.003)
        centre = a-Z*.008+Y*.011
        panel(m,centre,.064,.027,.032,"Copper" if not j else "Wave",.007,.002,r)
        for s in (-1.,1.):
            m.keeper(centre+r*(.023*s),Y,.0045)
    # The emitted geometry and the short work light share an actual filament.
    a = np.array((.573,-1.039,1.178))
    panel(m,a,.77,.049,.13,"Seal",.014,.003,r)
    panel(m,a+Y*.005,.704,.012,.007,"Bronze",.004,.001,r)
    m.box(a-.024*Z-.043*Y,(.629,.053,.009),"Lamp",.003,.001)
    for s in (-1.,1.):
        b = a + X*.36*s
        m.keeper(b+Y*.002,Y,.009,"Steel")
        m.box(b-Y*.032+Z*.023,(.047,.126,.028),"Keel",.009,.003)
        # Clipped, insulated leads run across the frame rather than
        # terminating in the empty space beside the instruments.
        c = p + X*(s*.525) + Z*.428 + Y*.06
        for j in range(2):
            offset = s*X*j*.028
            path = (b-Y*.019,b+X*.047*s-Y*.019,c-Z*.151+offset,
                    c-Z*.108+offset,c+Z*.072+offset,c+Z*.126+offset-Y*.031,
                    c+Z*.155+offset-Y*.077,c+Z*.167+offset-Y*.131)
            _cord(m,path,.012,"Bronze" if j else "Seal",segments=8)
        for z in (-.081,.043):
            at = c+Z*z+X*s*.014
            panel(m,at+Y*.02,.081,.029,.075,"Slate",.005,.002,r)
            m.keeper(at+Y*.022,Y,.007,"Steel",6)




def _passage(m):
    r = -Y
    n = -X
    panel = cabin._panel
    # Reinforced pockets on the cream service hatches flank the flight
    # doors. Leave the existing keypad, handwheel and pull bars accessible.
    for s in (-1.,1.):
        c = np.array((4.445,s*.953,1.625))
        panel(m,c,.332,.191,.052,"Keel",.029,.004,r)
        panel(m,c+n*.004,.294,.155,.024,"Slate",.019,.003,r)
        for j in range(6):
            p = c+n*.011+r*((j-2.5)*.0443)
            panel(m,p,.035,.1,.011,"Seal",.007,.002,r)
            panel(m,p+n*.004,.018,.064,.009,"Steel",.004,.002,r)
        for side in (-1.,1.):
            m.keeper(c+n*.009+Z*(side*.064),n,.007)
        a = np.array((4.445,s*.953,.798))
        panel(m,a,.328,.24,.048,"Slate",.035,.005,r)
        panel(m,a+n*.006,.273,.211,.021,"Keel",.033,.003,r)
        panel(m,a+n*.013,.232,.035,.014,"Seal",.008,.003,r)
        cabin._handle(m,a+n*.045,r,.178,.008,"Steel")
        for j in range(3):
            p = a+n*.01-Z*.058 + r*((j-1)*.037)
            panel(m,p,.028,.016,.007,"Copper" if j else "Ceramic",.003,.001,r)
        for side in (-1.,1.):
            p = a+r*(side*.144)
            m.keeper(p+n*.002,n,.01,"Bronze")
        a = np.array((4.453,s*.955,.242))
        panel(m,a,.385,.135,.068,"Keel",.019,.005,r)
        cabin._serial(m,a+n*.005,r,"F-1" if s > 0. else "F-2",1.28)
        for side in (-1.,1.):
            m.keeper(a+n*.004+r*(side*.161),n,.012,"Bronze")
        # Two-piece kick plate and a high-visibility grip guide above
        # the sill. Both rails stay clear of the central walking lane.
        a = np.array((4.438,s*.929,.113))
        panel(m,a,.477,.099,.099,"Slate",.019,.004,r)
        for i in range(7):
            p = a+n*.005+r*((i-3)*.06)
            panel(m,p,.039,.027,.012,"Seal",.006,.002,r)
        p = np.array((4.425,s*.711,1.879))
        knee = p - Z*.152 + Y*(s*.023)
        tip = p + Z*.197 - Y*(s*.156)
        for v in (knee,tip):
            m.pipe(v-X*.014,v+X*.079,.034,"Steel",12)
            m.keeper(v-X*.014,-X,.021,"Bronze")
        # The corner guard curves continuously with the angled upper jamb.
        _cord(m,[knee,knee-X*.027,knee-X*.046+Z*.024,p-X*.046,tip-X*.046+Y*(s*.023)-Z*.025,
                 tip-X*.039,tip-X*.017,tip],.019,"Seal",segments=10)
        m.beam(p-X*.047,p-X*.047+Z*.152-Y*(s*.117),.04,.041,"Bronze",X,.012)
        m.beam(p-X*.07+Z*.022-Y*(s*.016),p-X*.07+Z*.134-Y*(s*.103),.011,.011,"Lamp",X,.002)
        # Dual, colour-keyed leads meet the high power contacts.
        for j in range(2):
            a = np.array((4.429,s*(.622+j*.058),2.226))
            b = np.array((4.444,s*(.983+j*.054),1.884))
            _cord(m,[a+X*.093,a+X*.02,a-X*.012+Z*.021,a-X*.019+Z*.027+Y*s*.035,
                     b-X*.046+Z*.144,b-X*.042+Z*.04,b-X*.014,b+X*.056],
                  .021,"Seal" if not j else "Bronze",segments=9)
            for c in (a,b):
                m.pipe(c,c+X*.056,.026,"Keel",12)
                m.pipe(c+X*.006,c+X*.019,.028,"Copper" if not j else "Steel",12)
    # Soft-shod treads are only 6 mm proud of the walk surface. Preserve the
    # existing quick-lift section, and the companion route to the left of it.
    for i,centre in enumerate((.1,1.4,2.7,4.)):
        for s in (-1.,1.):
            for side in (-1.,1.):
                c = np.array((centre+side*.401,s*.444,.0025))
                m.box(c,(.319,.797,.007),"Keel",.032,.002)
                m.box(c+Z*.003,(.28,.714,.003),"Seal",.026,.001)
                for k in range(4):
                    a = c+X*((k-1.5)*.061)+Z*.0053
                    m.face(ring(a,X,Y,.009,.647,.004),"Slate",Z)
                for k in (-1.,1.):
                    m.keeper(c+Z*.004+X*(k*.128)+Y*(s*.369),Z,.008,"Steel")
            c = np.array((centre,s*.648,.0042))
            m.box(c,(.441,.401,.006),"Keel",.034,.002)
            m.box(c+Z*.003,(.4,.358,.004),"Slate",.028,.001)
            for j in range(5):
                p = c+X*((j-2)*.067)+Z*.0059
                m.face(ring(p,X,Y,.038,.258,.019),"Keel",Z)
            if (i+s)%2:
                for sign in (-1.,1.):
                    a = c+Y*(sign*.119)+Z*.0065
                    m.face((a-X*.062,a+X*.013,c+X*.097+Z*.0065,c+X*.022+Z*.0065),"Copper",Z)



def drawer(kit):
    """Under-seat pull-out service locker. Local origin is the closed latch plane."""
    m = Mesh()
    p = np.zeros(3)
    r,n = -X,Y
    panel = cabin._panel
    panel(m,p,.737,.147,.026,"Keel",.014,.003,r)
    panel(m,p+.005*n,.688,.126,.008,"Seal",.014,.002,r)
    panel(m,p+.008*n,.664,.109,.008,"Slate",.011,.002,r)
    cabin._handle(m,p+n*.049+X*.146,r,.216,.015)
    mark(m,"KIT" if kit else "STORES",p+n*.009+X*-.132,r,Z,.032,"Ceramic",.144)
    for s in (-1.,1.):
        m.keeper(p+X*(s*.348),Y,.008,"Steel")
        panel(m,p+X*(s*.28)+n*.012,.045,.07,.012,"Keel",.006,.002,r)
        for j in range(3):
            panel(m,p+X*(s*.28)+n*.014+Z*((j-1)*.017),.024,.007,.006,
                  "Copper" if j<2 else "Steel",.003,.001,r)
    # Rolled edge, corner stops, slide rail and a black moulded insert.
    m.box((0.,-.133,-.055),(.697,.226,.022),"Keel",.01,.003)
    m.box((0.,-.134,-.036),(.671,.198,.025),"Seal",.006,.003)
    for s in (-1.,1.):
        m.box((s*.343,-.131,-.004),(.016,.214,.107),"Steel",.004,.002)
        m.box((s*.346,-.176,-.01),(.023,.253,.042),"Seal",.004,.002)
        m.box((s*.343,-.127,.048),(.019,.196,.011),"Bronze",.003,.001)
    m.box((0.,-.242,-.004),(.694,.014,.106),"Slate",.006,.002)
    if kit:
        # Ferrules, socket tubes and a repair pouch.
        for i in range(7):
            a = np.array((-.28+.055*i,-.112,.012))
            m.pipe(a+Y*.07,a-Y*.086,.018,"Steel",12)
            m.pipe(a+Y*.041,a-Y*.061,.023,"Wave" if i>1 else "Copper",12)
            for c in (-.039,.017):
                m.pipe(a+Y*c,a+Y*(c+.012),.024,"Seal",12)
        m.box((.198,-.128,.009),(.239,.17,.074),"Bronze",.022,.008)
        m.box((.197,-.137,.046),(.194,.09,.009),"Seal",.013,.002)
        mark(m,"SERVICE",(.197,-.137,.052),-X,-Y,.024,"Ceramic",.14)
    else:
        # Three belted ration satchels with woven tags.
        for i in range(3):
            p = np.array((.214*(i-1),-.132,.003))
            m.box(p,(.197,.174,.082),"Wave" if i else "Slate",.021,.008)
            m.box(p+Z*.043,(.112,.093,.011),"Ceramic",.011,.003)
            mark(m,"01" if not i else f"0{i+1}",p+Z*.05,-X,-Y,.037,"Keel",.132)
            for s in (-1.,1.):
                m.box(p+X*s*.073+Z*.035,(.021,.178,.029),"Seal",.005,.002)
                m.box(p+X*s*.073+Z*.049+Y*.036,(.031,.042,.008),"Bronze",.005,.002)
    return m


def hab():
    m = Mesh()
    cabin._relay_doors(m,hab_reader=True)
    for kit in (cabin._rack,cabin._terminal,cabin._services):
        kit(m)
    cabin._workstation(m,tools=False)
    cabin._berth(m,fitted_linen=True)
    _workshop(m)
    _linen(m)
    _jacket(m)
    _keepsakes(m)
    _berth_reader(m)
    _passage(m)
    return m


def build(output=OUTPUT):
    report = {"palette": HAB_PALETTE, "meshes": {}, "drawer_x": DRAWER_X, "drawer_z": DRAWER_Z,
              "drawer_face": DRAWER_FACE, "drawer_stroke": DRAWER_STROKE}
    for name,mesh in (("hab",hab()),("kit_drawer",drawer(True)),("stores_drawer",drawer(False))):
        # Keep the actuator lights on their live channels. Retire the exterior
        # armour texture on furniture instead of stamping rivets through cloth.
        mesh.groups["Seal"].extend(mesh.groups.pop("Carbon",()))
        for slot in PAINT:
            if slot in mesh.groups:
                mesh.groups["Hab"+slot] = mesh.groups.pop(slot)
        doc = Glb()
        part = "wyvern_" + name
        stats = mesh.add_to(doc,part,HAB_PALETTE,smooth=TEXTILES)
        filename = part+".glb"
        doc.write(output/filename)
        stats.update(filename=filename,triangles=doc.triangles(),slots=len(doc.slots))
        report["meshes"][name] = stats
        print(f"{filename}  {stats['triangles']:,} triangles  {len(doc.slots)} slots")
    (output/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    build(parser.parse_args().output)

