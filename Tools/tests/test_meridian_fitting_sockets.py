"""Test the optional Meridian NEXT pole exclusion alongside the unmodified city."""

from __future__ import annotations

import json
import re
import unittest

from ..sites.city_gen_v2.fittings import covered
from ..sites.city_gen_v2.streets import plan
from ..sites.city_gen_v2.walkin_survey import INTERACTIONS


class MeridianSockets(unittest.TestCase):
    def test_exclusions_match_current_physical_decks(self):
        self.assertEqual(covered.rendered(), covered.TABLE.read_text())
        # Compare against the unaltered source IDs, never runtime row numbers.
        entries = re.findall(r"\{([0-9., -]+)\},", covered.TABLE.read_text())
        missing = {tuple(map(float, item.split(","))) for item in entries}
        self.assertEqual(len(missing), 6)
        site = json.loads((plan.OUT.parent / "meridian_next_v2.json").read_bytes())
        mount = site["block_part_ids"].index(covered.MAST)
        positions = [
            i for i, row in enumerate(site["instances"]) if row[0] == mount and tuple(row[2:]) in missing
        ]
        self.assertEqual(len(positions), 6)
        layer = json.loads(plan.OUT.read_bytes())
        self.assertTrue(set(positions).isdisjoint(item["host"] for item in layer["streets"]))
        furniture = {entry["part_id"] for entry in json.loads(INTERACTIONS.read_bytes())["props"]}
        self.assertNotIn(covered.MAST, furniture)

    def test_skip_does_not_change_the_report(self):
        src = covered.TABLE.with_name("SpaceMeridianSockets.h").read_text()
        self.assertIn('Site != TEXT("meridian_next_v2")', src)
        self.assertIn("/MeridianFittings/SM_ft01_boulevard_lamp.SM_ft01_boulevard_lamp", src)
        self.assertIn('TryGetArrayField(TEXT("lights"), Lights)', src)
        self.assertIn("Hole.Yaw", src)
        self.assertNotIn("SetArrayField", src)
        self.assertNotIn("RemoveAt", src)
        build = covered.TABLE.with_name("SpaceSite.cpp").read_text().split("bool ASpaceSite::BuildBlocks", 1)[1]
        self.assertLess(build.index("SpaceMeridianSockets::IsBuried"), build.index("Shapes->AddInstance("))


if __name__ == "__main__":
    unittest.main()
