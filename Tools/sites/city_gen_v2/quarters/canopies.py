"""Raised service galleries, weather protection and cross-lane bridles.

Roots are keyed to ground-level shops only. Upper pieces may extend over a
pedestrian reservation if they leave headroom. The two grounded feet of a crossing
are tested separately from the crossbeam, including a fresh accessibility test.
"""
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property
import math
import random

import shapely as s

from .network import acceptable
from .plan import Axis


@dataclass
class Fixture:
    block: int
    key: str
    axis: Axis
    z: float
    address: int
    kind: str

    def origin(self):
        return self.axis.x, self.axis.y, self.z, (self.axis.angle+180) % 360 - 180

    def footprint(self, stock):
        q = stock[self.key]
        return self.axis.box(*q['bounds_min'][:2], *q['bounds_max'][:2])

    def feet(self, stock):
        """Conservative 42 cm deep support zones across both ends."""
        half = stock[self.key]['bounds_max'][1]
        return (self.axis.box(-1.405, -half, 1.405, .42-half),
                self.axis.box(-1.405, half-.42, 1.405, half))


def build_up(block, lanes, stock):
    """Weather breaks are staggered along the row. One booth may carry a tower of
    rooms, its neighbour a single condenser, another a completely open terrace.
    """
    roofs = []
    weather = []
    bodies = s.STRtree([p.shape for p in block.parcels])
    for i, p in enumerate(block.parcels):
        if p.kind != 'booth':
            continue
        seq = random.Random(p.address*7103 + i*3109 + 107)
        line = lanes[p.address]
        x, y, z, _ = p.origin()
        base = Axis(x, y, p.axis.angle)
        depth = stock[p.key]['depth_m']
        upper = [q for q in stock.values() if q['family']=='upper' and q['width_m'] == p.width
                 and q['bounds_max'][1] <= depth]
        caps = [q for q in stock.values() if q['family']=='roof' and q['width_m'] == p.width
                and q['bounds_max'][1] <= depth]

        def seat(q, bottom):
            fixture = Fixture(block.id, q['id'], base, bottom, p.address, q['family'])
            poly = fixture.footprint(stock)
            if not block.plot.covers(poly) or block.hard_tree.query(poly, predicate='intersects').size:
                return False
            if any(int(j)!=i for j in bodies.query(poly, predicate='intersects')):
                return False
            if any(poly.intersection(obstruction).area > .0001 and parent != i
                   for parent, obstruction in weather):
                return False
            weather.append((i, poly))
            roofs.append(fixture)
            return True

        cover = seq.random()
        if cover < (.65 if line.style != 'industrial_catwalk' else .34):
            seat(stock[stock[p.key]['canopy']], z)
        z += 4.32
        count = seq.choices([0, 1, 2, 3], [15, 42, 32, 11] if line.style == 'neon_market'
                           else [32, 43, 21, 4])[0]
        for _ in range(count):
            seq.shuffle(upper)
            if not any(seat(q, z) for q in upper):
                break
            z += 3.54
        if caps and seq.random() < (.41 if count else .29):
            seat(seq.choice(caps), z)
    return roofs


def station(spine, p):
    c, u = spine.axis.rotation
    x, y = p.axis.x - spine.axis.x, p.axis.y - spine.axis.y
    return c*x + u*y


def openings(spine, shops):
    # Put the goalpost at a visually legible threshold, never halfway across a bay.
    candidates = []
    for p in shops:
        mid = station(spine, p)
        for x in (mid - p.width/2 - 1.65, mid + p.width/2 + 1.65):
            if 2.55 < x < spine.length-2.55:
                neighbours = sum(abs(station(spine, q)-x) <= 14 for q in shops)
                candidates.append((neighbours, x))
    return [x for n, x in sorted(candidates, reverse=True)]


def cross(block, access, lanes, stock, fixtures):
    by_line = defaultdict(list)
    for p in block.parcels:
        if p.kind == 'booth':
            by_line[p.address].append(p)
    bridges = []
    existing = [p.shape for p in block.parcels] + [q.footprint(stock) for q in fixtures]
    shapes = s.STRtree(existing)
    aprons = s.STRtree([p.path for p in block.parcels])
    for address, row in sorted(by_line.items()):
        if len(row) < 3:
            continue
        spine = lanes[address]
        starts = []
        style = 'duct' if (spine.style == 'industrial_catwalk') != (address%4 == 0) else 'bridge'
        clear = spine.width + .55
        first = [block.gates[address]] if address in block.gates else []
        for x in first + openings(spine, row):
            if any(abs(x-u)<16 for u in starts):
                continue
            basis = spine.axis.subframe(x, 0)
            for size in (6, 8, 10, 12):
                if size - .84 < clear + .025:
                    continue
                key = f'nl41_{style}{size:02d}'
                item = Fixture(block.id, key, basis, block.z, address, style)
                hull = item.footprint(stock)
                if shapes.query(hull, predicate='intersects').size or not block.plot.covers(hull):
                    break
                if block.hard_tree.query(hull, predicate='dwithin', distance=.18).size:
                    break
                if block.site.protected['civic'].query(hull).size:
                    break
                if any(hull.intersects(p.footprint(stock)) for p in bridges):
                    break
                posts = item.feet(stock)
                if not all(block.baseline.covers(q) and access.surface.covers(q)
                           and not aprons.query(q, predicate='intersects').size for q in posts):
                    continue
                # Subtract both supports and repeat the whole-block test with
                # every previous support left in place.
                previous = access.open
                access.open = previous.difference(s.union_all(posts).buffer(access.radius))
                checks = access.test(block.parcels)
                if all(acceptable(r, p) for p, r in zip(block.parcels, checks)):
                    bridges.append(item)
                    starts.append(x)
                    style = 'bridge' if style == 'duct' else 'duct'
                    break
                access.open = previous
            if len(starts) >= (2 if len(row) >= 8 else 1):
                break
    return bridges

