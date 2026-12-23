"""Fit small uses to the sides of streets after the public routes are solved.

The path to a seat or a stall is part of the pedestrian network. All other
objects must respect it. No part of a prop is allowed to close an existing
shortcut, hang off a quay or rest on a ramp.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import atan2, cos, degrees, dist, floor, radians, sin

import shapely as s

from ..quarters.wards import unit
from ..urban_blocks.plans import Axis, union
from . import gardens, pavements, street_trade as trade, streetgoods, streetlife
from .formation import LIFT
from .promenade import Lane

SIZES = {**streetgoods.SIZES, **streetlife.SIZES}
VISITS = trade.SEATING | {"shrine", "trolley", "sculpture", "haul"}
# Both curb and square seating use the same lane and turning allowances.
FRONTAGES = ('avenue', 'lane', 'return', 'shop')
MIN_SEGMENT, END_RESERVE, TURN = 2.8, 1.28, 1.40
# Demand varies over the day independently of how tidy a street is.
HOURS = {
    "business": (.98,.26), "promenade": (.89,.72), "night": (.42,1.),
    "residential": (.69,.63), "market": (1.,.74), "freight": (.84,.47),
    "foundry": (.76,.58),
}


@dataclass(frozen=True)
class Detail:
    role: str
    axis: Axis
    base: object
    space: object
    branch: Lane | None
    mood: trade.Character

    @property
    def key(self):
        return ("ub49_streetgoods_" if self.role in streetgoods.SIZES else "ub49_streetlife_")+self.role

    @property
    def builder(self):
        bank = streetgoods if self.role in streetgoods.SIZES else streetlife
        return bank.BUILDERS[self.role]


def _clearance(out):
    g, slab = out.ground, out.ground.block.street
    fixed = [g.street_wall, g.clear, out.planters, out.spaces, out.shade, out.collectors,
             slab.low, out.t.keep_clear, *pavements.vestibules(out.town),
             *(p.queue for p in out.stands), *(p.canopy for p in out.stands)]
    if out.yards:
        fixed.extend([out.works,*(p.reserve for p in out.service_lanes)])
    # The whole assembly and its approach need a level slab, including the
    # outer feet of an angled table. Allow for projecting lights and fascias.
    floor = g.estate.intersection(slab.plane).intersection(out.t.space(4.5))
    floor = s.set_precision(floor, 0.).difference(s.set_precision(union(fixed), 0.).buffer(.105, quad_segs=3))
    keep = [g.fronts, g.d.heart.buffer(min(3.2, .28*min(g.d.span))),
            *(p.line.buffer(max(1.13, p.width*.39), quad_segs=4) for p in g.street.links),
            *(p.buffer(1.04,quad_segs=4) for _,p in g.d.original)]
    keep.extend(s.LineString([*(p[:2] for p in e.course), e.seed]).buffer(e.width*.51, quad_segs=4)
                for e in out.t.entries_used.values())
    if out.perch:
        keep.extend((out.perch.lane.pavement, out.perch.apron))
    keep.extend(s.LineString([p[:2] for p in path]).buffer(.94,quad_segs=4)
                for _,path in gardens.promenades(out))
    clear = floor.difference(s.set_precision(union(keep), 0.))
    s.prepare(floor)
    s.prepare(clear)
    return floor, clear


def _runs(out):
    for i, road in enumerate(out.ground.street.links):
        if road.kind not in FRONTAGES:
            continue
        for j, (a, b) in enumerate(zip(road.path, road.path[1:])):
            length = dist(a,b)
            if length < MIN_SEGMENT:
                continue
            # Stable, non-periodic gaps on the two sides of the street.
            key = out.t.bid, road.source, road.finish, i, j
            direction = degrees(atan2(b[1]-a[1], b[0]-a[0]))
            for side in (0,1):
                frame = Axis(*(b if side else a), direction+side*180.)
                count = max(1, floor(length/(6.1+unit(key,side)*3.9)))
                for k in range(count):
                    seed = (*key,side,k)
                    x = END_RESERVE+(length-2*END_RESERVE)*(k+.18+.64*unit(seed,'at'))/count
                    yield seed, road, frame.subframe(x,0.)


def _box(a, left, front, right, back):
    return s.Polygon((a.xy(left,front),a.xy(right,front),a.xy(right,back),a.xy(left,back)))


def _turn(a, role):
    half = SIZES[role][0]*.5 if role in trade.SEATING else .64
    return _box(a, -half, -TURN, half, .03)


def _place(frame, road, role, seed, mood, floor, clear, occupied, *, setback=None):
    w,d,h = SIZES[role]
    visit = role in VISITS
    # Try the roomier side of a walk first. Small service goods can also
    # fit against a wall where a full second rank of tables is impossible.
    near = max(1.28, .403*road.width+.12, 1.87 if visit else 0.)
    angle = (unit(seed,role,"skew")-.5)*(3.+mood.seediness*(11. if visit else 28.))
    if role == "bollard":
        angle = 0.
    # A square may have a measured bay beyond the usual curbside range.
    # The approach must still start on the original street segment.
    if setback is not None and setback < near:
        return
    offsets = ((near+.27+unit(seed,"setback")*1.22, near, near+1.88)
               if setback is None else (setback,))
    for y in offsets:
        a = frame.subframe(0.,y,angle)
        if not s.contains_xy(clear,*a.xy(0., d*.5)):
            continue
        base = _box(a, -w*.5,0.,w*.5,d)
        if not clear.covers(base) or any(p.dwithin(base,.20) for p in occupied):
            continue
        space, branch = base, None
        if visit:
            # A shared approach off the main traffic line with room to
            # separate to the left and right seats at the mouth of the bay.
            turn = _turn(a, role)
            branch = Lane("bay",road.source,(a.xy(0.,-.83),frame.xy(0.,0.)),1.14,"visit")
            space = base.union(turn).union(branch.pavement)
            if not floor.covers(space) or any(p.dwithin(space,.15) for p in occupied):
                continue
        return Detail(role,a,base,space,branch,mood)


def terraces(out):
    """Give the oven, broth shop or dive first chance at a dining terrace.

    Fit the tables before casting the surrounding planter wall. Sightlines
    across an existing entrance take precedence over the nearest food shop.
    Leave the heart of the square free for its later, larger stalls.
    """
    food = [(point,key) for level,point,key,_ in out.town.ports
            if not level and key in ("nl41_broth","tn50_oven","tn50_dive")]
    if not food:
        return []
    floor, clear = _clearance(out)
    occupied = [out.ground.d.hub]
    candidates = []
    for seed,road,frame in _runs(out):
        p = (frame.x,frame.y)
        distance,key,door = min((dist(q,p),key,q) for q,key in food)
        if distance <= 14.:
            candidates.append((distance+3.*unit(seed,"terrace"),key,door,seed,road,frame))
    tables = []
    served = set()
    for _,key,door,seed,road,frame in sorted(candidates,key=lambda r:r[0]):
        if door in served:continue
        mood = trade.sample(out.t,frame.x,frame.y)
        roles = ("coffee","supper") if key=="tn50_oven" or mood.wealth>.65 else ("supper","coffee")
        for role in roles:
            table = _place(frame,road,role,seed,mood,floor,clear,occupied)
            if table:break
        else:continue
        tables.append(table)
        occupied.append(table.space)
        served.add(door)
        # The second seat group shares the address and orientation. It
        # still needs an unobstructed approach of its own.
        for sign in (-1.,1.):
            q = frame.subframe(sign*(SIZES[role][0]+.63),0.)
            if not road.line.dwithin(s.Point(q.x,q.y),.000001):continue
            extra = _place(q,road,role,seed,mood,floor,clear,occupied)
            if extra:
                tables.append(extra)
                occupied.append(extra.space)
                break
    return tables


def plan(out):
    floor,clear = _clearance(out)
    placed, occupied = list(out.details), [p.space for p in out.details]
    count = Counter(p.role for p in placed)
    curb = sum(p.line.length for p in out.ground.street.links)
    # Give the main street first use of corner sites. A quiet service lane
    # favours tools, delivery pallets or refuse, even in a wealthy ward.
    sources = sorted(_runs(out),key=lambda r:(r[1].kind=="shop",unit(r[0],"claim")))
    for seed,road,frame in sources:
        mood = trade.sample(out.t,frame.x,frame.y)
        if unit(seed,"gap") > .45+.43*mood.activity:
            continue
        if any(p.dwithin(s.Point(frame.x,frame.y),2.58) for p in occupied):
            continue
        near_square = out.ground.d.heart.distance(s.Point(frame.x,frame.y))<11.
        service = road.kind=="return" or (road.kind=="shop" and unit(seed,"service")<.19+.55*mood.industry)
        cafe = not service and (mood.family in ("market","night","promenade") or
                                (near_square and mood.industry<.6))
        menu = trade.menu(mood,seed,back=service,cafe=cafe,square=near_square)
        for role in menu[:5]:
            if role in ('recycler','bollard','sculpture','shrine','service'):
                spacing = dict(recycler=85.,bollard=49.,sculpture=218.,shrine=128.,service=95.)
                if count[role]>=max(1,int(curb/spacing[role])):continue
            fit = _place(frame,road,role,seed,mood,floor,clear,occupied)
            if fit:
                placed.append(fit)
                count[role]+=1
                occupied.append(fit.space)
                break
        else:
            continue
        side = trade.companion(role,mood,seed)
        if not side:
            continue
        x = (SIZES[role][0]+SIZES[side][0])*.5+.42+unit(seed,"service gap")*.69
        if unit(seed,"left") < .5:
            x *= -1.
        q = frame.subframe(x,0.)
        # Keep the joining point on the same segment. A projection beyond
        # the end would silently invent a link through a corner.
        if not road.line.dwithin(s.Point(q.x,q.y),.000001):
            continue
        match = _place(q,road,side,(seed,"partner"),mood,floor,clear,occupied)
        if match:
            placed.append(match)
            count[side]+=1
            occupied.append(match.space)
    return placed


def activity(out,first_walk):
    """Use the cushion surface, not the actor origin, for seat placement."""
    t = out.t
    cursor = first_walk
    for number, detail in enumerate(out.details):
        if detail.branch is None:
            continue
        a, mood, role = detail.axis, detail.mood, detail.role

        def slot(use,x,y,height,yaw):
            def point(u,v):
                return [round(float(k),5) for k in t.xyz(*a.xy(u,v),LIFT)]
            angle = radians(t.axis.angle+a.angle+yaw)
            return dict(use=use,point=point(x,y),seat_height=height,
                        approach=point(x,-.83),facing=[round(sin(angle),6),round(-cos(angle),6),0.])

        seats = streetlife.SEATS.get(role,())
        slots = [slot("seat",*seat) for seat in seats] or [slot("stand",0.,-.83,0.,180.)]
        day,night = HOURS[mood.family]
        use = .48+.52*mood.activity
        yield dict(id=f"{t.bid}/bay/{number}",block=t.bid,kind=role,district=t.district,
                   trade=t.climate.trade,wealth=round(mood.wealth,4),seediness=mood.seediness,
                   day=round(use*day,4),night=round(use*night,4),walk=cursor,slots=slots)
        cursor += 1
