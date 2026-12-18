"""Check the original v9 placement, not a separate synthetic city."""

from collections import Counter
from dataclasses import replace
import json
import unittest

import numpy as np
import shapely as s

from ..sites.city_gen_v2.quarters import renewal, renewal_scan, survey
from ..sites.city_gen_v2.quarters.renewal_space import Corridors


class RenewalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.city = survey.load()
        cls.book = renewal.load()
        cls.complete = cls.book.retire({b: cls.book.offers(b) for b in cls.book.blocks})
        cls.data = json.loads(renewal.INDEX.read_bytes())

    def test_every_registered_door_matches_both_manifests(self):
        interiors = json.loads(renewal.INTERIORS.read_bytes())["full_shells"]
        doors = json.loads(renewal.ENVELOPES.read_bytes())["envelopes"]
        rows = list(renewal_scan.service_addresses(self.city, doors, interiors))
        self.assertEqual(len(set(rows)), 2570)
        self.assertTrue(set(rows).isdisjoint(self.complete.rows))
        self.assertEqual(len(self.data["protected"]["landmark"]), 23)
        self.assertEqual(len(self.data["protected"]["skyline"]), 45)
        for held in self.data["protected"].values():
            self.assertTrue(set(held).isdisjoint(self.complete.rows))
        self.assertEqual(self.book.reasons(1888), ("interaction",))

    def test_support_graph_and_closure(self):
        protected = {slot for span in self.book.spans for slot in span}
        self.assertEqual((len(self.book.spans), len(protected), len(self.book.mounts)), (306, 474, 3255))
        self.assertTrue(protected.isdisjoint(self.complete.rows))
        available = set(self.complete.shells)
        fixtures = {j for j, hosts in self.book.mounts.items() if not available.isdisjoint(hosts)}
        self.assertEqual(fixtures, set(self.complete.fixtures))
        self.assertEqual(len(self.complete.rows), len(available) + len(fixtures))
        self.assertTrue(set(self.book.mounts).isdisjoint(protected))
        self.assertGreater(len(available), 4700)
        self.assertGreater(len(self.book.blocks), 1000)

    def test_single_and_shared_mounts(self):
        p = self.book.retire({223: [1884]})
        self.assertEqual(p.fixtures, (42943, 42944, 42946, 42948))
        self.assertEqual(self.book.mounts[42943], (1884, 1890))
        self.assertNotIn(1890, p.rows)
        pair = self.book.retire({223: [1890, 1884]})
        self.assertEqual(pair.rows.count(42943), 1)
        self.assertEqual(pair, self.book.retire({223: [1884, 1890]}))
        self.assertEqual(self.book.retire({689: [247]}).fixtures, ())

    def test_indices_survive_street_edits(self):
        self.assertIn("host_streets", self.book.reasons(225))
        plan = self.book.retire({723: [223], 775: [235]})
        city, world, shells, other, ground = survey.build_site({}, include_ground=True, renewal=plan)
        active, fallback = survey.instances(city)
        self.assertLess(len(active[225][1]), 6)
        self.assertEqual(city["instances"], self.city["instances"])
        retired = set(plan.rows)
        expected = [x for i, x in enumerate(active) if i >= 33 and i not in retired and len(x[1]) >= 6]
        self.assertEqual(shells + other, expected + [p for p in fallback if len(p[1]) >= 6])
        self.assertEqual(ground, active[:33])
        self.assertTrue(world["chunks"])

    def test_level_zero_private_projection(self):
        plan = self.book.retire({689: [246]})
        old = self.city["instances"]
        for level in (0, 1, 2):
            self.assertIs(plan.project(self.city, level), self.city)
        selected = set(plan.rows)
        self.assertEqual(selected, {246, 42122, 42123})
        new = plan.project(self.city, 3)
        self.assertEqual(len(new["instances"]), len(old))
        for field in self.city.keys() - {"instances"}:
            self.assertIs(new[field], self.city[field])
        for j, (before, after) in enumerate(zip(old, new["instances"], strict=True)):
            if j in selected:
                self.assertEqual(after, [])
                self.assertEqual(len(before), 6)
            elif before is not after:
                self.fail(f"Unrelated address {j} changed")
        self.assertEqual(plan.project(self.city, 1, first_level=1), new)
        with self.assertRaises(ValueError):
            plan.project(new, 3)

    def test_stale_fixture_aborts_the_whole_plan(self):
        plan = self.book.retire({689: [246]})
        rows = list(self.city["instances"])
        rows[42123] = [*rows[42123][:5], rows[42123][5] + 1.0]
        before = list(rows[246])
        with self.assertRaisesRegex(ValueError, "42123"):
            plan.project({**self.city, "instances": rows}, 3)
        self.assertEqual(rows[246], before)
        with self.assertRaises(ValueError):
            replace(plan, expected=plan.expected[:-1]).project(self.city, 3)

    def test_rejected_selections(self):
        for invalid in (
            {},
            {113: [246]},
            {689: []},
            {689: [True]},
            {689: [246, 246]},
            {689: [42122]},
            {223: [1888]},
            {784: [225]},
            {0: [-1]},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.book.retire(invalid)
        for invalid in (0, False, 4, 1.2):
            with self.assertRaises(ValueError):
                self.complete.document(first_level=invalid)

    def test_roundtrip_and_integrity(self):
        plan = self.book.retire({689: [248, 246], 223: [1884]})
        other = self.book.retire({223: [1884], 689: [246, 248]})
        encoded = renewal.encoded(plan.document())
        self.assertEqual(encoded, renewal.encoded(other.document()))
        self.assertEqual(plan, self.book.read(json.loads(encoded)))
        for key, value in (("basis", "0" * 64), ("rows", []), ("sockets", [])):
            with self.assertRaises(ValueError):
                self.book.read({**plan.document(), key: value})

    def test_footprints_respect_z_and_attachments(self):
        p = self.book.volume(246)
        self.assertIn(246, self.book.touching(689, p.footprint, p.lo, p.hi))
        self.assertNotIn(246, self.book.touching(689, p.footprint, p.hi + 100, p.hi + 140))
        lamp = self.book.volume(42122)
        self.assertIn(246, self.book.touching(689, lamp.footprint, lamp.lo, lamp.hi))
        self.assertEqual(self.book.offers(113), ())
        with self.assertRaises(ValueError):
            self.book.touching(689, p.footprint, 1.0, -1.0)

    def test_original_routes_and_contacts(self):
        routes = Corridors.from_city(self.city)
        self.assertGreaterEqual(Counter(routes.use)["interaction"], 39458)
        rows = [(name, list(row)) for i, name, *row in self.complete.expected]
        polys, a, b = survey.obbs(rows, self.data["extent"])
        self.assertEqual(list(routes.contacts(polys, a, b)), [])
        street = self.book.volume(1888)
        contacts = list(routes.contacts([street.footprint], [street.lo], [street.hi]))
        self.assertIn((0, "interaction"), contacts)

    def test_sloped_paths_and_zero_length_stands(self):
        routes = Corridors(
            [
                ("rising", [(0.0, 0.0, 0.0), (10.0, 0.0, 10.0)], 0.57, 0.2, 2.25, 1.55),
                ("descending", [(10.0, 0.0, 10.0), (0.0, 0.0, 0.0)], 0.57, 0.2, 2.25, 1.55),
                ("stand", [(0.0, 0.0, 0.0)], 0.57, 0.2, 2.25, 0.65),
            ]
        )
        box = s.box(-3.0, -3.0, 13.0, 3.0)
        middle = routes.masks(box, 5.0, 5.5)
        self.assertEqual(set(middle), {"rising", "descending"})
        self.assertTrue(middle["rising"].covers(s.Point(2.75, 1.55)))
        self.assertFalse(middle["rising"].covers(s.Point(0.0, 0.0)))
        self.assertAlmostEqual(middle["rising"].symmetric_difference(middle["descending"]).area, 0.0)
        self.assertEqual(routes.masks(box, 13.0, 16.0), {})
        self.assertIn("stand", routes.masks(box, 0.1, 1.6))
        self.assertEqual(list(routes.contacts(np.array([box]), [13.0], [16.0])), [])


if __name__ == "__main__":
    unittest.main()
