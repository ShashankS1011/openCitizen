"""Encode the published pedestrian graph for the standalone Meridian atlas.

Match full-precision site coordinates before encoding a five-decimal drawing.
A node belongs to the graph by its signed index. Labels never supply edges.
"""
from __future__ import annotations

from base64 import b64encode
from collections import defaultdict
from itertools import pairwise
import math
import re


# Names and occupations from the Night Lane and Meridian Tenants kits.
COUNTERS = {
    "nl41_broth": "Broth counter", "nl41_dye": "Dye shop", "nl41_garden": "Hydroponic nursery",
    "nl41_optic": "Optical workshop", "nl41_overhaul": "Repair shop", "nl41_splice": "Cable workshop",
    "tn50_luthier": "Crescent instruments", "tn50_courier": "Pneumatic post",
    "tn50_kelp": "Tide Press tea garden", "tn50_pulse": "Pulse listening room",
    "tn50_armature": "Gantry repair", "tn50_relic": "Oldtown ceramics",
    "tn50_orrery": "Orrery & clocks", "tn50_pressure": "Flight pack outfitter",
    "tn50_brocade": "Terrace tailoring", "tn50_steam": "Pressure coffee",
    "tn50_relay": "Weather instruments", "tn50_camera": "Cinema archive",
    "tn50_apothecary": "Tidegarden pharmacy", "tn50_cast": "Aureate casting",
    "tn50_chandler": "Bell & Tern outfitters", "tn50_chart": "Zenith charts",
    "tn50_dive": "Blue Lung dive shop", "tn50_oven": "Solar Mill bakery",
}
PLAZA = {
    "maintenance": "Pressure sampling station",
    "ticket": "Ticket counter", "claim": "Baggage claim", "waiting": "Waiting area",
    "tea": "Tea stall", "produce": "Produce stall", "coffee": "Coffee stand",
    "haul": "Cargo dolly", "supper": "Supper stall", "perch": "Street seating",
    "trolley": "Delivery trolley", "hoist": "Loading hoist", "orrery": "Orrery",
    "tideclock": "Tide clock", "flywheel": "Foundry wheel", "gliders": "Flight sculpture",
    "chimes": "Wind harps", "lanterns": "Lantern tree", "hanginggarden": "Hanging garden",
    "fountain": "Cascade fountain",
    "bench": "Bench", "gallery": "Gallery", "reading": "Reading room", "mint": "Mint",
    "registry": "Registry", "observatory": "Observatory", "shrine": "Shrine",
    "lookout": "Lookout", "sculpture": "Sculpture",
}


TERRACE = {"bench": "Terrace bench", "perch": "Terrace perch",
           "coffee": "Café table", "supper": "Supper table"}
LOOKOUTS = {"loge": "Viewing box", "grove": "Gallery garden", "tea": "Tea terrace",
            "navigation": "Navigation gallery", "lens": "Observation gallery"}


def _pack(rows):
    """Column deltas in signed LEB128-style zigzag encoding, safe for inline HTML."""
    output = bytearray()
    previous = [0] * len(rows[0])
    for row in rows:
        for col, number in enumerate(row):
            delta = number - previous[col]
            if not -(1 << 31) <= delta < (1 << 31):
                raise ValueError("Out-of-range atlas coordinate")
            previous[col] = number
            word = (abs(delta) << 1) - (delta < 0)
            while word >= 128:
                output.append((word & 127) | 128)
                word >>= 7
            output.append(word)
    return b64encode(output).decode("ascii")


def _point(walk, knot, *, tower_gate=False, old_street=False):
    i = 2 + 3 * knot
    if knot < 0 or i + 3 > len(walk) or (len(walk) - 2) % 3:
        raise ValueError("Invalid walking knot")
    xyz = tuple(walk[i:i+3])
    # New kerb supports insert a point at the analytical intersection
    # of the segment and a floor triangle. Preserve its exact XY for graph
    # lookups. The height and all registered thresholds retain their grid.
    # Refitted tower approaches use the same kerb fit. Ordinary group 15
    # approaches and both endpoints still have to meet the authored grid.
    interior = (walk[1] == 18 or (tower_gate and walk[1] == 15)
                or (old_street and walk[1] == 14)) and i > 2 and i + 3 < len(walk)
    if not all(math.isfinite(v) and ((interior and axis < 2) or round(v, 5) == v)
               for axis, v in enumerate(xyz)):
        raise ValueError("Invalid signed walk precision")
    return xyz


def _labels(walks, blocks, checked, extra=None):
    # The city contains older independent walks before District.integrate
    # appends the street jobs. Only the final signed labels have the added
    # street links, landing pad and revised stair approaches in their order.
    end = extra.first if extra else len(walks)
    offset = end - sum(len(checked[b["bid"]]["labels"]) for b in blocks)
    if not 0 <= offset <= end <= len(walks):
        raise ValueError("Missing district walks")
    result = {}
    for block in blocks:
        bid = block["bid"]
        report = checked[bid]
        labels = report["labels"]
        if not report["ok"] or report["usable_walks"] != list(range(len(labels))):
            raise ValueError(f"Unsigned walk in block {bid}")
        for label in labels:
            if walks[offset][0] != bid:
                raise ValueError(f"Route index mismatch at block {bid}")
            result[offset] = label
            offset += 1
    if extra:
        if set(extra.labels) != set(range(end, len(walks))):
            raise ValueError("Incomplete tower labels")
        result.update(extra.labels)
    return result


def _closest(p, a, b):
    """Distance to an existing link segment, solely to annotate its painted crossing."""
    x, y = b[0] - a[0], b[1] - a[1]
    t = ((p[0] - a[0])*x + (p[1] - a[1])*y) / max(x*x + y*y, 1.e-16)
    t = max(0., min(1., t))
    return math.hypot(a[0] + x*t - p[0], a[1] + y*t - p[1])


def _thresholds(blocks, checked, walks, traffic, extra, node, nodes, stops):
    """Join the measured white door marks to signed stops, in survey order.

    A sill can be between route knots. Follow its actual clear walk to the
    public stop. Never route to a projected door centre or a hand probe.
    """
    doors = set(traffic['doors'])
    upstairs = iter(traffic.get('upper', ()))
    offset = (extra.first if extra else len(walks)) - sum(len(checked[b['bid']]['labels']) for b in blocks)
    public = {s[0]: s[1] for s in stops if s[3] in ('counter', 'upper', 'lobby', 'room')}
    result = {}

    def counter(route):
        return node(route, (len(walks[route])-2)//3-1)

    for b in blocks:
        bid = b['bid']
        report = checked[bid]
        targets = result[bid] = []
        for door in report['doors']:
            if door['status'] != 'usable':
                continue
            routes = {offset + i for i in door['clear_walks']}
            if abs(door['point'][2] - b['z']) >= .5:
                route, knot = next(upstairs, (None, None))
                if route not in routes:
                    raise ValueError(f"Unknown upper doorway on {bid}")
                targets.append(node(route, knot))
            elif routes & doors:
                targets.append(counter(min(routes & doors)))
            else:
                raise ValueError(f"Unknown counter doorway on {bid}")
        offset += len(report['labels'])
    if next(upstairs, None) is not None:
        raise ValueError("Extra upper doorway")
    if extra:
        for bid in extra.public:
            result[bid] = [nodes[p] for b, p in extra.entrances if b == bid]
            result[bid].extend(counter(i) for i, _, _ in extra.shops.get(bid, ()))
            result[bid].extend(nodes[p] for _, p, _ in extra.sills.get(bid, ()))
        for bid, point in extra.entrances:
            if bid not in extra.public:
                result[bid].append(nodes[point])
        for bid, fronts in extra.fronts.items():
            result[bid].extend(node(route, 0) for route, _, _ in fronts)
    for bid, targets in result.items():
        if len(set(targets)) != len(targets) or any(public.get(i) != bid for i in targets):
            raise ValueError(f"Wrong destination at a surveyed doorway on {bid}")
    return result


def visitor_map(layout, blocks, checked, links, extra=None, traffic=None):
    """Use walkways.points and walkways.edges exactly as SpaceQuarterWalks::Read does."""
    graph = layout.get("walkways")
    if graph is None:
        return None
    if graph["version"] != 1:
        raise ValueError("Unknown Meridian walkways version")
    walks = layout["walks"]
    labels = _labels(walks, blocks, checked, extra)

    def point(route, knot):
        graded = extra and (route in extra.gates or route in extra.graded)
        return _point(walks[route], knot, tower_gate=bool(graded),
                      old_street=bool(extra) and extra.labels.get(route, '').startswith('old '))

    nodes, points, names = {}, [], []
    for route, *knots in graph["points"]:
        if route not in labels or walks[route][1] not in (14, 15, 16, 18):
            raise ValueError("Unknown pedestrian walk")
        for k in knots:
            p = point(route, k)
            if p in nodes:
                raise ValueError("Duplicate signed walking node")
            nodes[p] = len(nodes)
            points.append(p)
            names.append((walks[route][0], labels[route], route))

    edges = list(zip(graph["edges"][::2], graph["edges"][1::2], strict=True))
    if not edges or any(not 0 <= u < v < len(points) for u, v in edges):
        raise ValueError("Invalid signed pedestrian edge")
    edge_set = set(edges)

    def node(route, knot):
        p = point(route, knot)
        if p not in nodes:
            raise ValueError(f"Missing graph point on route {route}")
        return nodes[p]

    def segments(route):
        count = (len(walks[route])-2)//3
        for u, v in pairwise(node(route, i) for i in range(count)):
            if (min(u, v), max(u, v)) not in edge_set:
                raise ValueError(f"Unsigned step on route {route}")
            yield u, v

    # Place one event on each striped crossing, in the signed walk's direction.
    # A bridge can have a separate crossing on each bank.
    crossings = []
    streets = [(a, b, route, 18) for a, _, b, _, route in layout["street_links"]]
    if extra:
        streets.extend((l["a"], l["b"], l["route"], 14) for l in extra.links)
    for (a, b, route, group), link in zip(streets, links, strict=True):
        if (a, b) != (link["a"], link["b"]) or route not in labels or walks[route][:2] != [a, group]:
            raise ValueError("Mismatched walking link")
        steps = list(segments(route))
        indices = []
        for x, y in link["centres"]:
            i = min(range(len(steps)), key=lambda i: _closest((-y, x), *(points[k] for k in steps[i])))
            indices.append(i)
        if not indices:
            raise ValueError("Unsigned crossing")
        crossings.append([*steps[min(indices)], a, b, len(indices)])

    if extra:
        # A through walk on the same side names both blocks in the
        # itinerary without increasing its number of marked crossings.
        for route, (a, b) in extra.promenades.items():
            steps = list(segments(route))
            crossings.append([*steps[len(steps)//2], a, b, 0])

    portals = set(graph["portals"])
    stairs, gates, berth, ramps = set(), {}, {}, {}
    approaches = []
    quay = None
    for route, name in labels.items():
        raw = walks[route]
        if raw[1] == 18 and name in ("berth seawall", "berth deck"):
            steps = list(segments(route))
            if name in berth or (quay is not None and quay != raw[0]):
                raise ValueError("Ambiguous berth approach")
            quay = raw[0]
            berth[name] = steps[0][0], steps[-1][1]
        elif name.startswith("apron Skyport "):
            # Only the public walk between a surveyed ramp foot and the
            # receiving street is a pedestrian route. Never extend through
            # parked ships or draw a shortcut to the centre of a pad.
            if raw[1] != 15 or name in ramps or not re.fullmatch("apron Skyport (West|Central|East)", name):
                raise ValueError("Invalid Skyport ramp")
            approach = list(segments(route))
            if not approach or approach[0][0] == approach[-1][1]:
                raise ValueError("Missing Skyport approach")
            ramps[name] = [approach[0][0], raw[0], name.removeprefix("apron "), "ramp"]
        elif extra and route in extra.landings:
            # Multiple flights can start at the same public street knot.
            # Each route ends at a distinct landing on the old concourse.
            steps = list(segments(route))
            stairs.update(tuple(sorted(steps[k])) for k in extra.flights[route])
            start, landing = steps[0][0], steps[-1][1]
            approaches.append((raw[0], start, landing, name))
        elif ((raw[1] == 14 and re.fullmatch(r"stair\d+(?: up)?|high street \d+ rise\d+", name))
              or (raw[1] == 15 and re.fullmatch(r"arcade \d+ gallery stair", name))
              or (extra and route in extra.flights)
              or (extra and route in extra.destinations and extra.destinations[route][1] in ('upper', 'lookout'))):
            # Ground approaches and flat landings can be shared by shops.
            # Tag only the sloped flights of these signed stair routes.
            treads = extra.flights.get(route, ()) if extra else ()
            for i, (a, b) in enumerate(pairwise(raw[4::3])):
                if abs(a - b) <= .5 and i not in treads:
                    continue
                edge = tuple(sorted((node(route, i), node(route, i+1))))
                if edge not in edge_set:
                    raise ValueError("Unsigned stair flight")
                stairs.add(edge)
        elif raw[1] == 15 and name.startswith("entrance "):
            key = node(route, 0)
            if key not in portals:
                raise ValueError("Unsigned entrance")
            gates[key] = [key, raw[0], "Entrance " + name.split()[1], "gate"]
        elif extra and route in extra.gates:
            key = node(route, 0)
            gates[key] = [key, raw[0], "Street entrance" if key in portals else "Pavement", "gate"]
        elif raw[1] == 15 and name.startswith("existing "):
            key = node(route, 0)
            gates.setdefault(key, [key, raw[0], "Retained doorway", "gate"])

    if extra:
        for (bid, xyz), label in extra.entrances.items():
            key = nodes[xyz]
            gates[key] = [key, bid, label, "lobby"]
    stops = []
    if berth:
        if len(berth) != 2 or berth["berth seawall"][0] != berth["berth deck"][1]:
            raise ValueError("Incomplete berth approach")
        stops.append([berth["berth seawall"][0], 0, "Crown Quay", "pad"])

    # Keep the per-block ordering of activity_map(). A customer stops on the
    # public walk, never on a hand-reach probe behind the worktop.
    place_ids = defaultdict(int)
    places = {}
    # A covered street can contain a bench, a hatch and rooms upstairs.
    # A room's shared public walk ends at the door. Its customer approach
    # is a separate signed leg from that door, sometimes earlier in the job.
    arcade_rooms = {}
    for route, label in labels.items():
        match = re.fullmatch(r"(?:arcade|high street \d+) tn50_(\w+) (\w+)", label)
        if match and match[1] == match[2] and walks[route][1] == 16:
            row = walks[route]
            key = (row[0], match[1], tuple(row[-3:]))
            if key in arcade_rooms:
                raise ValueError("Ambiguous arcade counter")
            arcade_rooms[key] = route
    upper_nodes = set(graph.get("upper", ()))
    for place in layout.get("activity", {}).get("places", ()):
        route, bid = place["walk"], place["block"]
        walk = walks[route]
        if route not in labels or walk[0] != bid or walk[1] not in (14, 15):
            raise ValueError("Invalid destination reference")
        # Tower leases on both ordinary and outer lots include an extra
        # numeric tower address between /arcade/ and the lease number.
        if (re.fullmatch(fr"{bid}/arcade/[a-z_0-9]+", place.get('id', '')) and
                (not extra or route < extra.first)):
            tag = place['id'].split('/')[-1]
            slots = place['slots']
            if walk[1] != 14 or not slots:
                raise ValueError("Invalid high street appointment")
            if place['kind'] == 'counter':
                customers = [s for s in slots if s['use'] == 'customer']
                if len(customers) != 1:
                    raise ValueError("Missing arcade customer")
                key = bid, tag, tuple(customers[0]['approach'])
                branch = arcade_rooms.get(key)
                if branch is None or walk[-3:] != walks[branch][2:5]:
                    raise ValueError(f"Broken connection to arcade room {place['id']}")
                entry, end = list(segments(route))[-1][1], list(segments(branch))[-1][1]
                if (entry != node(branch, 0) or end not in upper_nodes or end in places):
                    raise ValueError("Unsigned arcade destination")
                places[end] = place_ids[bid], place['kind'], branch
            else:
                expected = {('seat', 'loge'): ['seat', 'seat'],
                            ('stall', 'tea'): ['customer', 'queue', 'staff']}
                if [s['use'] for s in slots] != expected.get((tag, place['kind'])):
                    raise ValueError("Invalid covered arcade bay")
                for n, slot in enumerate(slots):
                    if slot['use'] not in ('seat', 'customer'):
                        continue
                    branch = route + n
                    if (labels.get(branch) != f"arcade {tag} {slot['use']} {n}" or
                            walks[branch][:2] != [bid, 14] or walks[branch][-3:] != slot['approach'] or
                            walks[branch][2:5] != walk[2:5]):
                        raise ValueError("Changed arcade branch")
                    end = list(segments(branch))[-1][1]
                    title = f"Arcade bench · seat {n+1}" if tag == 'seat' else 'Arcade tea counter'
                    stops.append([end, bid, title, 'square', place_ids[bid]])
            place_ids[bid] += 1
            continue
        if labels[route].startswith("gallery rest "):
            # The activity row points at a shared upper walk. Its visitors
            # stand on the signed branches, never on the central turn.
            ident = place['id'].split('/')
            prefix = f"gallery rest {ident[-1]} branch "
            if (walk[1] != 14 or ident[:2] != [str(bid), 'gallery'] or
                    labels[route] != prefix + '0' or not place['slots']):
                raise ValueError("Invalid gallery appointment")
            trunk = {u for edge in segments(route) for u in edge}
            title = LOOKOUTS[place['kind']]
            for n, slot in enumerate(place['slots'], 1):
                branch = route + n
                if (slot['use'] not in ('seat', 'stand') or labels.get(branch) != prefix + str(n) or
                        walks[branch][:2] != [bid, 14] or
                        walks[branch][-3:] != slot['approach'] or node(branch, 0) not in trunk):
                    raise ValueError("Invalid upper gallery branch")
                end = list(segments(branch))[-1][1]
                where = f"seat {n}" if slot['use'] == 'seat' else 'instrument'
                stops.append([end, bid, title + ' · ' + where, 'lookout', place_ids[bid]])
            place_ids[bid] += 1
            continue
        i = node(route, 0 if walk[1] == 15 else (len(walk)-2)//3-1)
        if i in places:
            raise ValueError("Duplicate street activity")
        places[i] = place_ids[bid], place["kind"], route
        place_ids[bid] += 1

    if extra:
        for route, (first, seat) in extra.seats.items():
            if seat:
                i = node(route, 0)
                if i in places:
                    raise ValueError("Duplicate terrace seat")
                places[i] = places[node(first, 0)]

    for field, kind in (("doors", "counter"), ("market", "square"), ("upper", "upper")):
        for i in graph.get(field, ()):
            if not 0 <= i < len(nodes):
                raise ValueError("Invalid walking destination")
            bid, label, route = names[i]
            words = label.split()
            slot, use, appointment = places.pop(i, (-1, "", route))
            if slot >= 0 and walks[appointment][0] != bid:
                raise ValueError("Activity and stop are on different blocks")
            if extra and route in extra.destinations:
                title, category = extra.destinations[route]
                if kind != "square" or (category == "counter") != (slot >= 0):
                    raise ValueError("Changed stop at a lower shop or lookout")
                stops.append([i, bid, title, category, slot])
                continue
            if extra and route in extra.rooms:
                stops.append([i, bid, label, "room", slot])
                continue
            if kind == "counter":
                name = COUNTERS.get(words[1], "Shop counter") if len(words) > 1 else "Shop counter"
            elif kind == "upper":
                name = words[-1].capitalize() if words[-1] != "corner" else "Corner gallery"
            else:
                code = use or words[-1].removeprefix("ub49_square_")
                name = PLAZA.get(code, code.replace("_", " ").capitalize())
            if extra and appointment in extra.addresses:
                name += f" · T{extra.addresses[appointment]}"
                if appointment in extra.bays:
                    name += f" · {extra.bays[appointment]}"
            elif extra and route in extra.seats:
                name = f"{TERRACE[use]} · seat {extra.seats[route][1]+1}"
            elif kind == "upper" and label.startswith("high street "):
                name = "High street · " + COUNTERS.get(words[-2], name)
            elif kind == "upper" and label.startswith("arcade tn50_"):
                name = "Covered arcade · " + COUNTERS.get(words[1], name)
            # Terminal kiosks use the market geometry. Treat their staffed
            # windows like shop counters when finding the closest stop.
            stop_kind = "counter" if kind == "square" and use in ("ticket", "claim") else kind
            stops.append([i, bid, name, stop_kind, slot])
    if places:
        raise ValueError("Street activity outside the signed stops")
    if extra:
        for bid, sills in extra.sills.items():
            stops.extend([nodes[p], bid, name, "room"] for _, p, name in sills if name)
    stops.extend(gates.values())
    stops.extend(ramps.values())
    taken = {stop[0] for stop in stops}
    for key in sorted(portals - taken):
        if not 0 <= key < len(nodes):
            raise ValueError("Invalid street entrance")
        stops.append([key, names[key][0], "Street entrance", "gate"])
    shortcuts = defaultdict(list)
    if approaches:
        owners = {p[0]: p[1] for p in stops}
        for bid, start, landing, label in approaches:
            if landing in owners:
                raise ValueError("Ambiguous landmark stair landing")
            if start not in owners:
                owners[start] = names[start][0]
                stops.append([start, owners[start], extra.landmarks[bid] + " approach", "gate"])
            stops.append([landing, bid, label, "gate"])
            owners[landing] = bid
            shortcuts[bid].append((owners[start], start, landing))
    if len({stop[0] for stop in stops}) != len(stops):
        raise ValueError("Duplicate visitor stop")
    xyz = [(round(y*100000), round(-x*100000), round(z*100000)) for x, y, z in points]
    if len(set(xyz)) != len(xyz):
        raise ValueError("Drawing precision collapses distinct walking nodes")
    result = dict(points=_pack(xyz), edges=_pack(edges), stops=stops, stairs=sorted(stairs),
                  crossings=crossings, quay=quay)
    if shortcuts:
        result['landings'] = dict(shortcuts)
    if traffic:
        result['thresholds'] = _thresholds(blocks, checked, walks, traffic, extra, node, nodes, stops)
    return result


def waterfront(world):
    """Trace the arrival deck, market platforms and ramps from their actual mesh faces.

    These polygons give the walk its waterfront context outside the plot
    envelope. They are background ink only, never new navigable geometry.
    """
    from Tools.sites.city_gen_v2.harbour_geometry import add_berth, add_market

    chunks = world["chunks"]
    dock, = (b for chunk in chunks for b in chunk.get("berths", ()) if b["number"] == 1)
    if dock["label"] != "Crown Quay":
        raise ValueError("Changed arrival pier")
    centre = dock["centre"]
    decks = []

    def xy(p):
        return [round(p[1], 2), round(-p[0], 2)]

    class Deck:
        def face(self, vertices, slot, collide=True, **kwargs):
            if not collide or len(vertices) < 3 or abs(max(v[2] for v in vertices) - centre[2]) > .2:
                return
            # Only the large horizontal platforms and rising bridge plates.
            # Use signed area to exclude their soffits and vertical fascia.
            area = sum(vertices[i-1][0]*b[1] - vertices[i-1][1]*b[0]
                       for i, b in enumerate(vertices)) / 2
            if area > 90:
                decks.append([xy(p) for p in vertices])

    mesh, slots = Deck(), defaultdict(int)
    add_berth(mesh, slots, dock, (0, 0, 0))
    for chunk in chunks:
        for market in chunk.get("markets", ()):
            if market["origin"] == centre:
                add_market(mesh, slots, market, (0, 0, 0))

    shore = sorted([row["p0"] for c in chunks for row in c.get("quay_walls", ())
                    if not row.get("widened") and abs(row["p0"][0] - centre[0]) < 1500] +
                   [p for c in chunks for p in c.get("capitol_walk", {}).get("outline", ())])
    return dict(decks=decks, shore=[xy(p) for p in shore], centre=xy(centre), size=dock["size"])
