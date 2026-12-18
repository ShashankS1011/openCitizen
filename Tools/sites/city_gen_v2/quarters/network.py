"""Independent pedestrian envelope test for whole blocks, in site's horizontal frame.

Start at landings which actually meet the mesh, then measure sidewalk connectivity
with a round pedestrian, not a ray. An internal passage can connect components but
can't serve as proof that the same passage leads to a second public edge.
"""
from collections import defaultdict
from dataclasses import dataclass
import math

import numpy as np
import shapely as s

from .survey import chunks


def links(ground):
    out = defaultdict(list)
    for q in chunks(ground, 'terrace_access'):
        x, y = q['terrace'][:2]
        u, v = q['pavement'][:2]
        d = math.hypot(x-u, y-v)
        if d > .02:
            out[q['block_id']].append((x, y, (x-u)/d, (y-v)/d))
    return out


def bearing(block):
    """The exact source of the rendered top triangles, including subway apertures."""
    if 'cut_surface' in block:
        triangles = block['cut_surface']
    else:
        p = block['poly']
        triangles = [[p[k] for k in tri] for tri in block['tris']]
    pieces = [s.Polygon([v[:2] for v in tri]) for tri in triangles]
    # Shared edges may differ at the last binary digit after clipping. The source
    # grid is centimetres. Weld below 0.1 mm before erosion so an internal edge
    # cannot produce a fictitious 1.14 m wide obstacle.
    return s.union_all([q for q in pieces if q.area > 1e-8], grid_size=.0001)


def approach(p, back=False, x=0):
    if p.route:
        return s.Point(*p.mouth(back).xy(1.02, x))
    return s.Point(*p.axis.xy(x, (1 if back else -1)*(p.depth*.5 + 1.02)))


def ground_obstacles(site, i, radius, margin=2.45):
    hard = site.overhead.shapes(site, i, 2.25, min_z=.21)
    return s.union_all(s.buffer(hard, radius, quad_segs=5))


@dataclass
class Check:
    reachable: bool
    accessible_end: bool
    through_route: bool
    on_ground: bool
    front: int
    back: int


class Access:
    def __init__(self, site, i, landings, radius=.57):
        self.i = i
        self.landings = landings
        self.base = site.blocks[i]
        self.surface = bearing(site.blocks[i]).buffer(.00005, quad_segs=2)
        self.radius = radius
        self.grade = site.terrain[i]
        self.fixed = ground_obstacles(site, i, radius)
        self.open = site.poly[i].intersection(self.surface).buffer(-radius, quad_segs=5)
        # Raised terrain cuts flat circulation, not the physical stair
        # that supplies a landing. The upper treads can lie behind the
        # start and overlap its 57 cm setback. Test the complete ray
        # against fixed objects and seed only where it reaches open floor.
        self.open = self.open.difference(self.fixed).difference(self.grade.high)
        s.prepare(self.surface)
        self.entries = []
        for x, y, u, v in landings:
            # Move into the terrace from the physical stair. Require that the whole
            # centreline is free. Seed within the usable area, not on the curb itself.
            ray = s.LineString([(x, y), (x+u*1.16, y+v*1.16)])
            if not self.fixed.intersects(ray):
                self.entries.append(ray)

    def test(self, parcels):
        walls = (s.union_all(s.buffer([p.shape for p in parcels], self.radius, quad_segs=5))
                 if parcels else s.Polygon())
        pieces = s.get_parts(self.open.difference(walls))
        components = s.STRtree(pieces)

        def region(v):
            q = components.query(v, predicate='intersects')
            return int(q[0]) if len(q) else -1

        seeds = {region(v) for v in self.entries} - {-1}
        front = [region(approach(p)) for p in parcels]
        back = [region(approach(p, True)) if p.through else -1 for p in parcels]
        doors = defaultdict(list)
        for i, (a, b) in enumerate(zip(front, back)):
            if a >= 0 and b >= 0 and a != b:
                doors[a].append((b, i))
                doors[b].append((a, i))

        def visit(skip=-1):
            active = set(seeds)
            q = list(active)
            while q:
                for next_part, j in doors[q.pop()]:
                    if j != skip and next_part not in active:
                        q.append(next_part)
                        active.add(next_part)
            return active

        active = visit()
        results = []
        for j, (p, a, b) in enumerate(zip(parcels, front, back)):
            clear = a in active
            end = b in active if p.through else True
            alternate = False
            if p.through and clear and end:
                other = active if a == b else visit(j)
                alternate = a in other and b in other
            supported = self.surface.covers(p.shape) and self.grade.permits(p)
            results.append(Check(clear, end, alternate, supported, a, b))
        self.components = pieces
        self.seeds = seeds
        self.active = active
        return results


def acceptable(result, row):
    return result.reachable and result.on_ground and (not row.through or result.through_route)


def repair(block, access, stock):
    """Retain all possible good rows. Never let one inaccessible room kill a whole street.

    New activity can expose another way out. Try turning individual lots and closing
    one-ended passages, then removing a single bottleneck, and flood again.
    """
    from dataclasses import replace
    rows = list(block.parcels)
    if not access.entries:
        return []
    # Parcel coverage is invariant to flipping a row OR swapping between a through
    # and closed variant of the same size. A valid alternate path does not depend
    # on that door being open. Re-test after changes to the graph nonetheless.
    while rows:
        checks = access.test(rows)
        if all(acceptable(r, p) for p, r in zip(rows, checks)):
            break
        if not access.seeds:
            return []
        altered = False
        for j, (p, r) in enumerate(zip(rows, checks)):
            if acceptable(r, p):
                continue
            # A short, inaccessible branch at the back can become a proper shop.
            # All such variants share dimensions, but the new height is explicit.
            options = []
            if p.kind == 'court' and p.through:
                options = [a for a in stock[p.width] if not a['through']]
                options.sort(key=lambda a: (block.addresses[a['id']], abs(a['height_m']-p.height)))
            if r.on_ground and options and (r.reachable or r.accessible_end):
                asset = options[0]
                candidate = replace(p, key=asset['id'], height=asset['height_m'], through=False)
                if r.reachable and not block.hard_tree.query(candidate.path, predicate='intersects').size:
                    rows[j] = candidate
                    altered = True
                    break
            if r.on_ground and not r.reachable and not p.route:
                candidate = replace(p, axis=p.axis.subframe(0, 0, 180))
                if options:
                    asset = options[0]
                    candidate = replace(candidate, key=asset['id'], height=asset['height_m'], through=False)
                if not candidate.through:
                    pt = approach(candidate)
                    if any(access.components[k].covers(pt) for k in access.active):
                        nearby = any(near.shape.intersects(candidate.path)
                                     for t, near in enumerate(rows) if t != j)
                        if not nearby and not block.hard_tree.query(candidate.path, predicate='intersects').size:
                            rows[j] = candidate
                            altered = True
                            break
        if altered:
            continue
        # Discard the least expensive bad parcel at a bottleneck. Recompute to see
        # whether the new gap admits the entire rest of the court.
        blocked = [j for j, (p, r) in enumerate(zip(rows, checks)) if not acceptable(r, p)]
        mouths = [access.components[k] for k in sorted(access.active)]
        touched = s.STRtree(mouths)
        def cost(j):
            p = rows[j]
            edge = touched.query(p.shape, predicate='dwithin', distance=1.45).size > 0
            return (checks[j].on_ground, not edge, p.width*p.depth)
        rows.pop(min(blocked, key=cost))
    return rows

