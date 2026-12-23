"""Three sails curling around a pearl raised by a single bronze stem."""
from __future__ import annotations

from math import cos, pi, sin, radians

from ...nightlane.metal import cubic
from ..verge.hardware import FOOT

# Each blade has an independently raked leading edge, shoulder and tip.
_BLADES = ((-12.,221.,3.218), (113.,193.,2.717), (234.,171.,2.213))
_FOIL = ((1.,-.41),(.87,.34),(.5,.8),(.0,1.),(-.3,.92),
         (-.63,.34),(-.68,-.55),(-.34,-1.),(.24,-.966),(.77,-.83))


def _blade(p, index, coat):
    start, twist, span = _BLADES[index]

    def point(t, thick, width):
        # The forms are broader at the crest. A hollow centre survives
        # the turn so the suspended pearl is visible between the sails.
        wave = sin(pi*t)
        a = radians(start+twist*(1.-(1.-t)**1.34))
        r = .158 + .401*wave + .247*t*t
        u = thick*(.046*(1.-t)+.079*wave+.008)
        v = width*(.105*(1.-t)+.249*wave+.012)
        rake = .12+.36*t
        x = r+u*cos(rake)-v*sin(rake)
        y = u*sin(rake)+v*cos(rake)
        return x*cos(a)-y*sin(a), x*sin(a)+y*cos(a), .626+span*t+.249*v

    sections = [[point(i/34,u,v) for u,v in _FOIL] for i in range(35)]
    p.face(sections[0][::-1],p.brass)
    p.face(sections[-1],p.brass)
    for a,b in zip(sections,sections[1:]):
        for j in range(len(a)):
            finish = p.brass if j in (3,4,8) else (p.cobalt if 5<=j<=7 else coat)
            p.face([a[j-1],a[j],b[j],b[j-1]],finish)
    p.cable([row[2] for row in sections],lambda t:.009+.012*sin(pi*t),p.warm,6)
    p.cable([row[7] for row in sections],lambda t:.014+.038*sin(pi*t),p.bronze,7)
    # Keep three separate swept bodies. A solid cylindrical proxy across
    # the whole sculpture would block the space between the outer tips.
    p.loft([[point(i/7,u,v) for u,v in ((-.58,-.85),(.89,-.85),(.72,.92),(-.58,.92))]
            for i in range(8)],-1,True)


def sculpture(m):
    p = m.moved(0.,.84)
    p.lathe([(FOOT,.657),(.066,.713),(.116,.739),(.169,.701)],m.graphite,32)
    p.ring(0.,0.,.139,.728,.728,.064,.029,m.brass,32)
    p.lathe([(.133,.643),(.175,.68),(.299,.677),(.365,.62),(.405,.382)],m.stone,32)
    p.lathe([(.369,.485),(.428,.422),(.474,.317),(.562,.271),
             (.628,.324),(.662,.303)],m.bronze,24)
    p.ring(0.,0.,.448,.397,.397,.062,.021,m.warm,24)
    p.drum(0.,0.,.143,.714,.714,.36,-1,14,True)
    p.drum(0.,0.,.472,.371,.371,.379,-1,10,True)
    for i,coat in enumerate((m.blue,m.red,m.blue)):
        _blade(p,i,coat)
    stem = cubic((.024,0.,.601),(-.283,.083,.921),(.28,.043,1.376),(0.,0.,1.823),18)
    p.cable(stem,lambda t:.061+.111*(1.-t)**2,m.brass,10)
    p.drum(0.,0.,1.74,.092,.092,.084,m.bronze,18)
    pearl = p.moved(z=1.983).pitched(-19.)
    pearl.lathe([(.231*sin(a),.231*cos(a))
                 for a in [pi*(i/14.-.5) for i in range(1,14)]],m.enamel,24)
    pearl.ring(0.,0.,0.,.237,.237,.021,.015,m.brass,24)
    p.drum(0.,0.,1.23,.099,.099,1.235,-1,8,True)
    p.drum(0.,0.,1.967,.202,.202,.37,-1,8,True)
