"""Physical uses on service aprons, including formerly blocked rear courts."""

from math import dist
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import shapely as s

from Tools.sites.city_gen_v2.districts import grounds, measure, street_trade
from Tools.sites.city_gen_v2.districts.promenade import Lane
from Tools.sites.city_gen_v2.districts.workyards import access, layout
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis


def lot(shape):
    axis = Axis(0.0, 0.0, 0.0)
    anchor, r = grounds.inscribed(shape)
    return grounds.Bank(shape, "service", "foundry", None, axis, r, 3211, anchor)


def simple(bank):
    front = Lane("porch", "quay", ((-28.0, 0.0), (28.0, 0.0)), 4.36, "yard")
    return access.Passage((front,), (front,), tuple(front.path))


def fit(bank, trade, sky=None):
    mood = street_trade.Character(trade, 0.64, 0.45, 0.37, 0.71, 0.8)
    air = {h: bank.base for h in (4.5, 6.8, 8.8)}
    if sky is not None:
        air[8.8] = sky
    return layout.fit(bank, simple(bank), air, mood)


class Service(TestCase):
    def setUp(self):
        self.bank = lot(s.box(-30.0, -13.0, 30.0, 13.0))

    def test_workshop_or_cafe_on_the_same_ground(self):
        workshop = fit(self.bank, "foundry")
        public = fit(self.bank, "residential")
        self.assertTrue(workshop.items)
        self.assertIn("rotor", {p.role for p in workshop.items})
        self.assertFalse(workshop.cafes)
        self.assertFalse(public.items)
        self.assertEqual(len(public.cafes), 1)
        cafe = public.cafes[0]
        self.assertEqual(cafe.stand.key, "ub49_square_kettle")
        self.assertEqual(len(cafe.tables), 2)
        self.assertTrue(cafe.canopy.covers(cafe.stand.queue))
        self.assertTrue(cafe.canopy.covers(cafe.stand.base))
        self.assertFalse(cafe.base.intersects(cafe.stand.queue))
        for part in cafe.tables:
            self.assertFalse(cafe.base.intersects(part.space))
            self.assertTrue(cafe.canopy.covers(part.base))
            self.assertFalse(cafe.stand.queue.intersects(part.space))
            self.assertTrue(part.branch and part.branch.line.length > 0.6)
            self.assertLess(public.lanes[0].line.distance(s.Point(part.branch.path[-1])), 1e-7)

    def test_headroom(self):
        self.assertFalse(fit(self.bank, "residential", s.Polygon()).cafes)
        pieces = fit(self.bank, "freight", s.Polygon()).items
        self.assertTrue(pieces)
        self.assertNotIn("rotor", {p.role for p in pieces})

    def test_through_routes_and_occupied_bays_remain_open(self):
        for family in street_trade.TRADES:
            yard = fit(self.bank, family)
            solid = [q.base for q in (*yard.items, *yard.stands, *yard.details, *yard.cafes, *yard.islands)]
            for i, p in enumerate(solid):
                self.assertTrue(self.bank.base.covers(p))
                self.assertGreater(p.distance(yard.lanes[0].line), 1.18)
                for other in solid[:i]:
                    self.assertFalse(p.intersects(other))
            for bay in yard.details:
                if bay.branch:
                    for obstacle in solid:
                        if obstacle is not bay.base:
                            self.assertGreater(obstacle.distance(bay.branch.line), 0.44)
            self.assertGreater(len(yard.details), 5)

    def test_no_aisle_if_the_street_is_unreachable(self):
        street = Lane("west", "north", ((-50.0, -20.0), (-50.0, 20.0)), 4.2, "avenue")
        out = SimpleNamespace(ground=SimpleNamespace(street=SimpleNamespace(links=[street])))
        with patch.object(access, "floor_space", return_value=self.bank.base):
            self.assertIsNone(access.route(out, self.bank))

    def test_around_the_back_on_a_slotted_estate(self):
        shape = s.box(-40.0, -42.0, 40.0, 42.0).difference(s.box(-22.0, -23.0, 22.0, 23.0))
        roads = [Lane(str(x), "north", ((x, -32.0), (x, 32.0)), 4.2, "lane") for x in (-45.0, 45.0)]
        out = SimpleNamespace(ground=SimpleNamespace(street=SimpleNamespace(links=roads)))
        bank = lot(shape)
        free = s.box(-46.0, -42.0, 46.0, 42.0).difference(s.box(-22.75, -23.75, 22.75, 23.75))
        with patch.object(access, "floor_space", return_value=free):
            passage = access.route(out, bank)
            self.assertEqual(passage, access.route(out, bank))
        self.assertGreaterEqual(len(passage.aisles), 3)
        self.assertGreaterEqual(len(passage.gates), 2)
        for p in passage.gates:
            self.assertLess(min(road.line.distance(s.Point(p)) for road in roads), 1e-6)
        for lane in passage.lanes:
            self.assertTrue(free.buffer(0.002).covers(lane.line))
            self.assertGreater(min(map(dist, lane.path, lane.path[1:])), 0.001)

    def test_empty_grille_is_neither_planting_nor_a_workshop(self):
        out = SimpleNamespace(machines=[], equipment=[], margins=[], banks=[self.bank])
        self.assertTrue(measure.workshop(out).is_empty)
        self.assertTrue(measure.planted(out).is_empty)
        out.equipment.append(("ub49_quay_reel", Axis(0.0, 0.0, 0.0), self.bank.level))
        self.assertGreater(measure.workshop(out).area, 3.0)
        self.assertLess(measure.workshop(out).area, 30.0)
