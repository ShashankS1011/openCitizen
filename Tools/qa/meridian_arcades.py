"""Index the append-only tower walks without changing Meridian's public graph.

The street survey covers ordinary district jobs. Outer streets, tower arcades
and furnished terraces precede Lantern stairs, landmarks and lower streets. Their
reports describe the commits, but only the final layout can supply an edge.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import json
import re
from math import dist

from Tools.qa import meridian_landmarks


@dataclass
class Arcades:
    first: int
    labels: dict = field(default_factory=dict)
    rooms: set = field(default_factory=set)
    sills: dict = field(default_factory=lambda: defaultdict(list))
    gates: set = field(default_factory=set)
    buildings: dict = field(default_factory=lambda: defaultdict(list))
    shops: dict = field(default_factory=lambda: defaultdict(list))
    entrances: dict = field(default_factory=dict)
    addresses: dict = field(default_factory=dict)
    seats: dict = field(default_factory=dict)
    links: list = field(default_factory=list)
    promenades: dict = field(default_factory=dict)
    fronts: dict = field(default_factory=lambda: defaultdict(list))
    destinations: dict = field(default_factory=dict)
    graded: set = field(default_factory=set)
    flights: dict = field(default_factory=dict)
    landmarks: dict = field(default_factory=dict)
    landings: set = field(default_factory=set)
    bays: dict = field(default_factory=dict)
    supplements: int = 0
    public: dict = field(default_factory=lambda: defaultdict(list))
    towers: dict = field(default_factory=lambda: defaultdict(list))


def _street_links(extra, walks, entries, gates):
    """Resolve both ends against exact signed gate rows. A negative ID is
    a reference to a district entrance by walk number, never a block ID.
    """
    by_point = {(walks[i][0], tuple(walks[i][2:5])) for i in extra.gates}
    for entry in entries:
        a, _ = entry['a']
        b, target = entry['b']
        index = extra.first + entry['route']
        if extra.labels.get(index) != 'street path':
            raise ValueError("Invalid or repeated tower crossing")
        row = walks[index]
        if a != row[0] or (a, tuple(row[2:5])) not in by_point:
            raise ValueError("Unknown tower crossing origin")
        if b < 0:
            if (target not in gates or target >= extra.first or
                    walks[target][2:5] != row[-3:]):
                raise ValueError("Changed district landing on tower crossing")
            b = walks[target][0]
        elif (b, tuple(row[-3:])) not in by_point:
            raise ValueError("Unknown tower crossing destination")
        extra.labels[index] = f'crossing {a} to {b}'
        extra.links.append(dict(entry, a=a, b=b, route=index))


def _sills(extra, walks, end, through):
    """The exterior fitter preserves the original room route inside each
    approach. Recover the exact sill and the far end of each through room.
    No matching in drawing coordinates, no added edges.
    """
    def knots(row):
        return list(zip(row[2::3], row[3::3], row[4::3], strict=True))

    originals = defaultdict(list)
    bids = {w[0] for w in walks[extra.first:end]}
    for row in walks[:extra.first]:
        if row[0] in bids and row[1] in (2, 3, 4, 8, 9):
            points = knots(row)
            for line in (points, points[::-1]):
                originals[row[0], line[0]].append((row[1], line))
    found = 0
    for i in range(extra.first, end):
        row = walks[i]
        if row[1] != 14:
            continue
        path = knots(row)
        matches = []
        for j, p in enumerate(path[1:-1], 1):
            for group, line in originals.get((row[0], p), ()):
                # A room stops at its original far point. A through walk
                # has a second fitted approach after the original line.
                stop = j + len(line)
                terminates = stop == len(path)
                if terminates == (i in extra.rooms) and path[j:stop] == line:
                    matches.append((group, line))
        if not matches and i not in extra.rooms:
            continue
        if len(matches) != 1:
            raise ValueError(f"Missing or ambiguous original sill on route {i}")
        (group, line), = matches
        if i in extra.rooms:
            extra.labels[i] = 'Courtyard room' if group == 2 else 'Street room'
            extra.sills[row[0]].append((line[0], line[-1], None))
        else:
            found += 1
            title = 'Garden passage' if group == 3 else 'Courtyard passage'
            extra.sills[row[0]].extend((p, p, title) for p in (line[0], line[-1]))
    if found != through:
        raise ValueError("Mismatched through passages")


def _exterior(extra, walks, traffic, streets, hosts):
    first, summary = extra.first, streets['summary']
    end = first + summary['walks']
    if not 0 <= first < end <= len(walks):
        raise ValueError("Invalid tower street range")
    gates, retained, doors = (set(traffic[key]) for key in ('gates', 'retained', 'doors'))
    sills = set()
    for i in range(first, end):
        row = walks[i]
        if i in gates:
            extra.gates.add(i)
            sills.add((row[0], tuple(row[-3:])))
            label = 'street approach'
        elif i in retained:
            sills.add((row[0], tuple(row[2:5])))
            label = 'existing doorway'
        elif i in doors:
            extra.rooms.add(i)
            label = 'retained room'
        else:
            label = 'street path'
        if row[1] != (15 if i in gates or i in retained else 14):
            raise ValueError(f"Invalid tower street walk {i}")
        extra.labels[i] = label
    _street_links(extra, walks, streets['streets'], gates)
    _sills(extra, walks, end, streets['checked'].get('through', 0))
    # Only a portal on a surveyed tower mouth is called a tower entrance.
    # Gate ends and lobby starts can refer to the very same signed knot.
    actual = []
    for host in hosts:
        extra.towers[host.bid].append(host)
        entries = host.portals()
        reached = []
        for n, point in enumerate(entries):
            key = (host.bid, host.xyz(*point))
            if key in sills:
                reached.append(n)
                extra.entrances[key] = f'Tower {host.address} · lobby {n+1}'
        if not reached:
            raise ValueError(f"Missing arcade entrance at tower {host.address}")
        actual.append(dict(address=host.address, bid=host.bid, portals=reached, offered=len(entries)))
    if (streets['doors'] != actual or sorted(extra.towers) != streets['blocks'] or
            len(extra.entrances) != summary['entrances'] or len(extra.links) != summary['links'] or
            len(extra.gates) != streets['checked'].get('gate', 0) or
            len(extra.rooms) != streets['checked'].get('room', 0)):
        raise ValueError("Tower street survey does not match the installed entrances")


def _arcade_walks(extra, layout, arcades, hosts):
    """Each signed arcade batch has an independent ledger of occupied leases."""
    previous = len(extra.addresses)
    walks = layout['walks']
    first = extra.first + len(extra.labels)
    owners = {host.address: host.bid for host in hosts}
    counters = dict(layout['counters'])
    for i, address, label in arcades['labels']:
        if (i != extra.first + len(extra.labels) or i >= len(walks) or
                owners.get(address) != walks[i][0] or not label):
            raise ValueError("Missing or mismatched tower arcade walk")
        group = walks[i][1]
        if group == 4:
            if i not in counters or label != counters[i] + ' at counter':
                raise ValueError("Changed tower counter probe")
        elif group == 14:
            if i+1 not in counters or label.split()[1:] != [counters[i+1], 'booth']:
                raise ValueError("Changed tower counter approach")
        elif group != 15:
            raise ValueError("Invalid tower arcade walk")
        extra.labels[i] = label
        extra.addresses[i] = address
    if (len(extra.addresses)-previous != arcades['summary']['walks'] or
            sum(i in counters for i, _, _ in arcades['labels']) != arcades['summary']['counters']):
        raise ValueError("Incomplete tower arcade survey")
    places = [p for p in layout['activity']['places'] if first <= p['walk'] < first + len(arcades['labels'])]
    if len(places) != arcades['summary']['places']:
        raise ValueError("Incomplete arcade appointments")
    for p in places:
        i, bid = p['walk'], p['block']
        if walks[i][0] != bid or not p['id'].startswith(f"{bid}/arcade/{extra.addresses[i]}/"):
            raise ValueError("Arcade appointment has a different tower")
    return places


def index(layout, traffic, streets, arcades, terraces, hosts, *, lookouts=None, lower=None, ordinary=None,
          landmarks=None, landmark_hosts=(), footways=None, old=None, boroughs=None):
    """Bind all appended labels to the exact release and replay the traffic index."""
    from Tools.sites.city_gen_v2.districts import pedestrian

    if not traffic:
        raise ValueError("Tower streets require the final pedestrian index")
    walks = layout['walks']
    extra = Arcades(streets['first'])
    rebuilt = pedestrian.graph(layout, traffic)
    if any(layout['walkways'].get(k) != v for k, v in rebuilt.items()):
        raise ValueError("Pedestrian survey and final graph disagree")
    _exterior(extra, walks, traffic, streets, hosts)
    _arcade_walks(extra, layout, arcades, hosts)

    # One venue per furnished terrace, one registered approach per chair.
    # The first walk is the venue's public index. A second seat is a separate
    # graph stop, still linked to the original venue in the street-life layer.
    end = extra.first + len(extra.labels) + terraces['summary'].get('seats', 0)
    groups = 0
    for p in layout['activity']['places']:
        i, bid = p['walk'], p['block']
        if i < extra.first or i >= end:
            continue
        if i in extra.addresses:
            continue
        groups += 1
        if (bid not in extra.towers or not p['id'].startswith(f"{bid}/terrace/") or
                i != extra.first + len(extra.labels) or not p['slots']):
            raise ValueError("Unassigned tower terrace appointment")
        for j, slot in enumerate(p['slots']):
            route = i + j
            if (slot['use'] != 'seat' or route >= len(walks) or
                    walks[route][:5] != [bid, 15, *slot['approach']]):
                raise ValueError("Changed tower seat approach")
            extra.labels[route] = f"terrace {p['kind']} {j+1}"
            extra.seats[route] = i, j
    if (groups != terraces['summary'].get('groups', 0) or
            len(extra.seats) != terraces['summary'].get('seats', 0) or
            extra.first + len(extra.labels) != end):
        raise ValueError("Incomplete tower appointment survey")

    from Tools.qa import meridian_annexes
    meridian_annexes.register(extra, layout, traffic, lookouts, None)
    if landmarks is not None:
        meridian_landmarks.register(extra, layout, traffic, landmarks, landmark_hosts)
        places = _arcade_walks(extra, layout, landmarks['shops'], landmark_hosts)
        meridian_landmarks.tenants(extra, places, landmarks['shops'], landmark_hosts)
    meridian_annexes.register(extra, layout, traffic, None, lower)
    if footways is not None:
        meridian_annexes.footways(extra, layout, footways)
    if old is not None:
        meridian_annexes.old_streets(extra, layout, traffic, old)
    if boroughs is not None:
        meridian_annexes.borough_walks(extra, layout, traffic, boroughs)
    if extra.first + len(extra.labels) != len(walks):
        raise ValueError("Unassigned walks after tower survey")

    counters = dict(layout['counters'])
    public = {i for i in traffic['paths'] if i >= extra.first}
    if (public != extra.labels.keys() - counters.keys() or
            not extra.seats.keys() <= set(traffic['stops'])):
        raise ValueError("Unsigned tower walk")
    ordinary = set(layout['sections']) if ordinary is None else ordinary
    for i in sorted(public):
        bid = walks[i][0]
        if i < end and bid in layout['sections']:
            raise ValueError("Tower walk overlaps a district job")
        if bid in ordinary:
            extra.supplements += 1
        else:
            extra.public[bid].append(i)
    return extra


def _shops(extra, layout, hosts, *, internal=False):
    """The tenant catalogue gives the jamb positions. Require both the
    released instance pose and the exact registered customer route.
    """
    from Tools.sites.city_gen_v2.districts.podia.banks import USES

    keys = layout['block_part_ids']
    poses = {(keys[r[0]], tuple(r[2:])) for r in layout['instances'] if keys[r[0]] in USES}
    probes = dict(layout['counters'])
    # Covered high streets also use /arcade/, without a tower number.
    units = {p['id']: p['walk'] for p in layout['activity']['places']
             if p['kind'] == 'counter' and '/arcade/' in p['id'] and
             (p['walk'] >= extra.first or
              (internal and re.fullmatch(r'\d+/arcade/\d+/\d+', p['id'])))}
    for host in hosts:
        extra.buildings[host.bid].append(host)
        installed = ((k, p) for k, p in host.placements() if k in USES)
        for n, (key, pose) in enumerate(installed):
            ident = f"{host.bid}/arcade/{host.address}/{n}"
            route = units.pop(ident, None)
            if route is None:
                continue
            door, line = meridian_landmarks.lease(USES[key], pose)
            row = layout['walks'][route]
            if ((key, tuple(pose)) not in poses or probes.get(route+1) != key or
                    row[:2] != [host.bid, 14] or
                    min(dist(door, p) for p in zip(row[2::3], row[3::3])) > .00002):
                raise ValueError(f"Changed tower shop entrance {ident}")
            extra.shops[host.bid].append((route, door, line))
            extra.addresses[route] = host.address
    if units:
        raise ValueError("Tower counter is missing from the installed leases")


def _lobbies(extra, layout, jobs, checked, traffic):
    """Bind each internal tower mouth to its actual fitted street approach.

    Many other mouths have a walk on the inside only. A point on the public
    graph by itself is not proof that a route continues onto the street.
    """
    from .meridian_routes import _labels

    hosts = {h.address: h for job in jobs for h in extra.buildings.get(job['bid'], ())}
    public = set(traffic['paths'])
    reached = set()
    for i, label in _labels(layout['walks'], jobs, checked, extra).items():
        if i >= extra.first or not label.startswith('threshold tower'):
            continue
        address, n = map(int, label.removeprefix('threshold tower').split('.'))
        h = hosts.get(address)
        if not h or not 0 <= n < len(h.portals()):
            raise ValueError('Missing tower at ' + label)
        point = h.xyz(*h.portals()[n])
        if ((h.bid, point) in extra.entrances or i not in public or
                layout['walks'][i][:5] != [h.bid, 15, *point]):
            raise ValueError('Changed tower lobby at ' + label)
        extra.entrances[h.bid, point] = f'Tower {address} · lobby {n+1}'
        reached.add(address)
    if reached != hosts.keys():
        raise ValueError('Unregistered tower street')


def load(work, layout, jobs, traffic, checked=None):
    """Old editions end after the ordinary jobs and have no tower sidecars."""
    if not any((work / f'tower_{name}.json').exists() for name in ('streets', 'arcades', 'terraces')):
        return None
    from Tools.sites.city_gen_v2.districts import podia

    def read(name):
        return json.loads((work / (name + '.json')).read_bytes())

    # Older releases only had the six original MC6 replacement families.
    # The currently installed generator also knows about eight new towers.
    keys = set(layout['tower_refits']['parts']) & podia.LOBBY_HOSTS
    hosts = list(podia.surviving(keys, {i for job in jobs for i in job['removed']}))
    ordinary = {j['bid'] for j in jobs}
    original = set(layout['sections']) - ordinary
    extra = index(layout, traffic, read('tower_streets'), read('tower_arcades'), read('tower_terraces'),
                  [h for h in hosts if h.bid not in layout['sections']],
                  ordinary=ordinary,
                  landmarks=read('tower_landmarks') if (work/'tower_landmarks.json').is_file() else None,
                  landmark_hosts=[h for h in hosts if h.bid in original],
                  lookouts=read('rowhouse_walks') if (work/'rowhouse_walks.json').is_file() else None,
                  footways=read('public_lanes') if (work/'public_lanes.json').is_file() else None,
                  lower=read('lower_access') if (work/'lower_access.json').is_file() else None,
                  old=read('old_streets') if (work/'old_streets.json').is_file() else None,
                  boroughs=read('borough_walks') if (work/'borough_walks.json').is_file() else None)
    # A retained landmark can have a physical tower fit but no registered
    # walk. Keep the original landmark in context, without a spurious lot.
    hosts = [h for h in hosts if h.bid in ordinary or h.bid in extra.public]
    _shops(extra, layout, hosts, internal=checked is not None)
    if checked is not None:
        _lobbies(extra, layout, jobs, checked, traffic)
    return extra


def _verify_podia(podium, source, layout):
    """Verify the signed kit without imposing newer tower families on old releases."""
    from Tools.sites.city_gen_v2.districts import podia

    signed = layout['tower_refits']
    receipt = podium.receipt(source)
    packages = sorted(podium.package(k) + suffix for k in signed['parts'] for suffix in ('', '_c'))
    if packages != sorted(k for k in layout['required'] if k.startswith(podium.FOLDER+'/')):
        raise ValueError("Missing tower or contact mesh")
    if signed == receipt:
        podium.check(source)
        return
    # Accept only complete earlier catalogues. Verify their original survey,
    # the paired GLBs, manifest order and packages. Never accept arbitrary
    # subsets of the current importer or change its authorized release set.
    from Tools.sites.city_gen_v2.districts.rowhouse.source import HOST
    original = sorted((*podia.survey.HOSTS, podia.aspire.KEY, podia.ziggurat.shaft.HOST))
    porticos = sorted((*original, *podia.portico.FAMILIES, HOST))
    legacy = signed['parts']
    if (legacy not in (original, porticos) or not set(legacy) <= podium.SOURCES.keys() or
            signed != dict(receipt, parts=legacy)):
        raise ValueError("Mismatched tower footprint kit")
    rows = podium.validate_kit(source, podium.MANIFEST, podium.SCHEMA, podium.FOLDER,
                               '|'.join(legacy), set(legacy))
    if [p['id'] for p in rows] != legacy:
        raise ValueError("Mismatched legacy tower order")
    for part in rows:
        k = part['id']
        if (part['path'] != podium.package(k)+'.SM_'+k or part['glass'] or part['moving'] or
                not part.get('collision_triangles') or part['lights'] or part['survey'] != podium.SOURCES[k]):
            raise ValueError("Invalid legacy tower " + k)


def outlines(work, layout, extra, catalog, world, shells):
    """Show the open ground through a replacement podium at its actual scale.

    The old outline is useful context on nearby lots. Within a refitted lot
    it can cover every concourse, so substitute the signed standing-height
    section. A very thin wall still needs a stroke on the drawing.
    """
    import shapely as s
    from shapely import affinity
    from Tools.sites.city_gen_v2.districts._walk_scene import rotation
    from Tools.sites.city_gen_v2.quarters import audit, plan, survey, terrain
    from Tools.sites.city_gen_v2.walkin_survey import read_triangles
    from Tools.unreal import import_meridian_podia as podium

    source = work/'meridian_podia'
    _verify_podia(podium, source, layout)
    sites = {r['block_id']: r for r in survey.chunks(world, 'terraces')}
    # The original quarter courtyards and shopfronts along the tower
    # streets are still present. Pair every footprint with its live pose.
    keys = layout['block_part_ids']
    poses = {(keys[r[0]], tuple(r[2:])) for r in layout['instances']}
    wings = defaultdict(list)
    for parcel in audit.rows(work, 'plots', plan.Parcel):
        if parcel.block not in extra.public or parcel.kind not in ('court', 'front', 'garden'):
            continue
        pose = tuple(round(float(v), 4) for v in parcel.origin())
        if (parcel.key, pose) not in poses:
            raise ValueError("Missing retained terrace building")
        wings[parcel.block].append(parcel.shape)
    solids, sections = {}, {}
    for bid in sorted(extra.public.keys() | extra.buildings.keys()):
        site = sites[bid]
        plot = s.Polygon(site['poly'])
        if not plot.is_valid:
            plot = plot.buffer(0)  # survey.terraces also repairs self-touching plot edges
        previous = s.Polygon()
        if bid in extra.public:
            nearby = shells.geometries[shells.query(plot, predicate='intersects')]
            previous = s.union_all(nearby).intersection(plot)
        stock, walls = [], []
        for h in extra.buildings.get(bid, ()):
            row = [0, 0, *h.pose]
            stock.append((h.key, row))
            if h.key not in solids:
                solids[h.key] = read_triangles((source/(h.key + '_c.glb')).read_bytes())
            # Cut each model once per scale, tilt and street datum. Apply
            # yaw and translation only after the standing-height section.
            ground = round(site['z'] - row[4], 8)
            stamp = h.key, ground, tuple(row[6:])
            if stamp not in sections:
                pose = rotation([*row[:5], 0., *row[6:]]) * (row[8] if len(row) == 9 else 1.)
                faces = solids[h.key] @ pose
                xy = faces[:, :, :2].reshape(-1, 2)
                box = s.box(*xy.min(axis=0), *xy.max(axis=0))
                cut = terrain.footprint(faces, ground, box, terrain.STEP, terrain.HEAD, .34)
                sections[stamp] = cut.buffer(.045, quad_segs=1).simplify(.03)
            turned = affinity.rotate(sections[stamp], row[5], origin=(0., 0.))
            walls.append(affinity.translate(turned, *row[2:4]))
        old = s.union_all(survey.skyline(stock, catalog)).intersection(plot) if stock else s.Polygon()
        standing = s.union_all(walls).intersection(plot)
        retained = previous.difference(old)
        if bid in extra.landmarks:
            current, retired = meridian_landmarks.section(work, layout, bid, poses, plot, site['z'], catalog)
            retained = retained.difference(retired)
            wings[bid].append(current)
        retained = s.union_all([retained, *wings[bid]], grid_size=.001)
        yield bid, site['district'], plot, previous, retained, old, standing
