"""Use the actual solid planes on retained buildings as mounting surfaces.

A street can turn along the side or the back of an existing room. Extract
only wide, planar, opaque, outward-facing faces. A hole in the old mesh, a
window surround, a projecting pipe or a balcony all break up the new cladding.
The reusable kit is exported once per source building and finish.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import floor,ceil
from collections import defaultdict
from hashlib import sha1

import numpy as np
import shapely as s

from ..walkin_survey import read_triangles
from ..quarters import survey,renewal
from ..quarters._envelope_geometry import checked
from ..quarters.wards import unit
from ..urban_blocks.fabrication import at,CONCRETE,GRATE
from ..urban_blocks.plans import Axis
from .promenade import parts
from .bridges import reservation


@dataclass(frozen=True)
class Facet:
    pose:Axis
    span:float
    low:float
    high:float
    ordinal:int


@dataclass(frozen=True)
class Shell:
    row:int
    key:str
    pose:tuple


@lru_cache(1)
def plots():
    table=defaultdict(list)
    city=survey.load()
    parts_,_=survey.instances(city)
    registry=renewal.load()
    start=city['counts']['procedural_ground_chunks']
    stop=start+city['stage3_buildings_alleys_report']['total_buildings']
    for i in range(start,stop):
        k,r=parts_[i]
        if len(r)!=6:continue
        table[registry.block(i)].append(Shell(i,k,tuple(r[2:6])))
    return table


def kept(b):
    p=b.district.parcel
    for item in plots().get(b.id,()):
        if item.row not in p.removed:yield item


def sheets(g):
    """Split a clipped outline into rectangles without spanning an opening."""
    candidates=[]
    for p in parts(g):
        x,y,a,b=p.bounds
        if a-x<1.68 or b-y<1.98:continue
        if p.area>=(a-x)*(b-y)*.998 and p.buffer(.003).covers(s.box(x,y,a,b)):
            yield x,y,a,b
            continue
        # Doorways, window frames and ledges should continue to break the
        # run even inside a containing rectangle.
        for axis in (0,1):
            points=sorted({round(pt[axis],3) for ring in (p.exterior,*p.interiors)for pt in ring.coords})
            for i,k in enumerate(points[:-1]):
                for l in points[i+1:]:
                    if l-k<1.74:continue
                    window=s.box(k,y,l,b) if axis==0 else s.box(x,k,a,l)
                    for v in parts(window.intersection(p)):
                        x0,z0,x1,z1=v.bounds
                        if x1-x0<1.68 or z1-z0<1.98:continue
                        q=s.box(x0+.003,z0+.003,x1-.003,z1-.003)
                        if p.covers(q):candidates.append(q)
    used=[]
    for q in sorted(candidates,key=lambda p:(-p.area,p.bounds)):
        if any(q.intersection(a).area>.002 for a in used):continue
        yield q.bounds
        used.append(q)


@lru_cache(4)
def sources(folders=()):
    from .habitat import measured_catalogue
    return measured_catalogue(folders)


@lru_cache(None)
def carrier(key, folders=()):
    # Measuring an artist's newer export can hide a real door on an older
    # cooked building. Apply the same source selection as the street survey.
    return checked(sources(folders).get(key, {}))


@lru_cache(None)
def planes(key, folders=()):
    if not key.startswith(('cdi_interior_','cdi2_interior_','cdi3_interior_',
                           'cg1_dispatch_control_','cdi3_harbor_maritime_','ms01_arcade')):
        return ()
    path=carrier(key,folders)
    if not path or key=='cdi2_interior_underground_tram_station_24m':return ()
    xyz=read_triangles(path.read_bytes())
    normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    found=[]
    for j,sign,angle in ((0,1,90.),(0,-1,-90.),(1,1,180.),(1,-1,0.)):
        ii=1-j
        out=xyz[:,:,j]*sign
        horizontal=xyz[:,:,ii]*(sign if j==0 else -sign)
        z=xyz[:,:,2]
        height=z.max(1)
        depth=out.max(1)
        big=(normal[:,j]*sign>4.41)&(np.ptp(out,axis=1)<.002)&(depth>out.max()*.56)&(height>2.6)
        levels=np.round(depth[big],3)
        if not len(levels):continue
        for distance in sorted(set(map(float,levels)),reverse=True):
            face=big&(abs(depth-distance)<.0013)
            area=s.union_all(s.polygons(np.stack([horizontal[face],z[face]],axis=-1)),grid_size=.001)
            if area.area<9:continue
            # Mask *all* existing trim and mechanical parts outside that
            # plane. Conservative strips keep the service interval visible.
            u,_,v,top=area.bounds
            area=area.intersection(s.box(u,.166,v,top))
            project=(depth>distance+.008)&(height>.102)&(z.min(1)<top+.06)
            x=horizontal[project]
            y=z[project]
            if len(x):
                xy=np.round(np.column_stack([x.min(1)-.028,y.min(1)-.048,x.max(1)+.028,y.max(1)+.048]),3)
                # Reduce ornamental faces to their contiguous cover before
                # doing an exact subtraction against a wall.
                if len(xy)>15000:continue
                occupied=s.union_all(s.box(*np.unique(xy,axis=0).T),grid_size=.001)
                area=area.difference(occupied)
            root=Axis(distance*sign if not j else 0.,distance*sign if j else 0.,angle)
            for poly in parts(area):
                if len(poly.exterior.coords)>108 or sum(len(x.coords)for x in poly.interiors)>64:
                    continue
                for x,y,a,b in sheets(poly):
                    if a-x<1.89 or b-y<2:continue
                    pose=root.subframe((x+a)/2.,0.)
                    found.append(Facet(pose,a-x-.054,y+.021,b-.021,len(found)))
    return tuple(found)


def name(key,style):
    return 'ub49_casing_'+sha1(key.encode()).hexdigest()[:10]+str(style)


def installed(b):
    for host in kept(b):
        walls=planes(host.key,b.district.parcel.sources)
        if not walls:continue
        style=int(unit(host.key,host.row,b.id,'side')*3.)
        mounted=reservation.walls(host,walls,b.district.parcel.sources)
        if not mounted:continue
        label=name(host.key,style)
        if mounted!=walls:
            label=reservation.key_for(label,mounted)
        yield host,style,label,mounted



@lru_cache(1)
def hall_kits():
    from . import lofts,sorting
    return {module.HOST:{
        'ub49_'+tag:(build,module.BOUNDS[tag]if tag in module.BOUNDS else module.BOUNDS['ub49_'+tag])
        for tag,build in module.fittings()} for module in (lofts,sorting)}


@lru_cache(1)
def overhead():
    import json
    path=survey.GEOMETRY
    structure=json.loads(path.read_bytes())
    wires=[]
    for line in survey.chunks(structure,'rail_splines'):
        if len(line['points'])>1:
            wires.append(s.LineString([pt[:2]for pt in line['points']]).buffer(
                .5*line.get('deck_width_m',10.6)+.65))
    return s.STRtree(wires)


def halls(d):
    """Select several repeatable structural upgrades across a street.

    Retain each hall's original address, foundation, hull and interaction
    mesh. Reserve the full projections of the new roof before laying out
    the next-door building. Give precedence to the existing elevated line.
    """
    for shell in plots().get(d.site.bid,()):
        kit=hall_kits().get(shell.key)
        if not kit or shell.row in d.parcel.removed:continue
        names=tuple(kit)
        # A phase by building family keeps adjoining bays from all showing
        # the same silhouette. The same host always produces the same art.
        station=round((shell.pose[0]+shell.pose[1])/120.)
        name=names[(station+int(unit(shell.key,'works')*len(names)))%len(names)]
        method,(lo,hi)=kit[name]
        x,y,z,yaw=shell.pose
        q=Axis(x,y,yaw).box(*lo[:2],*hi[:2])
        if len(overhead().query(q,predicate='intersects')):continue
        if not d.site.plot.buffer(2.32).covers(d.site.axis.local_geometry(q)):continue
        fit=reservation.hall(shell,name,d.parcel.sources)
        if fit:
            yield shell,*fit,d.site.axis.local_geometry(q)


def accept(d):
    from dataclasses import replace
    ready=tuple(halls(d))
    if not ready:return d
    form=s.union_all([shape for _,_,_,shape in ready]).buffer(.197,quad_segs=2)
    p=d.parcel
    return replace(d,parcel=replace(p,overhead=p.overhead.difference(form),
                loose=p.loose.difference(form),upper=p.upper.difference(form)))

