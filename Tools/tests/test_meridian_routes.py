"""The offline atlas follows the same published node numbers as SpaceQuarterWalks."""
from __future__ import annotations

import json
import math
from pathlib import Path
import shutil
import subprocess
import unittest

from Tools.qa import meridian_routes as routes


def fixture():
    # A legacy entry precedes the two signed jobs. Node 9 shares the XY of
    # counter 7 at a different height and cannot be reached from the pad.
    walks = [
        [9, 8, 10, 0, 2, 10, 0, 3],
        [10, 15, 0, 0, 0, 1, 0, 0],
        [10, 18, -3, 0, 2, -2, 0, 2],
        [10, 18, -2, 0, 2, 0, 0, 0],
        [10, 18, 0, 0, 0, 0, 3, 4, 4, 3, 4],
        [10, 14, 1, 0, 0, 1, 3, 4],
        [10, 14, 1, 0, 0, 2, 0, 0],
        [11, 15, 4, 3, 4, 5, 3, 4],
        [11, 15, 2, 0, .00001, 2, 0, 7],
    ]
    graph = dict(version=1, points=[[1, 0, 1], [2, 0, 1], [4, 1, 2], [5, 1], [6, 1],
                                    [7, 1], [8, 0, 1]],
                 edges=[0, 1, 0, 3, 0, 4, 1, 6, 1, 7, 2, 3, 4, 5, 5, 8, 9, 10],
                 doors=[7], market=[], upper=[6], portals=[0, 5, 9])
    layout = dict(walks=walks, walkways=graph, street_links=[[10, 0, 11, 0, 4]],
                  activity=dict(places=[dict(block=10, walk=6, kind='counter')]))
    reports = {
        10: dict(ok=True, labels=['entrance 0', 'berth deck', 'berth seawall', 'crossing 10/0 to 11/0',
                                  'stair0 up', 'wing0 nl41_broth booth'], usable_walks=list(range(6))),
        11: dict(ok=True, labels=['entrance 0', 'entrance 1'], usable_walks=[0, 1]),
    }
    return layout, [dict(bid=10), dict(bid=11)], reports, [dict(a=10, b=11, centres=[[1, 0], [3, -2]])]


class TestMeridianAtlas(unittest.TestCase):
    def test_signed_destinations_and_berth(self):
        data = routes.visitor_map(*fixture())
        self.assertEqual(data['quay'], 10)
        self.assertEqual(data['stops'][0], [3, 0, 'Crown Quay', 'pad'])
        self.assertIn([7, 10, 'Broth counter', 'counter', 0], data['stops'])
        self.assertEqual(data['stairs'], [(1, 6)])
        self.assertEqual(data['crossings'], [[0, 4, 10, 11, 2]])
        self.assertIsNone(routes.visitor_map({}, [], {}, []))

    def test_landing_starts_at_the_real_ramp_foot(self):
        layout, blocks, reports, links = fixture()
        reports[11]["labels"][1] = "apron Skyport East"
        data = routes.visitor_map(layout, blocks, reports, links)
        self.assertIn([9, 11, "Skyport East", "ramp"], data["stops"])
        self.assertEqual(data["stops"][0], [3, 0, "Crown Quay", "pad"])
        layout["walkways"]["edges"] = layout["walkways"]["edges"][:-2]
        with self.assertRaisesRegex(ValueError, "Unsigned step"):
            routes.visitor_map(layout, blocks, reports, links)

    def test_exact_kerb_intersection_and_no_loss_of_topology(self):
        layout, blocks, reports, links = fixture()
        road = layout["walks"][4]
        road[5] = .0000028
        frame = routes.visitor_map(layout, blocks, reports, links)
        self.assertEqual(frame["crossings"], [[0, 4, 10, 11, 2]])
        road[5:8] = [2.000001, 0., 0.]
        with self.assertRaisesRegex(ValueError, "precision"):
            routes.visitor_map(layout, blocks, reports, links)

    def test_fail_closed_on_bad_source(self):
        for message, change in (
            ('berth', lambda d, b, r, l: r[10]['labels'].__setitem__(1, 'removed deck')),
            ('Unsigned walk', lambda d, b, r, l: r[11]['usable_walks'].pop()),
            ('Unsigned step', lambda d, b, r, l: d['walkways']['edges'].__delitem__(slice(4, 6))),
            ('precision', lambda d, b, r, l: d['walks'][8].__setitem__(4, .000001)),
            ('pedestrian edge', lambda d, b, r, l: d['walkways']['edges'].extend([0, 11])),
            ('Mismatched', lambda d, b, r, l: l[0].update(a=11)),
        ):
            with self.subTest(message=message):
                args = fixture()
                change(*args)
                with self.assertRaisesRegex(ValueError, message):
                    routes.visitor_map(*args)

    @unittest.skipUnless(shutil.which('node'), 'Node is required for the offline browser solver')
    def test_actual_browser_solver_and_reverse(self):
        script = Path(routes.__file__).with_suffix('.js').read_text()
        code = """
const g=walkGraph(JSON.parse(require('fs').readFileSync(0,'utf8')))
g.start(3)
const forward=g.route(8),upper=g.route(6),same=g.route(3),unreachable=g.route(9)
g.start(8)
const reverse=g.route(3)
console.log(JSON.stringify({forward,upper,same,unreachable,reverse,xyz:g.xyz}))
"""
        proc = subprocess.run(['node', '-e', script+code], input=json.dumps(routes.visitor_map(*fixture())),
                              check=True, text=True, capture_output=True, timeout=10)
        result = json.loads(proc.stdout)
        self.assertEqual(result['xyz'][9], [0, -2, .00001])
        self.assertEqual(result['xyz'][7], [0, -2, 0])
        self.assertIsNone(result['unreachable'])
        self.assertEqual(result['same']['metres'], 0)
        self.assertEqual(result['upper']['flights'], [3])
        a, b = result['forward'], result['reverse']
        self.assertEqual(a['nodes'], [3, 0, 4, 5, 8])
        self.assertEqual(a['nodes'], b['nodes'][::-1])
        self.assertEqual(a['up'], b['down'])
        self.assertEqual(a['down'], b['up'])
        self.assertEqual(a['links'], [[10, 11]])
        self.assertEqual(b['links'], [[11, 10]])
        self.assertEqual(b['crossings'], 2)
        self.assertAlmostEqual(a['metres'], math.sqrt(8)+5+4+1)
        self.assertAlmostEqual(a['metres'], b['metres'])


if __name__ == '__main__':
    unittest.main()
