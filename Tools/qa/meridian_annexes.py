"""Bind the Lantern stairs and lower streets to the published pedestrian graph.

Only signed stops are browseable. The geometry and the route reports supply
names, ground plans and thresholds, never edges or nearest-point shortcuts.
"""
from __future__ import annotations

from collections import Counter
from itertools import pairwise
from math import dist


SHOPS = dict(tea="Tea room", botany="Botanical shop", instruments="Instrument shop",
             cases="Transport cases", motors="Motor workshop", bowls="Kitchen counter",
             suits="Suit outfitter", archives="Archive")


def _length(row):
    return sum(dist(a, b) for a, b in pairwise(zip(row[2::3], row[3::3], row[4::3], strict=True)))


def _lookouts(extra, layout, traffic, report):
    from Tools.sites.city_gen_v2.districts.rowhouse import lookout

    first = extra.first + len(extra.labels)
    sites = report['sites']
    if report['first'] != first or len(sites) != report['summary']['signed']:
        raise ValueError("Missing Lantern stair survey")
    if not sites:
        return
    walks = layout['walks']
    refs = [(r, k) for r, *steps in layout['walkways']['points'] for k in steps]
    sites_by_row = {row: bid for row, bid, pose in lookout.buildings(layout)}
    for i, site in enumerate(sites, first):
        bid, source = site['bid'], site['anchor']
        if not (0 <= source < len(refs) and 0 <= site['destination'] < len(refs) and i < len(walks)):
            raise ValueError("Missing Lantern stair or source")
        r, k = refs[source]
        row = walks[i]
        if (sites_by_row.pop(site['row'], None) != bid or site['walk'] != i or
                row[:2] != [bid, 15] or i not in traffic['stops'] or
                r >= first or site['source'] != [r, k, *walks[r][:2]] or
                walks[r][2+3*k:5+3*k] != row[-3:] or
                refs[site['destination']] != (i, 0) or
                site['view']['eye'] != [row[2], row[3], round(row[4]+1.64, 5)] or
                abs(_length(row)-site['length_m']) > .000501):
            raise ValueError("Changed Lantern stair or street contact")
        extra.labels[i] = 'Lantern lookout'
        extra.destinations[i] = ('Lantern lookout', 'lookout')


def _lower(extra, layout, traffic, report):
    from Tools.sites.city_gen_v2.districts.legacy_links import live
    from Tools.sites.city_gen_v2.districts.lower_city import gallery, neighbors, tenants

    first = extra.first + len(extra.labels)
    doors, summary = report['doors'], report['summary']
    shops = list(tenants.doors())
    if first != report['first'] or len(doors) != len(shops):
        raise ValueError("Missing lower street survey")
    direct = [i for i, door in enumerate(doors) if door['direct']]
    served, network = neighbors.connected(direct, report['pavements'])
    if served != {i for i, door in enumerate(doors) if door['signed']} or len(served) != summary['active']:
        raise ValueError("Unreachable lower shop")

    walks = layout['walks']
    stops, retained = set(traffic['stops']), set(traffic['retained'])

    def take(door, label, *, stop=False, apron=False):
        i = extra.first + len(extra.labels)
        if (i >= len(walks) or walks[i][:2] != [door['bid'], 15] or (i in stops) != stop):
            raise ValueError(f"Wrong lower street walk {i}")
        extra.labels[i] = label
        if apron:
            extra.graded.add(i)
        return i, walks[i]

    # The approach begins on a previously numbered walkway or a registered
    # municipal pavement. Only the latter is a new live portal.
    anchors = live.quarter_nodes(dict(walks=walks, walkways=dict(
        points=[p for p in layout['walkways']['points'] if p[0] < first])))
    old = live.old_nodes(layout) if summary['public_contacts'].get('municipal') else set()
    contacts = Counter()
    for n in direct:
        door = doors[n]
        i, row = take(door, 'Lower street approach', apron=True)
        municipal = i in retained
        contacts['municipal' if municipal else 'quarter'] += 1
        if municipal:
            extra.gates.add(i)
        if ((i in traffic['live_portals']) != municipal or
                tuple(row[2:5]) not in (old if municipal else anchors) or row[-3:] != door['opening']):
            raise ValueError("Unregistered lower street contact")
    for a, b, length in network:
        i, row = take(doors[a], 'Lower pavement', apron=True)
        if (row[2:5] != doors[a]['opening'] or row[-3:] != doors[b]['opening'] or
                abs(_length(row)-length) > .005001):
            raise ValueError("Changed lower pavement")

    # The first reported point is the approach on the pavement. The actual
    # threshold is the next inside knot at y=0 in the fitted shop plan.
    # Later batches have their own reports and are checked by _late().
    additions = [p for p in layout['activity']['places'] if first <= p['walk'] < first+summary['walks']]
    places = {p['walk']: p for p in additions}
    if len(places) != len(additions):
        raise ValueError("Duplicate lower appointment")
    slots = 0
    for n in sorted(served):
        key, house, tenant = shops[n]
        door = doors[n]
        paths = tenants.floorplan(house)
        title = SHOPS[tenant.trade]
        i = extra.first + len(extra.labels)
        venue = tenants.activity(key, house, tenant, paths, i)
        if (door['address'] != n or door['key'] != key or door['bid'] != house.span.bid or
                door['edge'] != house.span.edge or door['loft'] != house.loft or door['depth'] != house.depth or
                door['shop'] != tenant.trade or door['counter'] != paths['counter'][-1].tolist() or
                places.pop(i, None) != venue):
            raise ValueError("Changed lower appointment " + key)
        slots += len(venue['slots'])
        for role, line in paths.items():
            j, row = take(door, role + ' ' + tenant.trade, stop=role != 'staff', apron=role != 'staff')
            body = line[::-1].ravel().tolist()
            end = door['counter'] if role == 'staff' else door['opening']
            if row[2:2+len(body)] != body or row[-3:] != end:
                raise ValueError("Changed shop floor or threshold " + key)
            if role == 'counter':
                extra.destinations[j] = (title, 'counter')
            elif role == 'gallery':
                extra.destinations[j] = (title+' · gallery', 'upper')
                # The gallery stores every tread, not a single long climb.
                # Exclude its flat landing turns and the ramp outside.
                tread = list(gallery.route(house))[::-1]
                extra.flights[j] = {k for k, (a, b) in enumerate(pairwise(tread)) if a[2] != b[2]}
        w, d = house.reveal, house.depth
        outline = [house.axis.xy(x, y) for x, y in ((-w, 0), (-w, d), (w, d), (w, 0))]
        extra.fronts[door['bid']].append((i, tuple(paths['counter'][1]), outline))
    if (places or contacts != summary['public_contacts'] or slots != summary['active_slots'] or
            len(served) != summary['places'] or extra.first+len(extra.labels)-first != summary['walks']):
        raise ValueError("Incomplete lower street appointments")


def register(extra, layout, traffic, lookouts, lower):
    if lookouts:
        _lookouts(extra, layout, traffic, lookouts)
    if lower:
        _lower(extra, layout, traffic, lower)


def footways(extra, layout, report):
    """Check every appended leg against the earlier signed knots at both ends."""
    from Tools.sites.city_gen_v2.districts.legacy_links.verify import digest

    first = extra.first + len(extra.labels)
    walks = layout['walks']
    links, summary = report['links'], report['summary']
    if (report['version'] != 1 or first != report['first'] or len(links) != summary['walks']
            or digest(walks[first:first+len(links)]) != report['proof']):
        raise ValueError('Changed municipal footways')
    contacts = {r: set(keys) for r, *keys in layout['walkways']['points'] if r < first}
    stripes = 0
    for i, link in enumerate(links, first):
        row, a, b = walks[i], link['a'], link['b']
        if row[:2] != [a, 14] or i != link['route'] or abs(_length(row)-link['length']) > .000501:
            raise ValueError('Changed municipal leg')
        for (r, k), bid, p in ((link['start'], a, row[2:5]), (link['end'], b, row[-3:])):
            if (k not in contacts.get(r, ()) or walks[r][0] != bid or
                    walks[r][2+k*3:5+k*3] != p):
                raise ValueError('Detached municipal connection')
        marks = link['centres']
        if marks:
            extra.labels[i] = f'crossing {a} to {b}'
            extra.links.append(dict(link, centre=marks[0]))
            stripes += len(marks)
        else:
            extra.labels[i] = f'promenade {a} to {b}'
            extra.promenades[i] = a, b
    if stripes != summary['crossings']:
        raise ValueError('Missing municipal crossing')


def old_streets(extra, layout, traffic, report):
    """The inherited blocks' street walks: exact rows, roles and both ends of each street link."""
    from Tools.sites.city_gen_v2.districts.legacy_links.verify import digest

    first, n = extra.first + len(extra.labels), report['walks']
    walks = layout['walks']
    if report['version'] != 1 or first != report['first'] or digest(walks[first:first+n]) != report['proof']:
        raise ValueError('Changed inherited street walks')
    roles = dict(report['roles'])
    if len(roles) != len(report['roles']) or any(not 0 <= i < n for i in roles) or Counter(roles.values()) != report['summary']:
        raise ValueError('Changed inherited street roles')
    paths = set(traffic['paths'])
    if not set(range(first, first+n)) <= paths:
        raise ValueError('Unpublished inherited street walk')
    for i in range(n):
        if walks[first+i][1] not in (14, 15):
            raise ValueError('Invalid inherited street walk')
        extra.labels[first+i] = {'room': 'old room', 'counter': 'old counter', 'lobby': 'old lobby',
                                 'gate': 'old gate', 'street': 'old street'}.get(roles.get(i), 'old lane')
        extra.graded.add(first+i)
    # A link starts and ends on the first knot of a published walk of that block,
    # or, for a negative block, on the walk with that number.
    starts = {(walks[i][0], tuple(walks[i][2:5])) for i in traffic['gates']+traffic['retained']}
    for link in report['links']:
        row = walks[first+link['route']]
        a, b, tail = link['a'][0], link['b'][0], tuple(row[-3:])
        if row[0] != a or (a, tuple(row[2:5])) not in starts:
            raise ValueError('Inherited street link has no origin')
        if (tuple(walks[link['b'][1]][2:5]) != tail) if b < 0 else ((b, tail) not in starts):
            raise ValueError('Inherited street link has no destination')
    if len(report['links']) != report['summary'].get('street', 0):
        raise ValueError('Missing inherited street link')


def borough_walks(extra, layout, traffic, report):
    """One walk per slot, from the slot to an older numbered knot; each walk has exactly one user."""
    from Tools.sites.city_gen_v2.districts.legacy_links.verify import digest

    first, n = extra.first + len(extra.labels), report['walks']
    walks, places = layout['walks'], [p for p in layout['activity']['places'] if p['walk'] >= extra.first+len(extra.labels)]
    if (report['version'] != 1 or first != report['first'] or first+n != len(walks) or digest(walks[first:]) != report['proof']
            or len(places) != report['places'] or digest(places) != report['proof_places']):
        raise ValueError('Changed borough visits')
    stops, paths = set(traffic['stops']), set(traffic['paths'])
    knots = {tuple(walks[r][2+3*k:5+3*k]) for r, *keys in layout['walkways']['points'] if r < first for k in keys}
    at = first
    for p in places:
        if p['walk'] != at or not p['slots']:
            raise ValueError('Borough visit out of order ' + p['id'])
        for j, slot in enumerate(p['slots']):
            row = walks[at] if at < len(walks) else [None]
            if (row[:5] != [p['block'], 15, *slot['approach']] or at not in stops or at not in paths
                    or tuple(row[-3:]) not in knots):
                raise ValueError('Detached borough visit ' + p['id'])
            extra.labels[at] = f"borough {p['kind']} {j+1}"
            extra.graded.add(at)
            at += 1
    if at != len(walks):
        raise ValueError('Borough walk without a visit')
