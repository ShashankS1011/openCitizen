"""Public furniture from separate generators has independent numbering."""

import unittest

from Tools.sites.city_gen_v2.districts.streetviews import _spots


class StreetViewSources(unittest.TestCase):
    def test_select_original_fixtures_only(self):
        pose = [2.0, 3.0, 4.0, 12.0]
        job = {
            "bid": 34,
            "placements": [
                ["ub49_verge_seat", [1.0, 0.0, 2.0, 1.0]],
                ["ub49_streetgoods_steam_trolley", pose],
            ],
            "activity": [
                {"id": "34/verge/8", "kind": "bench"},
                {"id": "34/terrace/17-2", "kind": "supper"},
                {"id": "34/bay/0", "kind": "trolley"},
            ],
        }
        self.assertEqual(list(_spots(job)), [(job["activity"][-1], pose)])
        for q in ("34/bay/3", "34/bay/-1", "34/bay/summer"):
            job["activity"][-1]["id"] = q
            with self.assertRaisesRegex(ValueError, "Invalid street fixture"):
                list(_spots(job))
        job["activity"][-1] = {"id": "34/bay/0", "kind": "bench"}
        with self.assertRaisesRegex(ValueError, "Lost fixture"):
            list(_spots(job))
