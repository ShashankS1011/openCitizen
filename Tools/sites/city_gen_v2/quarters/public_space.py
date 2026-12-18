"""Measure and build the spaces between buildings.

Flat structural terraces are never counted as public space. The report uses
non-overlapping ground polygons on the actual terrace triangles. The existing
elevated line casts a shadow but does not earn a square metre of the lot below.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import hypot, atan2, degrees
from pathlib import Path

import numpy as np
import shapely as s

from . import network
from .plan import Axis, axes
from .reserve import Layer
from .survey import skyline, chunks


def polygons(g, minimum=.03):
    """Small, clean construction polygons on a 1 cm tolerance lattice."""
    if g.is_empty:
        return s.Polygon()
    parts = s.get_parts(s.set_precision(g,.01))
    keep = parts[(s.get_type_id(parts)==3) & (s.area(parts)>=minimum)]
    return s.union_all(keep,grid_size=.01) if keep.size else s.Polygon()


def soften(g, radius):
    """Remove slivers without rounding off an entire architectural corner."""
    if g.is_empty:
        return g
    small = s.set_precision(g,0.).buffer(-radius,quad_segs=1,join_style='mitre',mitre_limit=1.52)
    if small.is_empty:
        return s.Polygon()
    result = small.buffer(radius,quad_segs=1,join_style='mitre',mitre_limit=1.52)
    return polygons(result.intersection(g),max(.15,radius*radius*1.45))


def deck(a,b,width):
    x,y=a[:2]
    dx,dy=b[0]-x,b[1]-y
    length=hypot(dx,dy)
    if length<.01:
        return s.Polygon()
    return Axis(x,y,degrees(atan2(dy,dx))).box(0,-width*.5,length,width*.5)


# Pedestrian promenade, depth of thresholds, paired surface finishes.
COURSES = {
    'east_foundry': (2.93,2.16,'concrete','deck'),
    'neon_underworld': (2.43,1.94,'deck','slate'),
    'grand_starport': (3.49,2.48,'concrete','stone'),
    'capitol_civic': (4.08,3.49,'stone','limestone'),
    'maritime_harbor': (3.11,2.61,'timber','stone'),
    'midtown_residential': (3.16,2.69,'stone','concrete'),
    'hillside_oldtown': (2.78,2.43,'sand','limestone'),
}


@dataclass
class Foot:
    block: int
    site_index: int
    zone: str
    level: float
    orientation: float
    plane: object
    original: object
    parcels: object
    streets: object
    land: object
    circuit: object
    fronts: object
    strip: object
    unplaced: object
    court: object = None
    verge: object = None
    swale: object = None
    piazza: object = None
    platforms: object = None
    plantings: object = None
    beds: tuple = ()

    @property
    def sections(self):
        return dict(structures=self.original, additions=self.parcels, raised_walks=self.streets,
                    promenade=self.circuit, apron=self.fronts, doorways=self.strip,
                    calendar=self.court or s.Polygon(), neighbourhood=self.verge or s.Polygon(),
                    gardens=self.swale or s.Polygon(), squares=self.piazza or s.Polygon(),
                    platforms=self.platforms or s.Polygon(), plantings=self.plantings or s.Polygon())

    def measures(self):
        total = self.plane.area
        sections = self.sections
        area = sum(g.area for g in sections.values())
        if total<=0 or area > total*1.00045+.16:
            raise ValueError((self.block,total,area))
        return dict(block=self.block, district=self.zone, area=round(total,3),
                    **{k:round(v.area,3) for k,v in sections.items()},
                    used=round(area/total,6), clear=round(total-area,3))


class TerracePlan:
    def __init__(self, site, catalog, lots, fixtures):
        self.site=site
        self.lots=lots
        self.fixtures=fixtures
        from .existing import AtGrade
        self.at_grade=AtGrade(site,catalog)
        self.primary=Layer(skyline(site.shells,catalog))
        self.follow=list(chunks(site.world,'alleys'))
        self.lanes=Layer([deck(v['p0'], v['p1'], v['width_m']) for v in self.follow])
        cuts=[]
        for k in ('parks','courtyards'):
            for row in chunks(site.world,k):
                cuts.append(s.Polygon(row['poly']).buffer(.23,join_style='mitre'))
        for k in ('station_cuts','station_aprons'):
            cuts.extend(s.Polygon(row['ring']) for row in chunks(site.world,k))
        for q in chunks(site.world,'interchange_links'):
            cuts.append(deck(q['p0'],q['p1'],q['width_m']+.57))
        for q in chunks(site.world,'terrace_access'):
            cuts.append(deck(q['terrace'],q['pavement'],q['width_m']+.21))
        for pad in site.city['pads']:
            x,y=pad['centre'][:2]
            u,v=pad['nose'][:2]
            w,d=pad['size_m'][:2]
            cuts.append(Axis(x,y,degrees(atan2(v,u))).box(-d*.5-.15,-w*.5-.15,d*.5+.15,w*.5+.15))
        self.cuts=Layer(cuts)

    def streets(self, level, land):
        blocked,active=[],[]
        for j in self.lanes.query(land):
            q = self.follow[j]
            a,b = q['p0'],q['p1']
            z = min(a[2],b[2])-level
            # Flat lanes already have a +6cm surface. Stepped runs that
            # dip below this particular terrace do not earn credit here.
            if z>=-.049 and not q.get('is_stair'):
                active.append(self.lanes.shapes[j])
            if max(a[2],b[2])-level>-.17:
                blocked.append(self.lanes.shapes[j])
        return s.union_all(active),s.union_all(blocked)

    def concrete(self,index):
        site=self.site
        block=site.blocks[index]
        bid=block['block_id']
        zone=block['district']
        z=block['z']
        width,depth,_,_=COURSES[zone]
        plots=self.lots.get(bid,())
        # Never bridge a station opening. The occupied outlines are disjoint
        # in the report, even when one landing meets an earlier porch.
        plane=polygons(network.bearing(block).intersection(site.poly[index]),.005)
        contours=s.set_precision(plane,0.)
        outside=contours.buffer(-.21,join_style='mitre',mitre_limit=1.45)
        buildings=polygons(s.union_all(self.primary.overlap(plane)).intersection(plane))
        extra=polygons(s.union_all([p.shape for p in plots]).intersection(plane).difference(buildings))
        bodies=buildings.union(extra)
        active,blocked=self.streets(z,plane)
        streets=polygons(active.intersection(plane).difference(bodies))
        public=plane.difference(bodies.union(streets))
        decks=polygons(public.intersection(s.union_all(list(self.at_grade.platforms(z,plane)))))
        planted=polygons(public.difference(decks).intersection(s.union_all(self.at_grade.planted(z,plane))))
        from .pocket_gardens import designs, treated
        pockets=tuple(designs(site,index,self.at_grade,plane))
        works=treated(pockets,self.fixtures.get(bid,()))
        swale=polygons(works.intersection(public).difference(decks.union(planted)))
        open_space=outside.difference(s.union_all([bodies,decks,planted]))
        # Block out all *drawn* structural surfaces, including deck edges
        # that occupy only part of the street section on a hill.
        leave=s.union_all([blocked.buffer(.034,join_style='mitre'),*self.cuts.overlap(plane)])
        available=polygons(open_space.difference(leave),.46)
        rim=contours.buffer(-width,join_style='mitre',mitre_limit=1.45)
        from .street_rooms import CAPITOL,podium
        court=s.Polygon()
        if bid==CAPITOL:
            court=polygons(available.intersection(podium()))
            if court.area<podium().area*.99:
                raise ValueError('Lost an entrance to the calendar court')
            available=polygons(available.difference(court))
        circuit=soften(available.difference(rim),.38)
        # Courtyard aprons follow the real contours of the facades, including
        # steps back from the pavement, instead of a second, smaller lot.
        trim=bodies.buffer(depth,join_style='mitre',mitre_limit=1.44)
        interior=available.difference(circuit)
        fronts=soften(interior.intersection(trim),.32)
        mouths=[]
        for p in plots:
            if p.route:
                mouths.extend(p.mouth(k).box(-.08,-1.61,4.45,1.61) for k in (False,True))
            if p.through and not p.route:
                mouths.append(p.axis.box(-1.56,-p.depth*.5-4.,1.56,p.depth*.5+4.))
            if p.kind in ('hall','garden'):
                mouths.append(p.axis.box(-p.width*.5-3.44,-1.55,p.width*.5+3.44,1.55))
        left=interior.difference(fronts)
        strip=soften(left.intersection(s.union_all(mouths)),.28) if mouths else s.Polygon()
        unplaced=polygons(left.difference(strip),.1)
        return Foot(bid,index,zone,z,axes(site,index)[0].angle,plane,buildings,
                    extra,streets,available,circuit,fronts,strip,unplaced,court,
                    platforms=decks,plantings=planted,swale=swale,beds=pockets)


def overview(rows):
    sums=Counter()
    for r in rows:
        for key,v in r.items():
            if key not in ('block','district','used'):
                sums[key]+=v
    ratio=np.array([r['used'] for r in rows])
    count=len(rows)
    return dict(blocks=count,designed=round(1-sums['clear']/sums['area'],5),
                buildings=round((sums['structures']+sums['additions'])/sums['area'],5),
                median=round(float(np.median(ratio)),5),
                under80=int(np.count_nonzero(ratio<.8)),under70=int(np.count_nonzero(ratio<.7)),
                **{k:round(v,1) for k,v in sums.items()})

