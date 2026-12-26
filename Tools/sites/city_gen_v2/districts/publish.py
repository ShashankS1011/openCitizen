"""Publish surveyed streets, surrounding buildings and the two existing landmarks.

Input is the output of districts.assembly. The staged kit and runtime manifest
can be exercised by a private cook before installing them in the working tree.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from pathlib import Path

from .assembly import remove_crossings
from . import crossings, crossings_kerbs, fabric, pedestrian, thresholds, verify_walks, views, walkways
from . import berth, bridge_views, landmark_views, skyport, station_pavement, streetviews
from .workyards import cameras as yard_views
from ..quarters import renewal
from ..quarters.publish import packed, read
from ..urban_blocks import kit, publish


def _street_kit(path, expected):
    """Strip generated crossing extensions and common bearings before a repeat run."""
    data = read(path)
    remove_crossings(data)
    if hashlib.sha256(packed(data)).hexdigest() != expected:
        raise ValueError("The staged kit and district design have changed")
    return data


def _with_curbs(doc, updates):
    """Preserve the prefix order, the two landmarks, and shared station entries."""
    first_shared = sum(len(a['placements']) for a in doc['assemblies'])
    enough = {j['bid']:j['placements'] for j in updates['jobs']}
    for assembly in doc['assemblies']:
        if assembly['block'] in enough:
            # Later fitting stages may append in place. An aliased list
            # would grow before first_shared was measured and consume the
            # permanent station entries immediately following this prefix.
            assembly['placements'] = list(enough[assembly['block']])
    doc['placements'] = [*(p for a in doc['assemblies'] for p in a['placements']),
                         *doc['placements'][first_shared:]]
    doc['parts'] = sorted([*doc['parts'], *updates['parts']], key=lambda p: p['id'])


class District:
    def __init__(self, work, folders=()):
        self.work = work
        source = read(work/'districts.json')
        self.jobs = source['jobs']
        from . import fixture_refits
        if fixture_refits.records(j["bid"] for j in self.jobs):
            from ....unreal import quarter_ground_receipt
            overlay = work / "meridian_quarter_ground"
            quarter_ground_receipt.validate(overlay)
            folders = (*folders, overlay)
        self.folders = (*folders, work/'meridian_works', work/'meridian_paving')
        self.plans = source['plans']
        self.omitted = {int(k): tuple(v) for k, v in source['omitted'].items()}
        self.works = source['works']
        if [t['bid'] for t in self.plans] != [j['bid'] for j in self.jobs]:
            raise ValueError("Walks and buildings disagree about their sites")
        expected = renewal.load().retire(self.omitted).rows if self.omitted else ()
        if sorted(i for job in self.jobs for i in job['removed']) != list(expected):
            raise ValueError("Changed retirement list")
        self.manifest = work/'meridian_works'/kit.MANIFEST
        self.assemblies = _street_kit(self.manifest, self.works)
        self.rows = {r['bid']: r for r in source['rows']}

    def streets(self):
        self.approaches = thresholds.fit(self.jobs, folders=self.folders)
        print("Fitted entrance approaches", len(self.approaches), flush=True)
        _, pairs = fabric.compose(self.rows.values())
        result = crossings.connect(self.jobs, pairs, rows=self.rows, folders=self.folders,
                                   propose_markings=True)
        (self.work/'crossings.json').write_bytes(packed(result))
        if not result['ok']:
            raise ValueError(("Disconnected neighbouring blocks", result['failures'][:5]))
        self.crossings = result['crossings']
        print("Measured street crossings", len(self.crossings), flush=True)
        update = crossings_kerbs.stage(self.work, self.jobs, result, folders=self.folders,
                                       plans=self.plans)
        self.resident_approaches = update['approaches']
        self.jobs = update['jobs']
        from .bridges import bridge_repair
        self.views, self.films, self.notes = views.neighborhoods(self.jobs, self.plans, self.rows)
        self.yard_chapter = 1 + max((n["district"] for n in self.notes),default=0)
        walks, films, notes, self.yard_options = yard_views.chapter(self.jobs, self.plans, self.yard_chapter)
        self.views.extend(walks)
        self.films.extend(films)
        self.notes.extend(notes)
        _with_curbs(self.assemblies, update)
        preview = bridge_repair.preview(self.work, self.assemblies, self.jobs, self.omitted,
                                        self.resident_approaches, films=self.films)
        staged = bridge_repair.stage(self.work, preview, folders=self.folders)
        if staged['unresolved']:
            raise ValueError(("Unresolved skybridge terminals",staged['unresolved'][:5]))
        self.supports = [[key,list(pose)] for key,pose in staged['placements']]
        self.refits = staged['changes']
        self.support_records = staged['records']
        from . import footings
        fitted = footings.stage(self.work, preview, self.jobs, folders=self.folders,
                                 supports=self.supports, refits=self.refits, plans=self.plans)
        self.jobs = fitted['jobs']
        _with_curbs(self.assemblies, fitted)
        print("Fitted tower and portal bases", fitted['summary'], flush=True)
        from . import uppers
        upper = uppers.stage(self.work, preview, self.jobs, folders=self.folders,
                             supports=self.supports, refits=self.refits)
        self.jobs = upper['jobs']
        from .rowhouse import plant
        upper['summary']['roof_slots'] = plant.integrate(self.assemblies, self.jobs)
        _with_curbs(self.assemblies, upper)
        apron = skyport.stage(self.work, self.jobs)
        self.jobs = apron['jobs']
        _with_curbs(self.assemblies, apron)
        from . import station_yards
        stations = station_yards.stage(self.work, self.jobs)
        _with_curbs(self.assemblies, stations)
        from . import causeways
        river = causeways.stage(self.work, preview, self.jobs, folders=self.folders,
                                 supports=self.supports, refits=self.refits)
        self.rivers = river['rivers']
        self.assemblies['parts'].extend(river['parts'])
        from . import podia
        towers = podia.stage(self.work, self.jobs)
        self.towers = towers["buildings"]
        self.jobs = towers["jobs"]
        _with_curbs(self.assemblies, towers)
        if self.towers:
            self.folders = (*self.folders, self.work/"meridian_podia")
            print("Street-level towers", len(self.towers), flush=True)
        self.shared = [*upper['shared'], *river['placements'], *towers["shared"]]
        self.stairs = []
        if self.towers:
            from . import street_edges
            # Survey the completed building rows, including the fitted hall
            # tenants. Only the concourse entries are in the shared tail yet.
            fronts = bridge_repair.preview(self.work, self.assemblies, self.jobs, self.omitted,
                                           self.resident_approaches, films=self.films)
            banks = street_edges.stage(self.work, fronts, self.jobs, self.towers,
                                       folders=self.folders, supports=[*self.supports, *self.shared],
                                       refits=self.refits)
            self.stairs = banks["stairs"]
            self.assemblies["parts"].extend(banks["parts"])
            (self.work/"terraces.json").write_bytes(packed(dict(
                stairs=self.stairs, summary=banks["summary"], placements=banks["placements"])))
            print("Street walls and stairs", banks["summary"], flush=True)
        self.assemblies['placements'].extend(self.shared)
        podia.mark(self.assemblies, self.towers, towers["shared"], jobs=towers["jobs"])
        if self.towers:
            self.assemblies['placements'].extend(banks["placements"])
            self.shared.extend(banks["placements"])
        (self.work/'upper_fits.json').write_bytes(packed(dict(summary=upper['summary'], rows=upper['report'])))
        print("Fitted upper bays and risers", upper['summary'], flush=True)
        self.assemblies['placements'].extend(self.supports)
        self.assemblies['parts'].extend(staged['parts'])
        self.assemblies['parts'].sort(key=lambda p:p['id'])
        raw = packed(self.assemblies)
        (self.work/'bridges.json').write_bytes(packed({k:staged[k] for k in
                                                     ('changes','records','summary','unresolved')}))
        print("Skybridge modules realigned",len(self.refits),"bearing groups",len(self.supports),flush=True)
        self.works = hashlib.sha256(raw).hexdigest()
        self.manifest.write_bytes(raw)
        (self.work/'curbs.json').write_bytes(packed(update['report']))
        print("Raised footway extensions", len(update['parts']), flush=True)
        (self.work/'views.json').write_bytes(packed(self.notes))

    def integrate(self, data):
        if data['works'] != self.works:
            raise ValueError("Geometry changed during the street survey")
        if {p[0] for p in self.views} & {p[0] for p in data['survey']}:
            raise ValueError("Duplicate survey camera")
        data['survey'].extend(self.views)
        data['survey_walks'].extend(self.films)
        data['span_refits'] = self.refits
        from . import fixture_refits
        fixtures = fixture_refits.records(self.rows, folders=self.folders)
        if fixtures:
            from ....unreal import import_meridian_ground
            data['fixture_refits'] = fixtures
            import_meridian_ground.attach(data, self.work/"meridian_quarter_ground")
        if self.towers:
            from ....unreal import import_meridian_podia
            from . import podia
            podia.check_frames(data, self.towers)
            import_meridian_podia.attach(data, self.work/"meridian_podia")
            entrances = podia.connect(data, self.jobs, self.towers, folders=self.folders)
            (self.work/"towers.json").write_bytes(packed(entrances))
            print("Direct tower streets", len(entrances), flush=True)
        berth.connect(data, self.jobs, folders=self.folders)
        station_pavement.connect(data, self.jobs, folders=self.folders)
        from . import station_yards
        station_yards.connect(data, self.jobs, folders=self.folders)
        arrivals = skyport.connect(data, self.jobs, folders=self.folders)
        from . import aisles
        lanes = aisles.connect(data, self.jobs, folders=self.folders)
        from . import gallery
        galleries = gallery.connect(data, self.jobs, folders=self.folders)
        (self.work / "galleries.json").write_bytes(packed(galleries))
        missing = [(r["bid"], r["pair"]) for r in galleries if not r.get("points")]
        if missing:
            raise ValueError(("Missing outdoor stair connection", missing[:5]))
        if galleries:
            print("Two-stair gallery walks", len(galleries),
                  "added", sum("walk" in r for r in galleries), flush=True)
        from . import lookouts
        lookouts.install(self, data, galleries)
        from .verge import seating
        seats = seating.connect(data, self.jobs, self.plans, self.rows, folders=self.folders)
        (self.work / "street_seats.json").write_bytes(packed(seats))
        print("Street bench and tea visits", seats["summary"], flush=True)
        from . import through_streets
        links = ()
        if fixture_refits.on_boulevards(self.folders):
            links = through_streets.connect(data, self.jobs, self.crossings, folders=self.folders)
            from . import through_infill
            links.extend(through_infill.connect(data, self.jobs, self.plans, self.crossings,
                                                folders=self.folders))
        if links:
            report = read(self.work / "crossings.json")
            report["crossings"] = self.crossings
            (self.work / "crossings.json").write_bytes(packed(report))
            print("Additional through streets", len(links), "total", len(self.crossings), flush=True)
        offsets = {}
        data["activity"] = dict(version=1, places=[])
        for job, plan in zip(self.jobs, self.plans, strict=True):
            start = len(data['walks'])
            offsets[job['bid']] = start
            data['walks'].extend(job['walks'])
            for place in job.get('activity',()):
                data["activity"]["places"].append(dict(place,walk=start+place["walk"]))
            data['counters'].extend([start+i, k] for i, k in job['counters'])
            data['architecture'].append(dict(
                block=job['bid'], instances=len(job['placements']), routes=len(job['walks']),
                floors=plan['floors'], entries=len(plan['gates']), destinations=plan['shops'],
                stairs=plan['stairs'], form=plan['form']))
        for entry in arrivals:
            start = offsets[entry['block']]
            entry.update(route=start+entry['walk'], receiving=start+entry['street'])
        (self.work/'skyport.json').write_bytes(packed(arrivals))
        data['architecture'].sort(key=lambda a: a['block'])
        data['street_links'] = [[r['a'], r['start'], r['b'], r['end'], offsets[r['a']]+r['walk']]
                                for r in self.crossings]

        # Check with every existing level-three fixture in place, including
        # fixtures from the surrounding neighbourhood and both landmarks.
        keys = data['block_part_ids']
        local = Counter((k, *v) for job in self.jobs for k, v in job['placements'])
        shared = []
        for i, _, *pose in data['instances']:
            k = keys[i]
            if local[k, *pose]:
                local[k, *pose] -= 1
            else:
                shared.append([k, pose])
        if any(local.values()):
            raise ValueError("Missing assemblies in the staged city")
        retired = set(q[0] for q in data["renewal"]["rows"])
        for job in self.jobs:
            retired.difference_update(job['removed'])
        merged = dict(placements=shared, blocks=self.jobs, removed=sorted(retired),
                      concourse_floors=data['concourse_floors'], span_refits=self.refits,
                      fixture_refits=fixtures)
        def photograph(scene):
            number = 1 + max((n["district"] for n in self.notes),default=0)
            cameras, notes = streetviews.frames(scene, self.jobs, number)
            elevated, skyline = landmark_views.frames(self.jobs, self.plans, number+1)
            joints, spans = bridge_views.frames(scene, self.support_records, self.plans, number+2)
            service, yards = yard_views.frames(scene,self.yard_options,self.yard_chapter)
            hall, arrivals = skyport.frames(scene, self.jobs, number+3)
            from .causeways import inspection
            water, banks, walks = inspection.review(scene, self.rivers, self.plans, number+4)
            (self.work/"causeways.json").write_bytes(packed(walks))
            data["survey"].extend([*service,*cameras,*elevated,*joints,*hall,*water])
            chapters = [*self.notes,*yards,*notes,*skyline,*spans,*arrivals,*banks]
            (self.work/"views.json").write_bytes(packed(chapters))
        result = verify_walks.verify(merged, folders=self.folders, inspect=photograph,
                                     shared_walks=data["walks"])
        (self.work/'routes.json').write_bytes(packed(result))
        summary = {k:v for k,v in result.items() if k not in ('blocks','changed_legacy_sources')}
        print(summary, flush=True)
        if not result['ok'] or result['failed_doors'] or result['unreachable']:
            raise ValueError("Blocked public paths. Inspect routes.json before publishing")
        traffic = walkways.build(data, self.jobs, self.plans, result)
        network = pedestrian.graph(data, traffic)
        grades = walkways.legacy_grades(data, self.plans, folders=self.folders,
                                        approaches=self.resident_approaches)
        if self.stairs:
            from .street_edges import regrade
            old_steps = [r for r in self.stairs if 'address' not in r]
            repairs = regrade.residents(podia.scene(data, self.folders), old_steps)
            existing = {(r["source"], r["name"]) for r in grades["repairs"]}
            if any((r["source"], r["name"]) in existing for r in repairs):
                raise ValueError("Conflicting resident paths on a refaced landing")
            grades["repairs"].extend(repairs)
        network['approaches'] = grades['repairs']
        data['walkways'] = network
        (self.work/'aisles.json').write_bytes(packed(aisles.audit(data, lanes)))
        from .roadside import fittings
        from itertools import chain
        from .legacy_links import landmarks, tower_streets
        forecourts = tower_streets.prepare(self, data)
        nursery = self.work / "meridian_nursery"
        preserved, stairways = landmarks.reserve(self, data)
        lanes = chain(forecourts.lanes(), stairways)
        vaults = fixture_refits.on_boulevards(self.folders)
        if vaults:
            from .lower_city import tenants
            from . import public_lanes
            lanes = chain(lanes, tenants.verges(), public_lanes.reserve())
        streets = fittings.install(self, data, nursery=nursery if nursery.exists() else None,
                                   reserved=lanes)
        print("Street furniture settings", len(streets), flush=True)
        batch = tower_streets.install(self, data, traffic, forecourts)
        from .rowhouse import lookout
        lookout.install(self, data, traffic, forecourts.hosts)
        landmarks.install(self, data, traffic, expected=preserved)
        if vaults:
            tenants.install(self, data, traffic)
            public_lanes.install(self, data, traffic)
        network = data["walkways"]
        (self.work/'pedestrian.json').write_bytes(packed(dict(traffic=traffic, grades=grades)))
        if grades["unresolved"]:
            raise ValueError(("Disconnected street approaches", grades["unresolved"][:5]))
        final_stations = station_yards.recheck(data, self.jobs, offsets, folders=self.folders)
        print("Furnished station access", final_stations, flush=True)
        print("Pedestrian links", len(network['edges'])//2, "street contacts", len(network['portals']),
              "refitted approaches", len(grades['repairs']), "unresolved", grades['unresolved'], flush=True)


def build(work, folders=()):
    district = District(work, folders)
    district.streets()
    return publish.build(work, district)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--folder', type=Path, action='append', default=[],
                        help='Matching legacy source meshes for the street survey')
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    data = build(args.work, args.folder)
    if args.publish:
        publish.install(args.work)
    print("City assembly", len(data['sections']), "sections", len(data['walks']), "routes",
          data['package_count'], "packages")
