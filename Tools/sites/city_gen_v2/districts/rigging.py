"""Carry power across a public lane between two real structural members.

Feed a stall from the opposite spandrel, or use two existing canopy uprights
to hang lights above the route. Connections are found after the last garden
is planted. They do not introduce freestanding poles on the pedestrian floor.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil, dist, floor, atan2, degrees

import shapely as s

from . import public_art

from ..urban_blocks.plans import Axis, edges, union
from . import planting
from .verge import tea


@dataclass(frozen=True)
class Socket:
    frame: Axis
    base: float
    row: int

    @property
    def xy(self):
        return self.frame.x, self.frame.y

    @property
    def wall(self):
        return self.row < 0

    def faces(self, other):
        if not self.wall:
            return True
        x, y = other.xy
        c, u = self.frame.rotation
        return (x-self.frame.x)*u - (y-self.frame.y)*c > .59*dist(self.xy,other.xy)


@dataclass(frozen=True)
class Span:
    a: Socket
    b: Socket
    style: str
    seed: float

    @property
    def line(self):
        return s.LineString((self.a.xy, self.b.xy))

    @property
    def length(self):
        return dist(self.a.xy, self.b.xy)

    @property
    def axis(self):
        x, y = self.a.xy
        u, v = self.b.xy
        return Axis(x, y, degrees(atan2(v-y,u-x)))


def brackets(shape):
    """The structural fascia between street ceiling and upper walk."""
    for i, (pose, width) in enumerate(edges(shape)):
        if width < 1.82:
            continue
        count = ceil(width/3.9)
        for j in range(count):
            yield Socket(pose.subframe(width*((j+.5)/count-.5),0.), 4.76, -i-1)


def masts(out):
    # The sleeves replace the cap on the final 8 cm of the specified posts.
    # Both end positions of a single roof have the same row identifier.
    for i, stand in enumerate(out.stands):
        if stand.key.endswith(('_tea', '_produce')):
            for sign in (-1., 1.):
                yield Socket(stand.axis.subframe(sign*1.43,.58),3.75,i)
    for i, (key, frame, _) in enumerate(out.seats, len(out.stands)):
        if key == 'ub49_verge_tea':
            for x in (-tea.HALF, tea.HALF):
                yield Socket(frame.subframe(x,1.673),tea.sail(x,.896)[2]-.04,i)
        if key == 'ub49_verge_service':
            for x in (-1.172,.996):
                yield Socket(frame.subframe(x,1.391),2.39,i)


def select(sockets, sky, roofs, walks, hub, seed, style, limit):
    """Solve possible runs in plan. The lowest point clears the whole route."""
    for shape in (sky, roofs, walks, hub):
        s.prepare(shape)
    sites = [s.Point(*p.xy) for p in sockets]
    index = s.STRtree(sites)
    candidates = []
    for i, a in enumerate(sockets):
        for j in sorted(index.query(sites[i],predicate='dwithin',distance=23.)):
            if i >= j:
                continue
            b = sockets[j]
            if a.row == b.row or dist(a.xy, b.xy) < 4.2 or not a.faces(b) or not b.faces(a):
                continue
            run = Span(a,b,style,seed('sag',i,int(j)))
            n, base = run.length, run.axis
            over = base.line(1.26,0.,n-1.26,0.)
            if not walks.intersects(over):
                continue
            # The fixture must face the walk, not cut across the very end
            # of it. Allow modest asymmetry for a stoop beside a long lane.
            central = walks.intersects(base.line(.30*n,0.,.70*n,0.))
            if not central and not hub.intersects(over):
                continue
            if not sky.covers(base.box(-.12,-.41,n+.12,.41)):
                continue
            if roofs.intersects(base.box(.42,-.28,n-.42,.28)):
                continue
            if roofs.intersects(base.box(.12,-.074,n-.12,.074)):
                continue
            weight = 1.5*central + .78*(a.wall != b.wall) + .48*(a.wall and b.wall)
            weight += .67*hub.intersects(over) - abs(n-10.)*.108 + .73*seed('run',i,int(j))
            candidates.append((-weight, i, int(j), run))
    chosen = []
    for _, _, _, run in sorted(candidates):
        if any(run.line.distance(p.line)<4.85 for p in chosen):
            continue
        chosen.append(run)
        if len(chosen) >= limit:
            break
    return chosen


def plan(out):
    g = out.ground
    sockets = [*masts(out), *brackets(g.high)]
    if len(sockets) < 2:
        return []
    # An overhead traverse can pass a low awning. The hoist, sculpture,
    # trees, planted arbors and upper stairs each own their airspace.
    forbidden = [p.reserve for p in out.shelters]
    forbidden.extend(q.canopy for q in out.stands if q.key.endswith('_hoist') or q.key in public_art.EXHIBITS)
    forbidden.extend(s.Point(a.x,a.y).buffer(3.) for key,a,_ in planting.plant(out)
                     if key == planting.LINDEN)
    forbidden.extend(q.base for q in out.machines)
    forbidden.extend(q.canopy for q in out.cafes)
    forbidden.extend(l.recess for wing in g.block.wings for l in wing.flights)
    sky = g.d.site.space(5.65)
    if forbidden:
        sky = sky.difference(union(forbidden).buffer(.19))
    if sky.is_empty:
        return []
    climate = out.t.climate
    style = ('night' if out.t.district == 'neon_underworld' else
             'glass' if out.profile in ('park', 'water') else
             'dock' if out.profile == 'yard' or climate.industry > .67 else
             'glass' if climate.wealth > .72 else 'night')
    count = min(11, 1+floor(out.network.area/(255. if style == 'glass' else 160.)))
    return select(sockets,sky,g.high,out.network,g.d.hub,out.town.seed_at,style,count)
