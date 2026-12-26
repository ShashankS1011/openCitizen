"""Connect ordinary blocks by the actual pavement and marked street crossings.

Call connect(jobs, source.pairs, rows=source.rows, folders=...) before the
whole-batch verify_walks.verify. Each accepted group 18 walk starts inside
one block, goes down its entrance, crosses a street and climbs the next
entrance to its first route node. All coordinates are absolute site metres.
"""

from __future__ import annotations

from collections import defaultdict
from heapq import heappop, heappush
from itertools import count
import json
import math

import numpy as np
import shapely as s

from ..quarters import survey
from . import fixture_refits
from ..street_surface import lerp
from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import measure
from . import verify_walks
from ._walk_scene import District, rotation
from .crossings_grade import fitted, smooth_grade
from .crossings_graph import Pavements
from .promenade import Pathways, containing

GROUP = 18
# Start on the footway. Where the old furniture blocks its entire width,
# test the road edge around the obstruction. Still require a marked crossing.
EDGES = (.32, .06, -.3, -.65, -1.1, -2.25)
CENTRE_TOLERANCE = 1.4


def _gates(jobs):
    result = {}
    for bid, (_, walks, labels) in jobs.items():
        for walk,label in zip(walks,labels):
            if walk.group == GROUP:
                raise ValueError(f'Block {bid} already contains crossings')
            if not label.startswith('entrance '):
                continue
            key = bid,int(label.split()[1])
            if key in result or walk.group != 15 or math.dist(*walk.points[:2,:2]) < .001:
                raise ValueError(f'Invalid street entrance {key}')
            result[key] = walk.points
    return result


def _neighbours(ids, pairs, rows):
    links = defaultdict(set)
    for pair in pairs:
        if pair.a in ids and pair.b in ids:
            links[pair.a,pair.b].add((pair.start,pair.end))
    if rows is not None:
        # A corner entrance can lead around the corner to a street where
        # the opposite parcel has no directly facing gate.
        for row in rows.values() if isinstance(rows,dict) else rows:
            i = row['bid']
            if i in ids:
                for j,_,_ in row['adjacent']:
                    if j in ids and i != j:
                        links.setdefault((min(i,j),max(i,j)),set())
    return links


class _Pavement:
    def __init__(self, plan, margin, *, outside=.32):
        paths, zebra = [], []
        for arm,stations in plan.strips:
            a,b = arm.start
            c,d = arm.end
            inner,outer = margin/arm.pavement,outside/arm.pavement
            corners = (lerp(a,b,inner),lerp(b,a,outer),lerp(d,c,outer),lerp(c,d,inner))
            shape = s.Polygon([p[:2] for p in corners])
            if shape.is_valid and shape.area > .20:
                paths.append(shape)
            for t in stations:
                kerb = arm.curb(t)
                axis = lerp(arm.a, arm.b, arm.chainage(kerb)/arm.length)
                stripe = s.LineString([axis[:2],kerb[:2]])
                zebra.append(stripe.buffer(1.35,cap_style='square'))
        self.paths = s.STRtree(paths)
        self.zebra = s.STRtree(zebra)

    def available(self, near, obstacles):
        def gather(tree):
            return s.union_all(tree.geometries[tree.query(near)],grid_size=.0001)
        area = gather(self.paths).union(gather(self.zebra)).intersection(near)
        return s.set_precision(area.difference(obstacles),.0001)


class _Decks:
    """Some alley mouths stand above the pavement and cut across it."""
    def __init__(self, world):
        alleys = list(survey.chunks(world, 'alleys'))
        self.lines = s.STRtree([s.LineString([a['p0'], a['p1']]) for a in alleys])
        self.widths = [a['width_m'] for a in alleys]
        self.excavated = s.STRtree([s.Polygon(row['ring']) for row in survey.chunks(world,'station_cuts')])

    def blocked(self,shape):
        return len(self.excavated.query(shape,predicate='intersects')) != 0

    def raised(self, line, near):
        for i in sorted(self.lines.query(near, predicate='dwithin', distance=4.)):
            deck = self.lines.geometries[i]
            a,b = s.shortest_line(line, deck).coords
            gap = deck.interpolate(deck.project(s.Point(b))).z - line.interpolate(line.project(s.Point(a))).z
            if .31 < gap < 2.24:
                yield deck.buffer(self.widths[i]*.5, cap_style='flat').buffer(.42, quad_segs=4)


def _fixtures(district, line, cache):
    """Approximate the waist-height footprint for routing only.

    A street tree's canopy can be wider than the pavement. Use the actual
    colliding proxy near the walking deck. The final capsule still tests
    *all* geometry including overhangs, landings and neighbouring buildings.
    """
    d = district
    for i in sorted(d.tree.query(line,predicate='dwithin',distance=5.8)):
        key,row = d.rows[i]
        if key.startswith(('meridian_next_chunk_', 'ub49_lot')):
            continue
        shape = d.tree.geometries[i]
        z = line.interpolate(line.project(shape.centroid)).z
        if d.top[i] < z-.12 or d.bottom[i] > z+2. or shape.area > 170.:
            continue
        # Height bins permit a local cache while keeping stacked streets
        # independent. Intersect the complete bin with the walking band.
        token = i, math.floor(z*10.)
        if token not in cache:
            turn = rotation(row) * (row[8] if len(row)==9 else 1.)
            if key in d.calibrated:
                turn = d.calibrated[key][:,None] * turn
            faces = d.assets.proxy(d.files[key]) @ turn + row[2:5]
            z0,z1,z2 = faces[:,:,2].T
            low = token[1]/10.
            top = np.maximum(np.maximum(z0,z1),z2)
            bottom = np.minimum(np.minimum(z0,z1),z2)
            keep = (top>=low+.025) & (bottom<=low+1.92)
            vertices = faces[keep,:,:2].reshape(-1,2)
            # A subway portal has a solid proxy under a wider cantilevered
            # roof. Reserve its actual drip line for through pedestrians
            # rounding the entrance. Only apply on the obstructed street
            # level. The final capsule sweep still uses the original proxy.
            if len(vertices) and key.startswith("sub_entrance_"):
                visual = d.assets.files[key]
                canopy = d.assets.proxy(visual) @ turn + row[2:5]
                above = canopy[:,:,2].max(1) >= low
                vertices = np.vstack((vertices,canopy[above,:,:2].reshape(-1,2)))
            # The hull depends only on its vertices. Feed one coordinate
            # sequence rather than constructing a point per GLB vertex.
            cache[token] = s.LineString(vertices).convex_hull if len(vertices) else None
        if cache[token] is not None:
            yield cache[token]


def _leave(entrance):
    # Go straight beyond the traction plate before making a turn.
    toe = entrance[0,:2]
    inward = entrance[1,:2]-toe
    return toe - inward*.82/np.linalg.norm(inward)


class _Route:
    def __init__(self, start, end, road, gates, tree, district, cache, decks):
        self.a, self.b = gates[start], gates[end]
        self.first, self.last = _leave(self.a), _leave(self.b)
        self.line = s.LineString(np.vstack((self.a[0],road,self.b[0])))
        self.near = self.line.buffer(5.3,quad_segs=3)
        fixed = list(_fixtures(district,self.line,cache))
        hard = s.union_all(s.buffer(fixed,.408,quad_segs=5))
        for i in sorted(tree.query(self.near,predicate='dwithin',distance=.2)):
            gate = tree.geometries[i]
            if gate.coords[0] not in (tuple(self.a[0,:2]),tuple(self.b[0,:2])):
                hard = hard.union(gate.buffer(.78))
        for mouth in decks.raised(self.line, self.near):
            hard = hard.union(mouth)
        self.hard = hard

    def path(self,region,centre):
        room = containing(region,self.first)
        if not room.covers(s.Point(self.last)):
            return None
        try:
            path = Pathways(room,{'a':self.first,'b':self.last}).route('a','b')
        except ValueError:
            return None
        # A broad local search must not turn a junction diagonal into an
        # apparent pedestrian crossing. Require the actual marked centre.
        if s.LineString(path).distance(s.Point(centre[:2])) > CENTRE_TOLERANCE:
            return None
        path = [self.a[0,:2],*path,self.b[0,:2]]
        pts = []
        for a,b in zip(path,path[1:]):
            for x in np.linspace(a,b,math.ceil(math.dist(a,b)/3),endpoint=False):
                if pts and math.dist(x,pts[-1][:2]) < .016:
                    continue
                z = self.line.interpolate(self.line.project(s.Point(x))).z
                pts.append((*x,z))
        if math.dist(pts[-1][:2],self.b[0,:2]) < .016:
            pts.pop()
        return pts[1:] or None

    def alternatives(self, lanes, centre):
        # Find clear routes near the kerb. Only open up the edge alongside
        # obstructions first, so a street tree needn't send an entire block
        # of pedestrians diagonally across the carriageway.
        natural = lanes[0.].available(self.near, s.Polygon()).buffer(.0004)
        ground = lanes[EDGES[0]].available(self.near, s.Polygon())
        local = [ground.union(self.hard.buffer(r, quad_segs=3)) for r in (1.15,2.2)]
        seen = set()
        for margin in EDGES:
            area = lanes[margin].available(self.near, self.hard)
            allowed = 2 if margin < -.66 else 1 if margin < 0 else 0
            choices = [s.set_precision(area.intersection(mask),.0001) for mask in local[:allowed]]
            for region in [*choices,area]:
                path = self.path(region,centre)
                if not path:
                    continue
                token = tuple(path)
                if token in seen:
                    continue
                seen.add(token)
                line = s.LineString(np.vstack((self.a[0],path,self.b[0]))[:,:2])
                outside = line.difference(natural)
                length = outside.length
                depth = 0.
                if length >= .01:
                    points = s.points(s.get_coordinates(outside.segmentize(.22)))
                    depth = float(np.max(s.distance(natural,points)))
                # Penalise both time outside the pedestrian surface and
                # the width of traffic lane consumed by the detour.
                yield line.length + 8*length + 17*depth, path, length, depth


def _validate(district,a,b,route):
    nominal = Walk(0,GROUP,np.vstack((a[::-1],route,b)),None)
    scene = district.scene([nominal])
    path = [*a[::-1]]
    middle = np.vstack((a[0],route,b[0]))
    for i,(u,v) in enumerate(zip(middle,middle[1:])):
        piece = fitted(scene,u,v)
        if piece is None:
            return None, 'unsupported street'
        if i:
            path[-1][2] = max(path[-1][2],piece[0,2])
        path.extend(piece[1:])
    # Both entrances must match their published routes. Never move a
    # threshold to get a clear result in the middle of the street.
    path.pop()
    path.extend(b)
    points = np.array(path)
    middle = points[len(a)-1:len(points)-len(b)+1]
    smooth_grade(middle)
    if not np.array_equal(middle[[0,-1]], [a[0],b[0]]):
        return None, 'steep landing'
    points = np.round(points,5)
    step = np.diff(points,axis=0)
    if (abs(step[:,2]) > .74*np.linalg.norm(step[:,:2],axis=1)+.001).any():
        return None, 'steep grade'
    walk = Walk(0,GROUP,points,None)
    check = measure(district.scene([walk]),[walk])
    if check['failures']:
        issue = check['failures'][0]
        return None, issue.get('owner',issue['kind'])
    return points, None


def _candidates(graph, first, last, facing):
    routes = []
    for start in first:
        for cost,end,road in graph.routes(start,last,limit=250.):
            preferred = (start[1],end[1]) in facing
            routes.append((cost,not preferred,start,end,road))
    # Include both ends of the street even if one gate has many candidates.
    routes.sort()
    chosen = routes[:8]
    centres = set()
    for record in routes:
        node, = graph.zebra.intersection(record[-1])
        if node not in centres and record not in chosen:
            chosen.append(record)
        centres.add(node)
    return chosen


def _ranked(options, graph, gates, tree, district, cache, decks, lanes):
    """Expand walks in cost order. Skip remote alternatives once a clear
    link wins, even in districts with many entrances on each frontage.
    """
    queue = []
    serial = count()
    for _,_,start,end,road in options:
        centre, = graph.zebra.intersection(road)
        if decks.blocked(s.Point(centre[:2])):
            continue # The station builder excises the road after the curb layout.
        # Any accepted route must pass within the tolerance of the zebra.
        bound = sum(math.dist(gates[g][0,:2],centre[:2]) for g in (start,end)) - 2*CENTRE_TOLERANCE
        heappush(queue,(bound,next(serial),start,end,centre,road,None))
    while queue:
        _,_,start,end,centre,road,candidate = heappop(queue)
        if candidate is not None:
            yield start,end,centre,*candidate
            continue
        route = _Route(start,end,road,gates,tree,district,cache,decks)
        for score,path,length,depth in route.alternatives(lanes,centre):
            heappush(queue,(score,next(serial),start,end,centre,None,(path,length,depth)))


def _record(start,end,centre,path,length,depth,**extra):
    total = float(np.linalg.norm(np.diff(path,axis=0),axis=1).sum())
    return dict(a=start[0],b=end[0],start=start[1],end=end[1],
                length_m=round(total,2),road_edge_m=round(depth,2),
                road_length_m=round(length,2),centre=list(centre),
                points=path.ravel().tolist(),**extra)


def connect(jobs, pairs, *, rows=None, folders=(), propose_markings=False):
    """Append successful links to their source jobs, without moving counters.

    Replay the augmented jobs with verify_walks.verify as part of the full
    district audit. Failed pairs have diagnostics and never become walks.
    road_length_m is projected distance off the pavement and marked crossing.
    road_edge_m is the peak excursion sampled at most every 22 cm.
    A publisher opting into propose_markings must also call crossings_kerbs.stage
    to install and replay the actual crossing plates and station approaches.
    """
    parsed,additions,removed,floors = verify_walks._read(jobs)
    links = _neighbours(parsed,pairs,rows)
    from . import river_walk
    bridge = propose_markings and {river_walk.WEST[0], river_walk.EAST[0]} <= parsed.keys()
    if not links and not bridge:
        return dict(ok=True,crossings=[],failures=[])
    gates = _gates(parsed)
    by_block = defaultdict(list)
    for gate in sorted(gates):
        by_block[gate[0]].append(gate)
    tree = s.STRtree([s.LineString(p[:,:2]) for p in gates.values()])
    world = json.loads(survey.GEOMETRY.read_bytes())
    plan = Pavements(world,gates)
    decks = _Decks(world)
    graph = plan.network(.255)
    lanes = {margin:_Pavement(plan,margin) for margin in (0., *EDGES)}
    district = District(folders,additions,removed,floors,True,
                                     fixtures=fixture_refits.records((job['bid'] for job in jobs), folders=folders))
    results, failures = [], []
    cache = {}
    corners = None
    for (a,b), facing in sorted(links.items()):
        options = _candidates(graph,by_block[a],by_block[b],facing)
        reasons = set()
        ranked = _ranked(options,graph,gates,tree,district,cache,decks,lanes)
        for start,end,centre,detour,edge,depth in ranked:
            path,reason = _validate(district,gates[start],gates[end],detour)
            if reason:
                reasons.add(reason)
                continue
            results.append(_record(start,end,centre,path,edge,depth))
            break
        else:
            if propose_markings:
                from .crossings_repairs import repair
                link = repair(world,plan,graph,gates,tree,district,cache,decks,lanes,options,a,b)
                if link is None and options:
                    from .crossings_missing import folded
                    link = folded(world,plan,graph,gates,tree,district,cache,decks,lanes,options)
                if link is None and not options:
                    from .crossings_missing import extend
                    link = extend(world,plan,graph,gates,tree,district,decks,lanes,a,b)
                if link is None and options:
                    from . import crossings_shoulder
                    if (a,b) == (951,952):
                        link = crossings_shoulder.docks(world,plan,graph,gates,tree,district,cache,decks,lanes,options)
                    else:
                        link = crossings_shoulder.tight(graph,gates,tree,district,cache,decks,lanes,options)
                if link is None:
                    from .north_walk import repair as north
                    link = north(world,plan,graph,gates,tree,district,cache,decks,lanes,options,a,b)
                if link is None and options and not reasons:
                    from .crossings_endcaps import repair as detour
                    link = detour(world,plan,graph,gates,tree,district,decks,lanes,options,a,b)
                if link is None and options and reasons:
                    from .crossings_levels import repair as measure_grade
                    link = measure_grade(graph,gates,tree,district,cache,decks,lanes,options)
                if link is None and fixture_refits.on_boulevards(folders):
                    from .through_corners import survey_corners
                    if corners is None:
                        corners = survey_corners(world, plan, gates, district, jobs, removed, folders)
                    link = corners.detour(graph, a, b)
                if link is not None:
                    results.append(link)
                    continue
            why = 'blocked pavement' if options else 'no marked crossing'
            failures.append(dict(a=a,b=b,reasons=sorted(reasons) or [why]))
    if bridge:
        try:
            results.append(river_walk.link(plan, graph, gates, tree, district, cache, decks, lanes))
        except (KeyError, ValueError, StopIteration) as exc:
            failures.append(dict(a=river_walk.WEST[0], b=river_walk.EAST[0], reasons=[str(exc)]))
    if list(district.assets.changed()):
        raise ValueError('Collision changed during the crossing survey')
    table = {job['bid']:job for job in jobs}
    for entry in results:
        a,b = entry['a'],entry['b']
        job = table[a]
        entry['walk'] = len(job['walks'])
        job['walks'].append([a,GROUP,*entry.pop('points')])
        job['labels'].append(f"crossing {a}/{entry['start']} to {b}/{entry['end']}")
    return dict(ok=not failures,crossings=results,failures=failures)
