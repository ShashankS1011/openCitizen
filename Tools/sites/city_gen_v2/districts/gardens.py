"""Cast the retaining structures and canopy posts along an occupied street."""
from __future__ import annotations

import shapely as s

from .. import pergola
from ..urban_blocks.fabrication import at,plate,bands,inlay,CONCRETE,GRATE,CHAR
from ..urban_blocks.plans import Axis,contour,union,edges,clean
from . import verge,planting


WATER=('MI_PBR_WaterBasin_Opaque',(.089,.28,.296))
SOIL=('MI_PBR_DesertDirt',(.236,.17,.104))


def build(m,out):
    m.mesh.materials=(*m.mesh.materials,WATER,SOIL)
    for p in out.shelters:
        pergola.build(m,p)
    for b in out.banks:
        course(m,b)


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
    yield from planting.plant(out)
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

