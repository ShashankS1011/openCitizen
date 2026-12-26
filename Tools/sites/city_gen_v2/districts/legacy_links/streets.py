"""Connect measured pavement contacts across real dropped-kerb crossings only."""

from collections import Counter
import json
from types import SimpleNamespace

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.districts import crossings as streets, crossings_missing
from .geometry import Local, course_ok
from . import live, intersections


def registered(data):
    # The originally signed gate rows are first in their respective blocks.
    # Do not treat a retained private lobby or a visit spur as a public gate.
    net = data['walkways']
    labels = [(route, k) for route,*knots in net['points'] for k in knots]
    starts = {tuple(data['walks'][route][2+3*k:5+3*k])
              for route,k in (labels[i] for i in net['portals'])}
    # The landmark concourses are published later. Their original entrance
    # counts belong to their own survey. A new type-15 spur e.g. at Calyx
    # can begin at a shop rather than a perimeter gate.
    from ..habitat import FIXED
    entries = Counter({b['block']: b['entries'] for b in data['architecture']
                       if b['block'] not in FIXED})
    for i, row in enumerate(data['walks']):
        if row[1] == 15 and entries[row[0]] > 0:
            if tuple(row[2:5]) not in starts:
                raise ValueError(('Existing entrance is not a graph portal', i))
            entries[row[0]] -= 1
            yield (-1, i), np.asarray(row[2:]).reshape(-1,3)


def candidates(data, gates, plan, *, limit=88.):
    network = plan.network(.49)
    keys = sorted(network.gates)
    tree = s.STRtree([s.Point(gates[k][0,:2]) for k in keys])
    choices = {}
    for first in keys:
        if first[0] < 0:
            continue
        near = tree.query(s.Point(gates[first][0,:2]), predicate='dwithin', distance=limit)
        ends = [keys[j] for j in sorted(near) if keys[j][0] < 0 or keys[j][0] > first[0]]
        for cost, last, line in network.routes(first, ends, limit=limit):
            if last[0] < 0:
                target = data['walks'][last[1]][0]
            else:
                target = last[0]
            centre, = network.zebra.intersection(line)
            choices.setdefault((first[0], target), []).append((cost, first, last, centre, line))
    for pair in sorted(choices):
        yield sorted(choices[pair])


def _passage(world, gates, roads, options):
    lanes, tree, decks, cache = roads
    for _, first, last, centre, chain in options[:2]:
        if decks.blocked(s.Point(centre[:2])):
            continue
        route = streets._Route(first, last, chain, gates, tree, world.district, cache, decks)
        # Stay on ordinary sidewalks and the painted band. A blocked link
        # is not permission to spill into a traffic lane, even for one step.
        region = lanes.available(route.near, route.hard)
        path = route.path(region, centre)
        if not path:
            continue
        nominal = np.vstack((route.a[0],path,route.b[0]))
        if world.occupants.intersects(nominal):
            continue
        scene = world.scene([nominal])
        ends = SimpleNamespace(a=nominal[:1], b=nominal[-1:])
        points = crossings_missing._fit(Local(scene), ends, np.asarray(path))
        if points is not None and course_ok(points) and not world.occupants.intersects(points):
            return dict(a=list(first), b=list(last), points=points.tolist(), centre=list(centre))


def link(data, world, blocks, *, scope='quarter', progress=None):
    if scope not in ('quarter', 'neighbourhood'):
        raise ValueError('Unknown street connection scope')
    gates = {(b['bid'], key): np.asarray(pts) for b in blocks
             for kind,key,pts in b['routes'] if kind == 'gate'}
    if not gates:
        return [], {}
    gates.update(registered(data))
    city = json.loads(survey.GEOMETRY.read_bytes())
    plan = streets.Pavements(city, gates)
    tree = s.STRtree([s.Point(v[0,:2]) for v in gates.values()])
    roads = streets._Pavement(plan, .32), tree, streets._Decks(city), {}
    contacts, counts = [], Counter()
    for options in candidates(data, gates, plan):
        category = 'quarter' if options[0][2][0] < 0 else 'neighbour'
        counts[category+'_pairs'] += 1
        if category == 'neighbour' and scope == 'quarter':
            continue
        row = _passage(world, gates, roads, options)
        if row:
            contacts.append(row)
            counts[category+'_ok'] += 1
    original, established = live.old_nodes(data), live.quarter_nodes(data)
    forest = live.seed(blocks, contacts, original, established)
    live.contacts(world, blocks, forest, original)
    if scope == 'neighbourhood':
        more, count = intersections.grow(world, gates, plan, roads, forest, progress=progress)
        counts['additional_trials'] = count
        counts['additional_ok'] = len(more)
        contacts.extend(more)
    return contacts, dict(counts)
