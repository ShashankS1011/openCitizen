"""Walk directly between entrances on the two pieces flanking a clear road bay."""

from collections import defaultdict
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import shapely as s

from Tools.sites.city_gen_v2.districts import crossings_bays as bays
from Tools.sites.city_gen_v2.districts.crossings_graph import Pavements
from Tools.sites.city_gen_v2.districts.crossings_repairs import _tactile
from Tools.sites.city_gen_v2.street_surface import HalfRoad


def side(y, end):
    def edge(x, q):
        return x, q, q * .03

    arm = HalfRoad(edge(0., y), edge(0., end), 10., 3.8)
    sign = 1. if end < y else -1.
    arm.start = edge(10. * sign, y), edge(13.8 * sign, y)
    arm.end = edge(10. * sign, end), edge(13.8 * sign, end)
    return arm, []


class BayTests(unittest.TestCase):
    def setUp(self):
        plan = self.plan = Pavements.__new__(Pavements)
        plan.strips = [side(y, end) for start in (-24., 0., 24.)
                       for y, end in ((start, start + 24.), (start + 24., start))]
        self.first, self.last = (19, 1), (22, 3)
        plan.by_strip = defaultdict(list, {4: [(self.first, .1)], 1: [(self.last, .15)]})
        self.strips = {(arm.a, arm.b): i for i, (arm, _) in enumerate(plan.strips)}
        self.eligible = {frozenset(key) for key in self.strips}
        self.excavation = s.Polygon()
        self.services = []

    def options(self, a=19, b=22):
        cuts = SimpleNamespace(blocked=self.excavation.intersects)
        roads = [dict(p0=arm.a, p1=arm.b, width_m=20., is_stair=False)
                 for arm, _ in self.plan.strips[::2]]
        world = {"chunks": [{"streets": roads}]}
        with patch.object(bays.survey, "load", return_value={"lanes": self.services}):
            return list(bays.intervening(world, self.plan, cuts, self.strips, self.eligible, a, b, _tactile))

    def test_actual_gate_nodes_are_retained_in_both_directions(self):
        before = self.plan.network(.255)
        a, b, road, centre, shape, details = self.options()[0]
        self.assertEqual((a, b), (self.first, self.last))
        self.assertEqual(centre, (0., 12., .36))
        self.assertEqual((road[0], road[-1]), (before.gates[a], before.gates[b]))
        self.assertEqual(road.count(centre), 1)
        self.assertEqual(self.options(22, 19)[0][2], road[::-1])
        self.assertFalse(self.plan.network(.255).zebra)
        self.assertEqual(len(details["plates"]), 2)
        for plate in details["plates"]:
            self.assertGreater(shape.intersection(s.Polygon(plate)).area, .5)

    def test_no_shortcut_across_broken_kerb_or_other_deck(self):
        arm = self.plan.strips[4][0]
        old = arm.start
        arm.start = (old[0], (old[1][0] - .4, *old[1][1:]))
        self.assertFalse(self.options())
        arm.start = tuple((x, y, z + 3.) for x, y, z in old)
        self.assertFalse(self.options())

    def test_existing_crossing_or_ineligible_approach(self):
        self.plan.strips[3][1].append(.2)
        self.assertFalse(self.options())
        self.plan.strips[3][1].clear()
        side = self.plan.strips[1][0]
        self.eligible.remove(frozenset((side.a, side.b)))
        self.assertFalse(self.options())

    def test_service_envelope_keeps_tactile_plates_out_of_traffic(self):
        self.services.append({"samples": [[10.3, 0., .0, 0., 1.], [10.3, 24., .72, 0., 1.]]})
        self.assertFalse(self.options())

    def test_full_excavation_clearance_includes_outer_paint(self):
        # Outside the narrowed walk but inside the painted crossing.
        self.excavation = s.box(-2., 13., 2., 13.1)
        self.assertNotEqual(self.options()[0][3], (0., 12., .36))
        self.excavation = s.box(-2., 2., 2., 22.)
        self.assertFalse(self.options())


if __name__ == "__main__":
    unittest.main()
