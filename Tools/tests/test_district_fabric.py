"""Scale the same block rules across irregular parcels and public approaches."""
from __future__ import annotations

from types import SimpleNamespace as Row
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2 import pergola
from Tools.sites.city_gen_v2.districts import (
    courtyard, formation, grounds, measure, precincts, promenade, rainwater,
)
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis, union


class StreetSearch(unittest.TestCase):
    def setUp(self):
        self.rows = {k: dict(bid=k, adjacent=[]) for k in (113, 701, 410, 411, 412, 413, 414, 415)}
        # Use one-sided entries, duplicate and self-references, and a short
        # meeting of corners that does not form a street frontage.
        for a, b, overlap in [(701,410,41.), (411,410,20.), (411,410,22.),
                              (411,411,50.), (410,412,19.99), (411,113,81.),
                              (412,413,43.), (701,414,30.), (414,415,29.)]:
            self.rows[a]['adjacent'].append([b, 11., overlap])
        forms = {k:dict(form='edge' if k == 414 else 'row') for k in self.rows}
        compose = patch.object(precincts.fabric, 'compose', return_value=(forms, []))
        compose.start()
        self.addCleanup(compose.stop)

    def test_rings_respect_edges_and_heritage(self):
        self.assertEqual(precincts.select(self.rows, [], [(701, 1)]), (410,))
        self.assertEqual(precincts.select(self.rows, [], [(701, 4)]), (410, 411))
        self.assertEqual(precincts.select(self.rows, [413], [(410, 0)]), (410, 413))
        for args in [([113], []), ([414], []), ([], [(701, 0)]),
                     ([], [(999, 2)]), ([], [(410, -1)])]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                precincts.select(self.rows, *args)

    def test_components_are_deterministic_and_ignore_unselected_bridges(self):
        for chosen in ([410,411,413,415], [415,411,410,413]):
            self.assertEqual(precincts.components(self.rows, chosen),
                             [(410, 411), (413,), (415,)])


class Pavement(unittest.TestCase):
    def test_approach_crests_before_a_bridgeable_grate(self):
        axis = Axis(3.125, -8.05, 21.)
        raised = axis.box(-2., -3., 4., 3.)
        grate = axis.box(.9515, .878, 3., 2.5)
        d = Row(site=Row(ground=raised.difference(grate), raised=raised))
        ramp = formation.Approach(axis, 1.58, 2.31, .052, 'door', .195)
        with patch.object(formation, 'slopes', return_value=[ramp]):
            floor = formation.Formation(d)
        # The diagonal aisle crosses the grate at the edge of the splay.
        point = axis.xy(1.4434, .9814)
        self.assertTrue(floor.plane.covers(s.Point(point)))
        self.assertEqual(floor.height(*point), formation.LIFT)
        self.assertAlmostEqual(floor.height(*axis.xy(0., .33)), ramp.low)
        self.assertGreater(floor.height(*axis.xy(.6, .33)), ramp.low)
        self.assertLess(floor.height(*axis.xy(.6, .33)), formation.LIFT)
        # A grate right at the threshold would need a different solution.
        self.assertIs(formation.crest(ramp, axis.box(.22, .4, 2., 2.)), ramp)

    def test_shifted_clear_aisle_is_used_through_door(self):
        door = Row(x=0., y=0., u=1., v=0., building=420,
                   route=[(0., 1.28, 0.), (3., 1.28, .01)])
        site = Row(main=s.box(.25, -5., 4., 5.), doors=[door])
        ((label, line),) = promenade.door_paths(site)
        self.assertEqual(label, 'door420')
        self.assertEqual(line[0], (-.82, 1.28))
        self.assertGreater(line[-1][0], .25)
        self.assertTrue(all(y == 1.28 for x, y in line))

    def test_oblique_pavement_keeps_thin_strip_at_low_level(self):
        a = Axis(3.125, -8.05, 21.)
        patch_area = a.box(-.07, -.9, -.069, .9)
        d = Row(site=Row(ground=patch_area))
        ramp = formation.Approach(a, 1.6, 2.4, .052, 'gate', .23)
        with patch.object(formation, 'slopes', return_value=[ramp]):
            floor = formation.Formation(d)
        self.assertGreater(floor.surface.area, 0.)
        self.assertLess(floor.surface.area, .002)
        self.assertTrue(floor.plane.is_empty)
        self.assertAlmostEqual(floor.height(*floor.surface.centroid.coords[0]), .052)

    def test_rounded_drain_at_tight_corner(self):
        # Minimal perimeter from lot 375. Rounding the arcs on a 1 mm grid
        # used to leave a self-intersecting hole at the two closest points.
        polygon = s.Polygon([(20.294,40.632), (20.282,40.63), (19.192,40.314),
                             (19.92,38.561), (20.305,40.482), (23.247,39.892),
                             (16.771,37.02), (16.71,43.945)])
        base = s.set_precision(s.MultiPolygon([polygon]), .001, mode='pointwise')
        margin = grounds.offset(base, .077)
        self.assertTrue(margin.is_valid)
        self.assertEqual(s.get_precision(margin), .001)
        self.assertTrue(margin.covers(base))
        self.assertTrue(s.box(0, 0, 60, 60).difference(margin).is_valid)

    def test_rain_gardens_preserve_walk_door_and_standing_space(self):
        plot = s.box(0, 0, 24, 21)
        street = s.box(11, 0, 13, 21)
        ramp = s.box(8, 1, 16, 2.5)
        aisle = s.box(0, 10, 24, 12)
        headroom = s.box(0, 0, 4, 21)
        door = s.box(8, 16, 10, 19)
        table = s.box(13., 4., 16., 6.7)
        seat = Axis(6., 7., 0.)
        clear = s.Polygon()
        g = Row(estate=plot, work=street, fronts=door, clear=aisle, high=headroom,
                block=Row(street=Row(low=ramp)), street_wall=s.box(-1., 0., 0., 21.),
                d=Row(parcel=Row(keep=clear), address=seat))
        shelter = pergola.plan([(18., 13.), (18., 19.5)], width=3.5)
        out = Row(ground=g, network=street, seats=[('ub49_verge_seat', seat, 0)],
                  shelters=[shelter], shade=shelter.reserve, bays=table,
                  planters=clear, yards=[], works=clear, town=Row(seed_at=lambda *_: .1),
                  t=Row(keep_clear=aisle, space=lambda _: plot, climate=Row(industry=.15)))
        edges = list(rainwater.fit(out))
        self.assertTrue(any(m.garden for m in edges))
        self.assertTrue(any(not m.garden for m in edges))
        keep = union((street, ramp, aisle, door, table, seat.box(-3., -1.83, 3., 1.7)))
        for margin in edges:
            self.assertTrue(plot.covers(margin.base))
            self.assertFalse(margin.base.intersects(keep))
            self.assertGreater(margin.base.distance(shelter.walk), .95)
            if margin.garden:
                self.assertTrue(margin.base.disjoint(headroom))
        self.assertAlmostEqual(union(m.base for m in edges).area,
                               sum(m.base.area for m in edges), places=3)

        # Reserve a working apron on a viable garden site. Neither the
        # planted version nor the drainage grille may cover that apron.
        out.works = next(m.base for m in edges if m.garden)
        out.yards = [Row(base=out.works)]
        revised = list(rainwater.fit(out))
        self.assertTrue(revised)
        for margin in revised:
            self.assertTrue(margin.base.disjoint(out.works))

    def test_overlapping_uses_count_once_and_exclude_roofs(self):
        blank = s.Polygon()
        site = Row(plot=s.box(0, 0, 10, 10))
        old = s.box(0, 0, 5, 5)
        out = Row(network=s.box(0, -1, 8, 2), planters=blank, spaces=blank,
                  loops=blank, shade=s.box(1, 0, 5, 1), collectors=blank,
                  banks=[], machines=[], margins=[], equipment=[])
        g = Row(d=Row(site=site, parcel=Row(keep=old, base=old)),
                block=Row(outside=out), street_wall=s.box(5, 0, 6, 5), high=site.plot)
        with patch.object(measure, 'terraces', return_value=s.box(1, 1, 3, 2)):
            a = measure.area_shapes(g)
        self.assertEqual(a['occupied'].area, 34.)
        self.assertEqual(a['street'].area, 16.)
        # A bare service finish cannot claim the entire yard or bury a path.
        out.banks = [Row(role='service', base=s.box(7, 0, 10, 10)),
                     Row(role='green', base=s.box(0, 0, 2, 1)),
                     Row(role='pool', base=s.box(6, 6, 8, 7))]
        out.machines = [Row(base=s.box(8, 3, 10, 5))]
        with patch.object(measure, 'terraces', return_value=blank):
            a = measure.area_shapes(g)
        self.assertEqual(a['water'].area, 2.)
        self.assertEqual(a['gardens'].area, 2.)
        self.assertEqual(a['service'].area, 4.)
        self.assertEqual(a['occupied'].area, 40.)


class DeckFit(unittest.TestCase):
    def test_all_visible_and_solid_shapes_fit_declared_envelopes(self):
        for key, (build, w, d, h) in courtyard.MODELS.items():
            mesh = kit.studio()
            build(mesh)
            triangles = mesh.mesh.triangles()
            for kind in ('visible', 'solid'):
                with self.subTest(key=key, kind=kind):
                    v = np.concatenate([t for (i, collision), t in triangles.items()
                                        if (i >= 0 if kind == 'visible' else collision)]).reshape((-1,3))
                    self.assertTrue(np.all(np.isfinite(v)))
                    self.assertTrue(np.all(v.min(0) >= [-w, -d, -.03]))
                    self.assertTrue(np.all(v.max(0) <= [w, d, h]))

    def test_deck_cannot_fit_under_passage_or_in_water_twice(self):
        axis = Axis(0., 0., 13.)
        floor = axis.box(-10., -5., 10., 5.)
        pool = Row(anchor=(0., 0.), frame=axis, label='p', role='pool', base=floor,
                   depth=5., level=.14, seed=11)
        out = Row(ground=Row(high=floor), banks=[pool],
                  t=Row(space=lambda _: floor, climate=Row(wealth=1.)),
                  town=Row(seed_at=lambda *_: .2))
        self.assertFalse(list(courtyard.install(out)))
        out.ground.high = s.Polygon()
        out.banks.append(Row(**{**vars(pool), 'label':'q'}))
        self.assertEqual([k for k, *_ in courtyard.install(out)], ['ub49_quay_vanes'])
