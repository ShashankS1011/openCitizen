"""Cast the retaining structures and canopy posts along an occupied street."""
from __future__ import annotations

from math import hypot

import shapely as s

from .. import pergola
from ..urban_blocks.fabrication import at,plate,bands,inlay,CONCRETE,GRATE,CHAR
from ..urban_blocks.plans import Axis,contour,union,edges,clean
from . import verge,planting,rainwater


WATER=('MI_PBR_WaterBasin_Opaque',(.089,.28,.296))
SOIL=('MI_PBR_DesertDirt',(.236,.17,.104))


def _distant(p):
    # Leave room for the projecting blade and pendant channel. Some long
    # waterfront plots extend 250 m on either side of their planning origin.
    return any(hypot(x,y)>136. for x,y in p.line.coords)


def _remote_seat(out):
    return out.perch and hypot(out.perch.axis.x,out.perch.axis.y)>136.


def partition(out):
    """Keep long plots' outlying work and its illumination in one local frame."""
    from . import pockets
    for i,p in enumerate(out.shelters):
        if _distant(p):
            x,y=p.line.interpolate(.5,normalized=True).coords[0]
            origin=Axis(x,y,0.)
            yield "arbor"+str(i), origin, lambda m,o=origin,q=p: pergola.build(m.moved(-o.x,-o.y),q)
    if _remote_seat(out):
        o=Axis(out.perch.axis.x,out.perch.axis.y,0.)
        yield "reading", o, lambda m: pockets.build(m.moved(-o.x,-o.y),out.perch)


def shared_yard(out):
    return (out.banks or out.yards or any(b.garden for b in out.margins)
            or (out.perch and not _remote_seat(out))
            or any(not _distant(p) for p in out.shelters))


def build(m,out):
    m.mesh.materials=(*m.mesh.materials,WATER,SOIL)
    for p in out.shelters:
        if not _distant(p):pergola.build(m,p)
    if out.yards:
        from .workyards.surfaces import foundations
        foundations(m,out)
    for b in out.banks:
        course(m,b)
    rainwater.beds(m,out,m.mesh.materials.index(SOIL))
    if out.perch and not _remote_seat(out):
        from . import pockets
        pockets.build(m,out.perch)


def course(m,b):
    z=b.level
    cap=m.stone if b.role=='green' else m.enamel if b.role=='pool' else m.armour
    plate(m,b.base,.002,z,m.graphite,CONCRETE,m.tire,True)
    plate(m,contour(b.base,.009),z-.117,z-.04,m.tire,m.bronze)
    bands(m,b.base,z+.003,[(.021,m.steel),(.079,m.tire),(.109,m.bronze)])
    inset=contour(b.base,-.114)
    bands(m,inset,z+.007,[(.251,cap),(.285,m.graphite),(.325,m.steel)])
    core=contour(inset,-.331)
    coat=m.mesh.materials.index(SOIL if b.role=='green' else WATER) if b.role!='service' else GRATE
    inlay(m,core,z+.005,coat)


def poses(out):
    for cafe in out.cafes:
        yield cafe.key,cafe.axis,0.
    for machine in out.machines:
        yield machine.key,machine.axis,machine.height
    for piece in out.details:
        yield piece.key,piece.axis,0.
    for p in out.stands:
        yield p.key,p.axis,0.
    yield from out.equipment
    yield from planting.plant(out)
    yield from rainwater.planting_poses(out)
    for key,a,f in out.seats:
        yield key,a,0.


def reserve(out):
    blocks=[out.planters,out.spaces]
    blocks.extend(p.line.buffer(.81,cap_style='flat') for p in out.shelters)
    return {0:blocks}


def promenades(out):
    def floor(g):return [(*p,0.)for p in g.coords]
    for c in out.courts:
        if c.return_way is not None:
            yield 'return '+str(c.index),floor(c.return_way)
    for i,p in enumerate(out.shelters):
        yield 'canopy '+str(i),floor(p.walk)
    for i,(key,a,f) in enumerate(out.seats):
        w=verge.SIZES[key][0]*.5-.5
        yield 'seat '+key+'/'+str(i),floor(a.line(-w,-1.12,w,-1.12))

