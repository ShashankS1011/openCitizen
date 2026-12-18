"""Small public rooms on the clear floor of each built terrace.

Each room has a physical footprint, a visible envelope and one or more ways
in. The three are tested separately. A linden canopy may shade paving. It
must not pass through a roof, and its seat must not close a route across town.
"""
from dataclasses import dataclass
from math import cos, sin, radians
import random

import numpy as np
import shapely as s

from . import network, sheltered
from .canopies import Fixture
from .plan import Axis


PLAZA = Axis(39.,585.,0.)
CAPITOL = 729
SKIP = ('bridge','duct')


def podium():
    """Open the four corners for the walks coming down the sides of the hall."""
    return PLAZA.global_geometry(s.Polygon([
        (-10,-30.8),(10,-30.8),(18.4,-22.4),(18.4,22.2),(10.2,30.4),(-10.2,30.4),
        (-18.4,22.2),(-18.4,-22.4)
    ]))


def seat(a,short):
    # Negative Y faces the guest. Use simple, slightly conservative outlines
    # for clearance accounting. The game itself uses paired triangle proxies.
    if short=='loggia':
        return a.box(-6.25,.745,6.25,1.735)
    if short=='treewell':
        return s.Point(a.x,a.y).buffer(2.57,quad_segs=10)
    if short=='calendar':
        return s.Point(a.x,a.y).buffer(4.336,quad_segs=14)
    if short=='bed':
        return s.union_all([a.box(-3.4,-.86,3.4,.86),a.box(.27,-1.48,2.57,.87),
                            a.box(-2.57,-.87,-.27,1.48)])
    if short=='quay':
        return a.box(-1.694,-.496,1.694,.496)
    raise KeyError(short)


def ground(q,lib):
    if q.kind in SKIP:
        return q.feet(lib.nl)
    if q.kind in ('prop','bench','frontage'):
        return [q.footprint(lib.arts)]
    if q.kind in ('pavilion','seat'):
        return [seat(q.axis,q.key.removeprefix('mr45_'))]
    return []


def test(b,access,works):
    before=access.open
    access.open=before.difference(s.union_all(works).buffer(access.radius))
    try:
        checks=access.test(b.parcels)
        if not access.active or any(not network.acceptable(r,p) for r,p in zip(checks,b.parcels,strict=True)):
            return False
        if any(not sheltered.cross_open(p,access) for p in b.parcels
               if p.key=='bazaar' or p.kind in ('hall','garden')):
            return False
        return True
    finally:
        access.open=before


def underplant(q):
    """The root system, flowers and seat are placed as a single assembly."""
    seed=random.Random(q.address*1739+q.block)
    if q.key=='mr45_treewell':
        yield Fixture(q.block,'meridian_next_linden',q.axis.subframe(0,0,seed.uniform(-178.,178.)),
                      q.z+.799,q.address,'grove')
        count=6
        for t in range(count):
            theta=360.*(t+.5)/count+seed.uniform(-6.,6.)
            r=seed.uniform(1.014,1.128)
            a=q.axis.subframe(0,0,theta).subframe(r,0,seed.uniform(-180.,180.))
            name='iris' if t%3!=2 else 'bay'
            yield Fixture(q.block,'cp36_plant_'+name,a,q.z+.789,q.address,'grove')
    if q.key=='mr45_bed':
        for j,name in enumerate(('iris','bay','rush','bay','rush','bay','iris')):
            a=q.axis.subframe((j-3)*.742,seed.uniform(-.185,.185),seed.uniform(-180.,180.))
            yield Fixture(q.block,'cp36_plant_'+name,a,q.z+.843,q.address,'grove')


def clearance(q,lib):
    k=q.key
    if k=='mr45_treewell':
        # Maximum canopy over all three linden skins and arbitrary yaw.
        return s.Point(q.axis.x,q.axis.y).buffer(3.71,quad_segs=12)
    if k=='mr45_bed':
        return q.axis.box(-3.61,-1.61,3.61,1.61)
    return q.footprint(lib.arts)


def calendar_court():
    yield 'calendar',PLAZA
    for j in (-1,1):
        for k in (-1,1):
            yield 'loggia',PLAZA.subframe(14.25*j,8.72*k,-j*90.)
            yield 'treewell',PLAZA.subframe(8.68*j,19.61*k,45*j*k)
            yield 'bed',PLAZA.subframe(14.54*j,20.38*k,90.)
            yield 'bed',PLAZA.subframe(6.85*j,25.76*k,180. if k<0 else 0.)
            yield 'quay',PLAZA.subframe(10.23*j,6.64*k,-j*90.)
    for j in (-1,1):
        yield 'bed',PLAZA.subframe(9.52*j,0,90.)
        for k in (-1,1):
            yield 'treewell',PLAZA.subframe(6.46*k,11.92*j,30.)
        yield 'quay',PLAZA.subframe(3.42*j,-7.19,180.)
        yield 'quay',PLAZA.subframe(3.42*j,7.19,0.)


def bazaar(b,fittings,lib):
    """Seat the crossing on the four inner corners, then grow vertical
    volumes on the outer roof plates when the headroom allows it.
    """
    for p in b.parcels:
        if p.key!='bazaar':
            continue
        seq=random.Random(p.address*4871)
        cool=b.zone in ('capitol_civic','maritime_harbor','grand_starport')
        tent='mr45_ocean' if seq.random()<(.87 if cool else .32) else 'mr45_awning'
        yield Fixture(b.id,tent,p.axis,b.z,p.address,'shelter')
        hosts=[q for q in fittings if q.address==p.address and q.kind in ('service','workshop')]
        for q in hosts:
            cx,cy=p.axis.local_geometry(s.Point(q.axis.x,q.axis.y)).coords[0]
            data=lib.nl[q.key]
            if abs(cx)-data['width_m']*.5<2.85 or seq.random()<.21:
                continue
            options=[k for k,v in lib.nl.items() if v['family'] in ('roof','upper')
                     and v['width_m']==data['width_m'] and v['bounds_max'][1]<=data['depth_m']]
            seq.shuffle(options)
            for k in options:
                f=Fixture(b.id,k,q.axis,b.z+4.32,q.address,lib.nl[k]['family'])
                top=4.32+lib.nl[k]['bounds_max'][2]
                form=f.footprint(lib.nl)
                if not p.shape.buffer(.002).covers(form):
                    continue
                if b.site.overhead.at(form,b.z+top+.41).size:
                    continue
                high=b.site.overhead.shapes(b.site,b.i,top+.41,min_z=-.25)
                if s.intersects(high,form).any():
                    continue
                yield f
                break


def place(b,access,extra,lib):
    fixed=list(bazaar(b,extra,lib))
    if b.id!=CAPITOL:
        return fixed
    works=[a for q in extra for a in ground(q,lib)]
    walls=b.site.overhead.shapes(b.site,b.i,11.32,min_z=-.45)
    cut=[*s.buffer(walls,.37),*[p.shape.buffer(.92) for p in b.parcels],
         *[p.path for p in b.parcels]]
    for k in ('walks','civic','alleys'):
        cut.extend(b.site.protected[k].overlap(b.plot))
    cut.extend(q.footprint(lib.arts) for q in extra if q.key in lib.arts)
    area=b.plot.intersection(access.surface).difference(s.union_all(cut))
    ordered=[]
    for i,(key,a) in enumerate(calendar_court()):
        f=Fixture(b.id,'mr45_'+key,a,b.z,41000000+i,'pavilion' if key=='loggia' else 'seat')
        need=clearance(f,lib)
        if not area.covers(need):
            raise ValueError(('Capitol sightline conflict',key,a,round(need.difference(area).area,3)))
        area=area.difference(need.buffer(.11))
        works.extend(ground(f,lib))
        ordered.extend((f,*underplant(f)))
    if not test(b,access,works):
        raise ValueError('Blocked Capitol approach')
    return fixed+ordered

