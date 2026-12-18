"""Bent steel, fired glaze, joinery, paper shades and hand-painted signs."""
from __future__ import annotations

import math


def canopy(p,x0,y0,z0,x1,y1,z1,width,material,thick=.093,solid=False):
    """A strip along a slope, with optional collision on both faces."""
    a,b,c,d=[(x0-width*.5,y0,z0),(x0+width*.5,y0,z0),(x1+width*.5,y1,z1),(x1-width*.5,y1,z1)]
    p.face([a,b,c,d],material,solid)
    base=[(x,y,z-thick)for x,y,z in(a,b,c,d)]
    p.face(base[::-1],material,solid)
    for j in range(4):
        p.face([base[j-1],base[j],(a,b,c,d)[j],(a,b,c,d)[j-1]],material,solid)


def shade(p,r=.28,h=.64,lit=None,cut=14,tail=True):
    """Pleated silk lantern. The pitch changes near the rolled paper ends."""
    glow=p.warm if lit is None else lit
    profile=[(-.5,.37),(-.44,.69),(-.29,.936),(-.12,1.),(.12,1.),(.29,.936),(.44,.69),(.5,.37)]
    for j in range(cut):
        a,b=math.tau*j/cut,math.tau*(j+1)/cut
        prev=None
        for z,g in profile:
            span=[(r*math.cos(t)*g,r*math.sin(t)*g,z*h) for t in (a,b)]
            if prev:
                p.face([*prev,*span[::-1]],glow if j%5 else p.orange)
                if j%3==1:
                    p.beam(prev[0],span[0],.017,p.bronze)
            prev=span
    for z,g in profile[1:-1]:
        p.ring(.0,.0,z*h,r*g+.007,r*g+.007,.013,.009,p.oxide,cut)
    for s in (-1.,1.):
        p.drum(.0,.0,.496*h*s,r*.491,r*.491,h*.121,p.red,cut)
        p.drum(.0,.0,.562*h*s,r*.435,r*.435,h*.045,p.brass,cut)
    if tail:
        p.drum(.0,.0,-.739*h,r*.067,r*.067,.349*h,p.red,8)
        p.drum(.0,.0,-.93*h,r*.106,r*.106,.137*h,p.brass,8)


def lanterns(p,width,z,gap=1.134,drop=.81,warm=True,phase=0):
    n=max(3,round(width/gap))
    points=[]
    for i in range(n+1):
        t=i/n
        points.append(((t-.5)*width,.0,z-drop*(4.*t*(1.-t))))
    for i,(a,b) in enumerate(zip(points,points[1:])):
        p.beam(a,b,.036,p.tire,n=5)
        x,y,h=[(u+v)*.5 for u,v in zip(a,b)]
        p.drum(x,y,h-.071,.012,.012,.151,p.bronze,6)
        j=i+phase
        r=.183+.031*(j%3)
        height=r*(2.38 if j%2 else 2.857)
        glow=(p.warm if (j%3 or not warm) else p.amber) if warm else (p.cyan if j%3==1 else p.white)
        shade(p.moved(x,y,h-.13-.568*height,32.*j),r,height,glow,10)


def rail(p,a,b,rise=1.087,copper=True):
    """Open mesh guard with a dark glove rail and narrow copper braid."""
    n=max(1,math.ceil(math.dist(a,b)/1.935))
    for i in range(n+1):
        x,y,z=[v+(w-v)*i/n for v,w in zip(a,b)]
        p.box(x,y,z+rise*.462,.096,.096,rise+.19,p.graphite,True,cut=.01)
        p.box(x,y,z+.143,.149,.149,.221,p.bronze,cut=.016)
    for delta,w,slot in ((.12,.09,p.graphite),(.363,.027,p.steel),(.642,.027,p.steel),
                         (rise-.083,.035,p.amber if copper else p.cyan),(rise,.086,p.wood)):
        p.beam((*a[:2],a[2]+delta),(*b[:2],b[2]+delta),w,slot,solid=delta in (.12,.642,rise))
    for i in range(n):
        x0,y0,z0=[v+(w-v)*(i+.037)/n for v,w in zip(a,b)]
        x1,y1,z1=[v+(w-v)*(i+.963)/n for v,w in zip(a,b)]
        p.beam((x0,y0,z0+.142),(x1,y1,z1+rise-.086),.043,p.oxide)


def panel(p,w,h,title="",accent=None,back=None):
    """Readable removable enamel placard facing -Y."""
    q=p.elevation()
    q.box(.0,.0,.0,w,h,.133,p.graphite,cut=.087,segments=2)
    q.box(.0,.0,.074,w-.046,h-.046,.061,p.bronze,cut=.071)
    q.box(.0,.0,.108,w-.113,h-.113,.067,p.black if back is None else back,cut=.046)
    if title:
        p.text(title,.0,-.151,.0,w*.891,h*.574,p.warm if accent is None else accent)


def stamp(p,finish=False):
    """Perforated race cards. Origin is the UTextRender component in front."""
    q=p.moved(y=.177)
    if not finish:
        q.box(.0,.13,-.341,1.031,.47,2.139,p.tire,True,cut=.054)
        q.box(.0,.12,-1.253,1.177,.617,.321,p.steel,True,cut=.047)
        q.box(.0,.113,.912,1.205,.791,.095,p.red,cut=.052)
        q.box(.0,.113,.852,1.132,.685,.047,p.warm,cut=.047)
        q.box(.0,.11,-.604,.883,.447,1.119,p.oxide,cut=.04)
        q.moved(y=.492,z=.368,yaw=180.).text("TEA RUN",.0,.0,.0,.877,.192,p.amber)
        q.text("SPICE TEA",.0,-.126,-.521,.791,.131,p.white)
        q.text("OVER THE BRIDGE",.0,-.126,-.721,.791,.083,p.white)
        for i in range(9):
            q.box((i-4)*.092,-.121,-1.007,.043,.066,.235,p.bronze,cut=.008)
    else:
        q.box(.0,.249,-.086,1.051,.401,1.277,p.oxide,True,cut=.017)
    panel(q.moved(z=.417),1.015,.407,"TEA RUN" if not finish else "FINISH",p.white,p.red)
    panel(q,1.006,.416)
    q.box(.0,-.116,-.286,.659,.167,.092,p.graphite,cut=.023)
    q.box(.0,-.211,-.282,.497,.032,.031,p.amber)
    for x in (-.461,.461):
        q.box(x,-.131,.211,.022,.037,.704,p.red)

