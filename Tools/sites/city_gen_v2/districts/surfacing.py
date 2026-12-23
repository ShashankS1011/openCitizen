"""Wearing courses shaped by the actual rooms, roofs and pedestrian network."""
from __future__ import annotations

from math import ceil,cos,sin,pi,atan2,degrees

import shapely as s

from ..quarters.paving import transoms
from ..urban_blocks.plans import Axis,clean,edges,union,contour
from ..urban_blocks.fabrication import CONCRETE,GRATE,ASHLAR,SHALE,at,inlay,bands,plate,runs,mark
from .promenade import parts
from . import grounds, rainwater


def joints(m,g,direction,pitch,spacing,datum):
    if g.is_empty:return
    cut=union(k for k in (transoms(g,g,direction,pitch,.021,.043),
                           transoms(g,g,direction+90.,spacing,.027,.203))if k is not None)
    inlay(m,cut,datum,m.tire)


def gutter(m,axis,span,start,signal):
    """Trench drain and inspection lights that turn with the curb."""
    if span<.28:return
    body=at(m,axis,start)
    for side,width,offset,coat in ((0.,.33,.0,m.tire),(.0,.224,.002,GRATE),
                    (.146,.026,.003,m.steel),(-.146,.023,.003,m.steel)):
        mark(body,side,offset,span,width,coat)
    if span<1.12:return
    n=ceil(span/1.85)
    width=span/n
    for j in range(n):
        x=((j+.5)/n-.5)*span
        p=body.moved(x)
        p.box(0.,0.,.002,.095,.267,.014,m.slate)
        if (j%4)==2 and width>.81:
            p.box(.285,0.,.004,.415,.298,.02,m.graphite,cut=.042)
            p.box(.285,0.,.012,.344,.168,.021,m.bronze)
            p.box(.285,0.,.025,.275,.046,.009,signal)


def landings(m,out,g):
    for f in out.town.stairs:
        if f.lower:continue
        stage=f.axis.box(-1.33,-1.64,.005,1.64)
        apron=stage.intersection(g)
        if apron.area<.21:continue
        inlay(m,apron,.022,m.slate)
        bands(m,apron,.024,[(.041,m.bronze),(.101,m.graphite)])
        if apron.area>4.29:
            a=at(m,f.axis)
            a.box(-.577,0,.023,.504,3.218,.008,m.tire,cut=.038)
            for i in range(17):
                a.box(-.579,(i-8.)*.181,.034,.348,.063,.015,m.orange,cut=.011)


def grid(m,out):
    g=out.ground
    t=g.block.town
    arr=t.seed_at('direction')<.49
    body=g.block.street.plane
    floor=clean(body.intersection(out.ground.estate))
    fields=out.planters
    grade=clean(floor.difference(union((fields,out.collectors))))
    rainwater.collectors(m,out)
    # The service aprons at the base of each building follow the wall,
    # including the returns at staircases and the sides of a passage.
    # A public garden can have no wings. Its clipped grade can contain both
    # paving and isolated edge contacts, which GEOS cannot intersect with an
    # empty wall or upper plate. Leave the whole street finish in place.
    collar=(s.Polygon() if g.street_wall.is_empty else
            clean(contour(g.street_wall,2.53).intersection(grade)))
    # A square uses a different slab size from the passage feeding it.
    square=clean(g.d.hub.intersection(grade))
    sidewalk=clean(out.network.intersection(grade).union(collar))
    plaza=clean(square.difference(collar))
    path=clean(sidewalk.difference(plaza))
    resting=clean(grade.difference(sidewalk.union(plaza)))
    first=(m.stone,CONCRETE,ASHLAR,m.weathered)[int(t.seed_at('walk')*4)]
    second=(m.deck,m.armour,SHALE,CONCRETE)[int(t.seed_at('ledge')*4)]
    bright=(m.arc,m.honey,m.warm)[int(t.seed_at('drains')*3)]
    # Continuous embedded bronze threshold. Wide joints belong to cargo
    # yards. At residential courts the modular size comes down to a pace.
    inlay(m,resting,.002,m.slate)
    joints(m,resting,0,4.,2.54,.005)
    inlay(m,path,.003,first)
    inside=bands(m,path,.007,[(.108,m.graphite),(.156,m.bronze),(.236,m.steel)])
    if not g.high.is_empty:
        covered=clean(g.high.intersection(inside))
        inlay(m,covered,.008,second)
    scale=1.27 if out.profile=='yard' else .79 if out.profile=='court' else .94
    joints(m,inside,90. if arr else 0.,2.76*scale,1.385*scale,.011)
    if not plaza.is_empty:
        inlay(m,plaza,.003,m.stone)
        inside=bands(m,plaza,.006,[(.132,m.graphite),(.17,m.bronze),(.592,second),
                             (.674,m.tire),(.711,m.bronze)])
        joints(m,inside,45. if arr else 0.,2.12,2.12,.009)
    # Rainwater collection follows a real physical edge. In a narrow
    # passage, use one trench rather than running one down each side.
    # A millimetre grid can close both sides of a concave gutter at
    # once. Keep the offset valid before clipping it to the thresholds.
    top=clean(grounds.offset(union((path,resting,plaza)),-.18))
    threshold=union([*(f.axis.box(-2.,-1.7,.48,1.7)for f in t.stairs if not f.lower),
                     *(e.axis.box(x-.96,-1.81,x+.96,.06)for e,w,d,x in t.fronts if x is not None)])
    top=clean(top.difference(threshold))
    for a,n in edges(g.street_wall):
        if n<2.26:continue
        face=a.line(-n*.5+.08,-.866,n*.5-.08,-.866)
        for p,length in runs(face.intersection(top)):
            if length>.756:
                gutter(m,p,length,.017,bright)
    landings(m,out,body)
    # Wide, rainproof threshold plates connect each boutique to the
    # sidewalk. The plate stops at the private floor, never in a room.
    for e,w,d,x in t.fronts:
        if x is None:continue
        a=e.axis.subframe(x,0.)
        threshold=clean(a.box(-.961,-1.336,.961,-.173).intersection(body))
        if threshold.area<1.02:continue
        inlay(m,threshold,.021,m.graphite)
        bands(m,threshold,.024,[(.059,m.steel),(.103,m.tire),(.139,m.bronze)])
        if threshold.area>2.17:
            p=at(m,a)
            for i in range(9):
                p.box(0,-.378-i*.092,.022,1.497,.039,.009,p.slate)
            p.box(0.,-1.201,.024,1.351,.037,.017,bright)

