"""Preserve a station landing and its surveyed flight through a new street."""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import atan2, degrees, dist

import numpy as np
import shapely as s

from ..quarters import survey, terrain
from ..quarters._envelope_geometry import checked
from ..urban_blocks.plans import Axis, union
from .promenade import public_exits


@dataclass(frozen=True)
class Landing:
    name: str
    axis: Axis
    width: float
    channel: object
    station: float
    street: float
    length: float
    door: object = None
    apron: tuple = ()
    plated: float = 0.
    lanes: tuple = ()

    @property
    def half_width(self):
        return self.width*.405

    def height(self, x, y):
        u, v = self.axis.rotation
        dx, dy = x-self.axis.x, y-self.axis.y
        at = dx*u + dy*v
        if (self.plated and at >= -self.length-self.plated-.001
                and abs(dy*u-dx*v) <= self.half_width):
            t = min(1., max(0., -(at+self.length)/self.plated))
            return self.street+.025 + t*(self.station+.02-self.street)
        return self.street + (self.street-self.station)*max(-1., min(0., at/self.length))

    def _deck(self, block, obstacle):
        """Overpass a narrow terrace remnant at the first tread only."""
        x, y = self.axis.local_geometry(s.Point(self.apron)).coords[0]
        run = -self.length-x-.13
        if abs(y)>.02 or run<.90 or not 0.<self.street-self.station<=.42*run:
            return
        r = self.half_width+.015
        debris = self.axis.local_geometry(block.local(obstacle)).intersection(
            s.box(-self.length-.006, -r, 0., r))
        if debris.is_empty or debris.bounds[2] > -self.length+.006:
            return
        # Check vertical clearance over the new deck and ramp. A full
        # wall across the flight needs a different street design.
        zone = self.axis.box(-self.length-run, -r, 0., r)
        faces = block._window.faces
        world = block.global_geometry(zone)
        solids = terrain.section(faces, block.z+self.street+.009, block.z+self.street+terrain.HEAD)
        if s.intersects(solids, world).any():
            return
        return replace(self, plated=run)

    def path(self, block):
        e = self.door
        if e is None:
            x,y = self.apron
            u,v = self.axis.rotation
            head = ((x-.82*u,y-.82*v),self.apron)
        else:
            x,y = e.route[0][:2]
            head = ((x-.82*e.u,y-.82*e.v), *(v[:2] for v in e.route[:-2]))
        start, end = self.axis.xy(-self.length, 0.), self.axis.xy(0., 0.)
        a, b = np.array([block.axis.xy(*xy) for xy in (start, end)])
        # Check the actual, retained stair in its own inclined frame.
        # A neighbouring terrace can project over one side of the first
        # tread. Keep both thresholds and use a clear lane on the flight.
        faces = block._window.faces.copy()
        k = (faces[:, :, :2]-a) @ (b-a) / self.length**2
        faces[:, :, 2] -= block.z + self.station + k*(self.street-self.station)
        # Include the old apron lip when there is no signed lower approach.
        lip = .006 if e is None else 0.
        r = self.width*.5
        edges = block.global_geometry(self.axis.box(-self.length-lip, -r, 0., r))
        obstacle = terrain.footprint(faces, 0., edges, terrain.STEP, terrain.HEAD, 0.).intersection(edges)
        candidates = [(d, terrain.CLEAR) for d in (self.lanes or (0., r*.5, -r*.5))]
        if e is None and r>1.:
            # A retained side opening can be one metre wide. Keep at
            # least 13 cm beyond the capsule, then sweep the full route.
            candidates.extend((d, terrain.RADIUS+.13) for d in (r-.50, .50-r))
        for shift, clear in candidates:
            # Stand just inside each actual tread at an unsigned apron.
            inset = .012 if e is None else 0.
            p, q = self.axis.xy(-self.length+inset, shift), self.axis.xy(-inset, shift)
            run = block.global_geometry(s.LineString([p, q]))
            if not obstacle.dwithin(run, clear):
                return self, (*head, p, q, self.axis.xy(1.55, shift if self.lanes else 0.))
        if e is None:
            bridge = self._deck(block, obstacle)
            if bridge:
                toe = self.axis.xy(-self.length-bridge.plated, 0.)
                return bridge, (*head, toe, start, end, self.axis.xy(1.55, 0.))
        raise ValueError(('obstructed station stair', block.bid, self.name))


def apron_entry(block, site, row, *, module=None):
    """Find the internal aisle of an active station without a signed exit.

    The station apron owns the physical stair, not a building ID. Require
    its exact checked module at the measured pose, and agreement on the
    aisle among the surveyed instances of that same module.
    """
    if 'origin' not in row:
        return ()
    origin, yaw = row['origin'], row['yaw_deg']
    assets = block.atlas.assets
    keys = []
    for i in assets.nearby(s.Point(origin[:2]).buffer(.1)):
        key, r = assets.site.rows[i]
        if (dist(r[2:5], origin)<.003 and abs((r[5]-yaw+180.)%360.-180.)<.001
                and not any(r[6:8]) and (len(r)<=8 or r[8]==1.)
                and checked(assets.catalogue[key])):
            keys.append(key)
    if len(keys)!=1 or (module is not None and keys[0]!=module):
        return ()
    refs = []
    for d in block.atlas.doors:
        if d['part_id']==keys[0] and d['door_vestibule_clear'] and d['route_to_pavement']:
            pose = Axis(*d['center_xyz'][:2], d['yaw_deg'])
            refs.append(pose.local_geometry(s.Point(d['route_to_pavement'][0][:2])).coords[0])
    if len(refs)<2 or np.ptp(refs, axis=0).max()>.003:
        return ()
    return site.point(Axis(*origin[:2], yaw).xy(*np.median(refs, axis=0)))


def _continuations(site, axis, width):
    """The last stair sample may fall just short of the eroded footway.

    Only extend a measured station doorway along its own tread. Require
    continuous load-bearing floor beneath the new ramp and a clear public
    exit beyond the normal cutout. Keep the same lane on the stair and
    on the landing, including at drains or furnishings beside the toe.
    """
    if site.main.distance(s.Point(axis.xy(0., 0.))) > terrain.RADIUS:
        return
    for y in (0., width*.25, -width*.25):
        floor = axis.box(0., y-terrain.RADIUS, 1.55, y+terrain.RADIUS)
        lead = s.LineString((axis.xy(0., y), axis.xy(1.55, y)))
        tail = s.LineString((axis.xy(.60, y), axis.xy(1.55, y)))
        if (site.surface.covers(floor) and site.ground.covers(lead)
                and site.main.covers(tail)):
            yield y


def _neighbouring_exit(block, site, row):
    """Identify a neighbouring station whose lower landing is in this lot.

    A portal can lie outside the receiving parcel. Require the exact live
    module and surveyed aisle, then match the *same* descending stair in
    the door inventory. A nearby station or a clear toe alone is insufficient.
    """
    if 'origin' not in row:
        return None
    p, q = row['link']['p0'], row['link']['p1']
    matches = []
    for door in block.atlas.doors:
        route = door['route_to_pavement']
        if (door['door_vestibule_clear'] and len(route) == 3
                and dist(door['center_xyz'], row['origin']) < .003
                and abs((door['yaw_deg'] - row['yaw_deg'] + 180.) % 360. - 180.) < .001
                and dist(route[1], p) < .003 and dist(route[2], q) < .003):
            matches.append(door)
    if len(matches) != 1:
        return None
    door, = matches
    apron = apron_entry(block, site, row, module=door['part_id'])
    if not apron or dist(site.point(door['route_to_pavement'][0]), apron) >= .003:
        return None
    return 'door'+str(door['building_id']), apron


def landings(block, site, registered):
    for i, row in enumerate(survey.chunks(block.atlas.site.world, 'station_aprons')):
        if 'link' not in row or 'stair_cut' not in row:
            continue
        p, q = row['link']['p0'], row['link']['p1']
        if abs(q[2]-site.z) > .05 or not block.site_plot.covers(s.Point(q[:2])):
            continue
        a, b = site.point(p), site.point(q)
        door = next((e for e in site.doors if len(e.route)>=3 and
                     dist(e.route[-1][:2],b)<.01 and dist(e.route[-2][:2],a)<.01), None)
        key = 'door'+str(door.building) if door is not None else 'flight'+str(i)
        # The station building may belong to a neighbouring lot. Leave
        # its stair open even when only this side of the cut is ours.
        axis = Axis(*b, degrees(atan2(b[1]-a[1], b[0]-a[0])))
        lanes, apron = (), ()
        if key not in registered and q[2]-p[2] <= terrain.STEP:
            if p[2] <= q[2]:
                continue
            if door is None:
                match = _neighbouring_exit(block, site, row)
                if not match:
                    continue
                key, apron = match
            lanes = tuple(_continuations(site, axis, row['link']['width_m']))
            if not lanes:
                continue
        channel = block.local(s.Polygon(row['ring']).union(s.Polygon(row['stair_cut'])))
        if not apron and door is None:
            apron = apron_entry(block, site, row)
        yield Landing(key, axis, row['link']['width_m'], channel.buffer(.006),
                      p[2]-site.z, q[2]-site.z, dist(a,b), door if key in registered or lanes else None,
                      apron, lanes=lanes)


def register(block, site):
    paths = tuple(public_exits(block, site))
    links = tuple(landings(block, site, {key for key, _ in paths}))
    if not links:
        return replace(site, public_exits=paths)
    openings = union(link.channel for link in links)
    guard = openings.buffer(terrain.CLEAR, quad_segs=5)
    result = replace(site, station_links=links,
                     ground=site.ground.difference(openings),
                     raised=site.raised.difference(openings),
                     walk=site.walk.difference(guard),
                     flat_walk=site.flat_walk.difference(guard))
    exits = dict(paths)
    built = []
    for link in links:
        if link.door is not None or link.apron:
            link, path = link.path(block)
            if not result.main.covers(s.Point(path[-1])):
                raise ValueError(('station stair has no public landing', site.bid, link.name))
            exits[link.name] = path
        built.append(link)
    return replace(result, public_exits=tuple(exits.items()), station_links=tuple(built))
