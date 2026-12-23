"""Index the append-only tower walks without changing Meridian's public graph.

The street survey covers ordinary district jobs. Outer streets, tower arcades
and furnished terraces follow that survey in three separate commits. Their
reports describe the commits, but only the final layout can supply an edge.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import json
from math import dist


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


def index(layout, traffic, streets, arcades, terraces, hosts):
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
    if (len(extra.addresses) != arcades['summary']['walks'] or
            sum(i in counters for i in extra.addresses) != arcades['summary']['counters']):
        raise ValueError("Incomplete tower arcade survey")

    # One venue per furnished terrace, one registered approach per chair.
    # The first walk is the venue's public index. A second seat is a separate
    # graph stop, still linked to the original venue in the street-life layer.
    arcade_places = groups = 0
    for p in layout['activity']['places']:
        i, bid = p['walk'], p['block']
        if i < extra.first:
            continue
        if i in extra.addresses:
            arcade_places += 1
            if walks[i][0] != bid or not p['id'].startswith(f"{bid}/arcade/{extra.addresses[i]}/"):
                raise ValueError("Arcade appointment has a different tower")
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
    if (arcade_places != arcades['summary']['places'] or
            groups != terraces['summary'].get('groups', 0) or
            len(extra.seats) != terraces['summary'].get('seats', 0) or
            extra.first + len(extra.labels) != len(walks)):
        raise ValueError("Incomplete tower appointment survey")

    public = {i for i in traffic['paths'] if i >= extra.first}
    if (public != extra.labels.keys() - counters.keys() or
            not extra.seats.keys() <= set(traffic['stops'])):
        raise ValueError("Unsigned tower walk")
    for i in sorted(public):
        row = walks[i]
        if row[0] in layout['sections']:
            raise ValueError("Tower walk overlaps a district job")
        extra.public[row[0]].append(i)
    return extra


def _shops(extra, layout, hosts):
    """The tenant catalogue gives the jamb positions. Require both the
    released instance pose and the exact registered customer route.
    """
    from Tools.sites.city_gen_v2.districts.podia.banks import USES
    from Tools.sites.city_gen_v2.urban_blocks.plans import Axis

    keys = layout['block_part_ids']
    poses = {(keys[r[0]], tuple(r[2:])) for r in layout['instances'] if keys[r[0]] in USES}
    probes = dict(layout['counters'])
    # Covered high streets also have an /arcade/ address. Their customer
    # walks belong to ordinary blocks, before the tower report starts.
    units = {p['id']: p['walk'] for p in layout['activity']['places']
             if p['walk'] >= extra.first and p['kind'] == 'counter' and '/arcade/' in p['id']}
    for host in hosts:
        extra.buildings[host.bid].append(host)
        installed = ((k, p) for k, p in host.placements() if k in USES)
        for n, (key, pose) in enumerate(installed):
            ident = f"{host.bid}/arcade/{host.address}/{n}"
            route = units.pop(ident, None)
            if route is None:
                continue
            w, d, x, clear, _ = USES[key]
            frame = Axis(*pose[:2], pose[3])
            door = frame.xy(x, 0.)
            row = layout['walks'][route]
            if ((key, tuple(pose)) not in poses or probes.get(route+1) != key or
                    row[:2] != [host.bid, 14] or
                    min(dist(door, p) for p in zip(row[2::3], row[3::3])) > .00002):
                raise ValueError(f"Changed tower shop entrance {ident}")
            # Trace the back and both walls up to the jambs. Leave the door open.
            jambs = ((x+clear/2, 0), (w/2, 0), (w/2, d), (-w/2, d), (-w/2, 0), (x-clear/2, 0))
            line = [frame.xy(a, b) for a, b in jambs]
            extra.shops[host.bid].append((route, door, line))
            extra.addresses[route] = host.address
    if units:
        raise ValueError("Tower counter is missing from the installed leases")


def load(work, layout, jobs, traffic):
    """Old editions end after the ordinary jobs and have no tower sidecars."""
    if not any((work / f'tower_{name}.json').exists() for name in ('streets', 'arcades', 'terraces')):
        return None
    from Tools.sites.city_gen_v2.districts import podia

    def read(name):
        return json.loads((work / (name + '.json')).read_bytes())

    hosts = list(podia.hosts(jobs))
    extra = index(layout, traffic, read('tower_streets'), read('tower_arcades'), read('tower_terraces'),
                  [h for h in hosts if h.bid not in layout['sections']])
    _shops(extra, layout, hosts)
    return extra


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
    if podium.receipt(source) != layout['tower_refits']:
        raise ValueError("Mismatched tower footprint kit")
    podium.check(source)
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
        retained = s.union_all([previous.difference(old), *wings[bid]], grid_size=.001)
        yield bid, site['district'], plot, previous, retained, old, standing
