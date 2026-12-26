"""Publish measured walks through a complete ordinary block."""
from __future__ import annotations

from copy import copy
from functools import cached_property
from math import dist, isfinite

from scipy.sparse.csgraph import dijkstra

from ..quarters import renewal
from ..urban_blocks.plans import PITCH
from ..urban_blocks.interiors import rooms
from ..urban_blocks.sections import catalogue
from ..urban_blocks.routes import Ways
from .pavements import navigate
from .construction import poses
from . import gardens, streetscape, vendors
from .formation import LIFT,landing


class StreetWays(Ways):
    """Keep a ground-floor route to public counters even on stacked blocks."""

    @cached_property
    def pavement(self):
        # Reuse all the triangulated floor cells, occupancy and stall sills.
        # Remove only the inter-floor and interior shortcut arcs from this
        # search. Other routes, including stair and gallery probes, stay 3D.
        level = copy(self)
        graph = self.graph.copy()
        for a,b in self.flight.keys() | self.indoor.keys():
            if a<b:
                graph[a,b] = 0.
        graph.eliminate_zeros()
        level.dist,level.prev,level.source = dijkstra(
            graph,directed=False,indices=self.seed,return_predecessors=True,min_only=True)
        return level

    def route(self,node,source=None):
        path = super().route(node,source)
        if source is None and node.level==0 and node.label.endswith(' booth') and any(z for _,_,z in path):
            floor = self.pavement
            if not isfinite(floor.dist[self.vertex(node)]):
                raise ValueError(('no ground route to booth',node.label))
            return Ways.route(floor,node)
        return path


def _graded_routes(links):
    """Give every spur on a through lane its own pavement height sample.

    The grade survey otherwise samples near ramps only. A single long
    chord to the next turn can miss the actual branch height by millimetres.
    Use exact local centres before the site transform and 5-decimal export.
    The floor is sampled again and the resulting walks are collision tested.
    """
    ends = sorted({tuple(lane.path[-1]) for lane in links})
    for lane in links:
        route = lane.route()
        steps = [route[0]]
        for a,b in zip(route,route[1:]):
            dx,dy = b[0]-a[0],b[1]-a[1]
            length = dist(a[:2],b[:2])
            knots = []
            if length>.002:
                for x,y in ends:
                    u,v = x-a[0],y-a[1]
                    at = (dx*u+dy*v)/length
                    if .001<at<length-.001 and abs(dx*v-dy*u)<1.e-8*length:
                        knots.append((at,(x,y,a[2])))
            steps.extend(p for _,p in sorted(knots))
            steps.append(b)
        yield lane,steps


def entries(g,branches=()):
    """Street toe, public landing, then the first measured path centre."""
    for k,p in g.d.site.entries_used.items():
        yield 'entrance '+str(k),(*p.course,(*p.seed,0.))
    for k,line in g.d.original:
        yield 'existing '+k,tuple((*p,0.)for p in line.coords)
    for lane,steps in _graded_routes([*g.street.links,*branches]):
        yield lane.kind+' '+lane.source+' '+lane.finish,steps


def inside(block):
    """Dedicated paths through galleries, side doors and narrow shop aisles."""
    for e in block.town.homes:
        if e.role not in ('court','suite'):continue
        plan=catalogue()[e.key]
        for r in plan['routes']:
            route=[]
            for x,y,h in r['points']:
                route.append((*e.axis.xy(x,y),e.level*PITCH+h))
            if e.role=='suite':
                # The room starts just past its door plane, the public
                # route ends one stride before. Include the entire sill.
                x,y,_=r['points'][0]
                where=min(plan['exits'],key=lambda q:dist(q['point'][:2],(x,y)))
                u,v,_=where['facing']
                sx,sy,_=where['point']
                route.insert(0,(*e.axis.xy(sx+1.06*u,sy+1.06*v),e.level*PITCH))
                if r['role']=='corner':
                    x,y,_=r['points'][-1]
                    end=min(plan['exits'],key=lambda q:dist(q['point'][:2],(x,y)))
                    u,v,_=end['facing']
                    sx,sy,_=end['point']
                    route.append((*e.axis.xy(sx+1.06*u,sy+1.06*v),e.level*PITCH))
            yield e.plot+' '+e.key+' '+r['role'],route


def document(g,extra=None,additional=(),placements=None):
    b=g.block
    if b.outside:
        guards=gardens.reserve(b.outside)
        for level,volumes in (extra or {}).items():
            guards.setdefault(level,[]).extend(volumes)
        extra=guards
        additional=(*gardens.promenades(b.outside),*additional)
    nav=navigate(b,extra)
    if nav.issues or nav.orphans:
        raise ValueError(('unreachable destination',b.id,nav.issues[:4],nav.orphans[:3]))
    if len({p.node for p in nav.entrances})>1:
        raise ValueError(('disconnected streets',b.id))
    if b.outside:
        for i, stand in enumerate(b.outside.stands):
            landing_node = stand.stop(nav, i)
            if landing_node.node != nav.entrances[0].node:
                raise ValueError(('disconnected square',b.id,stand.key))
            nav.destinations.append(landing_node)
    edges=StreetWays(nav)
    walks=[]
    labels=[]
    counters=[]
    removed=g.d.parcel.removed
    retired=renewal.load().retire({b.id:removed}).rows if removed else ()
    def add(group,label,seq):
        if label.startswith('entrance '):
            gate=g.d.site.entries_used[int(label.split()[-1])]
            seq=list(landing(gate))
            seq.extend(b.street.lift([(*gate.seed,0.)]))
        elif group==4:
            seq=[(x,y,z+LIFT)for x,y,z in seq]
        else:seq=b.street.lift(seq)
        flat=[round(float(v),5)for pt in seq for v in g.d.site.xyz(*pt)]
        if len(flat)<6:raise ValueError(('short walk',b.id,group,label))
        walks.append([b.id,group,*flat])
        labels.append(label)
    walks_outside = list(edges.survey())
    walks_inside = list(inside(b))
    rooms_open = [(e,path) for e,role,width,path in rooms(b.town,0) if role=='booth']
    for name,route in walks_outside:add(14,name,route)
    perch = getattr(b.outside,'perch',None)
    branches = (perch.lane,) if perch else ()
    activity = []
    if b.outside:
        branches = (*branches,*b.outside.service_lanes,*(p.branch for p in b.outside.details if p.branch))
    for name,route in entries(g,branches):add(15,name,route)
    if b.outside and placements is None:
        first_walk=len(walks)-sum(p.branch is not None for p in b.outside.details)
        activity.extend(streetscape.activity(b.outside,first_walk))
    for name,route in walks_inside:add(16,name,route)
    for name,route in additional:add(17,name,route)
    for e,path in rooms_open:
        counters.append([len(walks),e.key])
        add(4,e.key+' at counter', [(*p,0.) for p in path])
    if b.outside and placements is None:
        activity.extend(vendors.opportunities(g,walks,labels,counters))
    from . import passages
    job = dict(bid=b.id,walks=walks,counters=counters,labels=labels,activity=activity,removed=list(retired),
            placements=list(placements if placements is not None else poses(b)))
    return passages.attach(job)

