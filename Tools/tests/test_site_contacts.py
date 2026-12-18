"""Interaction datum checks using the source triangles that players see."""
from pathlib import Path
import json
import unittest

import numpy as np

from Tools.world.orbital_decks.deck_survey import mesh

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "Content/Animation/SmartObjects/prop_interaction_registry.json"


class SourceContacts(unittest.TestCase):
    def test_interaction_inventory(self):
        seen = set()
        for record in json.loads(TABLE.read_bytes())["props"]:
            if record["bounds_source"] != "binary_glb_vertices":
                continue
            key = record["part_id"]
            with self.subTest(key=key):
                self.assertNotIn(key, seen)
                seen.add(key)
                package = "SM_" + key
                self.assertTrue(record["ue_static_mesh"].endswith(f"/{package}.{package}"))
                data = mesh(ROOT / record["source_glb"]).reshape(-1, 3)
                box = record["mesh_bounds_local_m"]
                np.testing.assert_allclose(data.min(0), box["min"], atol=.00051, rtol=0.)
                np.testing.assert_allclose(data.max(0), box["max"], atol=.00051, rtol=0.)
                # The export computes size from the already rounded endpoints.
                np.testing.assert_allclose(np.subtract(box["max"], box["min"]), box["size"],
                                           atol=.000001, rtol=0.)
                if key == "mkhs_designer_accent_armchair_1m":
                    self.assertAlmostEqual(float(data[:, 2].min()), 0., places=5)
                    self.assertEqual(record["slots"][0]["seat_hip_local_m"], [0., -.42, .44])
        self.assertIn("mkhs_designer_accent_armchair_1m", seen)
        self.assertGreaterEqual(len(seen), 39)

