"""Find level places beside the new tower approaches and on the outer terrace lip."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property
from itertools import product, chain
from math import dist, floor
from types import SimpleNamespace

import numpy as np
import shapely as s

from ...quarters import wards
from ...urban_blocks.plans import Axis, edges
from ...urban_blocks.verify.sources import Sources
from .. import street_trade
from ..footings import clearance
from ..roadside.measure import _box_hit, _sample
from ..street_edges.survey import Map

# Front of the seat is local -Y. A sit point is never a walking target.
# Allow a full 1.42 m for the local turn before joining the thoroughfare.
BAYS = {
    'supper': (3.82, 2.87, 3.82),
    'coffee': (3.63, 2.54, 3.42),
    'bench': (3.15, 1.46, 2.97),
    'perch': (1.96, 1.05, 1.89),
    'garden': (3.15, 1.12, 1.84),
    'art': (2.45, 2.35, 4.41),
}


@dataclass(frozen=True)
class Bay:
    bid: int
    edge: int
    position: int
    axis: Axis
    z: float
    role: str
    zone: str
    mood: street_trade.Character

    @property
    def building(self):
        return SimpleNamespace(row=-1)

    @property
    def span(self):
        return BAYS[self.role]

    @property
    def frame(self):
        return self.bid, self.edge, self.position

    @property
    def active(self):
        return self.role not in ("garden", "art")

    @property
    def bounds(self):
        width, deep, top = self.span
        return width*.5, -1.47 if self.active else -.15, deep, max(top,2.23)

    @cached_property
    def footprint(self):
        w,y,d,_ = self.bounds
        return self.axis.box(-w,y,w,d)

    @cached_property
    def corners(self):
        w,y,d,h = self.bounds
        return np.array([(*self.axis.xy(x,t), self.z+z) for x,t,z in
                         product((-w,w),(y,d),(-.115,h))])

    def intersects(self, tri, *, on_backing=False):
        w,y,d,h = self.bounds
        c,u = self.axis.rotation
        lo,hi = np.array([-w-.041, y-.032, .044]), np.array([w+.041,d+.041,h+.11])
        t = (tri-[self.axis.x,self.axis.y,self.z]) @ np.array([
            (c,-u,0.),(u,c,0.),(0.,0.,1.)])
        keep = ((t.min(1)<hi)&(t.max(1)>lo)).all(1)
        if not keep.any():
            return False
        return _box_hit(t[keep]-(hi+lo)*.5, (hi-lo)*.5)

    def samples(self):
        w,y,d,h = self.bounds
        return [self.axis.xy(x,t) for x,t in product(
            np.linspace(-w,w,5),[y,0.,d*.42,d])]


def reserves(atlas, hosts):
    """Fit to actual terrace returns. Keep the public door apron completely open."""
    lots = defaultdict(list)
    for h in hosts:
        lots[h.bid].append(h)
    for bid, towers in sorted(lots.items()):
        zone = towers[0].district
        terrain, z = atlas.plot(bid)
        apertures = [h.xyz(*p) for h in towers for p in h.portals()]
        walkable = terrain.buffer(-.32)
        s.prepare(walkable)
        for edge, (axis, length) in enumerate(edges(terrain)):
            if length < 5.7:
                continue
            n = max(1, floor((length-2.25)/3.56))
            for i in range(n):
                x = (length-2.25)*((.5+i)/n-.5)
                px,py = axis.xy(x,1.86)
                if any(dist((px,py),p[:2])<5.3 for p in apertures):
                    continue
                climate = wards.local(zone,bid,px,py)
                mood = street_trade.sample(SimpleNamespace(axis=axis,climate=climate),x,1.86)
                # Alternate the scales by maintenance and street use. A single
                # frontage can have several pairs of tables and a quieter end.
                for role in menu(mood,bid,edge,i):
                    frame = axis.subframe(x,BAYS[role][1]+.52,180.)
                    pose = Axis(round(frame.x,5),round(frame.y,5),round(frame.angle%360.,5))
                    q = Bay(bid,edge,i,pose,z,role,zone,mood)
                    if walkable.covers(q.footprint):
                        yield q


def menu(mood,bid,edge,index):
    choice = wards.unit("veranda",bid,edge,index//3)
    if mood.family in ("night","market","promenade"):
        yield "supper" if choice < .62 else "coffee"
    elif choice < .35:
        yield "coffee"
    if choice > .79 and mood.wealth > .49:
        yield "art"
    yield "bench"
    yield "perch"
    yield "garden"


def deck(atlas, bays):
    """A receiver must be flush across the whole bay and the standing aisle."""
    groups = defaultdict(list)
    for q in bays:
        groups[q.bid].append(q)
    for bid, group in sorted(groups.items()):
        footprint,z = atlas.plot(bid)
        pts = np.asarray([q.samples() for q in group])
        xy = pts.reshape(-1,2)
        levels = np.full(len(xy),-np.inf)
        _sample(atlas.tiles.faces(footprint),s.STRtree(s.points(xy)),xy,np.full(len(xy),z),levels)
        good = (np.abs(levels.reshape(len(group),-1)-z)<=.012).all(1)
        for q,ok in zip(group,good,strict=True):
            if ok:
                yield q


def candidates(data, hosts, *, folders, reserved=()):
    atlas = Map(folders)
    bays = list(reserves(atlas,hosts))
    if not bays:
        return [], {}
    corners = np.stack([q.corners for q in bays])
    tree = s.STRtree([q.footprint for q in bays])
    lo,hi = corners[:,:,2].min(1),corners[:,:,2].max(1)
    active = (dict(activity=data.get("activity",{}).get("places",())),)
    paths = chain(clearance.legs(data,active), (np.asarray(p,float) for p in reserved))
    blocked = clearance.pedestrians(tree,lo,hi,paths)
    stats = dict(proposed=len(bays),paths=len(blocked))
    assets = Sources(tuple(folders))
    actors = clearance.placements(assets,data,(),(),())
    clearance.neighbors(assets,actors,bays,tree,lo,hi,blocked)
    if list(assets.changed()):
        raise ValueError("Street changes during terrace survey")
    stats["fixtures"] = len(blocked)-stats["paths"]
    kept = list(deck(atlas,(q for j,q in enumerate(bays) if j not in blocked)))
    return kept, dict(stats, stable=len(kept))
