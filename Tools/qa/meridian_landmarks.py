"""Bind original landmarks to their surviving concourses, stair flights and lobbies.

The public spine is a checked subset of older group 10 walking surfaces. Only
the new numbered rows participate in navigation. Hand targets and camera paths
on the original build never supply a shortcut.
"""
from __future__ import annotations

from collections import Counter
from itertools import pairwise
import json
from math import dist
import re


NAMES = {701: 'Calyx', 113: 'Foundry'}


def _access():
    from Tools.sites.city_gen_v2.quarters import survey

    return list(survey.chunks(json.loads(survey.GEOMETRY.read_bytes()), 'terrace_access'))


def _flight(stair, points):
    # The support replay can redrape the height and insert tread knots.
    # Match the two surveyed XY contacts, not a guessed slope or radius.
    def contact(key):
        hits = [i for i, p in enumerate(points) if p[:2] == tuple(stair[key][:2])]
        if len(hits) != 1:
            raise ValueError("Changed landmark stair contact")
        return hits[0]

    toe, deck = contact('pavement'), contact('terrace')
    if not 0 < toe < deck < len(points)-1:
        raise ValueError("Reversed or incomplete landmark flight")
    return range(toe, deck)


def register(extra, layout, traffic, report, hosts):
    from Tools.sites.city_gen_v2.districts.legacy_links import live

    walks = layout['walks']
    first = extra.first + len(extra.labels)
    blocks = report['blocks']
    expected = {h.bid for h in hosts}
    towers = {h.address: h for h in hosts}
    if (not expected or [b['bid'] for b in blocks] != sorted(expected)
            or not expected <= set(layout['sections']) or len(towers) != len(hosts)):
        raise ValueError("Unmatched landmark towers")
    entries = _access()
    previous = live.quarter_nodes(dict(walks=walks, walkways=dict(
        points=[row for row in layout['walkways']['points'] if row[0] < first])))
    gates, retained, portals = (set(traffic[k]) for k in ('gates', 'retained', 'live_portals'))
    stops = set(traffic['doors']) | set(traffic['stops']) | set(traffic.get('market', ()))
    live_lobbies = {i for b in blocks for h in b['entrances'] for _, i in h['doors'] if i in portals}
    original = live.old_nodes(layout) if live_lobbies or any(
        s['existing'] for b in blocks for s in b['streets']) else set()

    for block in blocks:
        bid = block['bid']
        title = extra.landmarks[bid] = NAMES.get(bid, 'Concourse')

        def take(i, label, *, municipal=False, lobby=False):
            if (i != extra.first + len(extra.labels) or i >= len(walks) or i in stops
                    or walks[i][:2] != [bid, 15] or len(walks[i]) < 8
                    or (i in gates) != municipal or (i in retained) != lobby
                    or (i in portals) != (municipal or i in live_lobbies)):
                raise ValueError(f"Invalid landmark route {i}")
            extra.labels[i] = label
            return live.zip_points(walks[i])

        pins = set()
        if not block['streets']:
            raise ValueError("Landmark missing a pavement approach")
        for n, street in enumerate(block['streets'], 1):
            i, stair, old = street['walk'], street['stair'], street['existing']
            label = f'{title} · stair {n}'
            path = take(i, label, municipal=old)
            if (not 0 <= stair < len(entries) or entries[stair]['block_id'] != bid
                    or path[0] not in (original if old else previous)):
                raise ValueError("Disconnected landmark stair")
            extra.gates.add(i)
            extra.landings.add(i)
            extra.flights[i] = _flight(entries[stair], path)
            pins.add(path[-1])

        for entry in block['entrances']:
            host = towers.pop(entry['address'], None)
            if host is None or host.bid != bid or not entry['doors']:
                raise ValueError("Missing landmark tower entrance")
            extra.towers[bid].append(host)
            mouths = host.portals()
            for side, i in entry['doors']:
                label = f'Tower {host.address} · lobby {side+1}'
                path = take(i, label, lobby=True)
                if (not 0 <= side < len(mouths) or path[0] != host.xyz(*mouths[side])
                        or (i in portals and path[0] not in original) or (bid, path[0]) in extra.entrances):
                    raise ValueError("Changed landmark lobby mouth")
                extra.entrances[bid, path[0]] = label
                pins.add(path[-1])

        edges = {frozenset((a, b)) for row in walks[:extra.first] if row[:2] == [bid, 10]
                 for a, b in pairwise(live.zip_points(row)) if a != b}
        knots = set()
        count = 0
        for i in block['courses']:
            path = take(i, title + ' concourse')
            knots.update(path)
            # Original concourses include half-flight spans and individually
            # surveyed curved treads. Exclude level runs and shallow sills.
            flights = []
            for j, step in enumerate(pairwise(path)):
                a, b = step
                rise = abs(a[2]-b[2])
                if rise > .1 and 3*rise > dist(a[:2], b[:2]):
                    flights.append(j)
                edge = frozenset(step)
                if edge not in edges:
                    raise ValueError("Changed or repeated landmark concourse edge")
                edges.remove(edge)
                count += 1
            if flights:
                extra.flights[i] = flights
        if (len(knots) != block['knots'] or count != block['segments']
                or not 0 <= block['dropped'] <= len(edges) or not pins <= knots):
            raise ValueError("Changed or disconnected landmark concourse")
    if towers:
        raise ValueError("Missing landmark host")


def tenants(extra, places, report, hosts):
    """Resolve labels from real leases, so repeated trades remain distinct."""
    summary = report['summary']
    uses = Counter(s['use'] for p in places for s in p['slots'])
    if (summary['hosts'] != len(hosts) or summary['slots'] != uses or
            {a for _, a, _ in report['labels']} != {h.address for h in hosts}):
        raise ValueError("Changed landmark appointments")
    for p in places:
        i = p['walk']
        address = extra.addresses[i]
        suffix = p['id'].split('/')[3:]
        label = extra.labels[i]
        if not suffix or not suffix[-1].isdigit():
            raise ValueError("Missing landmark bay number")
        bay = int(suffix[-1])
        if p['kind'] == 'counter':
            if len(suffix) != 1 or not label.startswith(f'{address}.{bay} '):
                raise ValueError("Changed landmark shop bay")
            extra.bays[i] = f'bay {bay+1}'
        elif p['kind'] == 'waiting':
            if (len(suffix) != 2 or suffix[0] not in ('waiting', 'loggia') or
                    not re.fullmatch(rf'(?:visit )?{address} {suffix[0]} {bay}\.\d+', label)):
                raise ValueError("Changed landmark waiting area")
            extra.bays[i] = f'{bay+1}'


def lease(spec, pose):
    """Trace the rear and side walls up to the jambs. Leave the door open."""
    from Tools.sites.city_gen_v2.urban_blocks.plans import Axis

    w, d, x, clear, _ = spec
    frame = Axis(*pose[:2], pose[3])
    jambs = ((x+clear/2, 0), (w/2, 0), (w/2, d), (-w/2, d), (-w/2, 0), (x-clear/2, 0))
    return frame.xy(x, 0.), [frame.xy(a, b) for a, b in jambs]


def section(work, layout, bid, poses, plot, ground, catalog):
    """Legacy landmarks have assembled Works, not ordinary plot parcels.

    Trace the ground-level tenant walls for context. For the structure,
    including the open sound hall, cut the installed paired collision meshes
    through the same standing-height band as the tower podium.
    """
    import hashlib
    import numpy as np
    import shapely as s
    from Tools.sites.city_gen_v2.districts._walk_scene import rotation
    from Tools.sites.city_gen_v2.districts.podia.banks import USES
    from Tools.sites.city_gen_v2.quarters import survey, terrain
    from Tools.sites.city_gen_v2.urban_blocks.kit import MANIFEST
    from Tools.sites.city_gen_v2.walkin_survey import read_triangles

    source = work / 'meridian_works'
    raw = (source / MANIFEST).read_bytes()
    if hashlib.sha256(raw).hexdigest() != layout['works']:
        raise ValueError("Changed landmark assembly")
    kit = json.loads(raw)
    parts = {p['id']: p for p in kit['parts'] if p['collision_triangles']}
    assembly, = [a for a in kit['assemblies'] if a['block'] == bid]
    leases, faces, solids = [], [], {}
    for key, pose in assembly['placements']:
        if (key, tuple(pose)) not in poses:
            raise ValueError("Missing landmark placement " + key)
        if key in USES and abs(pose[2]-ground) < .5:
            _, walls = lease(USES[key], pose)
            leases.append(s.LineString(walls))
        if key not in parts:
            continue
        if key not in solids:
            digest = hashlib.sha256((source/(key+'.glb')).read_bytes())
            proxy = (source/(key+'_c.glb')).read_bytes()
            digest.update(proxy)
            if digest.hexdigest() != parts[key]['signature']:
                raise ValueError("Changed landmark geometry " + key)
            solids[key] = read_triangles(proxy)
        row = [0, 0, *pose]
        transform = rotation(row) * (row[8] if len(row) == 9 else 1.)
        faces.append(solids[key] @ transform + pose[:3])
    cut = terrain.footprint(np.concatenate(faces), ground, plot, terrain.STEP, terrain.HEAD, .34)
    standing = s.union_all([cut, *leases], grid_size=.001).buffer(.045, quad_segs=1)
    # The context layer predates renewal. A second retired building can
    # otherwise occlude an entire open court beside the refitted tower.
    renewal = layout['renewal']
    retired = {i for lot, *ids in renewal['groups'] if lot == bid for i in ids}
    stock = [(key, row) for i, key, *row in renewal['rows'] if i in retired]
    if len(stock) != len(retired):
        raise ValueError("Missing landmark renewal envelope")
    old = s.union_all(survey.skyline(stock, catalog)) if stock else s.Polygon()
    return standing.simplify(.03).intersection(plot), old
