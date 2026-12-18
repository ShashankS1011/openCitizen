"""A smaller second street grid in the residual interstices.

Earlier stages start from street fronts. This stage starts from the rear of
those properties. Cut around each actual door, pier and existing accessible
plot, including bisections left open for cross traffic. No fraction-of-lot
stop condition. A separate accessibility test can veto any group of houses.
"""

from collections import Counter
from functools import lru_cache
from math import floor
import random

import numpy as np
import shapely as s

from . import courts, ribbons, sheltered
from .plan import Parcel


def reservation(b, fixtures, lib):
    protected = []
    for key in ('civic','walks','alleys'):
        protected.extend(b.site.protected[key].overlap(b.plot))
    # Keep open the view over arrival barriers. Reserve room for planting
    # beside them, and the historical sight line across the palace front.
    if b.id == 729:
        protected.append(s.box(30.,407.,50.,630.))
        protected.append(s.box(17.35,551.88,60.65,619.13))
    for q in fixtures:
        if q.key in lib.arts:
            protected.append(q.footprint(lib.arts).buffer(.42,join_style='mitre'))
    protected.extend(p.path for p in b.parcels)
    return s.union_all(protected)


def unclaimed(b, reserve, access, height, margin, frontage):
    walls = b.site.overhead.shapes(b.site,b.i,height+.37,min_z=-.76)
    parts = [*walls,*[p.shape for p in b.parcels]]
    if parts:
        reserve = reserve.union(s.union_all(
            s.buffer(parts,margin,join_style='mitre',mitre_limit=1.45)))
    # Don't build up to the very edge of a drop. Allow for the coping
    # and enough distance to return to a side entrance.
    edge = 1.46 if frontage else 1.35
    area = b.plot.intersection(access.surface).buffer(-edge,join_style='mitre')
    land = area.difference(reserve).difference(access.grade.body)
    if not b.avenue.is_empty:
        land = land.difference(b.avenue.buffer(-.47 if frontage else -.95))
    return land


def eligible(b, access, q, walls):
    if not access.open.covers(q.path):
        return False
    if walls.query(q.path,predicate='intersects').size:
        return False
    return True


def variations(b, pitch, choices, used, stream):
    scored = []
    civic = b.zone == 'capitol_civic'
    for q in choices:
        key = q['id']
        score = stream.random()
        score += .41*(q['family'] in courts.PREFERRED[b.zone])
        score -= .46*used.get(key,0)
        score += .33*q.get('through',False)
        score += .78*(pitch==(q['height_m']>21.66))
        if civic and b.id==729 and q['height_m']>22.:
            score -= 1.1
        if b.zone in q.get('districts',()):
            score += .68
        scored.append((score,key,q))
    return [q for _,_,q in sorted(scored,reverse=True)]


@lru_cache(maxsize=800)
def partitions(available, widths, count=3):
    if count==0:
        return ((),)
    result = [()]
    for w in widths:
        if w<=available:
            result.extend((w,*row) for row in partitions(available-w,widths,count-1))
    return tuple(result)


def rows(b, axes, land, portfolio, stream):
    """Generate continuous building lines with one common depth."""
    preferred = [b.plot.boundary]
    preferred.extend(b.site.protected['alleys'].overlap(b.plot))
    preferred.extend(b.site.protected['walks'].overlap(b.plot))
    if not b.avenue.is_empty:
        preferred.append(b.avenue)
    streets = s.GeometryCollection(preferred)
    schemes = {}
    for lot in portfolio:
        schemes.setdefault(lot['depth_m'],set()).add(lot['width_m'])
    depths = sorted(schemes)
    minimum = min(t['width_m'] for t in portfolio)
    for piece in s.get_parts(land):
        if piece.area < minimum*min(depths):
            continue
        for a in axes:
            for run in ribbons.scan(a.local_geometry(piece),a,[d+.04 for d in depths],minimum,.44,4):
                depth = max(d for d in depths if d+.02<run.depth)
                options = partitions(floor(min(run.width,44.)),tuple(sorted(schemes[depth])))
                layouts = [r for r in options if r]
                if not layouts:
                    continue
                row = max(layouts,key=lambda r:sum(r)+stream.uniform(0,1.)+(len(set(r))-1)*.83)
                span = sum(row)
                for edge in ([-1,1] if span+1.9<run.width else [0]):
                    for facing in (False,True):
                        origin = run.seat(span,0.,edge,facing)
                        front = origin.line(-span*.42,0,span*.42,0)
                        merit = span*depth*.46+min(8,span)*.35 - min(streets.distance(front),10)
                        yield merit+stream.random()*2.77,origin,depth,row


def fill(b,access,fixtures,lib,portfolio,height,small=False):
    if not portfolio or not access.entries or b.plot.area<117:
        return []
    seed = random.Random(7280073 + b.id*1093+int(small))
    protect = reservation(b,fixtures,lib)
    margin = .55 if small else .74
    free = unclaimed(b,protect,access,height,margin,not small)
    minimum = min(v['depth_m'] for v in portfolio)
    if free.is_empty or free.area<minimum*min(q['width_m'] for q in portfolio) or free.buffer(-minimum*.49).is_empty:
        return []
    stock = {}
    for proposal in portfolio:
        stock.setdefault((proposal['width_m'],proposal['depth_m']),[]).append(proposal)
    axes = [frame.subframe(0.,0.,a) for frame in b.frames for a in (0,90)]
    pending = sorted(rows(b,axes,free,portfolio,seed), key=lambda row:-row[0])
    s.prepare(free)
    used = Counter(q.key for q in b.parcels)
    result = []
    positions={}
    limit=1+int(b.plot.area>11500)+int(b.plot.area>33500)
    for _, origin, d, options in pending:
        w = sum(options)
        if not free.covers(origin.box(-w*.5,0.,w*.5,d)):
            continue
        # The garden cross, station forecourt and side entries are known
        # clear. Only place new entrances opening onto a usable public way.
        pitch = seed.random() < (.55 if b.zone in ('neon_underworld','midtown_residential') else .29)
        line = []
        start = -w*.5
        for width in options:
            pose = origin.subframe(start+width*.5,d*.5)
            start += width
            for q in variations(b,pitch,stock[(width,d)],used,seed):
                key=q['id']
                if small and (used.get(key,0)>=limit or any(
                        (pose.x-x)**2+(pose.y-y)**2<42.**2 for x,y in positions.get(key,()))):
                    continue
                if small and any(p.key==key for p in line):
                    continue
                p = Parcel(b.id,key,pose,b.z,width,d,q['height_m'],kind='front' if small else 'court',
                           through=q.get('through',False),zone=b.zone)
                if eligible(b,access,p,b.outlines):
                    line.append(p)
                    used[p.key]+=1
                    break
        if not line:
            continue
        # A new row may sever a link to a landing. Prove reachability by
        # flooding again, including every shop and both ends of every lane.
        n = len(b.parcels)
        b.parcels.extend(line[:-1])
        ok = sheltered.four_way(b,access,line[-1])
        del b.parcels[n:]
        if not ok:
            used.subtract(p.key for p in line)
            continue
        b.add(line,gap=margin)
        result.extend(line)
        for p in line:
            positions.setdefault(p.key,[]).append((p.axis.x,p.axis.y))
        free = free.difference(s.union_all([q for p in line for q in (
            p.path,p.shape.buffer(margin,join_style='mitre'))]))
        s.prepare(free)
    return result


def close_edges(b,access,fixtures,lib):
    # Earlier stages have already seated the large courtyards. Admit
    # actual small workshops and through halls in the narrow remainder.
    stock = [q for w in (8,10,14,16,20) for q in lib.court[w]]
    extra = fill(b,access,fixtures,lib,stock,max(q['height_m']for q in stock))
    if lib.frontage:
        extra += fill(b,access,fixtures,lib,lib.frontage,max(q['height_m']for q in lib.frontage),True)
    return extra
