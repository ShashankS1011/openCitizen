"""Suspended fittings carried on the two real bearing points of a lane."""
from __future__ import annotations

from math import ceil, cosh, pi, sin, cos

from ..nightlane.metal import BULB, COOL, MINT, PETAL
from ..urban_blocks.fabrication import at


HEIGHT = 4.9


def anchor(m, socket, industrial):
    p = at(m,socket.frame)
    y = 0.
    alloy = m.steel if industrial else m.brass
    if socket.wall:
        p.box(0.,.034,socket.base,.601,.238,.483,m.graphite,cut=.061)
        p.box(0.,-.081,socket.base,.434,.081,.404,alloy,cut=.036)
        for sign in (-1,1):
            p.box(sign*.214,-.101,socket.base,.055,.106,.292,m.steel)
        p.box(0.,-.138,4.76,.24,.053,.045,m.honey)
        p.beam((0.,-.096,4.58),(0.,-.279,4.93),.086,m.graphite,n=6)
        p.beam((0.,-.076,4.91),(0.,-.294,4.91),.119,alloy,n=8)
        y = -.235
    else:
        h = HEIGHT - socket.base
        p.drum(0.,0.,socket.base+.5*h,.058,.058,h+.12,m.graphite,10)
        p.drum(0.,0.,socket.base+.024,.115,.115,.16,alloy,10)
        for j in range(3):
            p.drum(0.,0.,socket.base+.146+j*.062,.073,.073,.025,alloy,10)
        p.drum(0.,0.,HEIGHT-.227,.077,.077,.191,alloy,10)
    p.drum(0.,y,HEIGHT,.114,.114,.242,m.tire,10)
    for j in range(4):
        p.drum(0.,y,HEIGHT+.069*j-.1,.14,.14,.034,alloy if j in (0,3) else m.enamel,10)


def feed(s):
    """The line joins the projecting eyes of the wall anchors."""
    def eye(p):
        return p.frame.xy(0.,-.235) if p.wall else p.xy
    x, y = eye(s.a)
    u, v = eye(s.b)
    length = ((x-u)**2+(y-v)**2)**.5
    t = min(.86, .21 + length * (.029 + .014*s.seed))
    # Solve a*(cosh(length/(2*a))-1) = t for equal-height supports.
    lo, hi = length/8., length*length/t
    for _ in range(26):
        a = (lo+hi)*.5
        if a*(cosh(length/(2*a))-1.) < t:
            hi = a
        else:
            lo = a

    def point(r):
        sag = a*(cosh(length*(r-.5)/a)-cosh(length/(2*a)))
        return x+(u-x)*r, y+(v-y)*r, HEIGHT+sag
    return length, point


def flood(q):
    """Shielded task light with two independent tubes and a skid."""
    q.box(0.,0.,-.067,.966,.273,.159,q.slate,cut=.05)
    for side in (-1.,1.):
        q.box(0.,side*.139,-.094,.87,.043,.086,q.orange)
        q.box(0.,side*.066,-.149,.755,.084,.063,q.white)
    for j in range(7):
        x = (j-3)*.147
        q.beam((x,-.15,-.132),(x,-.105,-.201),.019,q.steel)
        q.beam((x,.15,-.132),(x,.105,-.201),.019,q.steel)
        q.beam((x,-.105,-.201),(x,.105,-.201),.019,q.steel)
    q.fixture('task',(0.,0.,-.215),(0.,0.,-1.),(.733,.164),3270,6.2,COOL)


def shade(q, lamp, silk, real):
    if silk:
        q.lathe([(-.513,.129),(-.443,.196),(-.199,.196),(-.098,.132)],lamp,14)
        for k in range(5):
            q.ring(0.,0.,-.211-k*.049,.2,.2,.009,.011,q.wine,14)
        for j in range(6):
            a = j*pi/3.
            q.beam((.198*cos(a),.198*sin(a),-.438),
                   (.198*cos(a),.198*sin(a),-.197),.014,q.brass,n=5)
        q.drum(0.,0.,-.507,.139,.139,.059,q.graphite,12)
        q.drum(0.,0.,-.565,.051,.051,.089,q.honey,8)
        q.drum(0.,0.,-.604,.061,.061,.028,q.brass,10)
    else:
        q.lathe([(-.362,.1),(-.306,.201),(-.252,.204),(-.102,.083)],lamp,16)
        q.ring(0.,0.,-.286,.245,.245,.051,.033,q.brass,20)
        q.ring(0.,0.,-.116,.129,.129,.035,.028,q.enamel,14)
        q.drum(0.,0.,-.365,.087,.087,.047,q.brass,10)
    q.drum(0.,0.,-.104,.124,.124,.044,q.brass,12)
    q.drum(0.,0.,-.054,.044,.044,.106,q.graphite,8)
    if real:
        tint = PETAL if lamp == q.rose else MINT if lamp == q.jade else BULB
        q.fixture('shade',(0.,0.,-.64 if silk else -.412),(0.,0.,-1.),(.299,.27),1820,5.6,tint)


def hang(m, span):
    dock = span.style == 'dock'
    anchor(m,span.a,dock)
    anchor(m,span.b,dock)
    length, point = feed(span)
    sections = max(12,ceil(length/.86))
    cable = [point(i/sections) for i in range(sections+1)]
    m.cable(cable,.061 if dock else .035,m.graphite,7)
    # The small insulated feed sags independently between saddles.
    knots = max(3,ceil(length/2.73))
    run = []
    for i in range(knots*5+1):
        r = i/(knots*5)
        x,y,z = point(r)
        if i%5==0:
            m.drum(x,y,z,.061,.061,.13,m.orange if dock else m.brass,8)
        run.append((x,y,z-.038-(.096+.094*span.seed)*abs(sin(i*pi/5.))))
    if dock or span.seed < .63:
        m.cable(run,.038 if dock else .018,m.tire,6)
    if dock:
        for i in range(knots):
            x,y,z = point((i+.5)/knots)
            m.drum(x,y,z,.07,.07,.098,m.orange if i%2 else m.honey,8)
        x,y,z = point(.5)
        q=m.moved(x,y,z-.30,span.axis.angle)
        for sign in (-1.,1.):
            top = point(.5 + sign*.325/length)
            # Take the load on the actual sagging line, including when a
            # wall eye pulls its end off the original span axis.
            c,u = span.axis.rotation
            m.beam(top,(x+sign*.402*c,y+sign*.402*u,z-.324),.054,m.steel,n=6)
            m.drum(*top,.07,.07,.102,m.graphite,8)
        flood(q)
    else:
        silk = span.style == 'night'
        pairs = max(0,min(4,int((length-2.)/(3.32 if silk else 5.38))))
        # Pull the hanging fixtures away from the anchor's own awning.
        spread = min(.38, max(.0, .5-2.36/length))
        for j in range(-pairs,pairs+1):
            x,y,z = point(.5+spread*j/max(1,pairs))
            drop = .091 + .081*(.5+.5*cos(j*2.74+span.seed*5.))
            m.drum(x,y,z-drop*.5,.019,.019,drop+.027,m.steel,6)
            q = m.moved(x,y,z-drop,span.axis.angle)
            tint = m.rose if span.seed>.38 else m.jade
            shade(q, tint if silk and j%2==0 else m.honey, silk, j==0)


def light(m, runs):
    for run in runs:
        hang(m,run)
