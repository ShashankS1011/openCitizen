"""Generate and pin the Meridian block layer. Run from the project root.

    python3 -B -m Tools.sites.city_gen_v2.quarters.publish --work Intermediate/Quarters
    python3 -B -m Tools.sites.city_gen_v2.quarters.publish --work Intermediate/Quarters --publish

Use the second command on a complete design. Neither rewrites the source city
or the registered addresses. The editor and running game do not need Shapely.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import random

import shapely as s

from . import (anchors, beacons, canopies, courts, lanes, network, passages, perimeter, sheltered,
               squares, street_rooms, surveys)
from ..courtcity import lamps as court_lamps
from .plan import Block, parade
from . import pocket_gardens, existing, wards
from .reserve import Site
from .survey import ASSETS, PLACES, SOURCE, source

MASTER = Path(__file__).with_name('survey_v37.json')
KIT = ASSETS/'loc_kit'
LAYOUT = PLACES/'meridian_next_quarters_v1.json'
STAMP = SOURCE/'SpaceQuarterStamp.h'


def read(file):
    return json.loads(file.read_bytes())


def packed(data):
    return (json.dumps(data, allow_nan=False, separators=(',', ':'))+'\n').encode()


def signed(data):
    return hashlib.sha1(data).hexdigest()


def header(parent, layout):
    return f'''#pragma once

// Written by quarters.publish.
namespace SpaceQuarterStamp
{{
	static constexpr const TCHAR* Parent = TEXT("{signed(parent)}");
	static constexpr const TCHAR* Layout = TEXT("{signed(layout)}");
}}
'''


def templates(roots, name, relative):
    """Use a temporary library for art reviews without changing the checkout."""
    for root in roots:
        if (root/name/relative).is_file():
            return read(root/name/relative)
    raise FileNotFoundError(name+'/'+relative)


def span_lights(item):
    # Panels follow the visible undersides, including the two dropped cable lamps.
    # Emitters on the longer passages alternate between working light and warm light.
    warm, blue = [1., .54, .284], [.21, .68, 1.]
    panels = {
        'mp42_loom': [(-0., y, 3.965, .95, .065, 965, blue) for y in (-1.3, 1.3)],
        'mp42_tray': [(0., y, 4.184, .88, .098, 1190, warm) for y in (-1.08, 1.08)],
        'mp42_walk': [(0., y, 4.998, 1.21, .067, 1200, warm) for y in (-1.293, 1.293)],
        'mp42_cord': [(.57-.82*t, 2.26*t, 4.52+1.6*t*t-dz-.316,
                       .26, .24, 1210, warm) for t, dz in ((-.5,.41),(.3,.32))],
        'mp42_sail': [(0, y, 4.67, .303, .303, 1150, warm) for y in (-.9614, .9614)],
        'mp42_vault': [(0., y, 4.55, 2.238, .073, 1760, warm) for y in (-2.19, 2.19)],
        'mp42_shade': [(0., y, 4.034, 1.803, .047, 1070, warm) for y in (-1.54, 1.54)],
    }
    for x, y, z, w, h, lm, colour in panels.get(item, []):
        yield dict(priority=3, point=[x,y,z], aim=[0,0,-1], axis=[1,0,0],
                   width_m=w, height_m=h, reach_m=z+1.45, lumens=lm, colour=colour)


class Library:
    def __init__(self, city, roots=(KIT,), stairs=False):
        self.paths = dict(zip(city['block_part_ids'], city['blocks'], strict=True))
        self.paired = set()
        self.lights = {}
        self.arts = {}
        self.paths[passages.BACK] = (f'/Game/Art/Modular/urban_street_kit/SM_{passages.BACK}'
                                     +f'.SM_{passages.BACK}')

        def stock(folder, filename, paired=None):
            doc = templates(roots, folder, filename)
            for p in doc['parts']:
                k = p['id']
                path = f"{doc['folder']}/SM_{k}.SM_{k}"
                if k in self.paths or (p.get('path') and path != p['path']):
                    raise ValueError('Conflicting identity '+k)
                self.arts[k] = p
                self.paths[k] = path
                if paired or (paired is None and p.get('collision_triangles',0)):
                    self.paired.add(k)
                self.lights[k] = p.get('lights', []) or list(span_lights(k))
            return doc

        self.stock = stock
        self.court = courts.organize(stock('meridian_courtcity', 'court_city.json', True))
        panels = court_lamps.table(None)
        if set(panels) != set(self.arts):
            raise ValueError('Court panels and structural library must be regenerated together')
        self.lights.update(panels)
        night = stock('meridian_night_lane', 'meridian_night_lane_manifest.json')
        book = templates(roots,'meridian_night_lane','inventory.json')
        self.nl = lanes.stock(book)
        self.letters = book['legends']
        for p in night['parts']:
            if p['id'] in self.nl:
                scene = self.nl[p['id']]
                # The inventory records lot envelopes. The actual model
                # can be recessed by a few millimetres at the party walls.
                if scene['family'] != p['family']:
                    raise ValueError(('Changed use', p['id']))
                for key, sign in (('bounds_min', -1), ('bounds_max', 1)):
                    if any((a-b)*sign > .0001 for a,b in zip(p[key],scene[key],strict=True)):
                        raise ValueError((p['id'],key,scene[key],p[key]))
        self.gardens = stock('meridian_conservatory','meridian_conservatory.json',True)['parts']
        self.street = stock('meridian_rain_court','rain_court.json',True)['parts']
        for p in templates(roots,'meridian_civic','meridian_civic.json')['parts']:
            key=p['id']
            if key.startswith('cp36_plant_'):
                self.paths[key]=f'/Game/Art/Modular/MeridianCivic/SM_{key}.SM_{key}'
                self.arts[key]=p
        gallery=templates(roots,'meridian_galleries','meridian_galleries.json')
        for p in gallery['parts']:
            key=p['id']
            if key.removeprefix('mg39_v_') in pocket_gardens.LEAVES:
                self.paths[key]=f"{gallery['folder']}/SM_{key}.SM_{key}"
                self.arts[key]=p
        self.paired.add('meridian_next_linden')
        stock('meridian_beacons','meridian_beacons.json',True)
        self.halls=[]
        self.frontage=[]
        if any((r/'meridian_exchange44/exchange44.json').is_file() for r in roots):
            cross=stock('meridian_exchange44','exchange44.json')
            self.halls=[q for q in cross['parts'] if not q.get('glass')]
        if any((r/'meridian_frontage/meridian_frontage.json').is_file() for r in roots):
            self.frontage=stock('meridian_frontage','meridian_frontage.json',True)['parts']
        self.stairs = stairs
        if stairs:
            stock('meridian_stair_court','stair_court.json',True)
        stock('meridian_passages','passages.json',True)

    def lookup(self, key):
        path = self.paths[key]
        if not path.startswith('/Game/Art/Modular/') or not path.endswith('.SM_'+key):
            raise ValueError('Unexpected mesh '+path)
        return path

    def panels(self, indices):
        for key, i in indices.items():
            for v in self.lights.get(key, []):
                row = [i, v['priority'], *v['point'], *v['aim'], *v['axis'],
                       v['width_m'], v['height_m'], v['lumens'], v['reach_m'], *v['colour']]
                if len(row)!=18 or not all(map(math.isfinite, row)):
                    raise ValueError((key, row))
                yield [round(t, 6) for t in row]


class City:
    def __init__(self, catalogue, roots=(KIT,), stairs=False, *, legacy_passages=False):
        self.legacy_passages=legacy_passages
        self.site = Site(catalogue)
        self.lib = Library(self.site.city, roots, stairs)
        self.spines = lanes.corridors(self.site)
        self.anchors = anchors.stock(self.site, catalogue)
        self.gates = network.links(self.site.world)
        self.views = parade()
        self.plots = []
        self.extra = []
        self.counts = Counter()
        self.layers = [[], [], []]
        self.cameras = []
        self.at_grade=existing.AtGrade(self.site,catalogue)
        self.wards=wards.describe(self.site)

    def subdivision(self, i):
        site, lib = self.site, self.lib
        b = Block(site, i, site.reserve(i), self.views)
        access = network.Access(site, i, self.gates[b.id])
        planted=[]
        if self.at_grade.beds.query(b.plot).size:
            surface=access.surface.intersection(b.plot)
            for park in pocket_gardens.designs(site,i,self.at_grade,surface):
                planted.extend(pocket_gardens.flowers(site,i,park,lib))
                self.counts['pocket_gardens']+=1
            self.counts['flowers']+=len(planted)
        if not access.entries:
            return b, access, planted
        lane_space=sheltered.institution(b,access,lib.halls,site.reserve(i,clear=.65))
        # The historical passage and bazaar stamps supply their own side
        # walls. Keep them solely for comparison captures of the old plan.
        if self.legacy_passages:
            passages.arrange(b,lane_space,access,stairs=lib.stairs)
        anchors.arrange(b, self.anchors)
        lanes.arrange(b, self.spines[b.id], lib.nl)
        courts.arrange(b, lib.court)
        num = len(b.parcels)
        b.parcels = network.repair(b, access, lib.court)
        self.counts['rejected'] += num-len(b.parcels)
        b.prepare()
        lines = {p.index:p for p in b.sections}
        roofs = canopies.build_up(b, lines, lib.nl)
        bridges = canopies.cross(b, access, lines, lib.nl, roofs)
        upper = [q.footprint(lib.nl) for q in roofs+bridges]
        covered=[q for q in lib.halls if q['id']=='ex44_ferment' and b.id in sheltered.FERMENT]
        if self.legacy_passages:
            sheltered.arrange(b,access,covered,upper)
        squares.furnish(b, access, lib.gardens, upper)
        self.counts['infill'] += len(perimeter.close_edges(b,access,roofs+bridges,lib))
        beacons.install(b,lib)
        tests = access.test(b.parcels)
        if not all(network.acceptable(t,p) for p,t in zip(b.parcels, tests, strict=True)):
            raise ValueError('Disconnected market on block '+str(b.id))
        # The side pockets are never treated as independent lots. Composite
        # footprints in the plan are subdivided only after route validation.
        extra = [*roofs, *bridges]
        if self.legacy_passages:
            extra.extend(passages.dressing(b,lib.court,lib.nl))
            extra.extend(sheltered.counters(b,lib.nl))
        rooms=street_rooms.place(b,access,extra,lib)
        self.counts.update(q.key for q in rooms if q.kind in ('seat','shelter','pavilion'))
        extra.extend(rooms)
        extra.extend(planted)
        return b, access, extra

    def gather(self, b, fixtures):
        self.plots.extend(b.parcels)
        self.extra.extend(fixtures)
        if not b.parcels and not fixtures:
            return
        self.counts['blocks'] += 1
        if b.zone == 'east_foundry' and any(p.kind == 'passage' for p in b.parcels):
            self.counts['foundry_blocks'] += 1
        self.counts['routes'] += sum(p.through for p in b.parcels)
        self.counts.update(p.kind for p in b.parcels)
        self.counts.update(p.key for p in b.parcels if p.key.startswith(('mb43_','ex44_','fr46_')))
        self.counts['crossings'] += sum(q.kind in ('bridge','gantry','duct') for q in fixtures)
        self.counts['markets'] += len({p.address for p in b.parcels if p.kind=='booth'})
        tags = random.Random(748871 + b.id*433)
        last = {}
        for q in [*b.parcels, *fixtures]:
            if q.kind == 'passage':
                self.counts[q.key] += 1
                continue
            # If partial levels are requested, keep each group self-contained.
            # Aperture glass and the collision-bearing carrier are inseparable.
            level = (0 if q.kind in ('anchor', 'court', 'garden', 'hall', 'front') else
                     1 if q.kind in ('booth', 'workshop', 'service', 'trench','wing','climb') else 2)
            row = [q.block, q.key, *[round(float(v), 4) for v in q.origin()]]
            self.layers[level].append(row)
            if q.kind=='hall':
                for companion in self.lib.arts[q.key].get('companions',[]):
                    self.layers[level].append([b.id,companion,*row[2:]])
            if q.kind in ('booth','workshop','service'):
                for companion in self.lib.nl[q.key]['companions']:
                    self.layers[level].append([b.id, companion, *row[2:]])
                if q.key not in self.lib.letters or tags.random() < (.19 if q.kind!='service' else .64):
                    continue
                options = [r['id'] for r in self.lib.letters[q.key] if r['id'] != last.get(q.key)]
                if options:
                    last[q.key] = tags.choice(options)
                    self.layers[2].append([b.id, last[q.key], *row[2:]])

    def document(self):
        indices = {}
        rows, cuts = [], []
        for tier in self.layers:
            for bid, key, *pose in tier:
                ix = indices.setdefault(key,len(indices))
                # Slot 0 remains the native-material batching key. Wear and
                # light profiles resolve from the actual terrace, per instance.
                rows.append([ix, 0, *pose])
            cuts.append(len(rows))
        if not rows or len(set(map(tuple, rows))) != len(rows):
            raise ValueError('Empty or doubled-up placement')
        blocks = [self.lib.lookup(k) for k in indices]
        required = {path.split('.')[0] for path in blocks}
        required.update(self.lib.lookup(k).split('.')[0]+'_c' for k in indices if k in self.lib.paired)
        c = self.counts
        return dict(schema='meridian_quarters_v1', site='meridian_next_v2',
                    blocks=blocks, block_part_ids=list(indices), cuts=cuts,
                    plots=len(self.plots), markets=c['markets'], passages=c['passage'],
                    crossings=c['crossings'], required=sorted(required), package_count=len(required),
                    luminaires=list(self.lib.panels(indices)), instances=rows)


def generate(args):
    city = City(read(MASTER), [*args.library,KIT], args.stairs,
                legacy_passages=getattr(args,'legacy_passages',False))
    reserved=sorted(set(getattr(args,'section',())))
    if reserved and (args.publish or args.block or not set(reserved)<=city.site.by_id.keys()):
        raise ValueError('Reserve complete building sections only on the staging layout')
    for bid in args.block or city.site.by_id:
        if bid in reserved:continue
        b, access, extra = city.subdivision(city.site.by_id[bid])
        city.gather(b, extra)
    report = city.document()
    if not args.block:
        from . import terrain, terrain_audit
        report['sections']=reserved
        report['wards'] = wards.document(city.site,city.wards)
        report['survey'] = surveys.views(city)
        report['walks'] = surveys.walk_catalog(city)
        report['counters'] = city.counters
        terrain_audit.preflight(report, terrain.hosts(city.site.hosts))
    payload = packed(report)
    certificate = header(source().read_bytes(),payload)
    args.work.mkdir(exist_ok=True, parents=True)
    for title, collection in (('plots',city.plots),('fixtures',city.extra)):
        (args.work/(title+'.json')).write_bytes(packed([asdict(p) for p in collection]))
    (args.work/LAYOUT.name).write_bytes(payload)
    (args.work/STAMP.name).write_text(certificate)
    (args.work/'counts.json').write_text(json.dumps(city.counts, indent=2)+'\n')
    if args.publish:
        if args.block or args.library:
            raise ValueError('A deployment must use a complete local library and all blocks')
        LAYOUT.write_bytes(payload)
        STAMP.write_text(certificate)
    print(city.counts)
    print(len(payload), 'bytes,',sum(len(layer) for layer in city.layers),
          'instances,',signed(payload),flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work',required=True,type=Path)
    ap.add_argument('--publish',action='store_true')
    ap.add_argument('--legacy-passages',action='store_true',help='Reproduce the retired component layout')
    ap.add_argument('--section',type=int,action='append',default=[],help='Reserve a complete block for the multi-floor builder')
    ap.add_argument('--library',type=Path,action='append',default=[])
    ap.add_argument('--block',type=int,action='append',default=[])
    ap.add_argument('--stairs',action=argparse.BooleanOptionalAction,default=True)
    generate(ap.parse_args())


if __name__=='__main__':
    main()
