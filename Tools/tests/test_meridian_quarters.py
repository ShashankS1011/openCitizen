"""Published city data, kit registration and independent pedestrian clearances."""

from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
from itertools import combinations
import json
from math import dist, hypot, isfinite
from pathlib import Path
import unittest

from ..sites.city_gen_v2.courtcity import lamps
from .source_models import needs_models


ROOT = Path(__file__).resolve().parents[2]
PLACES = ROOT / 'Content/Places'
BASE = PLACES / 'meridian_next_v2.json'
LAYOUT = PLACES / 'meridian_next_quarters_v1.json'
STAMP = ROOT / 'Source/SpaceGame/Private/SpaceQuarterStamp.h'
KIT = ROOT / 'SourceAssets/generated/loc_kit'
PAVING = KIT/'meridian_paving'


def no_models(record: Path, wanted: str) -> str:
    """Why the models of this city cannot be checked here, or nothing. They are built, not kept in the repository."""
    if not record.is_file():
        return f"The city's source models are not here ({record.relative_to(ROOT)}); only who builds the city has them"
    if hashlib.sha256(record.read_bytes()).hexdigest() != wanted:
        return f"The source models here belong to another state of the city ({record.relative_to(ROOT)}); build it again to check them"
    return ""


class PublishedQuarters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(LAYOUT.read_bytes())

    @needs_models("loc_kit/meridian_night_lane")
    def test_layout_pins(self):
        data = self.data
        self.assertEqual(data['schema'], 'meridian_quarters_v1')
        self.assertEqual(data['site'], BASE.stem)
        for path, name in [(BASE,'Parent'),(LAYOUT,'Layout')]:
            self.assertIn(f'{name} = TEXT("{hashlib.sha1(path.read_bytes()).hexdigest()}")', STAMP.read_text())
        stages = [0,*data['cuts']]
        self.assertEqual(len(stages), 4)
        self.assertTrue(all(a < b for a,b in zip(stages,stages[1:])))
        self.assertEqual(stages[-1], len(data['instances']))
        poses = {}
        for level, (start,end) in enumerate(zip(stages,stages[1:])):
            for i,layer,*xyz in data['instances'][start:end]:
                self.assertEqual(layer, 0)
                self.assertTrue(0 <= i < len(data['blocks']))
                self.assertEqual(len(xyz), 4)
                self.assertTrue(all(map(isfinite, xyz)))
                pose = (data['block_part_ids'][i], *xyz)
                self.assertNotIn(pose, poses)
                poses[pose] = level
        categories = Counter(k[0] for k in poses)
        self.assertEqual(set(categories),set(data['block_part_ids']))
        # Streets now run between occupied walls. An old free-standing
        # alley or its companion catwalk would double up the street.
        self.assertNotIn('urb_back_alley_16m', categories)
        self.assertNotIn('mkvm_open_mezzanine_catwalk_6m', categories)
        self.assertEqual(data['sections'], [row['block'] for row in data['architecture']])
        self.assertEqual(len(data['sections']), len(set(data['sections'])))
        self.assertTrue({113, 701} <= set(data['sections']))
        bases = {key: (xyz, tier) for (key, *xyz), tier in poses.items()
                 if key.startswith('ub49_lot') and key.endswith('_base')}
        ordinary = set(data['sections']) - {113, 701}
        self.assertEqual(set(bases), {f'ub49_lot{bid}_base' for bid in ordinary})
        for key, (xyz, tier) in bases.items():
            finish = key.removesuffix('_base') + '_grade'
            self.assertEqual((categories[key], categories[finish]), (1, 1))
            self.assertEqual(tier, 2)  # Installed with the renewed buildings
            self.assertEqual(poses[(finish, *xyz)], tier)
        nl = json.loads((KIT/'meridian_night_lane/inventory.json').read_bytes())
        companions = {k['id']: k.get('companions', []) for k in nl['parts']}
        for (key,*xyz), level in poses.items():
            for companion in companions.get(key, []):
                self.assertEqual(poses[(companion,*xyz)],level)

    def test_works_recipe_installs_every_signed_city_layer(self):
        from ..unreal import import_city_and_field

        program = import_city_and_field.WORKS
        required = {"import_meridian_works", "import_meridian_paving"}
        if self.data.get("tower_refits"):
            required.add("import_meridian_podia")
        if self.data.get("ground_refits"):
            required.add("import_meridian_ground")
        if any("/MeridianTrades/" in k for k in self.data["required"]):
            required.add("import_meridian_trades")
        for item in required | {"import_meridian_nursery", "import_meridian_topiary"}:
            self.assertEqual(program.count(item), 1, item)
            self.assertTrue((ROOT / "Tools/unreal" / (item + ".py")).is_file(), item)
        self.assertLess(program.index("import_meridian_nursery"),
                        program.index("import_meridian_topiary"))
        self.assertLess(program.index("import_meridian_tenants"),
                        program.index("import_meridian_trades"))

    def test_runtime_packages(self):
        data = self.data
        required = set(data['required'])
        self.assertEqual(len(required), data['package_count'])
        paths = set()
        for key, path in zip(data['block_part_ids'],data['blocks'],strict=True):
            self.assertTrue(path.startswith('/Game/Art/Modular/'))
            self.assertTrue(path.endswith(f'/SM_{key}.SM_{key}'))
            package = path.split('.')[0]
            paths.add(package)
            self.assertIn(package,required)
            if key.startswith(('cc41_','sc42_','pc42_','mp42_','mb43_','mr45_')):
                self.assertIn(package+'_c',required)
        if 'ground_refits' in data:
            from ..unreal import import_meridian_ground as ground
            rows = [{"id": k} for k in data["ground_refits"]["parts"]]      # (as the city names them; the models themselves below)
            with self.subTest(what="street models"):
                missing = no_models(ground.SOURCE/ground.receipt.RECEIPT, data["ground_refits"]["receipt"])
                if missing:
                    self.skipTest(missing)
                self.assertCountEqual([row["id"] for row in ground.validate()], data["ground_refits"]["parts"])
            from ..sites.city_gen_v2.publish_quarter_ground import BOULEVARD_TILES, TILES
            pin = data["ground_refits"]["receipt"]
            tiles = TILES if pin == ground.receipt.SHA256 else BOULEVARD_TILES
            expected = {"th01_pier"} | {f"meridian_next_chunk_{n:02d}" for n in tiles}
            self.assertCountEqual([row["id"] for row in rows], expected)
            for row in rows:
                name = f"{ground.FOLDER}/SM_{row['id']}"
                self.assertTrue({name, name+'_c'} <= required)
                paths.add(name)
        if 'tower_refits' in data:
            from ..unreal import import_meridian_podia as podium
            with self.subTest(what="tower bases"):
                missing = no_models(podium.SOURCE/podium.MANIFEST, data["tower_refits"]["receipt"])
                if missing:
                    self.skipTest(missing)
                self.assertEqual({row["id"] for row in podium.validate()}, set(podium.SOURCES))
            for key in podium.SOURCES:
                self.assertIn(key,data['tower_refits']['parts'])
                name = podium.package(key)
                self.assertTrue({name, name+'_c'} <= required)
                paths.add(name)
        self.assertTrue(all(p in paths or (p.endswith('_c') and p[:-2] in paths) for p in required))

    def test_traversal(self):
        counts = Counter()
        routes = defaultdict(set)
        entries = {row['block']: row['entries'] for row in self.data['architecture']}
        approaches = defaultdict(list)
        connections = defaultdict(set)
        bends, galleries = set(), set()
        for block, group,*coords in self.data['walks']:
            self.assertGreaterEqual(block,0)
            self.assertGreaterEqual(len(coords),6)
            self.assertEqual(len(coords)%3,0)
            self.assertTrue(all(map(isfinite,coords)))
            path = [coords[i:i+3] for i in range(0,len(coords),3)]
            for a,b in zip(path,path[1:]):
                self.assertGreater(dist(a,b), .001)
                self.assertLessEqual(abs(a[2]-b[2]), .74*dist(a[:2], b[:2])+.001)
            counts[group]+=1
            routes[block].add(group)
            if group == 15:
                approaches[block].append(tuple(path[-1]))
            if group == 14:
                connections[block].add(frozenset((tuple(path[0]), tuple(path[-1]))))
            # The navigation mesh yields routes of arbitrary length. Check
            # the lateral offset from the direct line between destinations,
            # independent of rotation or the number of turns in a path.
            if group in (10, 14):
                a, b = path[0], path[-1]
                dx, dy = b[0]-a[0], b[1]-a[1]
                span = hypot(dx, dy)
                if span>3.8 and any(abs(dx*(p[1]-a[1])-dy*(p[0]-a[0])) > 3.8*span
                                    for p in path[1:-1]):
                    bends.add(block)
                if max(coords[2::3])-min(coords[2::3]) > 3.7:
                    galleries.add(block)
        self.assertEqual((counts[1], self.data['passages']), (0, 0))
        self.assertTrue(all(counts[i] > 0 for i in (2, 3, 4, 8, 10, 12, 13)))
        for bid in self.data['sections']:
            if bid in (113, 701):
                self.assertIn(10, routes[bid])
                self.assertIn(bid, bends)
                self.assertIn(bid, galleries)
            else:
                # journeys.entries emits all street approaches before
                # retained doors and links. Prove every pair is connected by
                # a real walk from the exact landing, including its height.
                gates = approaches[bid][:entries[bid]]
                self.assertGreater(entries[bid], 0)
                self.assertEqual(len(set(gates)), entries[bid])
                for pair in combinations(gates, 2):
                    self.assertIn(frozenset(pair), connections[bid], f"Missing walk on {bid}")
                if f'ub49_lot{bid}_walk' in self.data['block_part_ids']:
                    self.assertIn(14, routes[bid])
                    self.assertIn(bid, galleries)

    def test_market_stops(self):
        walks=self.data['walks']
        stops=dict(self.data['counters'])
        self.assertEqual(len(stops),len(self.data['counters']))
        self.assertTrue(stops)
        sections = set(self.data['sections'])
        for index, (block, group, *_) in enumerate(walks):
            if block in sections and group == 4:
                self.assertIn(index, stops)
        for index,key in stops.items():
            _,group,*path=walks[index]
            self.assertIn(group,(4,5))
            self.assertIn(key,self.data['block_part_ids'])
            self.assertAlmostEqual(path[-1],path[-4])
            self.assertGreater(dist(path[-6:-3],path[-3:]),.96)

    def test_public_floor(self):
        from ..unreal.import_meridian_paving import validate
        missing = no_models(PAVING/'meridian_paving.json', self.data['paving'])
        if missing:
            self.skipTest(missing)
        parts=validate(PAVING,LAYOUT)
        sectors={item['id'] for item in parts}
        self.assertEqual(sectors,{k for k in self.data['block_part_ids'] if k.startswith('mp45_')})
        # Every reserved block casts its own surface. The older, grouped
        # paving must survive everywhere else and only there.
        wards = {row[0] for row in self.data['wards']}
        paved = {block for p in parts for block in p['blocks']}
        self.assertEqual(paved, wards-set(self.data['sections']))
        self.assertTrue(all(item['triangles']>0 for item in parts))
        totals=json.loads((PAVING/'meridian_paving.json').read_bytes())['sections']
        self.assertTrue(0. < totals['buildings'] < totals['designed'] <= 1.)
        self.assertAlmostEqual(1.-totals['clear']/totals['area'], totals['designed'],places=4)
        self.assertAlmostEqual((totals['structures']+totals['additions'])/totals['area'],
                               totals['buildings'],places=4)
        self.assertGreater(totals['calendar'],2000.)

    def test_survey_lenses(self):
        views = self.data['survey']
        ids = {r[0] for r in views}
        self.assertEqual(len(ids),len(views))
        self.assertTrue(set(range(496,500)) | set(range(504,540)) <= ids)
        for row in views:
            self.assertEqual(len(row),16)
            self.assertTrue(all(map(isfinite,row)))
            self.assertTrue(55 <= row[14] <= 100)
            if row[15] >= 0:
                self.assertTrue(1.54 <= row[4]-row[15] <= 1.8)
            for t in (-.04,0.,.5,1.,1.04):
                a = [row[j]+row[j+6]*t for j in range(2,5)]
                b = [row[j]+row[j+6]*t for j in range(5,8)]
                self.assertGreater(dist(a,b),.8)

    def test_photometry(self):
        data = self.data
        slots = set()
        for v in data['luminaires']:
            self.assertEqual(len(v),18)
            self.assertTrue(all(map(isfinite,v)))
            self.assertIn(v[1],range(1,5))
            self.assertTrue(0 <= v[0] < len(data['blocks']))
            self.assertAlmostEqual(hypot(*v[5:8]),1.,delta=.00001)
            self.assertAlmostEqual(hypot(*v[8:11]),1.,delta=.00001)
            self.assertAlmostEqual(sum(a*b for a,b in zip(v[5:8],v[8:11])),0.,delta=.00001)
            self.assertTrue(min(v[11:15])>0)
            self.assertLessEqual(max(v[15:18]),1.)
            self.assertGreaterEqual(min(v[15:18]),0.)
            address = (v[0], *v[2:5])
            self.assertNotIn(address,slots)
            slots.add(address)

    @needs_models("loc_kit/meridian_courtcity")
    def test_physical_court_lamp_positions(self):
        lamps_by_key = lamps.table(KIT / 'meridian_courtcity')
        self.assertTrue(lamps_by_key)
        self.assertTrue(all(len(bundle)>=2 for bundle in lamps_by_key.values()))
