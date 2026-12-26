"""Connect retained street entries to a surveyed sidewalk or marked crossing.

Only intentional, already live graph vertices may terminate a frontage. A
nearby frontage supplies candidates, never an edge. Grade and sweep each
proposed edge, then let the independent final replay discard orphan paths.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from math import dist
from types import SimpleNamespace

import numpy as np
import shapely as s
from scipy.spatial import cKDTree

from ...quarters import survey
from .. import crossings as street, crossings_missing
from . import intersections, live, streets, verify
from .geometry import Geometry, Local
from .openings import Route


def _axes(gates):
    """A return flight starts parallel to the kerb. Use its door normal only
    to identify its side of the road. Leave on the actual tangent at the toe."""
    lookup = gates.copy()
    for key,p in gates.items():
        if key[0]>=0 and 2_000_000<=key[1]<3_000_000 and len(p)>=5:
            normal = p[-2]-p[-3]
            if np.linalg.norm(normal[:2])>.01:
                lookup[key] = np.array([p[0],p[0]+normal])
    return lookup


def _sidewalk_nodes(ordered, role, strips, toes, radius):
    """Require the same side and level of the same municipal road strip."""
    if not ordered or not len(toes):
        return {}
    spots = np.asarray(ordered)
    near = cKDTree(toes).query(spots[:,:2], distance_upper_bound=radius)[0]
    edges = s.STRtree([s.LineString((a.start[1][:2],a.end[1][:2])) for a,_ in strips])
    result = {}
    for idx in np.flatnonzero(np.isfinite(near)):
        pt = spots[idx]
        foot = s.Point(pt[:2])
        offers = []
        for k in edges.query(foot, predicate='dwithin', distance=3.75):
            line, arm = edges.geometries[k], strips[k][0]
            t = line.project(foot, normalized=True)
            edge = np.array(arm.outside(t))
            kerb = np.array(arm.curb(t))
            error = s.LineString((edge[:2],kerb[:2])).distance(foot)
            if error>.33 or abs(pt[2]-edge[2])>.241:
                continue
            normal = edge[:2]-kerb[:2]
            width = np.linalg.norm(normal)
            if width<.64 or (pt[:2]-kerb[:2]) @ normal < .14*width:
                continue
            offers.append((error+abs(pt[2]-edge[2]),int(k),normal/width))
        if offers:
            _,_,n = min(offers)
            result[role,int(idx)] = np.array([pt,pt+np.r_[n,0.]])
    return result


def _signed(data):
    """Only already numbered vertices on ordinary, signed street routes."""
    rows = data['walks']
    return sorted({tuple(rows[i][2+3*j:5+3*j]) for i,*knots in data['walkways']['points']
                   if rows[i][1]==18 for j in knots})


def _choices(graph, starts, ends, limit):
    by_node = defaultdict(list)
    for key in ends:
        if key in graph.gates:
            by_node[graph.gates[key]].append(key)
    for key in starts:
        if key not in graph.gates:
            continue
        cost, prev = crossings_missing._reach(graph,graph.gates[key],limit=limit)
        for end in cost.keys() & by_node.keys():
            at, chain = end, []
            while at is not None:
                chain.append(at)
                at = prev[at]
            chain.reverse()
            centres = [p for p in chain if p in graph.zebra]
            if len(centres)>3:
                continue
            for other in by_node[end]:
                if not centres and other[0]>=-1:
                    continue
                yield (cost[end],key,other,centres,chain)


def _candidates(items, gates):
    """A long pavement can have hundreds of nearly identical grade samples."""
    tried = defaultdict(list)
    for item in sorted(items):
        _,first,last,centres,chain = item
        target = tuple(gates[last][0])
        key = first,last[0],tuple(centres)
        if any(dist(x,target)<7. for x in tried[key]):
            continue
        tried[key].append(target)
        yield item


def _contact(world, gates, roads, item):
    """Join an active existing sidewalk knot, in either direction of travel."""
    floor,tree,decks,cache = roads
    _,first,last,centres,chain = item
    if any(decks.blocked(s.Point(c[:2])) for c in centres):
        return
    route = street._Route(first,last,chain,gates,tree,world.district,cache,decks)
    route.last = route.b[0,:2]
    busy = intersections._occupied(world,route)
    area = floor.available(route.near, route.hard.union(busy))
    if not centres:
        # A same-side walk may use the sidewalk only, not a band protruding
        # into the road at an intermediate crossing.
        ids = floor.paths.query(route.near)
        area = area.intersection(s.union_all(floor.paths.geometries[ids],grid_size=.0001))
    trial = intersections._path(area,route,centres)
    if trial is None:
        return
    path = np.vstack((route.a[0], trial, route.b[0]))
    if world.occupants.intersects(path):
        return
    ends = SimpleNamespace(a=path[:1], b=path[-1:])
    fitted = crossings_missing._fit(Local(world.scene([path])),ends,trial,pin_addresses=True)
    if fitted is None or not np.array_equal(fitted[[0,-1]],path[[0,-1]]):
        return
    line = s.LineString(fitted[:,:2])
    if any(line.distance(s.Point(c[:2]))>.025 for c in centres):
        return
    return dict(a=list(first),b=list(last),centres=list(map(list, centres)),points=fitted.tolist())


def _phase(city, world, lookup, forward, active, anchors, role, limit, *, max_attempts=None):
    """Ground entries may connect directly to a real gate, or through the
    pavement to an old live street or a numbered sidewalk vertex."""
    origins = [key for b in forward for key in forward[b]]
    if not origins:
        return
    toes = np.array([lookup[k][0,:2] for k in origins])
    survey_map = street.Pavements(city,_axes(lookup))
    targets = _sidewalk_nodes(anchors,role,survey_map.strips,toes,limit+6.)
    gates = {**lookup,**targets}
    plan = street.Pavements(city,_axes(gates))
    tree = s.STRtree([s.Point(v[0,:2]) for v in lookup.values()])
    roads = street._Pavement(plan,.06),tree,street._Decks(city),{}
    graph = plan.network(.49)
    for bid,starts in forward.items():
        goals = set(targets)
        if role==-2:
            goals.update(key for key,p in lookup.items()
                         if key[0]!=bid and (key[0]==-1 or active.rooted(p[0])))
        options = _choices(graph,starts,goals,limit)
        attempts = 0
        for item in _candidates(options,gates):
            cost, first, last, centres, chain = item
            if active.rooted(gates[first][0]):
                continue
            if max_attempts is not None and attempts >= max_attempts:
                break
            attempts += 1
            if last[0]>=-1:
                choice = intersections._cross(world,gates,roads,item)
            else:
                choice = _contact(world,gates,roads,item)
            if choice is None:
                continue
            path = np.array(choice['points'])
            route = Route('street',-1,path)
            if not verify.approved(world,[route],Counter(),Counter()):
                continue
            active.add(None,tuple(path[0]))
            yield bid,choice


def extend(data, proposal, *, folders, bids=None, limit=262.):
    """Return a new proposal, suitable for legacy_links.replay and install.

    Run after grade with scope='quarter' for a district, or to reinforce
    particular still-isolated plots in a larger neighbourhood proposal.
    Nothing mutates the original layout or proposal. Discarding a contact
    in final replay cannot anchor the rest of the network to thin air.
    """
    if proposal.get('version')!=1 or proposal['input']!=verify.addresses(data):
        raise ValueError("Locations changed before the frontage pass")
    blocks = {b['bid']:dict(b,routes=list(b['routes'])) for b in proposal['blocks']}
    links = list(proposal['streets'])
    focus = set(blocks) if bids is None else set(bids)
    gates = {(b['bid'],i):np.asarray(p) for b in blocks.values()
             for tag,i,p in b['routes'] if tag=='gate'}
    gates.update(streets.registered(data))
    old = live.old_nodes(data)
    current = live.quarter_nodes(data)
    active = live.seed(blocks.values(),links,old,current)
    world = Geometry(data,folders)
    city = json.loads(survey.GEOMETRY.read_bytes())
    joins = list(proposal.get('connections',{}).get('frontages',()))
    for role in (-2,-3):
        pending = defaultdict(list)
        for key,p in sorted(gates.items()):
            if key[0] in focus and not active.rooted(p[0]):
                pending[key[0]].append(key)
        if not pending:
            break
        goals = sorted(old) if role==-2 else _signed(data)
        for bid,row in _phase(city,world,gates,pending,active,goals,role,limit):
            kind,index = row['b']
            if kind>=-1:
                links.append(row)
                continue
            # A contact starts exactly at its previously live public knot.
            # Only old primary street nodes qualify for live_portals on
            # install. A signed crossing is joined by its existing XYZ.
            source = (-kind+2)*1_000_000+index
            path = row['points'][::-1]
            if tuple(path[0]) != goals[index]:
                raise ValueError('Changed public anchor')
            blocks[bid]['routes'].append(['contact',source,path])
            joins.append(dict(gate=row['a'],source=source,anchor=path[0],
                              original=kind==-2,centres=row['centres']))
    world.check()
    summary = dict(proposal.get('connections',{}),frontages=joins)
    return dict(proposal,blocks=list(blocks.values()),streets=links,connections=summary)


def _unconnected(gates, active):
    """A live legacy exit alone does not give a pedestrian an onward route."""
    pending = defaultdict(list)
    for key, points in sorted(gates.items()):
        if key[0] >= 0 and not active.rooted(points[0]):
            pending[key[0]].append(key)
    return pending


def unite(data, proposal, *, folders=(), limit=267., trials=16):
    """Bridge the remaining tower streets to the numbered pedestrian network.

    Keep all the surveyed municipal contacts. An old street can be live
    without belonging to the numbered district, so only seed this second
    forest from signed knots. Use the exact same pavement and capsule tests
    as the primary frontage pass. The cap limits expensive alternate routes
    around distant obstructions. Unserved sites remain explicit candidates
    for the next block plan.
    """
    if proposal.get('version') != 1 or proposal['input'] != verify.addresses(data):
        raise ValueError("Changed layout before joining tower streets")
    if trials < 1 or limit <= 0:
        raise ValueError("Missing street search budget")
    blocks = proposal['blocks']
    links = list(proposal['streets'])
    gates = {(b['bid'], i): np.asarray(p) for b in blocks
             for tag, i, p in b['routes'] if tag == 'gate'}
    gates.update(streets.registered(data))
    numbered = live.quarter_nodes(data)
    active = live.seed(blocks, links, set(), numbered)
    pending = _unconnected(gates, active)
    before = len(links)
    if pending:
        world = Geometry(data, folders)
        city = json.loads(survey.GEOMETRY.read_bytes())
        # No old-street anchors on this pass. Only complete, registered
        # gate pairs qualify, including an earlier connection in this pass.
        for _, row in _phase(city, world, gates, pending, active, (), -2, limit,
                             max_attempts=trials):
            links.append(row)
        world.check()
    forest = live.seed(blocks, links, set(), numbered)
    remaining = sorted(_unconnected(gates, forest))
    summary = dict(proposal.get('connections', {}),
                   additional_district_streets=len(links)-before,
                   off_network=remaining)
    return dict(proposal, streets=links, connections=summary)
