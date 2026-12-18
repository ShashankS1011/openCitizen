"""Ceramic arch liners on the existing shanty shell.

The original lamp, square service button, pegs and tapered adobe remain.
The visible arch opening is untouched. Dimensions were measured on the
published four-metre wall bay in the building entrance frame.
"""
from __future__ import annotations

from math import pi,sin,cos
from random import Random

from .craft import piece,order,plate,rivet,crest,rosary,prism,WOOD,CHAR

STYLES=("cistern","saffron","hearth","foundry","claret","spice")


def course(p,t0,t1,inside,outside,front,back,mat):
    def point(t,offset):
        return (1.075+offset)*cos(t),2.101+(.633+offset)*sin(t)
    prism(p,[point(t0,inside),point(t1,inside),point(t1,outside),point(t0,outside)],
          .5*(back+front),front-back,mat)


def weather(p,x,s,rnd,f,style):
    """Exposed mortar on a kick block and nicks along the upper moulding."""
    tone=p.stone if style in ("hearth","cistern","spice") else p.hull
    k=p.moved(x,.0,.394)
    # First courses turn pale near the paving. Keep the edge of every
    # chipped face joined to the older material, with a darker scar inside.
    offset=.031
    for j in range(8):
        u=(j-4)*.0295
        v=u+.0295
        t=min(.134,max(.006,offset+rnd.uniform(-.032,.051)))
        prism(k,[(u,.0),(v,.0),(v,t),(u,offset)],.0009,.0036,
              tone if rnd.uniform(.0,1.)>.27 else f.main)
        if j%2:
            px=u+.017
            plate(k,px,.5*offset,.021,.164*offset,.0034,f.edge,.004)
        offset=t
    sign=rnd.choice((-1.,1.))
    for i in range(7):
        y=rnd.uniform(.093,.277)
        w=rnd.uniform(.004,.026)
        px=sign*.117
        d=-sign*w
        # Small, uneven losses at the passing edge. The outer profile,
        # jamb width and service button remain in their original position.
        prism(k,[(px,y-.019),(px+d,y-.009),(px+d*.6,y+.021),(px,y+.027)],
              .001+i*.00037,.009,tone)
        if i==4: sign=-sign
    r=p.moved(x-.074*s,.235,.395)
    for i in range(5):
        a=rnd.uniform(.016,.093)*s
        b=rnd.uniform(-.045,.091)
        r.moved(a,b,.0004*i,yaw=rnd.uniform(-17.,8.)).box(.0,.0,.0,
            rnd.uniform(.006,.024),.004,.004,p.hull if i%2 else f.key)
    for y,depth in ((.374,.413),(2.014,.415)):
        q=p.moved(x,y,depth)
        for j in range(4):
            a=rnd.uniform(-.094,.094)
            b=rnd.uniform(.005,.018)
            prism(q,[(a-b,.009),(a,-.012),(a+b,.014)],.001,.0045,tone)


def carved(p,s,f,rnd,style):
    """A battered plinth beds into the sloping existing jamb."""
    x=s*1.171
    # A recessed return beds both feet into worn street grades. Nothing
    # bridges the original threshold or changes its navigation surface.
    p.box(x,-.174,.336,.226,.402,.101,f.main)
    p.box(x,1.091,.331,.225,2.049,.104,f.main)
    for y,w,h,t in ((.173,.243,.357,.394),(.375,.246,.047,.413),
                    (2.015,.241,.072,.415),(2.079,.303,.061,.403)):
        p.box(x,y,(t+.29)*.5,w,h,t-.29,f.edge)
    weather(p,x,s,rnd,f,style)
    for d in (-1,1):
        p.box(x+.091*d,1.195,.389,.015,1.585,.023,f.accent)
    if style in ("cistern","claret"):
        for j in range(10):
            y=.482+j*.159
            p.box(x,y,.381,.157,.153,.033,f.slip)
            plate(p,x,y,.147,.14,.4,f.edge)
            plate(p,x,y,.064,.081,.411,f.accent if j%3 else f.main)
    elif style=="foundry":
        for y in (.494,1.119,1.742):
            p.box(x,y,.394,.124,.091,.034,f.slip)
            rivet(p,x,y,.412,.027,f.edge)
        for j in range(7):
            p.box(x,.623+j*.06,.391,.106,.029,.031,f.key if j<3 else f.slip)
    else:
        p.box(x,1.142,.391,.127,1.351,.024,f.edge)
        count=8 if style=="hearth" else 11
        rosary(p.moved(x,1.136,yaw=90.),1.346,count,.408,f.edge,f.slip,f.accent)
        for y in (.422,1.893):
            rivet(p,x,y,.417,.048,f.key)


def portal(m,style):
    f=order(m,style)
    rnd=Random(17+STYLES.index(style))
    p=m.elevation()
    for sign in (-1.,1.):
        carved(p,sign,f,rnd,style)
    # Vary the courses slightly, retaining a continuous mortar core.
    count=29 if style in ("cistern","hearth","claret") else 21
    for j in range(count):
        a,b=pi*j/count,pi*(j+1)/count
        t=(a+b)*.5
        key=j==count//2
        extent=.212+.019*sin(t)+rnd.uniform(-.007,.007)
        if key: extent+=.02
        course(p,a,b,-.045,extent,.264,.147,CHAR)
        course(p,a,b,-.023,.014,.304,.223,f.accent)
        course(p,a,b,extent-.012,extent+.027,.293,.204,f.edge)
        if j!=count//2:
            body=f.main if j%2 else f.edge
        else:
            body=f.key
        course(p,a+.005,b-.005,.024,extent-.02,.297+rnd.uniform(-.004,.007),.241,body)
        x,z=1.182*cos(t),2.101+.74*sin(t)
        if key or abs(1.19*cos(t))<.194: continue
        q=p.moved(x,z,.305,90.+t*180./pi)
        if style=="foundry":
            q.box(.0,.0,.0,.081,.066,.026,f.slip if j%4 else f.key)
            rivet(q,.0,.0,.027,.018,f.edge)
        elif style in ("cistern","claret","hearth"):
            plate(q,.0,.0,.079,.14,.008,f.slip)
            plate(q,.0,.0,.043,.078,.017,f.key if j%4 else f.accent)
        else:
            q.box(.0,.0,.0,.025,.139,.023,f.slip)
    # Crown moulding is recessed on the street side to clear the
    # existing bell-shaped lantern. Brackets fill the two haunches.
    for s in (-1.,1.):
        x=s*1.17
        p.box(x,2.109,.328,.279,.133,.142,f.accent)
        for dx in (-.081,.0,.081):
            rivet(p,x+dx,2.106,.409,.028,f.main)
        if style in ("cistern","hearth","claret"):
            p.drum(s*1.34,2.649,.207,.179,.179,.107,f.accent,16)
            crest(p,s*1.34,2.649,.264,.152,f.edge,f.slip,f.main)
    # The return inside sits on the opposite, thinner adobe face.
    q=m.moved(yaw=180.).elevation()
    for s in (-1.,1.):
        q.box(s*1.176,1.085,.223,.192,2.029,.158,f.main)
        q.box(s*1.176,1.143,.303,.126,1.879,.022,f.edge)
        for y in (.436,1.062,1.719,2.025):
            q.box(s*1.176,y,.301,.204,.044,.064,f.accent)
    for j in range(25):
        a,b=pi*j/25.,pi*(j+1)/25.
        course(q,a,b,.011,.197,.282,.142,f.main)
        course(q,a,b,.016,.056,.309,.217,f.edge)
        if j%2:
            course(q,a+.016,b-.016,.069,.158,.292,.232,f.slip)


def pieces():
    from functools import partial
    for style in STYLES:
        yield style,partial(portal,style=style)
