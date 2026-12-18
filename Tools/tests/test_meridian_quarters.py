"""Published city data, kit registration and independent pedestrian clearances."""

from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
from math import dist, hypot, isfinite
from pathlib import Path
import unittest

from ..sites.city_gen_v2.courtcity import lamps


ROOT = Path(__file__).resolve().parents[2]
PLACES = ROOT / 'Content/Places'
BASE = PLACES / 'meridian_next_v2.json'
LAYOUT = PLACES / 'meridian_next_quarters_v1.json'
STAMP = ROOT / 'Source/SpaceGame/Private/SpaceQuarterStamp.h'
KIT = ROOT / 'SourceAssets/generated/loc_kit'


class PublishedQuarters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(LAYOUT.read_bytes())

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
        self.assertEqual(categories['urb_back_alley_16m'], categories['mkvm_open_mezzanine_catwalk_6m'])
        self.assertGreater(categories['urb_back_alley_16m'], 0)
        nl = json.loads((KIT/'meridian_night_lane/inventory.json').read_bytes())
        companions = {k['id']: k.get('companions', []) for k in nl['parts']}
        for (key,*xyz), level in poses.items():
            for companion in companions.get(key, []):
                self.assertEqual(poses[(companion,*xyz)],level)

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
        self.assertTrue(all(p in paths or (p.endswith('_c') and p[:-2] in paths) for p in required))

    def test_traversal(self):
        counts = Counter()
        doglegs = galleries = 0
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
            if group == 1 and len(path)>2:
                # Width of the pedestrian lane is 3.8 m. Its centreline
                # shift should break the direct view from one end to the other.
                a,b,c,d = path
                self.assertGreater(dist(b,c),3.8)
                self.assertAlmostEqual(sum((a[j]-b[j])*(b[j]-c[j]) for j in (0,1)),0.,delta=.007)
                self.assertAlmostEqual(sum((d[j]-c[j])*(b[j]-c[j]) for j in (0,1)),0.,delta=.007)
                doglegs+=1
            if group == 6 and max(p[2] for p in path) > 3.7+min(p[2] for p in path):
                galleries+=1
        self.assertGreater(doglegs,0)
        self.assertGreater(galleries,0)
        self.assertEqual(counts[1],self.data['passages'])
        self.assertTrue(all(counts[i] > 0 for i in range(1,7)))

    def test_market_stops(self):
        walks=self.data['walks']
        stops=dict(self.data['counters'])
        self.assertEqual(len(stops),len(self.data['counters']))
        self.assertTrue(stops)
        for index,key in stops.items():
            _,group,*path=walks[index]
            self.assertIn(group,(4,5))
            self.assertIn(key,self.data['block_part_ids'])
            self.assertAlmostEqual(path[-1],path[-4])
            self.assertGreater(dist(path[-6:-3],path[-3:]),.96)

    def test_public_floor(self):
        from ..unreal.import_meridian_paving import validate
        parts=validate()
        sectors={item['id'] for item in parts}
        self.assertEqual(sectors,{k for k in self.data['block_part_ids'] if k.startswith('mp45_')})
        self.assertTrue(all(item['triangles']>0 for item in parts))
        totals=json.loads((KIT/'meridian_paving/meridian_paving.json').read_bytes())['sections']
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

    def test_physical_court_lamp_positions(self):
        lamps_by_key = lamps.table(KIT / 'meridian_courtcity')
        self.assertTrue(lamps_by_key)
        self.assertTrue(all(len(bundle)>=2 for bundle in lamps_by_key.values()))
