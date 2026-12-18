"""Block frames, primary pedestrian network and parcels selected after construction.

The occupied plots are fixed. Connect the actual landing points to the arcade network,
use their orientations and the measured building lines as a local street grid, and
keep negative space for long views. This is a second subdivision pass, in metres.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cached_property
from math import atan2, cos, degrees, radians, sin
import random

import numpy as np
import shapely as s
from shapely.affinity import affine_transform

from .reserve import lane, chunks


@dataclass(frozen=True)
class Axis:
    x: float
    y: float
    angle: float

    @cached_property
    def rotation(self):
        return cos(radians(self.angle)), sin(radians(self.angle))

    def xy(self, x, y):
        c, u = self.rotation
        return self.x + x*c - y*u, self.y + x*u + y*c

    def global_geometry(self, local):
        c, u = self.rotation
        return affine_transform(local, [c, -u, u, c, self.x, self.y])

    def local_geometry(self, world):
        c, u = self.rotation
        return affine_transform(world, [c, u, -u, c, -c*self.x-u*self.y, u*self.x-c*self.y])

    def subframe(self, x, y, offset=0.):
        return Axis(*self.xy(x, y), self.angle + offset)

    def box(self, x0, y0, x1, y1):
        return self.global_geometry(s.box(x0, y0, x1, y1))

    def line(self, x0, y0, x1, y1):
        return s.LineString([self.xy(x0, y0), self.xy(x1, y1)])


def axes(site, index):
    """Votes for parcel bearings, weighted by metres of tangent, modulo a quarter turn."""
    boundary = site.poly[index]
    lengths = Counter()
    alignments = defaultdict(Counter)

    def vote(a, w):
        a = round((a + 45.) % 90. - 45., 2)
        key = round(a/5) % 18
        lengths[key] += w
        alignments[key][a] += w

    for ring in s.get_parts(boundary):
        points = list(ring.exterior.coords)
        for (x, y), (u, v) in zip(points, points[1:]):
            vote(degrees(atan2(v-y, u-x)), ((v-y)**2 + (u-x)**2)**.5)
    for j in site.primary.query(boundary):
        vote(site.shells[j][1][5], min(75, site.primary.shapes[j].length*.65))
    keys = lengths.most_common(4)
    origin = boundary.centroid
    results = []
    for k, w in keys:
        if w < keys[0][1]*.22:
            continue
        a = alignments[k].most_common(1)[0][0]
        if not any(abs((r.angle - a + 45.) % 90 - 45.) < 8 for r in results):
            results.append(Axis(round(origin.x, 2), round(origin.y, 2), a))
    return results[:2]


# Public views across the formal district. The nominal block at (40,520) is a
# 212-m square. Even filled along its outside edges, it needs a passage aligned
# on the spire and a broad diagonal along each side of the transit court.
def parade():
    return s.union_all([
        lane([(32, 325), (32, 409), (40, 563), (40, 760)], 42),
        lane([(-69, 627), (-14, 551), (25, 512), (132, 410)], 10),
        lane([(-65, 434), (21, 522), (145, 609)], 10),
        lane([(-166, 343), (32, 343), (250, 343)], 22),
        lane([(186, 204), (62, 317)], 16),
        lane([(-51, 262), (32, 343), (125, 295)], 15),
        lane([(405, 870), (431, 908), (470, 970)], 18),
    ])


def avenue(site, index, basis, free):
    """Lay out a junction in broad voids *before* occupying the street frontages.

    Leave a small plaza where the two uninterrupted cuts meet. An offset axis
    prevents the empty portions of every block turning into identical crosses.
    """
    plot = site.poly[index]
    centre = site.blocks[index]
    district = centre['district']
    if free.area < 2300 or plot.area < 4200:
        return s.Polygon()
    space = basis.local_geometry(free)
    pieces = s.get_parts(space)
    reserve = []
    roll = random.Random(782173 + centre['block_id'])
    for part in sorted(pieces, key=lambda h: -h.area):
        if part.area < 1860 or part.buffer(-8.4).is_empty:
            continue
        # Walk between public edges, rather than plan to a dead-end medial point.
        x0, y0, x1, y1 = part.bounds
        long = max(x1-x0, y1-y0)
        if long < 58:
            continue
        plaza = s.maximum_inscribed_circle(part, tolerance=.6).coords[0]
        x, y = plaza
        civic = district == 'capitol_civic'
        wd = 7.5 if civic else roll.uniform(4.65, 6.2)
        horizontal = (x1-x0) > (y1-y0)
        cross = part.area > 3800
        if horizontal or cross:
            reserve.append(s.box(x0-3, y-wd/2, x1+3, y+wd/2))
        if not horizontal or cross:
            reserve.append(s.box(x-wd/2, y0-3, x+wd/2, y1+3))
        if cross:
            reserve.append(s.Point(x, y).buffer(11 if civic else 8, quad_segs=2))
    return basis.global_geometry(s.union_all(reserve)).intersection(plot) if reserve else s.Polygon()


@dataclass
class Parcel:
    block: int
    key: str
    axis: Axis
    z: float
    # Width and depth of the conservative lot envelope, including all eaves.
    width: float
    depth: float
    height: float
    # Local XY from centre of envelope to the actual mesh insertion point.
    dx: float = 0.
    dy: float = 0.
    kind: str = 'anchor'
    zone: str = ''
    address: int = -1
    through: bool = False
    # Centreline between facade openings, in parcel coordinates. Where present,
    # this describes a whole assembly with both gateways and any doglegs.
    route: tuple = ()

    def mouth(self, back):
        a, b = (self.route[-1], self.route[-2]) if back else self.route[:2]
        yaw = degrees(atan2(a[1]-b[1], a[0]-b[0]))
        return self.axis.subframe(*a, yaw)

    @cached_property
    def shape(self):
        return self.axis.box(-self.width/2, -self.depth/2, self.width/2, self.depth/2)

    @cached_property
    def path(self):
        if self.route:
            mouths = [self.mouth(side).box(-.18, -1.6, 3.26, 1.6) for side in (False, True)]
            if self.key == 'bazaar':
                for direction in (-1,1):
                    y = self.depth*.5*direction
                    mouths.append(self.axis.box(-1.6,y,1.6,y+3.26*direction))
            return s.union_all(mouths)
        # Continuously protect the usable apron, even when the shell is closed.
        front = self.axis.box(-self.width*.44, -self.depth/2-2.65,
                              self.width*.44, -self.depth/2+.05)
        if not self.through:
            return front
        back = self.axis.box(-1.32, self.depth/2-.05, 1.32, self.depth/2+2.42)
        if self.kind in ('garden','hall'):
            side = self.axis.box(-self.width*.5-2.36,-1.58,self.width*.5+2.36,1.58)
            return s.union_all([front,back,side.difference(self.shape)])
        return s.union_all([front, back])

    def origin(self):
        a = self.axis
        return (*a.xy(self.dx, self.dy), self.z, (a.angle+180) % 360-180)


class Block:
    """Every proposed row is a transaction. Never leave half of a shared entrance."""
    def __init__(self, site, i, reserve, sight):
        self.site = site
        self.i = i
        block = site.blocks[i]
        self.id = block['block_id']
        self.z = block['z']
        self.zone = block['district']
        self.plot = site.poly[i]
        self.frames = axes(site, i)
        self.primary = self.frames[0]
        self.sequence = random.Random(3819197 + 79*self.id)
        self.avenue = avenue(site, i, self.primary, reserve)
        if sight.intersects(self.plot):
            self.avenue = self.avenue.union(sight.intersection(self.plot))
        self.free = reserve.difference(self.avenue)
        self.baseline = self.free
        self.parcels = []
        self.hard = site.assets.shapes[site.obstacles(i)]
        self.hard_tree = s.STRtree(self.hard)
        self.addresses = Counter(site.shells[j][0] for j in site.primary.query(self.plot))
        self.fronts = []
        self.sections = []
        self.gates = {}
        self.passage_plans = {}
        self.prepare()

    def prepare(self):
        s.prepare(self.free)
        self.outlines = s.STRtree([p.shape for p in self.parcels])

    def admits(self, parcel, apron=True):
        if not self.free.covers(parcel.shape):
            return False
        if apron:
            if self.hard_tree.query(parcel.path, predicate='intersects').size:
                return False
            if self.outlines.query(parcel.path, predicate='intersects').size:
                return False
        return True

    def add(self, parcels, gap=1.3):
        footprints = []
        for parcel in parcels:
            parcel.zone = self.zone
            self.parcels.append(parcel)
            self.addresses[parcel.key] += 1
            footprints.append(parcel.shape.buffer(gap, join_style='mitre'))
            footprints.append(parcel.path)
            self.fronts.append(parcel.path)
        self.free = self.free.difference(s.union_all(footprints))
        self.prepare()

