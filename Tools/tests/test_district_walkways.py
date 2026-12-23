"""The resident graph is a subset of the exact walks accepted by the survey."""
from __future__ import annotations

from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import pedestrian, walkways
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, quad, scene


def fixture():
    jobs, plans, reports = [], [], []
    # Prefix is a landmark walk. All later indices must stay absolute.
    data = dict(walks=[[113, 10, 0, 0, 0, -4, 0, 0]], street_links=[])

    def block(bid, sidewalk, start):
        job = dict(bid=bid, walks=[], labels=[])
        jobs.append(job)
        plans.append(dict(bid=bid, z=0., gates=[start]))

        def add(group, label, *points):
            row = [bid, group, *(n for p in points for n in p)]
            job['walks'].append(row)
            job['labels'].append(label)
            data['walks'].append(row)
            return len(data['walks'])-1

        add(15, 'entrance 2', sidewalk, start)
        return add

    a = block(3, (0, 0, -.2), (1, 0, 0))
    a(15, 'avenue gate2 square', (1, 0, 0), (1, 4, 0), (11, 4, 0))
    a(15, 'existing door6', (8, 8, 0), (8, 5, 0))
    a(15, 'sill door6 street1', (8, 5, 0), (8, 4, 0))
    a(15, 'existing door2', (3, 7, 0), (3, 6, 0))
    a(15, 'sill door2 street1', (3, 6, 0), (3, 4, 0))
    a(14, 'wing1 shop booth', (1, 0, 0), (2, 0, 0), (2, 2, 0))
    a(4, 'shop at counter', (2, 1, 0), (2, 2.36, 0))
    a(14, 'wing1 upper', (1, 0, 0), (1, 1, 4.1))
    a(16, 'upper gallery', (1, 1, 4.1), (6, 1, 4.1))
    a(17, 'seat', (9, 4, 0), (9, 5, 0))
    link = a(18, 'crossing', (1, 0, 0), (0, 0, -.2), (0, -2, -.2),
             (-9, -2, -.2), (-9, 0, -.2), (-10, 0, 0))
    data['street_links'].append([3, 2, 7, 2, link])
    block(7, (-9, 0, -.2), (-10, 0, 0))
    for job in jobs:
        reports.append(dict(bid=job['bid'], ok=True, labels=job['labels'],
                            usable_walks=list(range(len(job['walks']))), doors=[]))
    reports[0]['doors'] = [
        dict(address='block[3].placement[5]', point=[2, 1, 0], status='usable', clear_walks=[6, 7]),
        dict(address='block[3].placement[7]', point=[1, 1, 4.1], status='usable', clear_walks=[8, 9])]
    return data, jobs, plans, dict(ok=True, base=True, blocks=reports)


class Network(unittest.TestCase):
    def test_gallery_uses_a_real_stair_and_retains_separate_ground_access(self):
        args = fixture()
        index = walkways.build(*args)
        self.assertEqual(index['galleries'],[9])
        self.assertEqual(index['upper'],[[9,1]])
        graph = pedestrian.graph(args[0],index)
        self.assertEqual(len(graph['upper']),1)
        self.assertFalse(set(graph['doors']) & set(graph['upper']))
        # A landing vertically above the street does not provide an edge.
        args[1][0]['walks'][8][4] = 2.
        with self.assertRaisesRegex(ValueError,'disconnected'):
            pedestrian.graph(args[0],walkways.build(*args))

    def test_upper_through_shop_has_two_distinct_sills(self):
        job = dict(labels=['upper tea corner'],
                   walks=[[1,16,0.,0.,5., 1.,0.,5., 2.,1.,5., 2.,2.,5.]])
        door = dict(clear_walks=[0], status='usable', address='tea',point=(.8,0.,5.))
        self.assertEqual(walkways.upstairs(door,job,set()),(0,1))
        door['point']=(2.,1.2,5.)
        self.assertEqual(walkways.upstairs(door,job,set()),(0,2))
        door['point']=(2.,1.2,0.)
        with self.assertRaisesRegex(ValueError,'upper door'):
            walkways.upstairs(door,job,set())

    def test_ground_booth_cannot_depend_on_an_upstairs_shortcut(self):
        from scipy.sparse import csr_matrix
        from scipy.sparse.csgraph import dijkstra

        from Tools.sites.city_gen_v2.districts.journeys import StreetWays
        from Tools.sites.city_gen_v2.urban_blocks.circulation import Landing

        # Going upstairs (0-3-4-2) costs 3. The level walk (0-1-2) costs
        # 20, but is the only one available to the outdoor walking graph.
        def make(open_floor):
            ways = object.__new__(StreetWays)
            ways.seed = [0]
            ways.point = np.array([(i,0.) for i in range(5)])
            edges = [(0,3,1.),(3,4,1.),(2,4,1.)]
            if open_floor:
                edges.extend([(0,1,10.),(1,2,10.)])
            a,b,w = zip(*edges)
            ways.graph = csr_matrix((w,(a,b)),shape=(5,5))
            ways.flight = dict.fromkeys([(0,3),(3,0),(2,4),(4,2)])
            ways.indoor = {}
            ways.dist,ways.prev,ways.source = dijkstra(
                ways.graph,directed=False,indices=ways.seed,return_predecessors=True,min_only=True)
            ways.index = {id(booth):2,id(other):2}
            ways.three_d = lambda path:[(i,0.,5.2 if i>=3 else 0.) for i in path]
            return ways

        booth = Landing(0,(2.,0.),(0,0),'wing1 apothecary booth')
        other = Landing(0,(2.,0.),(0,0),'stair survey')
        ways = make(True)
        self.assertEqual([x for x,_,_ in ways.route(booth)],[0,1,2])
        self.assertEqual([x for x,_,_ in ways.route(other)],[0,3,4,2])
        with self.assertRaisesRegex(ValueError,'no ground route'):
            make(False).route(booth)

    def test_sill_on_an_approach_gets_the_same_floor_knot_before_grade(self):
        from Tools.sites.city_gen_v2.districts.formation import Approach, Axis, Formation
        from Tools.sites.city_gen_v2.districts.journeys import _graded_routes
        from Tools.sites.city_gen_v2.districts.promenade import Lane

        # The last incline sample is just shy of the flat floor. The next
        # through-lane corner is 35 m away, well beyond this pair of sills.
        surface = object.__new__(Formation)
        surface.outline = s.box(-2.,-5.,40.,5.)
        ramp = Approach(Axis(0.,0.,0.),1.451,2.22,.05,'gate',.1)
        surface.low = s.union_all(list(ramp.panels()))
        surface.ramps = [(ramp,surface.low)]
        avenue = Lane('gate','square',((0.,0.),(37.,0.)),4.,'avenue')
        left = Lane('shop','street1',((16.,3.),(16.,0.)),2.,'sill')
        right = Lane('shop2','street2',((8.,-3.),(8.,0.)),2.,'sill')
        links = [avenue,left,right]
        paths = {i:list(surface.lift(lane.route())) for i,lane in enumerate(links)}
        with self.assertRaisesRegex(ValueError,'Unconnected pedestrian'):
            walkways._junctions(paths,set(paths),paths[0][0])
        lifted = [list(surface.lift(steps)) for _,steps in _graded_routes(links)]
        self.assertIn(lifted[1][-1],lifted[0])
        self.assertIn(lifted[2][-1],lifted[0])
        self.assertEqual(walkways._junctions(dict(enumerate(lifted)),set(paths),lifted[0][0]),[])
        # A miss in the local plan cannot become a junction by rounding.
        miss = Lane('shop','street1',((16.,3.),(16.,.0005)),2.,'sill')
        _,steps = next(_graded_routes([avenue,miss]))
        self.assertEqual(steps,avenue.route())

    def test_indices_turns_and_all_ground_doors(self):
        args = fixture()
        before = deepcopy(args)
        net = walkways.build(*args)
        self.assertEqual(args, before)
        self.assertEqual(net['paths'], [1, 2, 3, 4, 5, 6, 7, 12, 13])
        self.assertEqual(net['gates'], [1, 13])
        self.assertEqual(net['doors'], [7])
        self.assertEqual(net['retained'], [3, 5])
        self.assertEqual(net['splits'], [[2, 1, 6], [2, 1, 4]])
        self.assertEqual(json.dumps(net), json.dumps(walkways.build(*deepcopy(args))))
        paths = {i: walkways._points(args[0]['walks'][i]) for i in net['paths']}
        for i, j, spur in reversed(net['splits']):
            paths[i].insert(j+1, paths[spur][-1])
        self.assertEqual(paths[2], [(1,0,0), (1,4,0), (3,4,0), (8,4,0), (11,4,0)])
        self.assertEqual(len(paths[12]), 6)
        self.assertEqual(walkways._flood(paths, (-10,0,0)), {p for pts in paths.values() for p in pts})

    def test_no_junction_to_a_parallel_path_or_different_height(self):
        for point in ((8, 4.02, 0), (8, 4, .013), (11.1, 4, 0)):
            args = fixture()
            args[0]['walks'][4][-3:] = point
            with self.subTest(point=point), self.assertRaisesRegex(ValueError, 'Unconnected'):
                walkways.build(*args)

    def test_crossing_needs_both_signed_approaches(self):
        for i in (2, 5, -6, -3):
            args = fixture()
            args[0]['walks'][12][i] += .1
            with self.subTest(index=i), self.assertRaisesRegex(ValueError, 'misses'):
                walkways.build(*args)
        args = fixture()
        args[0]['street_links'].clear()
        with self.assertRaisesRegex(ValueError, 'Unsigned'):
            walkways.build(*args)

    def test_unsurveyed_stale_or_hand_only_data_never_ships(self):
        for key in ('ok', 'base'):
            args = fixture()
            args[-1][key] = False
            with self.assertRaisesRegex(ValueError, 'whole-city'):
                walkways.build(*args)
        args = fixture()
        args[-1]['blocks'][0]['doors'][0]['clear_walks'] = [7]
        with self.assertRaisesRegex(ValueError, 'ground door'):
            walkways.build(*args)
        args = fixture()
        args[0]['walks'][2] = args[0]['walks'][2][:-3]
        with self.assertRaisesRegex(ValueError, 'changed'):
            walkways.build(*args)


class Grades(unittest.TestCase):
    def test_legacy_proposals_are_checked_and_never_change_original_tape(self):
        raw = [[-1, 0, 0], [0, .5, 0], [1, 0, 0]]
        tape = dict(walk_paths=[
            dict(name='low', points=raw, closed=True),
            dict(name='passage', points=raw[::2], closed=False),
            dict(name='already_correct', points=[[x,y,.192] for x,y,z in raw], closed=False),
            dict(name='outside', points=[[12,6,0],[13,6,0]], closed=False)])
        before = deepcopy(tape)
        data = dict(block_part_ids=[], instances=[], renewal=dict(rows=[]), concourse_floors=[])
        plans = [dict(bid=3, layers=dict(plot=s.geometry.mapping(s.box(-2,-2,2,2))))]
        deck = scene(floor(-2, 2, .192, .192))
        deck.who = lambda _: 'quarter[3]/ub49_lot3_base at (0,0,.192)'
        with patch.object(walkways.survey, 'LAYERS', ()), patch.object(walkways.survey, 'load', return_value=tape), \
                patch.object(walkways, 'District') as district:
            district.return_value.scene.return_value = deck
            district.return_value.assets.changed.return_value = ()
            result = walkways.legacy_grades(data, plans)
            self.assertEqual(tape, before)
            self.assertEqual(result['unresolved'], [])
            repair, passage = result['repairs']
            self.assertFalse(passage['closed'])
            self.assertEqual(passage['original'], raw[::2])
            self.assertEqual(len(passage['original']), 2)
            self.assertTrue(repair['closed'])
            self.assertEqual(repair['name'], 'low')
            self.assertEqual(repair['original'], raw)
            np.testing.assert_allclose(np.array(repair['points'])[:, :2], np.array(raw)[:, :2])
            self.assertTrue(all(.19 <= p[2] < .21 for p in repair['points']))

            # A real support gap remains unpatched. Never add a speculative
            # detour through the neighborhood to make an old gate pass.
            gap = scene(floor(-2, -.08, .192, .192) + floor(.08, 2, .192, .192))
            gap.who = deck.who
            district.return_value.scene.return_value = gap
            retry = walkways.legacy_grades(data, plans)
            self.assertEqual(retry['repairs'], [])
            self.assertEqual([name for _, name in retry['unresolved']], ['low', 'passage'])
            self.assertEqual(tape, before)

    def test_real_support_and_headroom_are_required(self):
        points = np.array([[-1., 0., 0.], [1., 0., 0.]])
        gap = scene(floor(-2, -.08, .192, .192) + floor(.08, 2, .192, .192))
        self.assertIsNone(walkways._drape(gap, points, False))
        wall = quad((0,-2,.192), (0,2,.192), (0,2,3.), (0,-2,3.))
        blocked = scene(floor(-2, 2, .192, .192) + wall)
        self.assertIsNone(walkways._drape(blocked, points, False))


if __name__ == '__main__':
    unittest.main()
