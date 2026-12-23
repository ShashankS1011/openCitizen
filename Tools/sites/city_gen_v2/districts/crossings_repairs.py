"""Last-resort street work inside the selected, staged Meridian district.

An old station can remove a zebra, the two pavements, or one piece of an
approach. Try a new surface marking between opposed entrances on one road
and a supported approach onto its measured station apron. Both require
the same grade and whole-player sweep as an unchanged street.
"""

from __future__ import annotations

from copy import copy
import math
import numpy as np
import shapely as s

from ..quarters import survey
from ..street_surface import lerp
from ..urban_blocks.verify.geometry import Triangles
from . import crossings as c
from .crossings_bends import around
from .crossings_bays import intervening
from .crossings_kerbs import _Joined
from .promenade import Pathways, containing


class _Lane:
    def __init__(self,lane,mark):
        self.lane = lane
        self.mark = mark

    def available(self,near,hard):
        added = self.mark.intersection(near).difference(hard)
        return s.set_precision(self.lane.available(near,hard).union(added),.0001)


def _tactile(arm,t):
    """Small, physically raised plate inset into the existing sidewalk."""
    delta = .86/math.dist(arm.start[0][:2],arm.end[0][:2])
    if not delta<t<1.-delta:
        return None
    return [lerp(arm.curb(q),arm.outside(q),d/arm.pavement,.014)
            for q,d in ((t-delta,.04),(t+delta,.04),(t+delta,.62),(t-delta,.62))]


def _markers(world,plan,decks,a,b):
    """Choose the two ends independently to avoid skew station cutouts."""
    strips = {(arm.a,arm.b):i for i,(arm,_) in enumerate(plan.strips)}
    eligible = {frozenset((tuple(r["p0"]),tuple(r["p1"])))
                for r in survey.chunks(world,"streets") if not r["is_stair"] and not r["is_bridge"]}
    for i,(arm,_) in enumerate(plan.strips):
        j = strips.get((arm.b,arm.a))
        if j is None or frozenset((arm.a,arm.b)) not in eligible:
            continue
        first = [(key,t)for key,t in plan.by_strip[i] if key[0]==a]
        last = [(key,t)for key,t in plan.by_strip[j] if key[0]==b]
        if not first or not last:
            continue
        other = plan.strips[j][0]
        for start,t in first:
            for end,u in last:
                # Begin near the opposed doors. Sample additional bays in
                # deterministic order on either side if the approach is cut.
                for x in sorted((.2,.3,.4,.5,.6,.7,.8),key=lambda k:abs(k-t)):
                    for y in sorted((.2,.3,.4,.5,.6,.7,.8),key=lambda k:abs(k-u)):
                        p,q = arm.curb(x),other.curb(y)
                        line = s.LineString([p[:2],q[:2]])
                        if line.length>arm.road*2.35:
                            continue
                        shape = line.buffer(1.35,cap_style='square')
                        if decks.blocked(shape.buffer(.44)):
                            continue
                        plates = [_tactile(arm,x),_tactile(other,y)]
                        if not all(plates):
                            continue
                        f = (arm.chainage(p)+arm.chainage(q))/(2.*arm.length)
                        centre = tuple(round(v,5) for v in lerp(arm.a,arm.b,f))
                        updated = copy(plan)
                        updated.strips = plan.strips.copy()
                        for idx in (i,j):
                            side,stations = plan.strips[idx]
                            d = side.chainage(side.start[0])
                            span = side.chainage(side.end[0])-d
                            pos = (side.chainage(centre)-d)/span
                            if not .01<pos<.99 or any(abs(k-pos)*span<4. for k in stations):
                                break
                            updated.strips[idx] = side,[*stations,pos]
                        else:
                            graph = updated.network(.255)
                            for _,_,road in graph.routes(start,[end],limit=100.):
                                if centre in road:
                                    yield start,end,road,centre,shape,dict(edges=[p,q],plates=plates)
                                    break

    yield from intervening(world, plan, decks, strips, eligible, a, b, _tactile)


def _posts(district,apron,near):
    """Project the occupied portion of the station hall around its open platform."""
    for i in sorted(district.tree.query(near,predicate='intersects')):
        key,row = district.rows[i]
        if math.dist(row[2:5],apron["origin"])>.02:
            continue
        turn = c.rotation(row)*(row[8] if len(row)==9 else 1.)
        if key in district.calibrated:
            turn = district.calibrated[key][:,None]*turn
        faces = district.assets.proxy(district.files[key])@turn+row[2:5]
        height = faces[:,:,2]
        z = apron["origin"][2]-.026
        keep = (height.max(1)>z+.16)&(height.min(1)<z+1.95)
        lo,hi = faces[:,:,:2].min(1),faces[:,:,:2].max(1)
        mask = (lo<=near.bounds[2:]).all(1)&(hi>=near.bounds[:2]).all(1)
        outline = s.union_all(s.polygons(faces[keep&mask,:,:2]),grid_size=.004)
        yield outline.buffer(.5,quad_segs=3).simplify(.022)


def _ramp(arm,zone,z):
    """Join both sides of a 1.62 m ramp to the precise excavation edge."""
    direction = 1. if zone.covers(s.Point(arm.curb(0.))) else -1.
    travel = np.array([arm.dx,arm.dy])*direction
    length = math.dist(arm.start[0][:2],arm.end[0][:2])
    def strip(t,k):
        return np.asarray(lerp(arm.curb(t),arm.outside(t),k))
    def edge(k):
        line = s.LineString([strip(0.,k),strip(1.,k)])
        hit = line.intersection(zone.boundary)
        if hit.is_empty or hit.geom_type!="Point":
            return None
        return line.project(hit,normalized=True)
    for fraction in (.54,.4,.68):
        offsets = [fraction,fraction-.81/arm.pavement,fraction+.81/arm.pavement]
        if min(offsets)<.015 or max(offsets)>.985:
            continue
        positions = [edge(k) for k in offsets]
        if None in positions:
            continue
        low = positions[0]+direction*5./length
        if not .01<low<.99:
            continue
        knots = []
        for u,k in zip(positions,offsets):
            a = strip(u,k)
            a[2] = z+.028
            a[:2] -= travel*.08
            b = strip(low,k)
            knots.append((a,b))
        (top,bottom),(a,b),(d,e) = knots
        quad = np.array([a,b,e,d])
        if not s.is_ccw(s.LinearRing(quad)):
            quad = quad[::-1]
        if .22<top[2]-bottom[2]<1.7 and s.Polygon(quad).is_valid:
            yield top,bottom,quad


def landing_faces(quad):
    """Two top triangles and a skirt, in the final export's winding."""
    q = np.asarray(quad)
    yield q[[0,1,2]]
    yield q[[0,2,3]]
    down = np.array([0.,0.,float(np.ptp(q[:,2]))+.24])
    for a,b in zip(q,np.roll(q,-1,axis=0)):
        yield [a-down,b-down,b]
        yield [b,a,a-down]


class _Trial:
    """Prove the solid approach before assigning a route to the publisher."""
    def __init__(self,base,quad):
        self.base = base
        self.deck = Triangles()
        self.deck.index_faces(np.array(list(landing_faces(quad))))

    def scene(self,walks):
        return _Joined(self.base.scene(walks),self.deck)


def _profile(route,xy,zone,height,quad,start,end):
    path = [route.a[0,:2],*xy,route.b[0,:2]]
    points = []
    ramp = s.Polygon(quad).buffer(.006)
    slope = s.LineString([start,end])
    for a,b in zip(path,path[1:]):
        for x in np.linspace(a,b,math.ceil(math.dist(a,b)/1.1),endpoint=False):
            if points and math.dist(x,points[-1][:2])<.016:
                continue
            p = s.Point(x)
            z = route.line.interpolate(route.line.project(p)).z
            if zone.covers(p):
                z = height
            if ramp.covers(p):
                t = slope.project(p,normalized=True)
                z = start[2]*(1-t)+end[2]*t
            points.append((*x,z))
    return points[1:]


def _landing(route,plan,lanes,district,apron,centre):
    zone = s.Polygon(apron["ring"])
    z = apron["origin"][2]-.026
    inside = route.line.intersection(zone)
    if inside.length < 2. or abs(inside.centroid.distance(route.line))>5.:
        return
    pad = zone.intersection(route.near)
    posts = s.union_all(list(_posts(district,apron,route.near)))
    hard = route.hard.union(posts)
    # A toe close to a retaining wall may need to turn within a foot.
    for arm,_ in plan.strips:
        strip = s.LineString([arm.curb(0.),arm.curb(1.)])
        if strip.distance(route.line)>2. or not strip.crosses(zone):
            continue
        for top,low,quad in _ramp(arm,zone,z):
            if s.Polygon(quad).distance(route.line)>2.:
                continue
            trial = _Trial(district,quad)
            if route.line.project(s.Point(top))>route.line.project(s.Point(low)):
                top,low = low,top
            for reach in (.26,.82):
                first = route.a[0,:2]+(route.first-route.a[0,:2])*reach/.82
                for margin in (.32,-.65,-1.1,-2.25):
                    area = lanes[margin].available(route.near,s.Polygon()).union(pad.buffer(-.02))
                    room = containing(area.difference(hard),first)
                    goals = dict(first=first,top=top[:2],low=low[:2],last=route.last)
                    if not all(room.covers(s.Point(p)) for p in goals.values()):
                        continue
                    try:
                        ways = Pathways(room,goals)
                        xy = [*ways.route("first","top"),*ways.route("low","last")]
                    except ValueError:
                        continue
                    if s.LineString(xy).distance(s.Point(centre[:2]))>c.CENTRE_TOLERANCE:
                        continue
                    middle = _profile(route,xy,zone,z,quad,top,low)
                    path,why = c._validate(trial,route.a,route.b,middle)
                    if why:
                        continue
                    natural = lanes[0.].available(route.near,s.Polygon()).union(zone)
                    line = s.LineString(np.vstack((route.a[0],middle,route.b[0]))[:,:2])
                    outside = line.difference(natural.buffer(.0004))
                    depth = 0. if outside.is_empty else float(np.max(s.distance(natural,s.points(
                        s.get_coordinates(outside.segmentize(.2))))))
                    yield path,outside.length,depth,dict(ring=apron["ring"],ramp=quad.tolist())


def repair(world,plan,graph,gates,tree,district,cache,decks,lanes,options,a,b):
    """Prefer an existing curb before proposing a new marker or access ramp."""
    existing = around(plan,graph,gates,tree,district,cache,decks,lanes,options)
    if existing is not None:
        return existing
    for start,end,road,centre,marking,details in _markers(world,plan,decks,a,b):
        route = c._Route(start,end,road,gates,tree,district,cache,decks)
        pads = decks.excavated.geometries[decks.excavated.query(route.near)]
        route.hard = route.hard.union(s.union_all(s.buffer(pads,.44,quad_segs=4)))
        active = {m:_Lane(paved,marking) for m,paved in lanes.items()}
        for _,path,length,depth in sorted(route.alternatives(active,centre),key=lambda line:line[0]):
            result,why = c._validate(district,route.a,route.b,path)
            if not why:
                return c._record(start,end,centre,result,length,depth,marking=details)
    for _,_,start,end,road in options:
        centre, = graph.zebra.intersection(road)
        if decks.blocked(s.Point(centre[:2])):
            continue
        for apron in survey.chunks(world,"station_aprons"):
            if not s.LineString(road).intersects(s.Polygon(apron["ring"])):
                continue
            route = c._Route(start,end,road,gates,tree,district,cache,decks)
            for result,length,depth,extra in _landing(route,plan,lanes,district,apron,centre):
                return c._record(start,end,centre,result,length,depth,apron=extra)
    return None
