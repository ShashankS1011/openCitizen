"""Check the warehouse fittings against their unmodified cargo hub host."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import sorting
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import verify as survey
from Tools.sites.city_gen_v2.soundhall import verify as finish
from Tools.sites.city_gen_v2.urban_blocks import fabrication, kit


def closed_surfaces(t):
    """Every edge, after welding UV and material splits, has a single reverse."""
    points, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    a = ids.astype(np.int64).reshape(-1, 3)
    b = np.roll(a, -1, axis=1)
    forward = np.sort((a * len(points) + b).ravel())
    reverse = np.sort((b * len(points) + a).ravel())
    return np.array_equal(forward, reverse) and (np.diff(forward) > 0).all()


class SortingWarehouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builders = {"ub49_" + key: builder for key, builder in sorting.fittings()}
        if source := os.getenv("SORTING_SOURCE"):
            cls.folder = Path(source)
            inventory = cls.folder / kit.MANIFEST
            if inventory.is_file():
                cls.rows = {
                    r["id"]: r for r in json.loads(inventory.read_bytes())["parts"] if r["id"] in cls.builders
                }
            else:
                cls.rows = {
                    key: json.loads((cls.folder / (key + ".json")).read_bytes()) for key in cls.builders
                }
        else:
            temp = tempfile.TemporaryDirectory()
            cls.addClassCleanup(temp.cleanup)
            cls.folder = Path(temp.name)
            cls.rows = {}
            for key, builder in cls.builders.items():
                m = fabrication.studio()
                builder(m)
                cls.rows[key] = kit.export(m, key, cls.folder)

        cls.skins = {key: survey.faces(cls.folder, key) for key in cls.builders}
        cls.host = survey.faces(kit.KIT / "cargo_hub_v1", sorting.HOST)

    def test_host_and_catalogue(self):
        np.testing.assert_allclose(self.host.min((0, 1)), [-13.1, -23.1, -0.9], atol=0.001)
        np.testing.assert_allclose(self.host.max((0, 1)), [13.1, 23.2, 16.9], atol=0.001)
        self.assertEqual(set(self.builders), set(sorting.SIZES))
        self.assertEqual(set(self.builders), set(sorting.BOUNDS))
        self.assertEqual(set(self.rows), set(self.builders))
        self.assertEqual(len(self.builders), 3)
        for key, row in self.rows.items():
            with self.subTest(key=key):
                self.assertEqual(row["id"], key)
                self.assertFalse(row["glass"] or row["moving"])
                self.assertEqual(row["collision_triangles"], 0)
                self.assertFalse((self.folder / (key + "_c.glb")).exists())
                self.assertEqual(row["triangles"], len(self.skins[key]))
                self.assertTrue(30000 <= row["triangles"] <= 75000)
                digest = hashlib.sha256((self.folder / (key + ".glb")).read_bytes())
                self.assertEqual(digest.hexdigest(), row["signature"])

    def test_parcel_and_pavement(self):
        for key, t in self.skins.items():
            with self.subTest(key=key):
                width, depth, h = sorting.SIZES[key]
                survey.geometry(
                    t,
                    dict(
                        bounds_min=[-0.5 * width, -0.5 * depth, 0.0], bounds_max=[0.5 * width, 0.5 * depth, h]
                    ),
                    key,
                )
                measured = t.min((0, 1)), t.max((0, 1))
                np.testing.assert_allclose(measured, sorting.BOUNDS[key], rtol=0.0, atol=0.00002)
                # No silhouette sticks more than 45 cm past the loading hall.
                lo, hi = self.host.min((0, 1)), self.host.max((0, 1))
                self.assertTrue((measured[0][:2] >= lo[:2] - 0.45).all())
                self.assertTrue((measured[1][:2] <= hi[:2] + 0.45).all())
                # The kick plates remain inboard of the old roof footprint
                # and hug the wall within 8 cm, including the portal returns.
                low = t[t[:, :, 2].min(1) < 3.25]
                self.assertTrue((low.min((0, 1))[:2] >= [-13.08, -23.08]).all())
                self.assertTrue((low.max((0, 1))[:2] <= [13.08, 22.98]).all())
                self.assertGreater(low[:, :, 2].min(), 0.3)

    def test_room_portal_and_rear_airlock(self):
        for key, t in self.skins.items():
            for passage, lo, hi in (
                ("warehouse", [-11.999, -21.999, -0.03], [11.999, 21.999, 15.999]),
                ("freighter mouth", [-8.20, 18.3, -0.1], [8.20, 30.0, 10.60]),
                ("airlock", [-1.8, -27.0, -0.04], [1.8, -21.94, 3.25]),
            ):
                with self.subTest(key=key, passage=passage):
                    # Even the triangle bounding boxes stay clear.
                    self.assertEqual(len(survey.near(t, lo, hi)), 0)

    def test_exterior_atlas_covered(self):
        for key, t in self.skins.items():
            with self.subTest(key=key):
                header = survey.near(t, [-5.11, 23.2, 12.31], [5.11, 23.55, 15.09])
                for x in np.linspace(-5.1, 5.1, 19):
                    for z in np.linspace(12.325, 15.075, 8):
                        self.assertTrue(
                            survey.ray_hit(header, np.array((x, 23.203, z)), np.array((0.0, 0.342, 0.0))),
                            (x, z),
                        )

    def test_sealed_and_anchored(self):
        # Cull only the interior racks. All attachment points lie on one
        # of the outer walls, the portal or the top of the steel roof.
        t = self.host
        exterior = t[
            (np.abs(t[:, :, 0]).max(1) > 12.4)
            | (np.abs(t[:, :, 1]).max(1) > 22.4)
            | (t[:, :, 2].max(1) > 16.32)
        ]
        for key, t in self.skins.items():
            with self.subTest(key=key):
                self.assertTrue(closed_surfaces(t))
                labels = groups(t)
                for j in np.unique(labels):
                    part = t[labels == j]
                    self.assertTrue(survey.meets(exterior, part), part.min((0, 1)))
                for side in (-1.0, 1.0):
                    for y in (-16.0, -8.0, 0.0, 8.0, 16.0):
                        self.assertTrue(
                            survey.ray_hit(
                                t, np.array((side * 12.926, y, 9.31)), np.array((side * 0.614, 0.0, 0.0))
                            )
                        )

    def test_baked_materials_and_lights(self):
        for key, t in self.skins.items():
            with self.subTest(key=key):
                report = finish.materials(self.folder / (key + ".glb"))
                self.assertLessEqual(report["materials"], 12)
                self.assertGreaterEqual(report["wear_surfaces"], 6)
                self.assertEqual(report["emissives"], 1)
                row = self.rows[key]
                self.assertEqual(finish.fixtures(t, row), 2)
                self.assertEqual({int(np.sign(lamp["point"][0])) for lamp in row["lights"]}, {-1, 1})
                for lamp in row["lights"]:
                    self.assertGreater(lamp["point"][1], 23.0)
                    self.assertLess(lamp["aim"][2], -0.6)
                    self.assertGreater(lamp["aim"][1], 0.4)


if __name__ == "__main__":
    unittest.main()
