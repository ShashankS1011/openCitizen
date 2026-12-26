"""Stage road-edge infill on a copy of the already measured pedestrian routes.

Call stage after connect and before choosing walk cameras. Only the new
GLBs go to work/meridian_works. The publisher owns manifest integration
and a final whole-city audit with the stock and all staged assets present.
"""

from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from dataclasses import replace
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import shapely as s

from ..quarters import survey
from . import fixture_refits
from ..urban_blocks import kit
from ..urban_blocks.verify.design import simplify
from ..urban_blocks.verify.geometry import Triangles
from ..urban_blocks.verify.replay import SHOE, contact, measure
from ..walkin_survey import read_triangles
from . import approaches, crossings, verify_walks
from .crossings_grade import footprint, smooth_grade, seat
from .crossings_paving import Paving, Shares, shoulder, landing
from .crossings_traffic import Traffic


def _safe_runs(exposed,reserve):
    """Keep safe stretches if a vehicle turn pinches just one end."""
    radius = min(.81,exposed.distance(reserve)-.12)
    if radius >= .44:
        return exposed,radius
    clear = exposed.difference(reserve.buffer(.66))
    return s.union_all([edge for edge in s.get_parts(clear) if edge.length>1.25]),.535


def _bays(shape,exposed,reserve,source):
    """Use local deck elevations when one long walk has distant shoulders."""
    def level(run):
        return source.interpolate(source.project(run.centroid)).z

    height = level(exposed)
    if shape.geom_type == 'MultiPolygon':
        regions = []
        for part in shape.geoms:
            run = exposed.intersection(part)
            if run.length > 0.:
                regions.append((part,run,reserve,level(run)))
        # Leave space for the kerb within Paving.faces' 2 m deck band.
        # The band prevents one street from picking up an overpass.
        levels = [height, *(row[-1] for row in regions)]
        if max(levels) - min(levels) > 1.8:
            if abs(sum(row[1].length for row in regions)-exposed.length)>.0001:
                raise ValueError("Disconnected curb missed part of the walk")
            return regions
    return [(shape,exposed,reserve,height)]


def _detours(parsed,result,plan,traffic,gates):
    pavement = crossings._Pavement(plan,0.)
    for entry in result["crossings"]:
        a,b = entry["a"],entry["b"]
        walk = parsed[a][1][entry["walk"]]
        first = len(gates[a,entry["start"]])-1
        last = len(walk.points)-len(gates[b,entry["end"]])+1
        path = walk.points[first:last]
        route = s.LineString(path[:,:2])
        near = route.buffer(3.)
        natural = pavement.available(near,s.Polygon())
        if 'apron' in entry:
            apron = entry['apron']
            natural = natural.union(s.Polygon(apron['ring'])).union(s.Polygon(apron['ramp']))
        if 'marking' in entry:
            marking = s.LineString(entry['marking']['edges'])
            natural = natural.union(marking.buffer(1.35,cap_style='square'))
        exposed = route.difference(natural.buffer(.0004))
        if exposed.length < .02:
            continue
        footway = s.union_all(pavement.paths.geometries[pavement.paths.query(near)])
        reserve = traffic.reserve(exposed)
        exposed,radius = _safe_runs(exposed,reserve)
        if exposed.is_empty:
            yield entry,None,"vehicle clearance"
            continue
        shape = shoulder(exposed,natural,footway,radius)
        shape = shape.difference(reserve.buffer(.11))
        if 'apron' in entry:
            shape = shape.difference(s.Polygon(apron['ring']))
        if shape.is_empty or not shape.buffer(-.415).covers(exposed):
            yield entry,None,"narrow traffic margin"
            continue
        yield entry,_bays(shape,exposed,reserve,s.LineString(path)),None


class _Joined(Triangles):
    """Test the exported proxy together with every original street solid."""
    def __init__(self, base, added):
        self.base = base
        self.index_faces(np.concatenate([base.tri,added.tri]))

    def who(self,face):
        return self.base.who(face) if face<len(self.base.tri) else "raised curb"

    def owner(self,face):
        return self.base.owner(face) if face<len(self.base.tri) else SimpleNamespace(key="raised curb")


def _adjust_between_gates(deck, walk, base, first, last):
    """Conform the street between two fixed, shared door routes.

    Do not resample an entrance as though it were new pavement. Even an
    unchanged ramp can put extra knots into the middle of a stair flight.
    seat() and measure() recheck the complete concatenated path below.
    """
    path = walk.points
    lo, hi = len(first)-1, len(path)-len(last)
    if lo >= hi:
        raise ValueError("Missing street between gates")
    middle = _adjust(deck, path[lo:hi+1], base)
    return np.vstack((path[:lo], middle, path[hi+1:]))


def _adjust(deck,points,base):
    """Keep the XY path. Lift only where supported by a new piece."""
    knots = [points[0]]
    breaks = [0]
    for a,b in zip(points,points[1:]):
        steps = max(1,math.ceil(math.dist(a[:2],b[:2])/.075))
        samples = np.linspace(a,b,steps+1)
        lo,hi = samples.min(0)-.4,samples.max(0)+.4
        if not len(deck.box(lo,hi)):
            knots.append(b)
            breaks.append(len(knots)-1)
            continue
        levels = samples[:,2]
        # The old foot can already sit above a lower tread beside a kerb.
        # Measure its true support so the two step allowances never add.
        support = levels+np.maximum(contact(base,samples),contact(deck,samples))
        # A new apron can support the sole while a higher edge of the old
        # pavement touches the side of the foot. Check both sets of faces
        # along the chord, reserving room for rounding and simplification.
        sphere = footprint(deck,samples)
        existing = footprint(base,samples)
        desired = np.maximum.reduce((support,sphere+.006,existing-SHOE+.012))
        levels[:] = np.maximum(levels,np.minimum(support+.119,desired))
        knots[-1] = samples[0]
        knots.extend(samples[1:])
        breaks.append(len(knots)-1)
    path = np.array(knots)
    smooth_grade(path)
    # A capsule tangent over a slope asks for a little lift even on a
    # supported stair. Pin both toes and limit the adjacent lift to the
    # same grade. The joined collision scene must still pass every sweep.
    if not np.array_equal(path[[0,-1]],points[[0,-1]]):
        path[[0,-1]] = points[[0,-1]]
        for route in (path, path[::-1]):
            for prev, nxt in zip(route, route[1:-1]):
                nxt[2] = min(nxt[2], prev[2] + .74 * math.dist(prev[:2], nxt[:2]))
    selected = [0]
    for i,j in zip(breaks,breaks[1:]):
        selected.extend(i+n for n in simplify(path[i:j+1,2],.002)[1:])
    path = np.round(path[selected],5)
    diffs = np.diff(path,axis=0)
    if (abs(diffs[:,2])>.74*np.linalg.norm(diffs[:,:2],axis=1)+.001).any():
        raise ValueError("Raised sidewalk exceeds grade")
    return path


def _joints(plan, entries, parsed):
    """A signed zebra crosses two separate road halves at their shared crest.

    Keep a planted foot off a naked edge when a grade knot sits on this
    joint. Use the exact paired station and reject cut-out or skew crossings.
    """
    arms = defaultdict(list)
    for arm, stations in plan.strips:
        for t in stations:
            xyz = crossings.lerp(arm.a, arm.b, arm.chainage(arm.curb(t))/arm.length)
            arms[tuple(round(v,5) for v in xyz)].append(arm)
    # River bridges cross a separate zebra on each bank.
    signed = ((entry, tuple(station)) for entry in entries
              for station in entry.get('centres', (entry.get('centre', ()),)))
    for entry, centre in signed:
        if len(arms[centre]) != 2 or 'marking' in entry:
            continue
        arm, other = arms[centre]
        if (arm.a,arm.b) != (other.b,other.a):
            continue
        walk = parsed[entry['a']][1][entry['walk']]
        along = np.array([arm.dx, arm.dy, arm.grade])
        across = np.array([-arm.dy, arm.dx, 0.])
        step = walk.points - centre
        on = ((abs(step @ across) <= .004) &
              (abs(step[:,:2] @ along[:2]) < 1.32) & (abs(step[:,2]) < .12))
        if not on.any():
            continue
        # Below the crossing paint. Keep the diagonal away from the crown
        # centre and cover only the bare strip between painted half-roads.
        top = np.asarray(centre) + [0.,0.,.005]
        quad = np.array([top + x*along + y*across for x,y in
                         ((-1.37,-.08),(1.37,-.08),(1.37,.14),(-1.37,.14))])
        yield entry, walk, quad
        del arms[centre]


def _supported(district, walk, quad):
    """Grade both ends and the entire section on real colliding road faces."""
    scene = district.scene([replace(walk,points=quad)])
    points = np.linspace(np.linspace(quad[0],quad[1],29),
                         np.linspace(quad[3],quad[2],29),6).reshape(-1,3)
    clearance = -contact(scene,points)
    return np.isfinite(clearance).all() and clearance.min() >= .0005 and clearance.max() <= .012


def stage(work,jobs,result,*,folders=(),plans=()):
    """Return kit parts, placement rows, upgraded jobs, and measurement notes."""
    if not result["ok"]:
        raise ValueError("Resolve disconnected blocks before adding pavement")
    updated = deepcopy(jobs)
    parsed,additions,removed,floors = verify_walks._read(updated)
    table = {j["bid"]:j for j in updated}
    world = json.loads(survey.GEOMETRY.read_bytes())
    gates = {(bid,int(label.split()[1])):walk.points
             for bid,(_,walks,labels) in parsed.items()
             for walk,label in zip(walks,labels) if label.startswith("entrance ")}
    plan = crossings.Pavements(world,gates)
    traffic = Traffic(world,survey.load("streets")["lanes"])
    paving = Paving(world,traffic)
    district = None
    plates, resident = {}, {}
    if plans:
        district = crossings.District(folders,additions,removed,floors,True,
                                     fixtures=fixture_refits.records((job['bid'] for job in jobs), folders=folders))
        plates,resident = approaches.propose(district,world,plans,traffic,gates)
        approaches.street_sills(plates,district,world,traffic,gates,parsed,result["crossings"])
    groups = defaultdict(list)
    requests = []
    notes = []
    special = defaultdict(list)
    for entry in result['crossings']:
        if 'marking' in entry or 'apron' in entry:
            special[entry['a']].append(entry)
    for entry,bays,why in _detours(parsed,result,plan,traffic,gates):
        link = dict(a=entry["a"],b=entry["b"],walk=entry["walk"])
        if why:
            notes.append(dict(link,skipped=why))
            continue
        used = sum(bay[1].length for bay in bays)
        reserved = round(max(0.,entry.get('road_length_m',0.)-used),2)
        for bay in bays:
            item = dict(link,reserved_m=reserved)
            reserved = 0.  # Count the vehicle reserve once per walk.
            notes.append(item)
            groups[entry["a"]].append((item,bay,len(requests)))
            requests.append(bay)

    joints = defaultdict(list)
    for crossing,walk,quad in _joints(plan,result["crossings"],parsed):
        if district is None:
            district = crossings.District(folders,additions,removed,floors,True,
                                     fixtures=fixture_refits.records((job['bid'] for job in jobs), folders=folders))
        if _supported(district,walk,quad):
            joints[crossing["a"]].append((crossing,quad))
    shares = Shares(requests)
    folder = Path(work)/"meridian_works"
    folder.mkdir(parents=True,exist_ok=True)
    parts,placements,footprints,faces = [],[],[],[]
    landings = []
    for bid in sorted(groups.keys() | special.keys() | plates.keys() | joints.keys()):
        sites = groups[bid]
        key = f"ub49_lot{bid}_curb"
        mesh = kit.studio()
        if sites:
            xy = s.union_all([bay[0] for _,bay,_ in sites]).centroid
            origin = np.round([xy.x,xy.y,sites[0][1][3]],3)
        elif special[bid]:
            origin = np.round(special[bid][0]['centre'],3)
        elif plates.get(bid):
            origin = np.round(plates[bid][0][0].mean(0),3)
        else:
            origin = np.round(joints[bid][0][1].mean(0),3)
        for quad,name in plates.get(bid,()):
            landings.append((bid,landing(mesh,origin,quad)))
            notes.append(dict(a=bid,b=bid,walk=None,part=key,approach=name,landing=quad.tolist()))
        for entry in special[bid]:
            item = dict(a=bid,b=entry['b'],part=key,walk=entry['walk'])
            if 'marking' in entry:
                surface = paving.marking(mesh,origin,entry['marking'])
                item['marking'] = entry['marking']['edges']
            else:
                surface = landing(mesh,origin,entry['apron']['ramp'])
                item['ramp'] = entry['apron']['ramp']
            if traffic.reserve(surface).intersects(surface):
                raise ValueError(("New landing in a vehicle lane",bid))
            notes.append(item)
            footprints.append(surface)
        for item,(_,exposed,reserve,height),index in sites:
            shape,outline,common,owners = shares.claim(index)
            own = paving.build(mesh,origin,shape,exposed,height,outline) if shape.area>.00001 else s.Polygon()
            if not own.is_empty:
                shares.built[index] = key,own
                footprints.append(own)
            covered = own.union(common)
            if covered.is_empty or not covered.buffer(.006).covers(exposed):
                raise ValueError(("Missing curb support",bid,exposed.difference(covered.buffer(.006)).length))
            if covered.intersects(reserve):
                raise ValueError(("Curb inside traffic envelope",bid))
            if common.area>.001:
                item['shared'] = owners
            item.update(part=key if not own.is_empty else owners[0],
                        extended_m=round(exposed.length,3),area_m2=round(own.area,3),
                        traffic_clearance_m=round(covered.distance(reserve),3))
        for crossing,quad in joints[bid]:
            # Flush expansion cover in the carriageway, unlike a raised
            # curb. All four edges return below the measured road surface.
            face = quad-origin
            down = np.array([0.,0.,.024])
            mesh.mesh.face(face,mesh.steel)
            for a,b in zip(face,np.roll(face,-1,axis=0)):
                mesh.mesh.face([a-down,b-down,b,a],mesh.graphite)
            footprints.append(s.Polygon(quad))
            notes.append(dict(a=bid,b=crossing["b"],walk=crossing["walk"],
                              part=key,joint=quad.tolist()))
        if not mesh.mesh.faces:
            continue
        record = kit.export(mesh,key,folder,study=False)
        pose = [key,[*origin.tolist(),0.]]
        parts.append(record)
        placements.append(pose)
        table[bid]["placements"].append(pose)
        triangles = read_triangles((folder/(key+"_c.glb")).read_bytes())
        faces.append(triangles+origin)
    for bid,surface in landings:
        if any(surface.intersection(other).area > .000001 for other in footprints):
            raise ValueError(("Overlapping stair landing and staged pavement",bid))
        footprints.append(surface)
    links = {(row['a'],row['walk']):row for row in result['crossings']}
    if faces or links:
        if district is None:
            district = crossings.District(folders,additions,removed,floors,True,
                                     fixtures=fixture_refits.records((job['bid'] for job in jobs), folders=folders))
        floor = s.union_all(footprints)
        deck = Triangles()
        if faces:
            deck.index_faces(np.concatenate(faces))
        for bid,(_,walks,labels) in parsed.items():
            nearby = []
            for walk in walks:
                touches = bool(faces) and floor.dwithin(s.LineString(walk.points),.45)
                if not touches and walk.group!=crossings.GROUP:
                    continue
                if touches and walk.group==crossings.GROUP:
                    link = links[bid,walk.index]
                    adjusted = _adjust_between_gates(deck, walk, district.scene([walk]),
                                gates[bid,link['start']], gates[link['b'],link['end']])
                    walk = replace(walk,points=adjusted)
                nearby.append(walk)
            if not nearby:
                continue
            scene = district.scene(nearby)
            if faces:
                scene = _Joined(scene,deck)
            for j,walk in enumerate(nearby):
                if walk.group!=crossings.GROUP:
                    continue
                link = links[bid,walk.index]
                first,last = gates[bid,link['start']],gates[link['b'],link['end']]
                try:
                    points = seat(scene,walk.points,first,last)
                except ValueError as exc:
                    raise ValueError(("Unsupported crossing",bid,link['b'],str(exc))) from exc
                nearby[j] = replace(walk,points=points)
                table[bid]["walks"][walk.index] = [bid,walk.group,*points.ravel().tolist()]
            audit = measure(scene,nearby)
            if audit["failures"]:
                raise ValueError(("Raised sidewalk blocks a walk",bid,audit["failures"][:3]))
        if list(district.assets.changed()):
            raise ValueError("Collision changed during sidewalk survey")
    return dict(jobs=updated,parts=parts,placements=placements,report=notes,approaches=resident)
