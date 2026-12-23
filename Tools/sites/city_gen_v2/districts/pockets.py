"""Fit a public reading seat to the end or edge of a narrow walk.

A sliver beyond an existing courtyard cannot take another street wall.
Try a connected recess in an empty, supported part of the strip. Otherwise
try an unused margin of the walk without removing any raised planting.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import atan2, ceil, degrees, dist

import shapely as s

from ..nightlane.metal import cubic
from ..urban_blocks.fabrication import at, bands, inlay
from ..urban_blocks.plans import Axis, edges, union
from . import gardens, grounds, pavements, rainwater, verge
from .promenade import Lane, Pathways, containing, parts
from .verge import hardware, plants


W, D = 1.55, 1.16


@dataclass(frozen=True)
class Perch:
    axis: Axis
    base: object
    lane: Lane
    apron: object
    cut: object
    seed: int


def _space(out):
    g, t = out.ground, out.t
    # A planted bank can be split by a walk. A pool, service platform,
    # post footing, canopy aisle, doorway or queuing space cannot.
    shade = out.shade
    keep = [g.high, g.street_wall, g.fronts, shade, out.spaces, out.bays]
    keep.extend(b.base for b in out.banks if b.role!='green' or b.base.intersects(shade))
    keep.extend(q.queue for q in out.stands)
    keep.extend(q.canopy for q in out.stands)
    keep.extend(a.box(-verge.SIZES[k][0]/2, -1.83, verge.SIZES[k][0]/2, verge.SIZES[k][1])
                for k,a,_ in out.seats)
    keep.extend(grounds.canopy_access(p) for p in out.shelters)
    floor = s.set_precision(g.estate,0.).difference(s.set_precision(union(keep),0.))
    way = g.street.region.intersection(floor.buffer(-.598,quad_segs=3))
    # The access may share an existing incline. The bench, light and
    # planter require a level slab and clearance up to the next storey.
    plain = floor.intersection(g.block.street.plane).intersection(t.space(3.95))
    fixed = union([g.block.street.low,g.clear,t.keep_clear,out.network,out.planters])
    room = plain.difference(s.set_precision(fixed,0.).buffer(.049,quad_segs=3))
    empty = room.difference(s.set_precision(out.collectors,0.).buffer(.049,quad_segs=3))
    return floor,way,room,empty


def _perch(floor, q, link, route, seed):
    lane = Lane('alcove',link.source,tuple(route),1.14,'perch')
    apron = q.box(-.70,-1.25,.70,.03)
    if not floor.covers(lane.pavement) or not floor.covers(apron):
        return
    base = q.box(-W/2,0.,W/2,D)
    cut = lane.pavement.union(apron).union(base).buffer(.11,quad_segs=4)
    return Perch(q,base,lane,apron,cut,seed)


def _ends(floor, way, empty, streets, furniture, beds, seed):
    for face in rainwater.strips(empty,.38,4.8):
        point,r = grounds.inscribed(face)
        if r<.71 or furniture.dwithin(s.Point(point),4.1):
            continue
        aisle = containing(way,point)
        reachable = [l for l in streets if aisle.intersects(l.line)]
        if not reachable:
            continue
        link = min(reachable,key=lambda l:l.line.distance(s.Point(point)))
        end = s.shortest_line(s.Point(point),link.line.intersection(aisle)).coords[-1]
        if dist(point,end)<4.:
            continue
        # Face the first turn on the way back to the street. A fixed
        # orientation in block space can leave the seat facing the parapet.
        approach = Pathways(aisle,{'p':point,'x':end}).route('p','x')
        x,y = approach[1]
        turn = degrees(atan2(y-point[1],x-point[0]))+90.
        for twist in (0.,11.,-11.,24.,-24.):
            q = Axis(*point,turn+twist).subframe(0.,-D/2)
            base = q.box(-W/2,0.,W/2,D)
            start = q.xy(0.,-.85)
            if not empty.covers(base) or not aisle.covers(s.Point(start)):
                continue
            route = containing(aisle.difference(base.buffer(.62)),start)
            if not route.covers(s.Point(end)):
                continue
            # Prefer going around a bed. Where unavoidable, move the
            # kerb inward just enough for a continuous planted edge.
            for extent in (.71,-.32,-.65):
                bank = beds.buffer(extent,quad_segs=3)
                if bank.is_empty:
                    break
                side = containing(route.difference(bank),start)
                if side.covers(s.Point(end)):
                    route = side
                    break
            path = Pathways(route,{'p':start,'x':end}).route('p','x')
            p = _perch(floor,q,link,path,seed)
            if not p or not 2.5<=p.lane.line.length<=36.:
                continue
            removed = p.cut.intersection(beds).area
            if removed<=.465*beds.area:
                yield p.lane.line.length-.25*removed,p
                break


def _bays(room):
    for body in parts(room):
        if body.area<W*D:
            continue
        for a,n in edges(body.simplify(.113)):
            if n<W:
                continue
            count = ceil((n-W)/.85)+1
            for i in range(count):
                x = (i-(count-1)*.5)*max(0.,n-W-.08)/max(1,count-1)
                for y in (.045,.24,.57):
                    q = a.subframe(x,y)
                    if body.covers(q.box(-W/2,0.,W/2,D)):
                        yield q
                        yield q.subframe(0.,D,180.)


def _close(floor, way, room, streets, furniture, beds, drain, seed):
    for q in _bays(room):
        if furniture.dwithin(q.box(-W/2,0.,W/2,D),4.1):
            continue
        if not way.covers(q.line(-.36,-.85,.36,-.85)):
            continue
        head = s.Point(q.xy(0.,-.85))
        for link in streets:
            tail = link.line.interpolate(link.line.project(head))
            depth = -q.local_geometry(tail).y
            run = s.LineString([head,tail])
            if depth<=1.1 or not .43<=run.length<=5.9 or not way.covers(run):
                continue
            p = _perch(floor,q,link,run.coords,seed)
            if p and not beds.intersects(p.cut):
                yield .44*(depth-.85)/run.length-.22*run.length-p.cut.intersection(drain).area,p


def _replant(out, p, empty):
    margins, banks = [], []
    for b in out.margins:
        if not b.base.intersects(p.cut):
            margins.append(b)
            continue
        left = b.base.difference(p.cut)
        if b.garden:
            strips = rainwater.strips(left,.46,1.62)
        else:
            strips = [r for r in parts(left) if r.area>=.94 and not r.buffer(-.16).is_empty]
        for j,body in enumerate(strips):
            margins.append(replace(b,base=body,seed=b.seed+j))
    for b in out.banks:
        if not b.base.intersects(p.cut):
            banks.append(b)
        elif b.role!='green' or b.base.intersects(out.shade):
            return
        else:
            for j,body in enumerate(rainwater.strips(b.base.difference(p.cut),.46,2.)):
                margins.append(rainwater.Margin(body,b.frame,b.seed+j,True))
    # Continue the low garden around the light, only within this bay.
    spare = empty.intersection(p.base.buffer(10.,quad_segs=4)).difference(p.cut)
    for j,body in enumerate(rainwater.strips(spare,.47,2.4)):
        if body.distance(p.base)<=1.2:
            margins.append(rainwater.Margin(body,p.axis,p.seed+j,True))
    trial = replace(out,banks=banks,margins=margins,perch=p)
    if trial.planters.area>=out.planters.area*.51:
        return trial


def _open(out):
    nav = pavements.navigate(out.ground.block,gardens.reserve(out))
    if not nav.entrances or nav.issues or nav.orphans:
        return False
    node = nav.entrances[0].node
    if node is None or any(a.node!=node for a in nav.entrances):
        return False
    if any(q.stop(nav,i).node!=node for i,q in enumerate(out.stands)):
        return False
    return nav.identify(0,out.perch.lane.path[0],'perch').node==node


def fit(out):
    """One recess for a quiet street end or a small through block without seating."""
    gates = len(out.t.entries_used)
    if out.t.plot.area>4000. or gates>2 or (gates>1 and out.seats):
        return out
    floor,way,room,empty = _space(out)
    streets = [l for l in out.ground.street.links if l.kind in ('avenue','lane','shop','return','sill')]
    seed = int(out.town.seed_at('reading seat')*1000000)
    choices = (_ends(floor,way,empty,streets,out.spaces,out.planters,seed),
               _close(floor,way,room,streets,out.spaces,out.planters,out.collectors,seed))
    for group in choices:
        for _,p in sorted(group,key=lambda v:-v[0]):
            trial = _replant(out,p,empty)
            if trial and _open(trial):
                return trial
    return out


def build(m,p):
    """One reading seat with shielded task lighting and a planted windbreak."""
    inlay(m,p.apron,.031,m.slate)
    bands(m,p.apron,.034,[(.047,m.graphite),(.077,m.bronze)])
    q = at(m,p.axis)
    q.box(0.,.576,.066,1.496,1.086,.175,q.graphite,cut=.151,segments=3)
    q.solid(0.,.576,.07,1.473,1.058,.188,cut=.146)
    color = (q.indigo,q.wine,q.blue)[p.seed%3]
    q.taper(0.,.446,0.,1.382,.778,.128,[(.133,.023),(.197,0.),(.344,.014),(.401,.052)],color,n=3)
    q.solid(0.,.451,.302,1.349,.767,.366,cut=.118)
    for i in range(-4,5):
        q.box(i*.124,.061,.259,.088,.034,.143,q.timber,cut=.012)
    q.box(0.,.047,.168,.85,.022,.027,q.warm)
    q.box(0.,.428,.402,1.391,.757,.071,q.timber,cut=.136,segments=3)
    hardware.cushion(q.moved(0.,.39,.425),1.055,.581,.093,color)
    for sign in (-1.,1.):
        f = q.moved(.609*sign,.451)
        f.beam((0.,-.122,.37),(0.,-.119,.694),.102,q.steel)
        f.box(0.,-.01,.668,.11,.522,.068,q.timber,cut=.045)
        f.beam((0.,.204,.354),(0.,.371,1.134),.092,q.brass)
    for n in range(5):
        q.box(0.,.717+.024*n,.55+.129*n,1.313,.089,.109,q.timber,cut=.028)
    q.solid(0.,.772,.775,1.223,.134,.719,cut=.04)
    bed = q.moved(0.,.998,.149)
    z = hardware.trough(bed,1.36,.216,.677,color,cut=.086,n=3)
    for j in range(6):
        plants.rosette(bed,(j-2.5)*.209,0.,z,.082,.612+.097*(j%3),p.seed+11*j,n=13,broad=True)
    post = q.moved(.669,.802)
    post.drum(0.,0.,1.111,.05,.05,1.955,q.graphite,10)
    post.drum(0.,0.,1.111,.062,.062,1.955,-1,8,True)
    for h in (1.155,1.87):
        post.drum(0.,0.,h,.07,.07,.131,q.brass,10)
        post.drum(0.,0.,h,.072,.072,.048,q.arc,10)
    post.cable(cubic((0.,0.,2.04),(-.024,-.032,2.36),(-.594,-.24,2.431),
                     (-.786,-.375,2.255),13),.068,q.brass,8)
    hardware.light(post.moved(-.786,-.375,2.258),.151,cool=bool(p.seed%2))
