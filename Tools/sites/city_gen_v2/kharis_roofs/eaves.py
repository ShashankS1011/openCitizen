"""Hand-laid terrace headers, in the local frame of the top of a wall.

Fill the whole soffit, even below the recessed landings. Above it, the
outer paving runs into the adobe. Thin timber ribs underneath are part
of the same mesh. No instanced boards or per-building materials.
"""
from __future__ import annotations

from math import sin, cos
from ..kharis_windworks.clay import Kiln
from ..publish_plating import _Files
from ..kharis_windows import shell

BASE, BED, TOP = -.152, -.047, .014


def cells(plan):
    for x in range(1-plan.width//2, plan.width//2, 2):
        for y in range(1-plan.depth//2, plan.depth//2, 2):
            if not any(abs(x-a)<2 and abs(y-b)<2 for a,b in plan.terraces):
                yield x,y


def _laths(p, width, depth):
    """Pocket timber into the wall and terminate with a narrow fired slip."""
    a,b=width*.5,depth*.5
    for side in (-1,1):
        p.tile((0.,side*(b-.33),-.158),(width-.45,.125,.042),"timber",.012,.005,2)
    for i in range(width//2):
        x=-a+1+i*2
        p.tile((x,0.,-.154),(.179,depth-.38,.072),"timber",.026,.012,2)
        for side in (-1,1):
            p.tile((x,side*(b-.413),-.166),(.23,.173,.063),"clay",.026,.012,2)
        # Split fired clay joins on the transverse reed ceiling.
        if i+1<width//2:
            for j in range(1,depth,2):
                p.tile((x+1,-b+j,-.144),(1.95,.068,.049),"sand",.021,.011,2)


def _slab(p, x, y):
    # Individual repair slabs with eased corners and a slightly uneven lip.
    # The two-metre grid follows the hand-laid terrace modules above it.
    angle=sin(1.284*x+3.926*y)
    edge=.027+.015*cos(1.73*x-.89*y)
    height=TOP+.003*angle
    depth=height-BED+.015
    p.tile((x,y,height-depth*.5),(1.984+.004*angle,1.988,depth),
           ("sand" if angle>-.73 else "lime"),edge,.009,3)
    if angle<.273:
        return
    # A pair of clay cramps bedded across old channel cuts. No detail
    # projects high enough to snag a foot. The other joints stay plain.
    q=p.place((x,y,height),yaw=90.*((x*7+y*3)//2%4))
    for k in (-1,1):
        q.tile((k*.274,.90,-.001),(.245,.045,.013),"clay",.016,.004,2)
        q.tile((k*.274,.913,.003),(.065,.068,.011),"timber",.012,.003,2)


def export(plan,directory):
    w,d=plan.width,plan.depth
    key=plan.name
    visual,proxy=Kiln(),Kiln()
    visual.tile((0.,0.,(BED+BASE)*.5),(w-.052,d-.052,BED-BASE),"lime",.078,.014,4)
    _laths(visual,w,d)
    for x,y in cells(plan):
        _slab(visual,x,y)
    # Continuous walking surface at the nominal terrace datum. All original
    # terrace tops stay exposed. The 0–17 mm stone offsets are visual only.
    proxy.tile((0.,0.,BASE*.5),(w-.04,d-.04,-BASE),"lime",0.,0.,1)
    files=_Files()
    visual.export(key,files)
    proxy.export(key+"_c",files)
    return shell.assemble(directory,key,[],files.data[key+".glb"],files.data[key+"_c.glb"])
