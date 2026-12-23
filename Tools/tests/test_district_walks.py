"""Collision and route regression checks for the ordinary-block adapter."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts._walk_scene import display_only, rotation
from Tools.sites.city_gen_v2.districts.verify_walks import verify
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_contract import mesh, wall
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor


def row(key, x=0.0, y=0.0, z=0.0, yaw=0.0):
    return [key, [x, y, z, yaw]]


def block(bid, placements, *walks):
    return dict(bid=bid, removed=[], placements=placements, walks=[[bid, 10, *w] for w in walks])


class Tapes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.kit = Path(tmp.name)
        self.plate = "ub49_fixture_slab"
        self.pier = "ub49_fixture_pier"
        self.make(self.plate, floor(-6, 6))
        self.make(self.pier, wall(0.27))  # Between consecutive vertical probes.
        self.path = (-2, 0, 0, 2, 0, 0)

    def make(self, key, faces):
        mesh(self.kit / (key + "_c.glb"), faces)

    def audit(self, doc, *folders):
        result = verify(doc, base=False, folders=[self.kit, *folders])
        json.dumps(result, allow_nan=False)
        return result

    def test_station_at_a_new_landing_keeps_its_independent_sweep(self):
        stub = block(641, [row(self.plate)], self.path)
        walks = [[99, 13, *self.path], [641, 10, *self.path], [641, 13, *self.path]]
        def replay(z):
            stub["placements"] = [row(self.plate, z=z)]
            stub["walks"][0][4] = stub["walks"][0][7] = z
            result = verify([stub], folders=[self.kit], base=False, shared_walks=walks)
            self.assertTrue(result["blocks"][0]["ok"])
            self.assertEqual(result["usable_walks"], 1)
            self.assertEqual([q["walk"] for q in result["stations"]], [2])
            json.dumps(result, allow_nan=False)
            return result
        self.assertTrue(replay(.02)["ok"])
        lifted = replay(.19)
        self.assertFalse(lifted["ok"])
        self.assertGreater(lifted["stations"][0]["steps_lost"], 0)
        self.assertEqual(lifted["stations"][0]["gaps"], [[0, 0., 1.]])

    def test_neighbour_and_shared_legs(self):
        a = block(7, [row(self.plate)], self.path, self.path)
        a["labels"] = ["bay", "cafe"]
        b = block(8, [row(self.pier)], (-4, 0, 0, -2, 0, 0))
        result = self.audit([a, b])
        self.assertFalse(result["ok"])
        self.assertEqual(result["sweeps_blocked"], 2)
        self.assertEqual(result["usable_walks"], 1)
        issue = result["blocks"][0]["failures"][0]
        self.assertIn("block[8].placement[0]/" + self.pier, issue["owner"])
        self.assertEqual([r["label"] for r in issue["routes"]], ["bay", "cafe"])
        self.assertEqual([r["section"] for r in issue["routes"]], [5, 5])
        self.assertTrue(result["blocks"][1]["ok"])

    def test_ramp_shared_lift_upper_clearance_and_yaw(self):
        key = "ub49_fixture_stairs"
        self.make(key, floor(-3, 0) + floor(0, 3, 0, 2.7) + floor(3, 7, 2.7, 2.7))
        entry = row(key, 11, 8, 9, 90)
        a = block(7, [entry], (11, 6, 9, 11, 8, 9, 11, 11, 11.7, 11, 14, 11.7))
        self.assertTrue(self.audit(a)["ok"])
        a["placements"].append(row(self.plate, 11, 13, 13.51))
        result = self.audit(a)
        self.assertFalse(result["ok"])
        self.assertIn(self.plate, result["blocks"][0]["failures"][0]["owner"])
        # The landing also needs the adjacent 90% grade's 117.4 mm lift
        # at the shared vertex. 1.83 m headroom would clear level ground.
        a["placements"][-1][1][2] = 13.53
        self.assertFalse(self.audit(a)["ok"])
        a["placements"][-1][1][2] = 13.64
        self.assertTrue(self.audit(a)["ok"])

    def test_support_gap_label_zero_step_and_height_band(self):
        a = block(7, [row(self.plate, z=-0.15)], self.path, (-1, 0, 0, -1, 0, 0))
        result = self.audit(a)
        self.assertEqual(result["steps_lost"], 6)
        self.assertEqual(result["zero_steps"], 1)
        first = result["blocks"][0]["failures"][0]
        self.assertEqual(first["label"], "7/g10/walk[0]")
        self.assertIn(self.plate, first["owner"])
        self.assertAlmostEqual(first["gap_m"], -0.15)
        a["placements"] = []
        self.assertIsNone(self.audit(a)["blocks"][0]["failures"][0]["gap_m"])

    def test_displays_and_live_crown_proxy(self):
        for key in (
            "nl41_arcade_glass",
            "mk47_test",
            "ex44_aviary_glass",
            "mp45_test",
            "ub49_test_grade",
            "ub49_test_diffuser",
            "ub49_test_intake",
            "cp36_plant_iris",
            "mg39_v_post",
            "hv37_band",
        ):
            self.assertTrue(display_only(key))
        self.assertFalse(display_only("ub49_new_ground"))
        self.assertFalse(display_only("cc41_test_grade"))
        a = block(1, [row(self.plate), row("ub49_test_grade")], self.path)
        self.assertTrue(self.audit(a)["ok"])
        a["placements"].append(row("cy01_linden"))
        result = self.audit(a)
        self.assertEqual(result["scene"]["trunk"], 1)
        self.assertIn("cy01_linden", result["blocks"][0]["failures"][0]["owner"])
        a["placements"][-1] = row("mkf_civic_planter_bench_4m", yaw=90)
        result = self.audit(a)
        self.assertEqual(result["scene"]["legacy_complex"], 1)
        self.assertIn("mkf_civic_planter_bench_4m", result["blocks"][0]["failures"][0]["owner"])

    def test_counter_stop_and_first_hit(self):
        key = "tn50_fixture_host"
        self.make(key, floor(-2, 2) + wall(1.2))
        a = block(2, [row(key)], (-1, 0, 0, 1, 0, 0))
        a["walks"][0][1] = 4
        a["counters"] = [[0, key]]
        self.assertTrue(self.audit(a)["ok"])
        a["counters"] = [[0, "tn50_wrong_host"]]
        result = self.audit(a)
        self.assertEqual(result["unreachable"], 1)
        issue = result["blocks"][0]["failures"][0]
        self.assertEqual(issue["section"], 5)
        self.assertEqual(issue["label"], "2/g4/walk[0]")

    def test_door_crossing_and_overhead_in_a_second_block(self):
        key = "fr46_fixture"
        self.make(key, floor(-3, 3))
        door = dict(role="stationer", point=[0, 0, 0], facing=[-1, 0, 0], width_m=1.2)
        (self.kit / "inventory.json").write_text(json.dumps({"parts": [{"id": key, "doors": [door]}]}))
        a = block(1, [row(key, 1, 2, 5, 90)], (1, 1, 5, 1, 3, 5))
        b = block(2, [], (1, 3, 5, 1, 1, 5))
        result = self.audit([a, b])
        self.assertEqual(result["usable_doors"], 1)
        self.assertEqual(result["blocks"][0]["doors"][0]["point"], [1.0, 2.0, 5.0])
        blocked = self.audit({"blocks": [a, b], "placements": [row(self.pier, x=1, y=2, z=5.4)]})
        self.assertEqual(blocked["failed_doors"], 1)
        self.assertEqual(blocked["usable_doors"], 0)
        parallel = block(1, a["placements"], (0, 2, 5, 2, 2, 5))
        self.assertEqual(self.audit(parallel)["untested_doors"], 1)

    def test_rotation_and_overrides(self):
        self.assertTrue(np.allclose([1, 0, 0] @ rotation([0, 0, 0, 0, 0, 0, 90, 0, 1]), [0, 0, -1]))
        self.assertTrue(np.allclose([0, 1, 0] @ rotation([0, 0, 0, 0, 0, 0, 0, 90, 1]), [0, 0, 1]))
        second = self.kit / "v2" / "meshes"
        second.mkdir(parents=True)
        mesh(second / (self.plate + "_c.glb"), wall(0.5))
        result = self.audit(block(7, [row(self.plate)], self.path), second)
        self.assertGreater(result["sweeps_blocked"], 0)
        self.assertGreater(result["steps_lost"], 0)

    def test_refuse_malformed_or_missing_data(self):
        bad = block(7, [row("ub49_missing_fixture")], self.path)
        mesh(self.kit / "ub49_missing_fixture.glb", floor(-2, 2))
        with self.assertRaises(FileNotFoundError):
            self.audit(bad)
        a = block(7, [row(self.plate)], self.path)
        for doc in (
            [],
            [a, a],
            dict(a, labels=[]),
            dict(a, walks=[[8, 1, *self.path]]),
            dict(a, removed=[0]),
            dict(a, walks=[[7, 2, 0, 0, 0, 1, 1, float("nan")]]),
        ):
            with self.assertRaises(ValueError):
                self.audit(doc)


class Meridian(unittest.TestCase):
    def test_existing_actor_clearance_and_absolute_retirement(self):
        a = block(701, [], (-361.9, 553.2, 11.64, -341.9, 553.2, 11.64))
        blocked = verify(a)
        self.assertEqual(blocked["sweeps_blocked"], 1)
        self.assertIn("base[177]/mc3_garrison_block_16m", blocked["blocks"][0]["failures"][0]["owner"])
        a["removed"] = [177]
        clear = verify(a)
        self.assertTrue(clear["ok"])
        self.assertGreater(clear["floor_samples"], 20)

    def test_existing_door_counter_and_two_level_stair(self):
        # Freeze this small extract so a later survey can reorder its rows.
        fixture = json.loads((Path(__file__).parent / "fixtures/meridian_walks.json").read_bytes())
        self.assertGreater(np.ptp(fixture[-1]["walks"][0][4::3]), 10.0)
        result = verify(fixture)
        self.assertTrue(result["ok"])
        self.assertEqual(result["usable_doors"], 2)
        self.assertEqual(result["sweeps"], 19)
        self.assertEqual(result["floor_samples"], 84)
        self.assertEqual(sum(b["counters"]["tested"] for b in result["blocks"]), 1)


if __name__ == "__main__":
    unittest.main()
