"""Source ownership, street clearance contracts and stale tape rejection."""

from __future__ import annotations

import json
import math
import unittest

from Tools.sites.city_gen_v2.districts import fixture_refits, pavement_refits, terrace_fixtures
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.streets import plinths
from Tools.tests.source_models import needs_models


class PavementRefitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chunks = json.loads(survey.GEOMETRY.read_bytes())["chunks"]
        cls.city = survey.load()
        cls.active = survey.instances(cls.city)[0]

    def test_disjoint_addresses_preserve_all_poses_and_crowns(self):
        additions = pavement_refits.records()
        self.assertEqual(len(additions), 200)
        self.assertEqual(additions, sorted(additions))
        previous = [*fixture_refits.records({87, 112}), *terrace_fixtures.REFITS]
        combined = sorted([*additions, *previous], key=lambda row: row[0])
        result = fixture_refits.corrections(self.active, combined)
        self.assertEqual(len(result), len(combined))
        planted = {}
        crowns = []
        for i, name, old, new in additions:
            source = self.city["instances"][i]
            self.assertEqual(self.city["block_part_ids"][source[0]], name)
            self.assertEqual(source[2:], old)
            self.assertEqual(result[i][1][2:5], new[:3])
            self.assertEqual(result[i][1][6:], source[6:])
            self.assertLessEqual(math.dist(old[:3], new[:3]), 80.)
            if name == fixture_refits.CROWN:
                self.assertEqual(result[i][1][5:], source[5:])
                crowns.append((old, new))
            else:
                planted[tuple(old[:2])] = (old, new)
        self.assertEqual((len(planted), len(crowns)), (178, 22))
        for old, new in crowns:
            base, host = planted[tuple(old[:2])]
            self.assertEqual(host[:2], new[:2])
            self.assertAlmostEqual(old[2] - base[2], new[2] - host[2], places=6)
        additions[0][2][0] += 0.1
        with self.assertRaises(ValueError):
            fixture_refits.corrections(self.active, additions)
        self.assertNotEqual(additions, pavement_refits.records())

    def test_tower_crossings_reseat_the_three_pairs_on_upper_terraces(self):
        from shapely import Point

        blocks, outlines = survey.terraces({"chunks": self.chunks})
        terraces = {b["block_id"]: (p, b["z"]) for b, p in zip(blocks, outlines, strict=True)}
        poses = {i: (old, new) for i, _, old, new in pavement_refits.records()}
        moved = []
        for host, crown, bid in ((20400, 51246, 706), (27480, 51255, 706), (27778, 51095, 763)):
            old, new = poses[host]
            branch, target = poses[crown]
            self.assertEqual((len(new), len(target)), (3, 3))
            self.assertEqual(old[:2], branch[:2])
            self.assertEqual(new[:2], target[:2])
            self.assertAlmostEqual(target[2] - new[2], branch[2] - old[2], places=6)
            terrace, z = terraces[bid]
            self.assertEqual(z, new[2])
            self.assertTrue(terrace.buffer(-3.0).covers(Point(*new[:2])))
            self.assertGreater(math.dist(new[:2], old[:2]), 8.0)
            for other in moved:
                self.assertGreater(math.dist(new[:2], other[:2]), 6.0)
            moved.append(new)

    @needs_models("modular_master_registry.json")
    def test_original_indices_only_and_no_shared_footings(self):
        skipped = pavement_refits.bearings(self.chunks)
        self.assertEqual(len(skipped), 173)
        self.assertTrue({(17, 42), (17, 176), (17, 179), (14, 469), (15, 256),
                         (15, 262), (19, 91), (19, 93), (11, 455),
                         (14, 223), (14, 553)} <= skipped)
        self.assertTrue(skipped.isdisjoint((i, j) for i, j, *_ in fixture_refits.BEARINGS))
        self.assertTrue(skipped.isdisjoint((i, j) for i, j, *_ in plinths.verified(self.chunks)))
        self.assertEqual(pavement_refits.bearings(self.chunks), skipped)
        tile, j = 17, 42
        original = self.chunks[tile]
        tape = list(original["plinths"])
        start, end, half, depth = tape[j]
        for changed in ([end, start, half, depth], [start, end, half + 0.01, depth],
                        [start, end, half, depth + 0.01], None):
            wrong = list(self.chunks)
            altered = list(tape)
            if changed:
                altered[j] = changed
            else:
                del altered[0]
            wrong[tile] = dict(original, plinths=altered)
            with self.assertRaisesRegex(ValueError, "bearing"):
                pavement_refits.bearings(wrong)
        self.assertEqual(original["plinths"], tape)


if __name__ == "__main__":
    unittest.main()
