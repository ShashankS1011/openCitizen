"""Resident routes across old stairs must stay supported between probes."""

from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import resident_grade, walkways
from Tools.sites.city_gen_v2.districts.crossings_grade import floor_gaps
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import measure
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, quad, scene


def flight():
    faces = floor(-2., .42, .192, .192)
    for i in range(1, 8):
        start = max(.42, i*.4)
        z = (i+.5)*1.5/9+.026
        faces += floor(start, (i+1)*.4, z, z)
    model = scene(faces + floor(3.2, 4., 1.5, 1.5))
    model.who = lambda i: 'block[13]/ub49_lot13_base at (0,0,0)' if i < 2 else 'ground[0]/tile'
    return model


class ResidentGrade(unittest.TestCase):
    def test_return_over_recessed_landing_keeps_both_ends_and_continuous_contact(self):
        # The exposed part of the old tread is narrower than a probe interval.
        def landing(centre):
            return scene(floor(-2., .42, .192, .192) + centre +
                         floor(.432, 2.66, .192, -.82) + floor(2.66, 4., -.82, -.82))

        model = landing(floor(.42, .432, .047, .047))
        for closed in (False, True):
            line = [[0., 0., 0.], [2.59, 0., -1.025]]
            points = np.array(line + (line[:1] if closed else []))
            before = walkways._drape(model, points, closed)
            self.assertEqual(len(list(floor_gaps(model, before))), 1 + int(closed))
            path = walkways.landing_grade(model, points, closed)
            np.testing.assert_array_equal(path[[0, -1]], before[[0, -1]])
            self.assertFalse(list(floor_gaps(model, path)))
            self.assertFalse(measure(model, [Walk(0, 15, path, None)])['failures'])
            self.assertIsNone(walkways.landing_grade(landing([]), points, closed))

    def test_uphill_stair_and_return_keep_the_registered_turns(self):
        model = flight()
        raw = [[-1., -.5, 0.], [0., 0., 0.], [3.6, 0., 1.5], [0., 0., 0.]]
        tape = dict(walk_paths=[dict(name='entry', points=raw[1:3], closed=False),
                                dict(name='roundtrip', points=raw, closed=True)])
        before = deepcopy(tape)
        self.assertIsNone(walkways._drape(model, np.array(raw[1:3]), False))
        district = SimpleNamespace(scene=lambda _:model, assets=SimpleNamespace(changed=lambda:()))
        data = dict(block_part_ids=[], instances=[], renewal=dict(rows=[]), concourse_floors=[])
        plans = [dict(bid=13, layers=dict(plot=s.geometry.mapping(s.box(-2., -2., 2., 2.))))]
        with patch.object(walkways, 'District', return_value=district), \
                patch.object(walkways.survey, 'LAYERS', ()), \
                patch.object(walkways.survey, 'load', return_value=tape):
            restored = walkways.legacy_grades(data, plans)
        self.assertEqual(tape, before)
        self.assertFalse(restored['unresolved'])
        self.assertEqual(len(restored['repairs']), 2)
        for source, fit in zip(tape['walk_paths'], restored['repairs']):
            self.assertEqual(source['points'], fit['original'])
            self.assertEqual(source['closed'], fit['closed'])
            path = np.array(fit['points'] + fit['points'][:int(fit['closed'])])
            start = 0
            for anchor in source['points'] + source['points'][:int(source['closed'])]:
                index = next(i for i in range(start, len(path)) if list(path[i,:2]) == anchor[:2])
                self.assertEqual(path[index,2], max(.192, anchor[2]))
                start = index+1
            self.assertEqual(start, len(path))
            self.assertFalse(list(floor_gaps(model, path)))
            self.assertFalse(measure(model, [Walk(0, 15, path, None)])['failures'])

    def test_arcade_wall_follows_the_same_deck_between_registered_knots(self):
        terrace = floor(-3., 10., .192, .192)
        wall = quad((1., -.03, 0.), (7., -.03, 0.), (7., -.03, 3.), (1., -.03, 3.))
        model = scene(terrace + wall)
        model.who = lambda i: 'quarter[7]/ub49_lot13_base at (0,0,0)' if i < 2 else 'old wall'
        raw = [[-1., 0., 0.], [0., 0., 0.], [8., 0., 0.]]
        tape = dict(walk_paths=[dict(name='gate', points=raw, closed=False),
                                dict(name='return', points=raw + [raw[1]], closed=True)])
        before = deepcopy(tape)
        district = SimpleNamespace(scene=lambda _: model, assets=SimpleNamespace(changed=lambda: ()))
        data = dict(block_part_ids=[], instances=[], renewal=dict(rows=[]), concourse_floors=[])
        plans = [dict(bid=13, layers=dict(plot=s.geometry.mapping(s.box(-3., -2., 10., 2.))))]
        with patch.object(walkways, 'District', return_value=district), \
                patch.object(walkways.survey, 'LAYERS', ()), \
                patch.object(walkways.survey, 'load', return_value=tape):
            restored = walkways.legacy_grades(data, plans)
        self.assertEqual(tape, before)
        self.assertFalse(restored['unresolved'])
        gate, circuit = restored['repairs']
        self.assertEqual(gate['original'], raw)
        self.assertEqual(circuit['original'], raw + [raw[1]])
        path = np.array(gate['points'])
        np.testing.assert_array_equal(path[[0, 1, -1], :2], np.array(raw)[:, :2])
        np.testing.assert_array_equal(path[:, 2], .192)
        self.assertGreater(path[2:4, 1].min(), .4)
        self.assertEqual(circuit['points'], gate['points'] + gate['points'][-2:0:-1])
        self.assertFalse(list(floor_gaps(model, path)))
        self.assertFalse(measure(model, [Walk(0, 15, path, None)])['failures'])

    def test_wall_return_reloads_changed_corridor_and_requires_both_feet_on_the_deck(self):
        points = np.array([[0., 0., 0.], [8., 0., 0.]])
        terrace = floor(-2., 10., .192, .192)
        wall = quad((1., -.03, 0.), (7., -.03, 0.), (7., -.03, 3.), (1., -.03, 3.))
        original = scene(terrace + wall)
        # Outside the initial 45 cm query, inside the shifted capsule.
        post = quad((4., .72, 0.), (4.1, .72, 0.), (4.1, .72, 3.), (4., .72, 3.))
        # Enough deck along the new centreline, but lost under one foot.
        ledge = np.asarray(terrace)
        ledge[:, :, 1] = np.minimum(ledge[:, :, 1], .60)
        for blocked in (scene(terrace + wall + post), scene(ledge.tolist() + wall)):
            district = SimpleNamespace(scene=lambda _: blocked)
            self.assertIsNone(resident_grade.around_wall(district, original, points))

    def test_resident_lip_requires_support_between_gameplay_stations(self):
        raw = [[-1., 0., 0.], [1., 0., 0.]]
        tape = dict(walk_paths=[dict(name='arcade', points=raw, closed=False)])
        model = scene(floor(-2., 0.) + floor(0., 2., .192, .192))
        model.who = lambda i: 'quarter[7]/ub49_lot13_base at (0,0,0)' if i >= 2 else 'original'
        # A coarse chord can pass replay but lose the lower slab
        # briefly just before the leading edge of the raised terrace.
        rough = np.array([[-.04, 0., .139], [.04, 0., .1918]])
        self.assertFalse(measure(model, [Walk(0, 15, rough, None)])['failures'])
        self.assertTrue(list(floor_gaps(model, rough)))
        district = SimpleNamespace(scene=lambda _: model, assets=SimpleNamespace(changed=lambda: ()))
        data = dict(block_part_ids=[], instances=[], renewal=dict(rows=[]), concourse_floors=[])
        plans = [dict(bid=13, layers=dict(plot=s.geometry.mapping(s.box(-2., -2., 2., 2.))))]
        with patch.object(walkways, 'District', return_value=district), \
                patch.object(walkways.survey, 'LAYERS', ()), \
                patch.object(walkways.survey, 'load', return_value=tape):
            result = walkways.legacy_grades(data, plans)
        self.assertFalse(result['unresolved'])
        fitted, = result['repairs']
        self.assertEqual(fitted['original'], raw)
        path = np.array(fitted['points'])
        np.testing.assert_array_equal(path[[0, -1], :2], np.array(raw)[:, :2])
        self.assertFalse(list(floor_gaps(model, path)))
        self.assertFalse(measure(model, [Walk(0, 15, path, None)])['failures'])

    def test_rejects_missing_support_low_ceiling_and_wall(self):
        points = np.array([[0., 0., 0.], [1.2, 0., 0.]])
        # A gap between the 12 mm fitting stations is still a real gap.
        gap = scene(floor(-1., .603) + floor(.607, 2.))
        wall = quad((.5,-1.,0.), (.5,1.,0.), (.5,1.,2.), (.5,-1.,2.))
        for model in (gap, scene(floor(-1., 2.) + wall),
                      scene(floor(-1., 2.) + floor(-1., 2., 1.5, 1.5))):
            self.assertIsNone(resident_grade.refit(model, points, False))


if __name__ == '__main__':
    unittest.main()
