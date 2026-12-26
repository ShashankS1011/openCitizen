"""Protect occupied midrise slots and neighboring roof fittings in either direction."""

from copy import deepcopy
import unittest

from Tools.sites.city_gen_v2.districts.rowhouse import plant
from Tools.sites.city_gen_v2.districts.rowhouse.source import PREFIX
from Tools.tests.source_models import needs_models


@needs_models("loc_kit/urban_street_kit")
class MidriseRoof(unittest.TestCase):
    def test_reuse_the_right_rotated_raft_preserving_every_other_index(self):
        roof = ["ub49_roof_lantern1", [-824.98429, 1318.97, 91.7, 90.0]]
        after = [PREFIX + "weir", [-827.93, 1319.97, 48.0, 90.0]]
        retained = [PREFIX + "kept", [-717.93, 1319.97, 48.0, 90.0]]
        adjacent = ["ub49_roof_radiator1", [-714.98429, 1318.97, 91.7, 90.0]]
        rows = [["ub49_other", [10.0, 2.0, 3.0, 4.0]], roof, adjacent]
        job = {"bid": 658, "placements": [*rows, retained, after]}
        doc = {
            "parts": [{"id": r[0]} for r in rows],
            "placements": rows + [["ub49_extra", [-3.0, 0.0, 0.0, 0.0]]],
            "assemblies": [dict(block=658, placements=rows)],
        }
        original = deepcopy(doc)
        self.assertEqual(plant.integrate(doc, [job]), 1)
        self.assertEqual(job["placements"], [rows[0], after, adjacent, retained])
        self.assertEqual(doc[plant.TAG]["parts"], [{"id": roof[0]}])
        doc["assemblies"][0]["placements"] = list(job["placements"])
        doc["placements"][:3] = job["placements"]
        altered = deepcopy(doc)
        altered["assemblies"][0]["placements"][1][1][2] += 1.0
        with self.assertRaises(ValueError):
            plant.restore(altered)
        plant.restore(doc)
        self.assertEqual(doc["parts"], original["parts"])
        self.assertEqual(doc["placements"][:3], rows)
        self.assertEqual(doc["assemblies"][0]["placements"][:3], rows)
        self.assertEqual(doc["placements"][-1], original["placements"][-1])

    def test_hovering_roof_fails_even_without_a_collision(self):
        rows = [[0, 0, 0.0, 0.0, 0.0, 180.0], [1, 0, 1.0, 2.94571, 43.7, 0.0]]
        plan = {"instances": rows, "block_part_ids": [PREFIX + "strand", "ub49_roof_collector1"]}
        with self.assertRaisesRegex(ValueError, "Unsupported plant"):
            plant.check(plan)
        plan["block_part_ids"][0] = PREFIX + "kept"
        plant.check(plan)

    def test_cover_full_landing_and_match_height(self):
        site = [0.0, 0.0, 0.0, 0.0]
        self.assertTrue(plant.seated(site, ["ub49_roof_radiator1", [-1.0, -2.94571, 43.7, 0.0]]))
        for pose in (
            (-1.0, -2.94571, 44.0, 0.0),
            (5.0, -2.94571, 43.7, 0.0),
            (-1.0, -8.0, 43.7, 0.0),
        ):
            self.assertFalse(plant.seated(site, ["ub49_roof_radiator1", pose]))
