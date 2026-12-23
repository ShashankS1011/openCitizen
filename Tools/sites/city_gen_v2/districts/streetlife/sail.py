"""A radial fabric roof on a wall-side davit. No light actors."""
from __future__ import annotations

from math import cos, sin, tau

from ...nightlane.metal import cubic
from ..verge.hardware import FOOT


def _skin(a, t, depth=0.):
    # Tension peaks at each spar, with a shallow pocket between two spars.
    fold = .5+.5*cos(12*a)
    r = t*(1.-.046*(1.-fold)*t)
    x, y = 1.28*r*cos(a), .953*r*sin(a)
    z = 2.695-r**1.34*(.397-.108*cos(2*a))+.058*y+.075*fold*t
    return x,y,z-depth


def _cloth(p):
    rings = [.061,.248,.552,.81,.926,1.]
    def loop(r, depth=0.):
        return [_skin(i*tau/60,r,depth) for i in range(60)]
    for i,(inner,outer) in enumerate(zip(rings,rings[1:])):
        p.band(loop(outer),loop(inner),p.red if i!=3 else p.orange)
        p.band(loop(inner,.023),loop(outer,.023),p.red if i!=3 else p.orange)
    p.band(loop(1.,.023),loop(1.),p.bronze)
    for i in range(12):
        a = tau*i/12
        path = [_skin(a,r,.028) for r in rings]
        p.cable(path,.036,p.tire,6)
        x,y,z = path[-1]
        end = p.moved(x,y,z)
        end.drum(0.,0.,-.012,.032,.032,.058,p.bronze,8)
        end.drum(0.,0.,-.047,.022,.022,.019,p.warm,7)
    # Double-rolled seams are visible on the upper face when looking down.
    for i in range(0,12,2):
        p.cable([_skin(tau*i/12,r,-.005) for r in rings],.018,p.bronze,5)


def awning(m):
    p = m.moved(0.,1.05)
    q = p.moved(0.,.813)
    q.lathe([(FOOT,.153),(.091,.179),(.148,.144),(.258,.087)],m.tire,14)
    q.drum(0.,0.,1.227,.067,.067,2.163,m.weathered,12)
    q.drum(0.,0.,1.182,.094,.094,2.429,-1,8,True)
    for z in (.271,1.296,2.173):
        q.drum(0.,0.,z,.085,.085,.122,m.orange,12)
        q.drum(0.,0.,z+.06,.094,.094,.026,m.tire,12)
    q.cable([(.012,.034,.174),(.021,.091,.281),(.029,.09,1.285),
             (.024,.095,2.162),(.008,.0,2.265)],.024,m.tire,7)
    for h in (.64,1.801):
        q.ring(0.,0.,h,.108,.108,.053,.023,m.bronze,10)
    for i in (-1.,1.):
        p.cable(cubic((0.,.813,2.113),(.276*i,.809,2.337),
                      (.506*i,.681,2.322),_skin(tau*(.25-i/12.),.883,.051),8),
                .048,m.bronze,7)
    p.cable(cubic((0.,.813,2.24),(0.,.739,2.377),(0.,.318,2.505),
                  (0.,0.,2.601),8),.092,m.weathered,8)
    _cloth(p)
    p.drum(0.,0.,2.437,1.221,.933,.232,-1,12,True)
    p.lathe([(2.537,.099),(2.662,.116),(2.724,.134),(2.776,.091),(2.803,.037)],m.bronze,16)
    # A shrouded emitter hangs over the bowls, high above the seated heads.
    p.drum(0.,0.,2.379,.031,.031,.411,m.tire,8)
    p = p.moved(z=-.115)
    p.lathe([(2.254,.169),(2.301,.144),(2.333,.078),(2.36,.051)],m.orange,14)
    p.lathe([(2.084,.079),(2.121,.112),(2.232,.13),(2.278,.103)],m.warm,14)
    p.drum(0.,0.,2.082,.083,.083,.035,m.bronze,12)
    for j in range(6):
        f = p.moved(yaw=60*j)
        f.beam((.15,0.,2.266),(.071,0.,2.078),.018,m.tire)
