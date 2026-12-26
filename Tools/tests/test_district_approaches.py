"""Physical landing checks on small independent collision meshes."""
from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import approaches, walkways
from Tools.sites.city_gen_v2.districts.crossings_repairs import _Trial
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, quad, scene


def flight():
    stair = dict(terrace=[0., 0., 0.], pavement=[2.442, 0., -.941], width_m=2.25, block_id=13)
    plot = s.box(-4., -4., .42, 4.)
    curb = dict(p0=[1.82, 2.191, -.04], p1=[-6., 2.191, -.04], width_m=4.31)
    return stair, plot, curb


def site(faces):
    model = scene(faces)
    model.who = lambda _: 'block[13]/ub49_lot13_base at (0,0,0)'
    return SimpleNamespace(scene=lambda _: model, assets=SimpleNamespace(changed=lambda: ()))


def steps():
    return (floor(-3.,.42,.192,.192) + floor(.42,.61,.022,.022) +
            floor(.61,2.442,-.203,-.836) + floor(2.442,3.,-.941,-.941))


class Stair(unittest.TestCase):
    def test_lip_and_toe_use_the_true_lot_boundary(self):
        stair, plot, _ = flight()
        surface, bends = approaches.plate(stair, plot, [])
        self.assertFalse(bends)
        np.testing.assert_allclose(surface[[0,3],0], .42)
        np.testing.assert_allclose(surface[[0,3],2], .192)
        np.testing.assert_allclose(surface[[1,2],0], 2.442+.032)
        self.assertLess(s.Polygon(surface).bounds[3], stair['width_m']*.5)
        # Refuse a short uncovered drop, an uphill toe and a split lot.
        self.assertIsNone(approaches.plate(stair, s.box(-1.,-2.,2.,2.), []))
        self.assertIsNone(approaches.plate(dict(stair,pavement=[2.,0.,.3]), plot, []))
        self.assertIsNone(approaches.plate(stair, plot.union(s.box(1.,-2.,1.2,2.)), []))

    def test_only_failed_old_walks_receive_a_plate(self):
        stair, plot, _ = flight()
        world = dict(chunks=[dict(terrace_access=[stair],alleys=[])])
        plans = [dict(bid=13, layers=dict(plot=s.geometry.mapping(plot)))]
        road = SimpleNamespace(reserve=lambda _:s.box(15.,15.,20.,20.))
        raw = [stair['terrace'], stair['pavement']]
        tape = dict(walk_paths=[dict(name='door',points=raw,closed=False),
                                dict(name='return',points=raw[::-1],closed=False)])
        original = deepcopy((tape,world))
        base = site(steps())
        with patch.object(approaches.survey,'LAYERS',()), patch.object(approaches.survey,'load',return_value=tape):
            def propose(district, traffic=road):
                return approaches.propose(district,world,plans,traffic,{})
            plates,mapping = propose(base)
            self.assertEqual(len(mapping),1)
            (surface,_), = plates[13]
            # Replaying with the landing installed needs no second plate.
            self.assertFalse(propose(_Trial(base,surface))[0])
            self.assertFalse(propose(base,SimpleNamespace(reserve=lambda _:plot.buffer(2.)))[0])
            self.assertEqual((tape,world),original)

    def test_short_parallel_wall_ends_before_the_midpoint(self):
        stair, plot, curb = flight()
        stair['pavement'] = [3.912, 0., -1.736]
        curb.update(p0=[1.82, 2.482, -.04], p1=[-53.02, 2.482, -.04], width_m=4.21)
        original = deepcopy((stair, curb))
        surface, bends = approaches.plate(stair, plot, [curb])
        self.assertEqual((stair, curb), original)
        self.assertAlmostEqual(surface[:,1].max(), .363)
        self.assertLess(.42, bends[0][0])
        self.assertLess(bends[0][0], bends[1][0])
        self.assertAlmostEqual(bends[1][0], 1.82)
        self.assertLess(bends[1][0], stair["pavement"][0]*.5)
        pair = tuple(stair['terrace']), tuple(stair['pavement'])
        tape = np.array([*pair, pair[0]])
        bent, used = walkways._stair_points(tape, {pair:bends})
        self.assertEqual(used, {pair})
        np.testing.assert_allclose(bent, bent[::-1])
        np.testing.assert_allclose(bent[::3], tape)
        self.assertIsNone(approaches.plate(stair, plot, [dict(curb, p0=[.75, 2.482, -.04])]))
        self.assertIsNone(approaches.plate(stair, plot, [dict(curb, p0=[3.843, 2.482, -.04])]))

    def test_long_curb_compares_only_the_segment_beside_the_stair(self):
        stair, plot, curb = flight()
        # Same 0.012 m drift over 104.4 m as the passage on 969.
        curb["p1"] = [-102.58, 2.179, -.04]
        surface, bends = approaches.plate(stair, plot, [curb])
        self.assertEqual(len(bends), 2)
        self.assertLess(surface[:, 1].max(), .0221)
        self.assertGreater(surface[:, 1].max(), .021)
        reverse = dict(curb, p0=curb["p1"], p1=curb["p0"])
        flipped, inward = approaches.plate(stair, plot, [reverse])
        np.testing.assert_allclose(surface, flipped)
        np.testing.assert_allclose(bends, inward)
        # A genuinely oblique neighbour still cannot request a parallel bend.
        curb["p1"][1] = 1.67
        self.assertFalse(approaches.plate(stair, plot, [curb])[1])

    def test_parallel_curb_is_untouched_and_both_directions_clear(self):
        stair, plot, curb = flight()
        original = deepcopy((stair,curb))
        surface, bends = approaches.plate(stair,plot,[curb])
        self.assertEqual((stair,curb),original)
        wall = quad((-2.,.036,-.43),(1.82,.036,-.43),(1.82,.036,.1),(-2.,.036,.1))
        base = site(steps()+wall)
        district = _Trial(base,surface)
        pair = tuple(stair['terrace']),tuple(stair['pavement'])
        route = np.array([*pair,pair[0]])
        self.assertLess(surface[:,1].max(),.036)
        self.assertIsNone(walkways._drape(district.scene([]),route,True))
        revised, used = walkways._stair_points(route,{pair:bends})
        self.assertEqual(used,{pair})
        np.testing.assert_array_equal(revised[::3],route)
        np.testing.assert_array_equal(revised,revised[::-1])
        self.assertLess(abs(revised[:,1]).max(),.55)
        self.assertIsNotNone(walkways._drape(district.scene([]),revised,True))
        # There is no safe centre strip if the curb covers the stair axis.
        broad = dict(curb,width_m=5.)
        self.assertIsNone(approaches.plate(stair,plot,[broad]))

    def test_staged_bends_must_match_and_pass_final_collision(self):
        stair, plot, curb = flight()
        surface, bends = approaches.plate(stair, plot, [curb])
        opposite = dict(curb,p0=[1.82,-2.191,-.04],p1=[-6.,-2.191,-.04])
        mirrored, reverse = approaches.plate(stair, plot, [opposite])
        np.testing.assert_allclose(mirrored, surface[::-1]*[1.,-1.,1.])
        np.testing.assert_allclose(reverse, np.asarray(bends)*[1.,-1.,1.])
        raw = [stair['terrace'], stair['pavement']]
        tape = dict(walk_paths=[dict(name='passage',points=raw,closed=False)])
        data = dict(block_part_ids=[], instances=[], renewal=dict(rows=[]), concourse_floors=[])
        plans = [dict(bid=13, layers=dict(plot=s.geometry.mapping(plot)))]
        pair = tuple(raw[0]),tuple(raw[1])
        base = site(steps())
        trial = _Trial(base,surface)
        trial.assets = base.assets
        with patch.object(walkways.survey,'LAYERS',()), patch.object(walkways.survey,'load',return_value=tape), \
                patch.object(walkways,'District',return_value=trial) as district:
            result = walkways.legacy_grades(data,plans,approaches={pair:bends})
            repair, = result['repairs']
            self.assertFalse(repair['closed'])
            self.assertEqual(repair['original'],raw)
            self.assertLess(min(p[1] for p in repair['points']),-.3)
            with self.assertRaisesRegex(ValueError,'Missing original walk'):
                walkways.legacy_grades(data,plans,approaches={(pair[0],(2.,0.,0.)):bends})
            district.return_value = base
            with self.assertRaisesRegex(ValueError,'fails resident replay'):
                walkways.legacy_grades(data,plans,approaches={pair:bends})


if __name__ == '__main__':
    unittest.main()
