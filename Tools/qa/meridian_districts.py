"""Generate an offline district atlas from staged Meridian geometry and measured routes."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
import shapely as s

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from Tools.qa import meridian_arcades
from Tools.qa.meridian_landmarks import NAMES
from Tools.qa.meridian_routes import visitor_map, waterfront
from Tools.sites.city_gen_v2.districts.crossings_graph import _Streets
from Tools.sites.city_gen_v2.districts.crossings import CENTRE_TOLERANCE, GROUP
from Tools.sites.city_gen_v2.districts.fabric import FORMS
from Tools.sites.city_gen_v2.districts.publish import _street_kit
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.street_surface import lerp
from Tools.sites.city_gen_v2.urban_blocks.kit import MANIFEST
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import matrix
from Tools.sites.city_gen_v2.walkin_survey import read_triangles

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(path.read_bytes())


def xy(p):
    return [round(p[1], 2), round(-p[0], 2)]


def activity_map(document):
    """Only display reservations in the same published layout as the walk."""
    result = {}
    for place in document.get('activity',{}).get('places',()):
        bid = place['block']
        walk = document['walks'][place['walk']]
        if walk[0] != bid or walk[1] not in (14,15):
            raise ValueError(f"Missing activity route for {place['id']}")
        entry = {k:place[k] for k in ('kind','trade','day','night','wealth','seediness')}
        entry['slots'] = [[*xy(s['point']), s['use'], *xy(s['facing'])] for s in place['slots']]
        result.setdefault(bid,[]).append(entry)
    return result


def path(points):
    """Compact, reusable SVG paths in plan metres. Site +X points up."""
    return 'M' + ' '.join(f'{v:g}' for p in points for v in xy(p))


def footprint(geom):
    if geom.is_empty:
        return ''
    if geom.geom_type == 'Polygon':
        return ''.join(path(r.coords[:-1]) + 'Z' for r in (geom.exterior, *geom.interiors))
    return ''.join(footprint(part) for part in getattr(geom, 'geoms', ()))


def neighbourhoods(plots, links):
    """Keep adjacent plots together across streets, including unusual signed links."""
    ids = list(plots)
    index = s.STRtree(list(plots.values()))
    edges = {bid: {ids[j] for j in index.query(poly, predicate='dwithin', distance=64)}
             for bid, poly in plots.items()}
    for a, _, b, _, _ in links:
        edges[a].add(b)
        edges[b].add(a)
    while edges:
        found = set()
        pending = {next(iter(edges))}
        while pending:
            bid = pending.pop()
            found.add(bid)
            pending.update(edges.pop(bid) - found)
        yield sorted(found)


def streets(area, world, shells, network, added=None, arrival=None):
    """Clip unmodified NEXT shells and the road emitter's paired curb strips to the district."""
    window = area.envelope.buffer(210).envelope
    if arrival:
        window = window.union(s.Point(-arrival['centre'][1], arrival['centre'][0]).buffer(170)).envelope
    neighbours = shells.geometries[shells.query(window, predicate='intersects')]
    context = s.union_all(neighbours).intersection(window).difference(area).simplify(.20)
    roads, pavements, channels = [], [], []
    kerbs = defaultdict(list)
    for road in survey.chunks(world, 'streets'):
        segment = s.LineString((road['p0'][:2], road['p1'][:2]))
        if not segment.intersects(window):
            continue
        # The report's crosswalk dots can miss the actual dropped curbs by metres.
        # Use the same mitered half-roads and crossing stations as the route solver.
        arms = []
        network.emit(arms, road, None)
        for arm, stations in arms:
            roads.append(s.Polygon([arm.a[:2], arm.b[:2], arm.end[0][:2], arm.start[0][:2]]))
            pavements.append(s.Polygon([arm.start[0][:2], arm.end[0][:2],
                                         arm.end[1][:2], arm.start[1][:2]]))
            for t in stations:
                edge = arm.curb(t)
                centre = lerp(arm.a, arm.b, arm.chainage(edge) / arm.length)
                kerbs[tuple(round(v, 5) for v in centre)].append(edge)
        if road['has_center_channel'] and road['width_m'] >= 10:
            channels.append(path(segment.intersection(window).coords))

    if added is not None:
        # The station pass physically removes some source zebras. Show the
        # replacement stripes and actual raised sidewalk meshes at grade.
        cuts = added['cuts']
        kerbs = {p:v for p,v in kerbs.items()
                 if not len(cuts.query(s.Point(p[:2]),predicate='intersects'))}
        for centre,edges in added['markers'].items():
            if window.covers(s.Point(centre[:2])):
                kerbs[centre] = edges
        pavements.extend(shape for shape in added['pavements'] if window.intersects(shape))

    def merged(parts):
        # Offset edges can cross at a short arm on a tight bend.
        return footprint(s.union_all(s.make_valid(parts), grid_size=.01).intersection(window).simplify(.04))

    return dict(shells=footprint(context), roads=merged(roads), sidewalks=merged(pavements),
                channels=''.join(channels),
                zebras=''.join(path(ends) for ends in kerbs.values() if len(ends) == 2)), kerbs


def city_survey():
    catalog = read(ROOT/'Tools/sites/city_gen_v2/quarters/survey_v37.json')
    _, world, rows, _ = survey.build_site(catalog)
    shells = s.STRtree(survey.skyline(rows, catalog))
    return catalog, world, shells


def outer_lots(work, document, activity, extra, site, blocks):
    by_id = {b['bid']: b for b in blocks}
    for bid, zone, plot, before, retained, old, walls in meridian_arcades.outlines(work, document, extra, *site):
        banks = extra.shops.get(bid, ())
        shapes = dict(base=footprint(old), walls=footprint(walls),
                      banks=''.join(path(line) for _, _, line in banks))
        if bid in by_id:
            by_id[bid]['shapes'].update(shapes)
            by_id[bid]['doors'].extend(xy(knot) for lot, knot in extra.entrances if lot == bid)
            continue
        towers = [h.address for h in extra.towers.get(bid, ())]
        name = ('Tower ' if len(towers) == 1 else 'Towers ') + ', '.join(map(str, towers))
        if bid in extra.landmarks:
            name = extra.landmarks[bid] + ' · ' + name
        x0, y0, x1, y1 = plot.bounds
        places = activity.get(bid, [])
        public = extra.public[bid]
        doors = [xy(knot) for (lot, knot) in extra.entrances if lot == bid]
        lobbies = len(doors)
        doors.extend(xy(sill) for _, sill, _ in banks)
        doors.extend(xy(sill) for sill, _, _ in extra.sills.get(bid, ()))
        yield plot, dict(bid=bid, zone=zone, annex=True, form='tower' if towers else 'court',
                         name=name if towers else ('Lower street' if bid in extra.fronts else
                                                    'Lantern stair' if any(i in extra.destinations for i in public)
                                                    else 'Connecting court'),
                         box=[xy((x1, y0)), xy((x0, y1))],
                         areas=dict(plot=plot.area, previous=before.area),
                         shapes=dict(plot=footprint(plot), previous=footprint(before.simplify(.06)),
                                     retained=footprint(retained.simplify(.06)), **shapes),
                         places=places, doors=doors, paths='', walks=len(public),
                         gates=len(extra.gates.intersection(public)), rooms=len(extra.rooms.intersection(public)),
                         lobbies=lobbies, counters=len(banks))


def map_context(drawing, document, plots, added=None, quay=None, *, site=None, extra=None):
    _, world, shells = site or city_survey()
    network = _Streets(world['chunks'])
    if added is not None:
        added = dict(added,cuts=s.STRtree([s.Polygon(row['ring']) for row in survey.chunks(world,'station_cuts')]))
    plans = {p['bid']: p for p in drawing['plans']}
    sites = {r['block_id']: s.Polygon(r['poly']) for r in survey.chunks(world, 'terraces')}
    areas, kerbs = [], {}
    links = list(document['street_links'])
    if extra:
        links.extend([r['a'], None, r['b'], None, r['route']] for r in extra.links)
        for row in survey.chunks(world, 'terraces'):
            if row['block_id'] in extra.public:
                plans[row['block_id']] = dict(zone=row['district'])
    groups = list(neighbourhoods(plots, links))
    if extra and extra.fronts:
        # Remote shop runs are addresses on this same city map. Isolated
        # strips need the common area selector and geographical context.
        # This does not join components of the pedestrian graph.
        ordinary = {p['bid'] for p in drawing['plans']}
        if sum(bool(ordinary.intersection(ids)) for ids in groups) == 1:
            groups = [sorted(plots)]
    for ids in groups:
        area = s.union_all([plots[bid] for bid in ids])
        dock = waterfront(world) if quay in ids else None
        context, edges = streets(area, world, shells, network, added, dock)
        kerbs.update(edges)
        zone = Counter(plans[bid]['zone'] for bid in ids).most_common(1)[0][0]
        name = zone.replace('_', ' ').title()
        landmarks = []
        for bid, label in NAMES.items():
            site = sites[bid]
            if bid not in plots and site.distance(area) < 100:
                landmarks.append(dict(name=label, bid=bid, plot=footprint(site), pos=xy(site.centroid.coords[0])))
                name = label + ' precinct'
        name = 'Port Meridian' if len(ids)>20 else plans[ids[0]].get('cohort') or name
        areas.append(dict(name=name, ids=ids, context=context, landmarks=landmarks, dock=dock))
    names = Counter(a['name'] for a in areas)
    for area in areas:
        if names[area['name']] > 1:
            area['name'] += f" · {area['ids'][0]}"
    return areas, kerbs


def street_work(work, document, report):
    """Only show added markings if their signed, colliding street kit is present."""
    path = work/'curbs.json'
    edits = [r for r in report['crossings'] if 'marking' in r or 'apron' in r]
    if not path.exists() and not edits:
        return None
    notes = read(path)
    folder = work/'meridian_works'
    parts = {r['id']:r for r in read(folder/MANIFEST)['parts']}
    shapes,markers = {},{}
    ids = document['block_part_ids']
    for key in sorted({r['part'] for r in notes if 'part' in r}):
        pose, = [p for p in document['instances'] if ids[p[0]]==key]
        stamp = hashlib.sha256((folder/(key+'.glb')).read_bytes())
        raw = (folder/(key+'_c.glb')).read_bytes()
        stamp.update(raw)
        if stamp.hexdigest() != parts[key]['signature']:
            raise ValueError('Changed curb geometry '+key)
        tri = read_triangles(raw) @ matrix(pose[5]) + pose[2:5]
        n = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        up = n[:,2]>.72*np.linalg.norm(n,axis=1)
        shapes[key] = s.union_all(s.polygons(tri[up,:,:2]),grid_size=.0001)
    for edit in edits:
        a,b = edit['a'],edit['b']
        rows = [r for r in notes if (r['a'],r['b'],r['walk'])==(a,b,edit['walk'])]
        if 'marking' in edit:
            row, = [r for r in rows if 'marking' in r]
            ends = edit['marking']['edges']
            centre = tuple(edit['centre'])
            if (row['marking']!=ends or len(ends)!=2 or
                    s.LineString(ends).distance(s.Point(centre))>.005 or
                    not all(shapes[row['part']].buffer(.005).covers(s.Polygon(q))
                            for q in edit['marking']['plates'])):
                raise ValueError(f"Missing physical crossing plates between {a} and {b}")
            markers[centre] = ends
        if 'apron' in edit:
            row, = [r for r in rows if 'ramp' in r]
            if row['ramp']!=edit['apron']['ramp'] or not shapes[row['part']].buffer(.005).covers(s.Polygon(row['ramp'])):
                raise ValueError(f"Missing station access between {a} and {b}")
    return dict(markers=markers,pavements=list(shapes.values()))


def street_links(document, report, kerbs, extra=None):
    crossings = {(e['a'], e['start'], e['b'], e['end']): e
                 for e in report['crossings']}
    if (not report['ok'] or len(crossings) != len(document['street_links'])
            or len(crossings) != len(report['crossings'])):
        raise ValueError("Mismatch between street links and crossing report")
    entries = [(a, b, index, GROUP, crossings.pop((a, start, b, end)))
               for a, start, b, end, index in document['street_links']]
    if extra:
        entries.extend((r['a'], r['b'], r['route'], 14, r) for r in extra.links)
    for a, b, index, group, entry in entries:
        row = document['walks'][index]
        centres = [tuple(p) for p in entry.get('centres', [entry['centre']])]
        if (row[:2] != [a, group] or not centres or centres[0] != tuple(entry['centre'])
                or len(set(centres)) != len(centres) or any(len(kerbs.get(t, ())) != 2 for t in centres)):
            raise ValueError(f"Missing walk or dropped curbs between {a} and {b}")
        points = list(zip(row[2::3], row[3::3], row[4::3], strict=True))
        line = s.LineString([p[:2] for p in points])
        if any(line.distance(s.Point(t[:2])) > CENTRE_TOLERANCE + .001 for t in centres):
            raise ValueError(f"Walk {a} to {b} misses its marked crossing")
        # Distances include the entire signed walk and changes of elevation.
        distance = math.fsum(math.dist(p, q) for p, q in zip(points, points[1:]))
        yield dict(a=a, b=b, centre=xy(centres[0]), centres=[xy(t) for t in centres],
                   zebra=''.join(path(kerbs[t]) for t in centres),
                   width=round(math.fsum(math.dist(*kerbs[t]) for t in centres), 1),
                   distance=round(distance, 1), extent=[xy(p) for p in line.envelope.exterior.coords]
                   if line.envelope.geom_type == 'Polygon' else [xy(p) for p in line.coords],
                   route=path(line.simplify(.025).coords))


def replay_totals(document, records):
    """Include the signed station walks that Unreal checks with the street jobs.

    The offline audit reports these separately to keep local walk labels
    stable. Reconcile each route with its actual owner before adding it.
    """
    totals = {k: records[k] for k in ('usable_doors', 'route_count', 'sweeps', 'floor_samples')}
    if 'stations' not in records:
        return totals
    bids = {row['bid'] for row in records['blocks']}
    expected = {i: row[0] for i, row in enumerate(document['walks'])
                if row[0] in bids and row[1] == 13}
    for entry in records['stations']:
        if (not entry['ok'] or entry['gaps'] or entry['route_count'] != 1 or
                expected.pop(entry['walk'], None) != entry['bid'] or
                entry['sweeps_blocked'] or entry['steps_lost'] or entry['zero_steps']):
            raise ValueError("Invalid or duplicate station walk in district survey")
        for key in ('route_count', 'sweeps', 'floor_samples'):
            totals[key] += entry[key]
    if expected:
        raise ValueError("Missing station walks in district survey")
    return totals


def game_walk(captures, layout, count, routes, arrival=None, *, ordinary=None):
    """Accept only a complete level-three replay of this exact district kit."""
    if not captures:
        if arrival:
            raise ValueError("A landing-pad survey also requires a full street replay")
        return None
    raw = layout.read_bytes()
    digest = hashlib.sha1(raw).hexdigest()
    model = json.loads(raw)
    graph = model['walkways']
    # QuarterSweep filters hand probes to the selected lots. SpaceQuarterWalks
    # reports access to every door on the site, including the outer towers.
    doors, upper = len(graph['doors']), len(graph.get('upper', ()))
    hands = doors if ordinary is None else sum(model['walks'][i][0] in ordinary for i, _ in model['counters'])
    qa = read(captures/'auto_qa_metrics.json')
    if qa.get('suite') != 'district_blocks':
        raise ValueError("Expected the packaged district survey")
    for row in qa['views']:
        if row['skipped'] or not row['frames']:
            continue
        note = dict(re.findall(r'(\w+)=([^ ]+)',row['note']))
        if note.get('layout') != digest:
            continue
        checks = dict(quarter_ok=1, level=3, mismatch=0, nulls=0, street_access=1,
                      requested_blocks=count, walked_blocks=count, route_count=routes,
                      sweeps_blocked=0, steps_lost=0, zero_steps=0, unreachable=0)
        if any(note.get(k) != str(v) for k, v in checks.items()):
            continue
        if not hands or note.get('counters') != str(hands):
            continue
        contacts = int(note['floor_samples'])
        gates = int(note['connected_gates'])
        if upper and note.get('upper_access') != f'{upper}/{upper}':
            continue
        if doors and gates and contacts and note['door_access'] == f'{doors}/{doors}':
            proof = dict(build=digest, contacts=contacts, hands=hands, doors=doors, upper=upper, gates=gates,
                         visits=int(note['visits']), lots=count, routes=routes)
            if arrival:
                proof['arrival'] = verify_arrival(arrival, digest, doors)
            return proof
    raise ValueError("No complete in-game sweep of the selected layout")


def verify_arrival(captures, digest, doors):
    qa = read(captures/'auto_qa_metrics.json')
    # FromPad replays one path. Its counters are distinct from the full
    # survey so the two probes can share a frame without shadowing keys.
    checks = dict(layout=digest, quarter_ok=1, arrival_ok=1, level=3, nulls=0, mismatch=0,
                  arrival_blocked=0, arrival_lost=0)
    for row in qa['views']:
        if qa.get('suite')!='district_blocks' or row['skipped'] or not row['frames']:
            continue
        note = dict(re.findall(r'(\w+)=([^ ]+)',row['note']))
        if any(note.get(k)!=str(v) for k,v in checks.items()):
            continue
        try:
            found, total = map(int, note['arrival_doors'].split('/'))
            portals, gates = map(int, note['arrival_gates'].split('/'))
            distance = float(note['arrival_m'])
            samples = int(note['arrival_samples'])
            starts = int(note['arrival_starts'])
        except (KeyError, ValueError):
            continue
        if (0 < found <= total == doors and 0 < portals <= gates and starts > 0
                and 0 < distance < math.inf and samples > 0):
            return dict(distance=distance, reachable=found, starts=starts, samples=samples)
    raise ValueError("No successful landing-pad route on the selected layout")


def build(work, root, slug, title, sweep=None, arrival=None):
    drawing = read(work/'districts.json')
    document = read(work/'architecture/meridian_next_quarters_v1.json')
    records = read(work/'routes.json')
    if not records['ok']:
        raise ValueError("Drawings, runtime kit or surveys do not match")
    if drawing['works'] != document['works']:
        # The road edges are surveyed between blocks after their plans are
        # drawn. Check both the unextended and the final on-street assembly.
        parts = work/'meridian_works'/MANIFEST
        _street_kit(parts, drawing['works'])
        if hashlib.sha256(parts.read_bytes()).hexdigest() != document['works']:
            raise ValueError("Street kit and runtime layout do not match")
    checked = {b['bid']: b for b in records['blocks']}
    hands = Counter(document['walks'][i][0] for i, _ in document.get('counters', ()))
    activity = activity_map(document)
    blocks = []
    plots = {}
    for plan, job in zip(drawing['plans'], drawing['jobs'], strict=True):
        bid = plan['bid']
        if bid != job['bid'] or bid not in checked:
            raise ValueError(bid)
        layers = {k: s.geometry.shape(v) for k, v in plan['layers'].items() if k != 'courts'}
        plots[bid] = layers['plot']
        x0, y0, x1, y1 = layers['plot'].bounds
        b = {k: plan[k] for k in ('bid', 'form', 'areas', 'zone')}
        b['name'] = FORMS[plan['form']].label
        b['box'] = [xy((x1, y0)), xy((x0, y1))]
        b['shapes'] = {k: footprint(v) for k, v in layers.items()}
        b['gates'] = len(plan['gates'])
        b['walks'] = checked[bid]['route_count']
        b['doors'] = [xy(p['point']) for p in checked[bid]['doors'] if p['status'] == 'usable']
        b['counters'] = hands[bid] if 'counters' in document else len(job['counters'])
        b['places'] = activity.get(bid,[])
        b['paths'] = '' if document.get('walkways') else ''.join(path(line) for line in plan['routes'])
        blocks.append(b)
    traffic = read(work/'pedestrian.json')['traffic'] if (work/'pedestrian.json').is_file() else None
    extra = meridian_arcades.load(work, document, drawing['jobs'], traffic, checked)
    site = city_survey()
    if extra:
        for plot, b in outer_lots(work, document, activity, extra, site, blocks):
            if b['bid'] in plots:
                raise ValueError("Duplicate tower parcel")
            plots[b['bid']] = plot
            blocks.append(b)
        for b in blocks:
            fronts = extra.fronts.get(b['bid'])
            if fronts:
                b['doors'].extend(xy(sill) for _, sill, _ in fronts)
                b['counters'] += len(fronts)
                b['shapes']['banks'] = b['shapes'].get('banks', '') + ''.join(path(row) for _, _, row in fronts)
        if set(activity) - plots.keys():
            raise ValueError("Activity without an atlas address")
    report = read(work/'crossings.json')
    quay = next((k for k,r in checked.items() if 'berth seawall' in r.get('labels', ())), None)
    areas, kerbs = map_context(drawing, document, plots, street_work(work,document,report), quay,
                               site=site, extra=extra)
    links = list(street_links(document, report, kerbs, extra))
    photos = []
    gallery = root/slug/'gallery.json'
    if gallery.exists():
        for photo in read(gallery):
            for key in ('image', 'film', 'before'):
                if not photo.get(key):
                    continue
                asset = root/slug/photo[key]
                if not asset.is_file():
                    raise FileNotFoundError(asset)
                photo[key] = asset.relative_to(root).as_posix()
            photos.append(photo)
    numbers = replay_totals(document, records)
    if title == 'The harbor blocks':
        if len(areas) > 1:
            title = 'Meridian districts'
        elif drawing['plans'][0]['zone'] != 'maritime_harbor':
            title = areas[0]['name']
    # The game sweeps every walk owned by the selected lots, including
    # additional lower-street and lookout paths outside the offline audit.
    native_count = numbers['route_count'] + (extra.supplements if extra else 0)
    proof = game_walk(sweep, work/'architecture/meridian_next_quarters_v1.json',
                      len(checked), native_count, arrival, ordinary=set(checked))
    data = dict(title=title, blocks=blocks, links=links, areas=areas, photos=photos, proof=proof,
                life=slug=='meridian-streetlife', **numbers)
    data['visitor'] = visitor_map(document, drawing['plans'], checked, links, extra, traffic)
    if data['visitor'] and traffic:
        data['doorLinks'] = True
        targets = data['visitor'].pop('thresholds')
        landings = data['visitor'].pop('landings', {})
        for b in blocks:
            if b['bid'] in landings:
                b['landings'] = landings[b['bid']]
            for point, target in zip(b['doors'], targets[b['bid']], strict=True):
                point.append(target)
    if extra:
        data['additional'] = dict(lots=len(extra.public), towers=len(extra.towers),
                                  routes=sum(map(len, extra.public.values())),
                                  venues=sum(len(activity.get(bid, ())) for bid in extra.public))
        if extra.destinations:
            data['additional']['extensions'] = Counter(kind for _, kind in extra.destinations.values())
    template = Path(__file__).with_suffix('.html').read_text()
    template = template.replace('/* VISITOR */', Path(__file__).with_name('meridian_routes.js').read_text())
    raw = json.dumps(data, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
    html = template.replace('@@PLAN@@', raw)
    if (root/'meridian-night.html').is_file():
        html = html.replace('<!-- NIGHT -->','<a href="meridian-night.html">Dusk &amp; night ↗</a> &nbsp; ')
    output = root/(slug+'.html')
    output.with_suffix('.tmp').write_text(html)
    output.with_suffix('.tmp').replace(output)
    print(output, len(blocks), Counter(b['form'] for b in blocks), len(links), len(photos))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('work', type=Path)
    cli.add_argument('--root', type=Path, default=ROOT/'Saved/Review')
    cli.add_argument('--slug', default='meridian-harbor')
    cli.add_argument('--title', default='The harbor blocks')
    cli.add_argument('--sweep',type=Path,help='AutoQA captures with the matching complete collision replay')
    cli.add_argument('--arrival',type=Path,help='Matching landing-pad to shop replay')
    args = cli.parse_args()
    build(args.work, args.root, args.slug, args.title, args.sweep, args.arrival)
