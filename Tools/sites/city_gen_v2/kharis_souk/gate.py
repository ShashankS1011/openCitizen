"""Cut adobe panels with cast, ceramic-lined pressure collars.

Openings stay through-cuts down to grade. Both faces are worked. The large
jaws and stays belong to the street side only. The smaller collars in the
connecting neck have an off-centre opening to share one straight axis.
"""
from __future__ import annotations

from math import pi
from random import Random

import numpy as np

from ..kharis_windworks.arcade import keycap, _scar, _silt
from .make import Module, point, solid, collar


def _arc(t, radius, spring, rise, offset=0.):
    # Elliptical spring with a shallow raised crown. Outer rings maintain
    # the same profile as the cut. The top stays below the bonding beam.
    c = np.maximum(0., np.cos(t))
    return np.stack(np.broadcast_arrays((radius+offset)*np.sin(t),
                    spring+(rise+offset)*c*(.885+.115*c**6)), axis=-1)


def _key(p, a, b, arch, inner, outer, low, face, coat):
    # Small quadrilateral sectors keep the tapers planar through the reveal.
    for u, v in zip(a, b):
        q = [arch(u, inner), arch(v, inner), arch(v, outer), arch(u, outer)]
        p.polygon(q, low, face, coat)


def _ring(p, arc, inner, outer, low, face, coat, count=26):
    edges = np.linspace(-pi*.5, pi*.5, count+1)
    _key(p, edges[:-1], edges[1:], arc, inner, outer, low, face, coat)


def _jamb(p, radius, spring, tint, rng, street):
    # Front is an elevation frame. +Z runs out of the wall.
    f = p.front()
    h = spring-.06
    tint2 = tint.band if street else "bronze"
    f.tile((radius+.079, h*.5, .292), (.174, h+.073, .066), tint2, .026, .006)
    f.tile((radius+.025, h*.5, .326), (.027, h+.027, .038), "brass", .013)
    count = 6 if street else 4
    for i in range(count):
        spacing = (h-.31)/count
        z = .306+(i+.5)*spacing
        f.tile((radius+.108, z, .332), (.115, spacing-.009, .059),
               tint.enamel if (i+1)%4 else "slip", .022, .006)
        if i%2 == 1:
            keycap(f, radius+.108, z, .363, .022)
    f.tile((radius+.083, spring-.04, .328), (.213, .119, .116), "sand", .009)
    f.tile((radius+.089, spring-.033, .384), (.172, .052, .023), "brass", .006)
    if not street:
        f.tile((radius+.08, .056, .299), (.176, .51, .133), "sand", .009)
        return
    # Windward feet get a pair of tapering stone shoes. The slip is
    # knocked through along the outside corner at cart height.
    x = radius+.362
    p.loft([point(x+np.array([.331,-.331,-.331,.331])*s,
                  np.array([d,d,.193,.193]), z)
            for z,d,s in ((-.655,.647,1.),(.269,.615,.959),(.366,.563,.904),
                          (.577,.519,.727),(1.237,.405,.528),(1.34,.343,.446))],
           "sand",smooth=False)
    f.tile((x,.804,.441),(.178,.722,.083),"clay",.041,.009)
    f.tile((x,.93,.503),(.084,.426,.068),tint.enamel,.039,.007)
    for z in (.818,1.032):
        keycap(f,x,z,.541,.026)
    f.tile((x,.296,.607),(.586,.065,.042),"bronze",.014)
    _silt(p,(x,.536,.339),.46,.124,.059,tint.seed+17)
    for i in range(7):
        _scar(f, x+rng.choice((-1,1))*rng.uniform(.044,.074), rng.uniform(.51,1.06),
              .4825, rng.uniform(.019,.046), "sand", i*.71)
    # Two offset ceramic feed lines enter the wall above the lock.
    for u in (x-.049, x+.052):
        pts = [(u,.355,1.32),(u,.421,1.389),(u,.42,1.671),
               (u+.094,.421,1.766),(u+.094,.416,2.12),(u+.094,.301,2.241),
               (u+.094,.181,2.288)]
        p.tube(pts,.029,"bronze",10)
        for z in (1.48,1.56):
            collar(p,(u,.42,z),(u,.42,z+.046),.048,tint.enamel,12)


def _ceramics(p, r, spring, rise, tint, rng, street):
    f = p.front()
    def arc(t, o):
        return _arc(t,r,spring,rise,o)
    _ring(f, arc, -.004, .178, .232, .325, "bronze", 32)
    _ring(f, arc, .012, .039, .313, .348, "brass", 32)
    n = 23 if street else 17
    for i in range(n):
        a, b = pi*(np.array([i+.025,i+.975])/n-.5)
        t = np.linspace(a,b,3)
        key = i==n//2
        out = .316 if key and street else .288 if street else .188
        coat = "slip" if (i-n//2)%tint.motif==0 else tint.enamel
        _key(f,t[:-1],t[1:],arc,.056,out,.307,.41 if key else .371+rng.uniform(-.011,.014),coat)
        if key or street and i%3==2:
            pt = arc((a+b)*.5,out*.67)
            keycap(f,*pt,.412 if key else .384,.044 if key else .024)
    for mirror in (False,True):
        _jamb(p.place(mirror=mirror), r, spring, tint, rng, street)


def _ferrule(p, tint, width, gate):
    # The wall's full thickness is visible from within. The dark strap down
    # the centre ties both locking cheeks into the machined inner throat.
    for sign in (-1,1):
        x = sign*(width+.008)
        for y in (-.192,.0,.192):
            p.tile((x,y,gate*.5),(.048,.069,gate+.075),
                   "bronze" if y else "iron",.011,.003,1)
            for h in (.41,1.376):
                p.tile((x-sign*.017,y,h),(.034,.103,.123),tint.enamel,.009)
        for i in range(3):
            p.tile((x-sign*.032,0.,1.541+i*.066),(.018,.046,.032),
                   "slip" if i==2 else tint.enamel,.005)


def cut(name, site, yaw, offset, floor, tint, street=False, roof=False):
    # site is the measured centre of the original 4 m bay at its wall base.
    # offset and floor are local to that bay, relative to its pivot.
    kit = Module(name,site,yaw,name)
    p = kit.visual.place((offset,0.,floor))
    c = kit.walk.place((offset,0.,floor))
    rng = Random(tint.seed)
    lo,hi = -2.021-offset, 2.021-offset
    base = -floor-.20
    head = 3.609-floor
    radius = 1.074 if street else .938 if not roof else .897
    spring = 2.02 if street else 2.072
    rise = .743 if street else .565
    if min(hi,-lo)<radius+.213:
        raise ValueError(f"{name} opening collides with adjacent bay")
    if head < spring+rise+.345:
        raise ValueError(f"{name} lacks room for the bond beam")
    # The source wall finishes 0.27 m back from the axis and the new work
    # overlaps its joints by 2 cm. Close every cut all the way to the roof.
    for model, steps in ((p,30),(c,10)):
        f = model.front()
        for a,b in ((lo,-radius),(radius,hi)):
            solid(model,a,b,-.264,.273,base,head,"adobe")
        q = _arc(np.linspace(-pi*.5,pi*.5,steps+1),radius,spring,rise)
        for a,b in zip(q,q[1:]):
            f.polygon((a,b,(b[0],head),(a[0],head)),-.264,.273,"adobe")
    for a,b in ((lo,-radius-.035),(radius+.035,hi)):
        solid(c,a,b,-.35,.352,base,spring)
    _ceramics(p,radius,spring,rise,tint,rng,street)
    _ceramics(p.place(yaw=180.),radius,spring,rise,tint,rng,False)
    _ferrule(p,tint,radius,spring)
    for y in (-.213,.196):
        _ring(p.front(),lambda t,o:_arc(t,radius,spring,rise,o),-.028,.007,y,y+.038,"bronze")
    for sign in (1,-1):
        if street:
            solid(c.place(mirror=sign<0),radius+.04,radius+.656,.26,.581,base-.35,.36)
    if street:
        solid(p,lo+.006,hi-.006,.247,.378,head-.188,head-.054,"sand",.009)
        for x in np.linspace(lo+.236,hi-.236,12):
            p.tile((x,.361,head-.11),(.152,.179,.179),"timber",.026,.007,2)
    return kit
