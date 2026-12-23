"""Build non-negotiable constraints from the *shipped* routes and access geometry.

Use independent layers. A walkable route may pass under an overhead gallery in the
future but a train viaduct or a landing approach may never be used that way.
"""
from pathlib import Path
from functools import cached_property
import json
import math

import numpy as np
import shapely as s
from shapely.affinity import translate
from .measure import is_viaduct
from .viaduct import GUIDE_M, Overhead

from .survey import GEOMETRY, LAYERS, load, chunks, terraces, obbs, build_site

ENTRIES = GEOMETRY.with_name('meridian_next_interiors_envelope.json')


def xy(p):
    return p[0], p[1]


def lane(points, width, closed=False):
    path = [xy(p) for p in points]
    if closed and path:
        path.append(path[0])
    if len(path) <= 1 or len(set(path)) == 1:
        return s.Point(path[0]).buffer(width/2, quad_segs=6)
    return s.LineString(path).buffer(width/2, quad_segs=6)


def walks(city):
    for j, layer in enumerate([None, *LAYERS]):
        data = load(layer) if layer else city
        for route in data.get('walk_paths', ()):
            if route['points']:
                yield lane(route['points'], 3.1 if not j else 2.6, route.get('closed'))
        for marker in [*data.get('npc_spots', ()), *data.get('player_spots', {}).values()]:
            yield s.Point(*xy(marker['point'])).buffer(2.15, quad_segs=6)
    for row in json.loads(ENTRIES.read_bytes())['envelopes']:
        door = xy(row['door_world_xyz'])
        route = row['route_to_pavement']
        a = math.radians(row['door_facing_yaw_deg'])
        lead = (door[0] + 3.25*math.cos(a), door[1] + 3.25*math.sin(a))
        yield lane([door, lead], 3.9)
        if route:
            yield lane(route, 2.45)
    for mode in ('transfers', 'ferry_transfers'):
        for ticket in city['high_line'][mode]:
            for key in ('reader', 'arrival'):
                p = ticket.get(key)
                if p and isinstance(p, list):
                    yield s.Point(*xy(p)).buffer(2.7)
    for hub in city['hubs']:
        yield s.Point(*hub['xy']).buffer(10)


def civic(city, ground):
    for pad in city['pads']:
        u, v = pad['nose'][:2]
        x, y = pad['centre'][:2]
        w, d = pad['size_m'][:2]
        # Keep a full wingspan margin outside the allocated pad and a clear
        # passage to the stair. Also protect the unbounded air above it.
        yield s.Polygon([(x + a*u + b*v, y + a*v - b*u) for a, b in
                         s.box(-d/2, -w/2, d/2, w/2).exterior.coords]).buffer(13)
    for key in ('station_cuts', 'station_aprons'):
        for row in chunks(ground, key):
            yield s.Polygon(row['ring']).buffer(2.25)
    for key in ('parks', 'courtyards'):
        for row in chunks(ground, key):
            yield s.Polygon(row['poly']).buffer(.55)
    for row in chunks(ground, 'interchange_links'):
        yield lane([row['p0'], row['p1']], row['width_m'] + 3)
    for row in chunks(ground, 'terrace_access'):
        yield lane([row['terrace'], row['pavement']], row['width_m'] + 2.35)
    for a, b, half, _ in chunks(ground, 'plinths'):
        yield lane([a, b], 2*half+.4)
    for m in chunks(ground, 'markers'):
        yield s.Point(*xy(m['base'])).buffer(1.5)
    for stub in city['showcase_anchors'].values():
        if 'p0' in stub and 'p1' in stub:
            yield lane([stub['p0'], stub['p1']], 5.5)


def alleys(ground):
    for row in chunks(ground, 'alleys'):
        yield lane([row['p0'], row['p1']], row['width_m'] + .55)


FOUNDRY = 'cdi3_underworld_noodle_alley_block_24m'


def thresholds(shells):
    """Keep both ends of the old East Foundry noodle hall open for pedestrians.

    The hall extends along local Y, 10.44m each side. Unlike a single-tenant
    door in the old address list, it has two public exits through its mesh.
    """
    for key, r in shells:
        if key == FOUNDRY:
            a = math.radians(r[5])
            x, y, u, v = r[2], r[3], math.sin(a), math.cos(a)
            for side in (-1, 1):
                yield s.Polygon([(x+v*dx-u*dy*side, y+u*dx+v*dy*side)
                                 for dx, dy in ((-1.55, 9.8), (-1.55, 15.2),
                                                (1.55, 15.2), (1.55, 9.8))])


class Layer:
    def __init__(self, shapes):
        self.shapes = np.asarray(shapes)
        self.tree = s.STRtree(self.shapes)

    def query(self, zone):
        return self.tree.query(zone, predicate='intersects')

    def overlap(self, zone):
        return self.shapes[self.query(zone)]


class Site:
    """All geometry is represented in the same local XY frame as the cooked chunks."""
    def __init__(self, catalogue, *, renewal=None, ground_files=None):
        self.renewal = renewal
        self.city, self.world, self.shells, self.other, self.hosts = build_site(
            catalogue, include_ground=True, renewal=renewal)
        from .terrain import paired
        self.ground_proxies = paired(self.hosts, ground_files or {})
        self.blocks, self.poly = terraces(self.world)
        self.rows = self.shells + self.other
        ext = {k: b['extent'] for k, b in catalogue.items()}
        shapes, self.lo, self.hi = obbs(self.rows, ext)
        for i, (key, r) in enumerate(self.rows):
            if not is_viaduct(key):
                continue
            assert not r[5] and (len(r) == 6 or r[6:] == [0, 0, 1])
            boxes = s.box(*np.array(catalogue[key]['strips']).T)
            shapes[i] = translate(s.union_all(boxes), r[2], r[3])
        self.assets = Layer(shapes)
        self.primary = Layer(shapes[:len(self.shells)])
        # Only the full-height pass uses the unconditional railway reservation.
        self.overhead = Overhead(self, catalogue)
        from ..urban_blocks.concourse import reservations
        self.by_id = {b['block_id']: i for i, b in enumerate(self.blocks)}
        self.protected = {
            # Use the same gauge as the low-height solver. Add 10 cm to
            # protect sharp bends and tessellated ends of the polyline.
            'rail': Layer([lane(r['points'], 2*(GUIDE_M+.10), r.get('is_closed'))
                           for r in chunks(self.world, 'rail_splines')]),
            'civic': Layer([*civic(self.city,self.world),*reservations(self,catalogue)]),
            'walks': Layer([*walks(self.city), *thresholds(self.shells)]),
            'alleys': Layer(list(alleys(self.world))),
        }

    @cached_property
    def terrain(self):
        from .terrain import Ground, hosts
        return Ground(self.poly, self.blocks, hosts(self.hosts, overrides=self.ground_proxies))

    def obstacles(self, i, headroom=180., margin=4, min_z=-.76):
        block, z = self.poly[i], self.blocks[i]['z']
        near = self.assets.query(block.buffer(margin))
        # Do not populate bays over raised public corridors or the transfer
        # mezzanine. Fully buried subway tubes can pass beneath new foundations.
        return near[(self.hi[near] > z + min_z) & (self.lo[near] < z + headroom)]

    def reserve(self, i, headroom=180., inset=1.6, clear=1.55):
        land = self.poly[i]
        near = self.obstacles(i, headroom)
        hard = self.assets.shapes[near]
        closed = [s.buffer(hard, clear, join_style='mitre', mitre_limit=1.6)]
        closed += [layer.overlap(land) for layer in self.protected.values()]
        walls = s.union_all(np.concatenate(closed))
        return land.buffer(-inset, join_style='mitre').difference(walls).difference(self.terrain[i].body)

