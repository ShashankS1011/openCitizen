"""Fit drifts of wet bank planting, understorey and full-sized street trees."""
from __future__ import annotations

from math import cos, sin, floor, ceil, dist, pi, sqrt
from random import Random

import numpy as np
import shapely as s

from ..urban_blocks.plans import Axis,union

# Radial extents of the actual mesh, including leaves outside the crown's axis.
LINDEN='meridian_next_linden'
LOW={'clover':.40,'maiden':.75,'mallow':.45,'mat':.39}
CROWNS={**LOW,'iris':.82,'rush':1.02,'bay':1.04,'broom':.94,'quince':1.08}
DRIFTS=(('iris','iris','bay','rush','broom'),('bay','bay','quince','broom'),
        ('rush','iris','rush','iris','rush','maiden'),('broom','quince','bay','iris'))
HERBS=(('maiden','maiden','mat','mallow'),('mat','clover','maiden','mallow'))


def asset(k):
    return ('cp36_plant_' if k in ('bay','rush','iris') else 'mg39_v_')+k


def candidates(bank,step,seed,tidy):
    """Staggered local grid. Perturb less in the civic districts."""
    a=bank.frame
    grid=a.local_geometry(bank.base)
    x0,y0,x1,y1=grid.bounds
    h=.866*step
    ox,oy=seed.uniform(0.,step),seed.uniform(0.,h)
    loose=step*tidy
    for row in range(ceil((y1-y0)/h)+1):
        y=y0+oy+h*row
        for i in range(-1,ceil((x1-x0)/step)):
            x=x0+ox+step*(i+.5*(row%2))
            yield a.xy(x+seed.uniform(-loose,loose),y+seed.uniform(-loose,loose))


def plant(out):
    beds=[b for b in out.banks if b.role=='green']
    if not beds:return
    t=out.t
    edges=union((out.shade,out.spaces,out.ground.high))
    clear=t.space(11.4).difference(edges).buffer(-3.68,quad_segs=6)
    medium=t.space(3.95).difference(union((out.shade,out.spaces)))
    shoulder=medium.buffer(-1.12,quad_segs=5)
    s.prepare(clear)
    s.prepare(shoulder)
    c=t.climate
    crowns=[]
    for b in sorted(beds,key=lambda p:(-p.depth,p.label)):
        if b.depth<1.83:continue
        root=b.base.buffer(-1.59,quad_segs=4)
        s.prepare(root)
        rng=Random(b.seed+593)
        for p in (b.anchor,*candidates(b,7.25,rng,.04+.083*c.wear)):
            if not s.contains_xy(root,*p) or not s.contains_xy(clear,*p):continue
            if any(dist(p,q)<5.93 for q in crowns):continue
            crowns.append(p)
            yield LINDEN,Axis(*p,rng.uniform(-180.,180.)),b.level
    # Leave the passage clear at eye height. Narrow seams carry ground
    # cover. Larger plants grow in grouped stands, underneath the trees too.
    for b in beds:
        rng=Random(b.seed)
        body=b.base.buffer(-.81,quad_segs=3)
        if body.is_empty:continue
        s.prepare(body)
        rim=b.base.boundary
        kind=rng.randrange(len(DRIFTS))
        tide=rng.uniform(-pi,pi)
        herbs=HERBS[b.seed%len(HERBS)]
        pitch=1.59+.15*c.industry-.22*c.rain
        points=list(candidates(b,pitch,rng,.065+.131*c.wear))
        cover=list(s.contains_xy(body,points))
        if not any(cover):
            points,cover=[b.anchor],[True]
        for k,p in enumerate(points):
            if not cover[k] or any(dist(p,q)<.73 for q in crowns):continue
            x,y=p
            wave=sin(.802*x+.209*y)+cos(.421*y-.301*x+tide)
            i=(kind+floor(wave*.72))%len(DRIFTS)
            group=DRIFTS[i] if s.contains_xy(shoulder,x,y) else herbs
            if wave<-.93 or rng.random()<.11:group=herbs
            leaf=rng.choice(group)
            if rim.distance(s.Point(p))<CROWNS[leaf]+.044:
                leaf=rng.choice(herbs)
            yield asset(leaf),Axis(*p,rng.uniform(-180.,180.)),b.level+.009

