"""Ordinary streets keep their destinations when furniture pinches a passage."""
from __future__ import annotations

from types import SimpleNamespace
import unittest

import shapely as s

from Tools.sites.city_gen_v2.districts import census, formation, journeys, pavements
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis, Let, Project


def passage(half_width=.4):
    """Two rooms connected by an alley. The seed floor is already eroded."""
    lane = s.box(-5., -half_width, 5., half_width)
    main = s.union_all([lane, s.box(-10., -5., -4., 5.), s.box(4., -5., 10., 5.)])
    gate = SimpleNamespace(seed=(-7., 0.))
    site = SimpleNamespace(main=main, ground=main.buffer(.573), keep_clear=s.Polygon(),
                           entries_used={0: gate})
    lanes = SimpleNamespace(goals={"gate0": gate.seed, "square": (-5., 0.)},
                            gates={"gate0": gate.seed}, doors={}, links=[])
    district = SimpleNamespace(site=site, heart=s.Point(-5., 0.), lanes=lanes)
    town = Project(1, Axis(0., 0., 0.), 0., "street", "pier")
    town.extend(0, site.ground)
    town.footings[0] = s.Polygon()
    town.exposed[0] = []
    town.ports.append((0, (7., 0.), "shop", "right"))
    return SimpleNamespace(id=1, town=town, district=district, wings=[])


def cart(town, name, x, y, level=0):
    town.attachments.append(Let(name, Axis(x, y, 0.), level, "merchant", "booth"))
    town.ties.append((level, s.box(x-.5, y-.3, x+.5, y+.3)))


class ShopAccess(unittest.TestCase):
    def test_two_bottlenecks_preserve_other_fittings_and_every_door(self):
        block = passage()
        t = block.town
        cart(t, "left", -8., 3.)
        cart(t, "pinch", -2., 0.)
        t.attachments.append(Let("machine", Axis(2., .25, 0.), 0, "machine", "return"))
        cart(t, "right", 8., -3.)
        cart(t, "upstairs", 0., 0., 1)
        t.attachments.append(Let("awning", Axis(0., 0., 0.), 0, "awning", "booth"))
        ports, ties = list(t.ports), list(t.ties)
        self.assertTrue(pavements.navigate(block).issues)
        result = pavements.street_layout(block)
        self.assertFalse(pavements.navigate(block).issues)
        self.assertEqual(t.ports, ports)
        self.assertEqual(result.street.goals["shop0"], ports[0][1])
        self.assertTrue(result.street.verify(list(pavements.furniture(t))))
        self.assertEqual([q.key for q in t.attachments], ["left", "right", "upstairs", "awning"])
        self.assertEqual(t.ties, [ties[0], ties[2], ties[3]])
        self.assertTrue(result.open.covers(s.Point(0., 0.)))
        self.assertFalse(result.open.covers(s.Point(-8., 3.)))

    def test_one_side_of_a_narrow_lane_can_still_trade(self):
        block = passage(.8)
        cart(block.town, "north", 0., .7)
        cart(block.town, "south", 0., -.7)
        self.assertTrue(pavements.navigate(block).issues)
        pavements.street_layout(block)
        self.assertEqual([q.key for q in block.town.attachments], ["north"])
        self.assertFalse(pavements.navigate(block).issues)

    def test_real_wall_cannot_be_cured_by_dropping_a_destination(self):
        block = passage()
        t = block.town
        t.build("wall", s.box(-.5, -2., .5, 2.), 0, 3.)
        cart(t, "cart", 0., 0.)
        with self.assertRaisesRegex(ValueError, "disconnected frontage"):
            pavements.street_layout(block)
        self.assertEqual((len(t.ports), len(t.attachments), len(t.ties)), (1, 1, 1))

    def test_old_lobby_route_remains_on_its_own_floor(self):
        district = SimpleNamespace(
            site=SimpleNamespace(ground=s.box(0., 0., 30., 5.), entries_used={}),
            parcel=SimpleNamespace(concourse=()),
            original=(("old", s.LineString([(-22., 3.), (-20., 3.)])),
                      ("corner", s.LineString([(-1., -1.), (0., 0.)])),
                      ("entry", s.LineString([(-3., 2.), (2., 2.)]))))
        slopes = list(formation.slopes(district))
        self.assertEqual([(a.name, a.axis.x, a.axis.y) for a in slopes], [("entry", 0., 2.)])
        ground = SimpleNamespace(d=district, street=SimpleNamespace(links=[]))
        routes = dict(journeys.entries(ground))
        self.assertEqual(len(routes), 3)
        lift = formation.Formation(district)
        self.assertEqual(list(lift.lift(routes["existing old"])),
                         [(-22., 3., .064), (-20., 3., .064)])


class Census(unittest.TestCase):
    def test_failed_lots_are_reported_and_good_lots_weighted_by_area(self):
        source = SimpleNamespace(rows={1: {"zone": "harbor", "trade": "pier"}},
                                 briefs={1: {"form": "row"}}, plan=lambda _: None)
        traces = {}
        failed = census.inspect_lot(source, 1, traces)
        self.assertFalse(failed["ok"])
        self.assertEqual(traces[failed["error"]][0]["bid"], 1)
        values = {k: 0 for k in census.summarize([])["tallies"]}
        results = [dict(values, ok=True, seconds=.25, occupied_pct=80,
                        areas=dict(plot=300, occupied=240)),
                   dict(values, ok=True, seconds=.12, occupied_pct=40,
                        areas=dict(plot=100, occupied=40)), failed]
        totals = census.summarize(results)
        self.assertEqual((totals["attempted"], totals["ok"], totals["fail"]), (3, 2, 1))
        self.assertEqual(totals["weighted_coverage"]["occupied"], 70.)
        self.assertEqual(totals["occupied_ge80"], 1)


if __name__ == "__main__":
    unittest.main()
