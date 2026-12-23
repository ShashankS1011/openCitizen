"""Late final collision replay. No unpublished route can enter the working graph."""

from collections import Counter
from hashlib import sha256
import json

import numpy as np

from Tools.sites.city_gen_v2.districts import pedestrian
from .geometry import Geometry, Walk, course_ok, failures, grade, service, public
from .lanes import reachable
from . import live as anchors
from .openings import Route


def digest(value):
    return sha256(json.dumps(value, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def addresses(data):
    # Furniture changes may be replayed. A changed doorway, hand probe, user
    # of a terrace or published route index requires fitting again.
    return digest([*(data[key] for key in ('sections', 'walks', 'counters', 'street_links', 'renewal')),
                   data['walkways']['approaches']])


def _installation(data):
    return digest([addresses(data), *(data.get(key) for key in (
        'works', 'block_part_ids', 'instances', 'concourse_floors', 'span_refits', 'fixture_refits', 'activity'))])


def _reached(world, route):
    raw = world.last[route.source]
    reach = service(world.counters[route.source], raw)
    if not np.array_equal(public(np.asarray(raw[-6:]).reshape(2,3), reach), route.points[-2:]):
        raise ValueError(('Changed service stop', route.source))
    probe = route.points.copy()
    probe[-1] = reach.limit
    return probe, reach


def approved(world, routes, held, stats):
    if not routes:
        return []
    checks, drops = [], {}
    for i, route in enumerate(routes):
        path = route.points
        if not course_ok(path):
            drops[i] = 'grade'
            continue
        if world.occupants.intersects(path):
            drops[i] = 'occupied'
            continue
        checks.extend([Walk(3*i, 14, path, None), Walk(3*i+1, 14, path[::-1], None)])
        if route.kind == 'counter':
            probe, reach = _reached(world, route)
            checks.append(Walk(3*i+2, 4, probe, reach))
            stats['hand_tests'] += 1
    if checks:
        # The geometry search needs the hand endpoint but each body follows
        # the shortened, exported public line in both directions.
        scene = world.scene([w.points for w in checks if w.index % 3 != 1])
        stats['sweeps'] += sum(len(w.points)-1 for w in checks)
        drops.update({i//3: why for i, why in failures(scene, checks).items()})
        for i, route in enumerate(routes):
            if i not in drops:
                stats['continuous_segments'] += len(route.points)-1
                if next(grade.floor_gaps(scene, route.points), None) is not None:
                    drops[i] = 'floor'
    for i, reason in drops.items():
        held['final_' + routes[i].kind + '_' + reason] += 1
    return [r for i, r in enumerate(routes) if i not in drops]


def _live(data, gates, address):
    bid, key = address
    if bid < 0:
        row = data['walks'][key]
        if row[1] != 15:
            raise ValueError(('Expected registered gate', key))
        return tuple(row[2:5])
    return gates.get((bid, key))


def replay(data, proposal, *, folders=(), progress=None):
    """Check fitted open paths against current placements. Drop disconnected spurs too."""
    if proposal.get('version') != 1 or addresses(data) != proposal.get('input'):
        raise ValueError('Stale retained street proposal')
    world = Geometry(data, folders)
    rows, tags, gates, held, hints = [], [], {}, Counter(), {}
    stats = Counter()
    index = {name: [] for name in ('paths', 'gates', 'retained', 'market', 'doors')}
    committed = set()

    def record(bid, item):
        ref = len(rows)
        group = 15 if item.kind in ('gate', 'lobby', 'contact') else 14
        rows.append([bid, group, *item.points.ravel().tolist()])
        index['paths'].append(ref)
        tag = dict(gate='gates', lobby='retained', contact='retained', room='doors', counter='market').get(item.kind)
        if tag:
            index[tag].append(ref)
        tags.append((item.kind, item.source))
        if item.kind == 'gate':
            gates[bid, item.source] = tuple(item.points[0])

    for i, block in enumerate(proposal['blocks']):
        bid = block['bid']
        if bid in committed or bid in data['sections']:
            raise ValueError(('Duplicate retained block', bid))
        committed.add(bid)
        held.update(block.get('held', {}))
        routes = [Route(k, n, np.asarray(p, float)) for k, n, p in block['routes']]
        live = reachable(approved(world, routes, held, stats), held) if routes else []
        if live:
            if len(live) == len(routes) and block.get('opportunity'):
                hints[bid] = block['opportunity']
            for item in live:
                record(bid, item)
        if progress:
            progress('replay', i+1, bid)
    joined = []
    for link in proposal.get('streets', ()):
        first, end, path = link['a'], link['b'], link['points']
        if (_live(data, gates, first) != tuple(path[0]) or _live(data, gates, end) != tuple(path[-1])):
            held['detached_gate'] += 1
            continue
        item = Route('street', -1, np.asarray(path, float))
        if approved(world, [item], held, stats):
            joined.append(dict(a=first, b=end, centre=link.get('centre'), route=len(rows),
                               centres=link.get('centres', [link.get('centre')])))
            record(first[0], item)
    world.check()
    rows, index, joined, served = anchors.retain(data, rows, tags, index, joined, stats, held, hints)
    return dict(version=1, input=_installation(data), proof=digest([rows, index]),
                rows=rows, index=index, metrics=dict(stats), held=dict(held), streets=joined, served=served, opportunities=hints)


def graph(data, traffic):
    """Replay the original street index with only proven dynamic entry points.

    A gate is a real route to a pavement. It is not permission to ask the
    runtime for a second, less conservative join to any old walk within 8.75 m.
    Keep the gate in the graph but omit uncertain contacts from its portal list.
    """
    network = pedestrian.graph(data, traffic)
    if 'live_portals' in traffic:
        wanted = {tuple(data['walks'][i][2:5]) for i in traffic['live_portals']}
        current = set(network['portals'])
        selected = []
        offset = 0
        for i,*knots in network['points']:
            row = data['walks'][i]
            for k in knots:
                if offset in current and tuple(row[2+3*k:5+3*k]) in wanted:
                    selected.append(offset)
                offset += 1
        if len(selected) != len(wanted):
            raise ValueError('Missing original or certified portal')
        network['portals'] = selected
    return network


def install(data, traffic, batch):
    """Commit append-only after validating the prospective graph and its existing node IDs."""
    if batch.get('version') != 1 or _installation(data) != batch.get('input'):
        raise ValueError('Layout changed after retained street replay')
    rows, index = batch['rows'], batch['index']
    if batch.get('proof') != digest([rows, index]):
        raise ValueError('Retained street batch changed after replay')
    original = anchors.old_nodes(data)
    if not all(anchors.attached(data, rows, index, original)):
        raise ValueError('A retained route has no exact live contact')
    start = len(data['walks'])
    proposed = {**traffic, **{name: [*traffic[name], *(start+i for i in keys)] for name, keys in index.items()}}
    walks = data['walks'] + rows
    current = traffic.get('live_portals', traffic['gates']+traffic['retained'])
    confirmed = [start+i for i in index['gates']+index['retained'] if tuple(rows[i][2:5]) in original]
    proposed['live_portals'] = sorted([*current, *confirmed])
    network = graph(dict(data, walks=walks), proposed)
    previous = data['walkways']
    if network['points'][:len(previous['points'])] != previous['points']:
        raise ValueError('Existing activity nodes no longer reference their original XYZ')
    if not set(previous['portals']) <= set(network['portals']):
        raise ValueError('Existing portal changed')
    network['approaches'] = previous['approaches']
    data.update(walks=walks, walkways=network)
    traffic.update(proposed)
    return network


def select(data, batch, bids):
    """Create a smaller trial from a passing replay. Keep no implied outside connection."""
    if (batch.get('version') != 1 or batch.get('input') != _installation(data)
            or batch['proof'] != digest([batch['rows'], batch['index']])):
        raise ValueError('Cannot subset a stale retained street survey')
    wanted = set(bids)
    outside = {s['route'] for s in batch['streets'] if s['b'][0] >= 0 and s['b'][0] not in wanted}
    roles = {i:(tag, source) for i, _, tag, source in batch['served']}
    rows, tags, lookup = [], [], {}
    for i, row in enumerate(batch['rows']):
        if row[0] in wanted and i not in outside:
            lookup[i] = len(rows)
            rows.append(row)
            tags.append(roles.get(i, ('lane', -1)))
    index = {key: [lookup[i] for i in group if i in lookup] for key, group in batch['index'].items()}
    links = [dict(r, route=lookup[r['route']]) for r in batch['streets'] if r['route'] in lookup]
    hints = {int(k):v for k,v in batch['opportunities'].items() if int(k) in wanted}
    stats, held = Counter(), Counter()
    rows, index, joined, served = anchors.retain(data, rows, tags, index, links, stats, held, hints)
    return dict(version=1, input=batch['input'], proof=digest([rows, index]), rows=rows, index=index,
                metrics=dict(stats), held=dict(held), streets=joined, served=served, opportunities=hints)
