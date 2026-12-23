"""Group sheltered tables and quiet overlooks at reachable ends of tower landings."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import dist

import numpy as np
import shapely as s

from ...quarters import wards
from ..legacy_links import geometry
from ..podia import joint
from . import seats, tables


@dataclass
class Setting:
    bay: tables.Bay
    walks: list

    @property
    def active(self):
        return bool(self.walks)

    @property
    def pose(self):
        return [self.bay.axis.x,self.bay.axis.y,self.bay.z,self.bay.axis.angle]


@dataclass
class Candidate:
    q: tables.Bay
    target: float
    options: list


def links(q, points):
    """One throat per setting, one approach per chair. Approaches are not seats."""
    arr = np.array([s['approach'] for s in seats.slots(q)])
    centre = seats.local(q,0.,-1.286)
    # Walk into the back of the seating aisle from the public side of a landing.
    # Reject a spur through the occupied area, even if its furniture is low.
    fixtures = q.axis.box(-q.span[0]*.5,-.15,q.span[0]*.5,q.span[1])
    for d,end in sorted((dist(centre,p),p) for p in points if abs(centre[2]-p[2])<.081):
        if d>30.0:
            break
        if d<.81 or fixtures.dwithin(s.LineString([centre,end]),.49):
            continue
        yield d, [np.array([a,centre,end]) for a in arr]


def ranking(q):
    # Trade regularity lasts a few neighbouring settings. A pair of dinner
    # tables can share a district palette and still have a break on either side.
    mode = wards.unit('occupation',q.bid,q.edge,q.position//4)
    role = q.role
    bias = {'coffee':.83,'supper':.94,'bench':.59,'perch':.31,'art':.6,'garden':.42}[role]
    if mode < .22:
        bias += .38*(role=='perch')+.14*q.mood.wear
    elif mode > .66:
        bias += .29*(role=='bench')
    if role=='perch':
        bias += .27*q.mood.industry
    return bias + .74*wards.unit('terrace',q.bid,q.edge,q.position//3)+.15*wards.unit(*q.frame,role)


def groups(rows, points, occupied):
    # Select only a few dozen proposals per block before doing any geometry.
    candidates,art = [], []
    for q in rows:
        if not q.active:
            art.append(q)
            continue
        choices = []
        first = None
        for d,paths in links(q,points):
            if any(occupied.intersects(p) for p in paths):
                continue
            if first is None:
                first = d
            choices.append(paths)
            if len(choices)>=3:
                break
        if choices:
            candidates.append(Candidate(q,ranking(q)-.039*first,choices))

    candidates.sort(key=lambda p:(-p.target,p.q.frame,p.q.role))
    art.sort(key=lambda q:(-ranking(q),q.frame,q.role))
    return candidates, art


class Landing:
    def __init__(self):
        self.accepted = []
        self.by_edge = Counter()
        self.frames = {}
        self.reserved = []
        self.legs = []

    def fits(self, q):
        if q.frame in self.frames:
            return False
        if any(z.dwithin(q.footprint,.122) for z in self.reserved):
            return False
        if any(path.dwithin(q.footprint,.45) for path in self.legs):
            return False
        return True

    def distance(self,q):
        return min((q.footprint.distance(r) for r in self.reserved),default=99.)

    def add(self,q,paths):
        self.frames[q.frame] = q
        self.by_edge[q.edge] += 1
        self.accepted.append(Setting(q,paths))
        self.reserved.append(q.footprint)
        self.legs.extend(s.LineString(p[:,:2]) for p in paths)

    def chairs(self,candidates,world,target,stats):
        if not candidates:
            return
        # Bound the amount of legacy lobby collision that needs to be paged.
        pool = candidates[:max(28,target*6)]
        paths = [p for option in pool for routes in option.options for p in routes]
        scene = world.scene(paths)
        for step in range(target):
            def rank(item):
                q = item.q
                dist = self.distance(q)
                # First prefer a new frontage or the next setting in a pair.
                pair = .61 if len(self.accepted)%2 and 0.<dist<4.85 else 0.
                return (item.target + pair - .39*self.by_edge[q.edge]
                        - .28*(dist<9.5 and not pair),-q.edge,-q.position)
            while pool:
                c = max(pool,key=rank)
                pool.pop(next(i for i,v in enumerate(pool) if v is c))
                q = c.q
                if not self.fits(q):
                    continue
                if len([b for b in self.reserved if q.footprint.dwithin(b,6.6)])>=2:
                    continue
                for routes in c.options:
                    if any(part.dwithin(s.LineString(p[:,:2]),.48)
                           for part in self.reserved for p in routes):
                        continue
                    if all(joint._both(scene,path) for path in routes):
                        self.add(q,routes)
                        break
                    stats['failed_walks'] += 1
                else:
                    continue
                break
            else:
                return

    def accents(self, options, target):
        pieces = 0
        for q in options:
            if pieces>=target:
                break
            if not self.fits(q):
                continue
            cluster = sum(q.footprint.dwithin(k,6.6) for k in self.reserved)
            if cluster>=2 or (q.role=='art' and self.distance(q)<5.):
                continue
            if any(a.role==q.role and a.footprint.dwithin(q.footprint,
                   28. if q.role=='art' else 6.3) for a in self.frames.values()):
                continue
            if self.by_edge[q.edge] >= 5:
                continue
            self.add(q,[])
            pieces += 1


def plan(data,rows,points,folders):
    sites = defaultdict(list)
    for q in rows:
        sites[q.bid].append(q)
    if not sites:
        return [],{}
    world = geometry.Geometry(data,folders)
    accepted = []
    stats = Counter()
    for bid,group in sorted(sites.items()):
        contacts = [p['xyz'] for p in points[bid]]
        candidates,art = groups(group,contacts,world.occupants)
        count = len({q.frame for q in group})
        activity = sum(q.mood.activity for q in group)/len(group)
        goal = max(2,round(count*(.061+.078*activity)))
        landing = Landing()
        landing.chairs(candidates,world,goal,stats)
        landing.accents(art,1+round(.053*count))
        accepted.extend(landing.accepted)
        stats['offered'] += len(group)
        stats['actions'] += len(candidates)
        stats['target'] += goal
        stats['lots'] += bool(landing.accepted)
    world.check()
    accepted.sort(key=lambda p:p.bay.frame)
    return accepted,dict(stats,installed=len(accepted),active=sum(p.active for p in accepted))
