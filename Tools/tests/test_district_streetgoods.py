"""Round-trip the small street kit at its front-edge placement datum."""

import hashlib
from math import cos, radians, sin
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import streetgoods
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.urban_blocks import kit


class StreetGoods(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.records = {}
        cls.art = {}
        cls.proxy = {}
        for role, builder in streetgoods.BUILDERS.items():
            mesh = kit.studio()
            builder(mesh)
            name = "ub49_streetgoods_" + role
            cls.records[role] = kit.export(mesh, name, cls.folder)
            cls.art[role] = verify.faces(cls.folder, name)
            cls.proxy[role] = verify.faces(cls.folder, name, True)

    def test_contract_and_export(self):
        roles = {"haul", "trolley", "return", "pails", "bundles", "bollard", "recycler", "service"}
        self.assertEqual(set(streetgoods.SIZES), roles)
        self.assertEqual(set(self.records), roles)
        for role, row in self.records.items():
            with self.subTest(role=role):
                self.assertEqual(row["id"], "ub49_streetgoods_" + role)
                self.assertFalse(row["lights"] or row["glass"] or row["moving"])
                self.assertEqual(row["triangles"], len(self.art[role]))
                self.assertEqual(row["collision_triangles"], len(self.proxy[role]))
                self.assertLessEqual(row["triangles"], 6000)
                self.assertLessEqual(row["collision_triangles"], 256)
                self.assertLessEqual(len(row["materials"]), 8)
                self.assertTrue(all(k.startswith(("MI_PBR_", "MI_NL41_")) for k in row["materials"]))
                path = self.folder / (row["id"] + ".glb")
                digest = hashlib.sha256(path.read_bytes())
                digest.update((self.folder / (row["id"] + "_c.glb")).read_bytes())
                self.assertEqual(row["signature"], digest.hexdigest())
                for slot, values in measure(path).items():
                    for field, count in values.items():
                        if field not in ("area_m2", "triangles"):
                            self.assertFalse(count, (slot, field, count))

    def test_front_edge_bounds_and_contact(self):
        for role, (w, d, h) in streetgoods.SIZES.items():
            with self.subTest(role=role):
                spec = dict(bounds_min=[-w / 2 + 0.01, 0.01, -0.03], bounds_max=[w / 2 - 0.01, d - 0.01, h])
                visible, body = self.art[role], self.proxy[role]
                for t in (visible, body):
                    verify.geometry(t, spec, role)
                    # The two pails and two groups of freight stand separately.
                    # Everything on either one must reach the paving through
                    # real triangle contact, including the loose fabric.
                    roots = groups(t)
                    self.assertEqual(len(np.unique(roots)), 2 if role in {"pails", "bundles"} else 1)
                    for root in np.unique(roots):
                        z = t[roots == root, :, 2]
                        self.assertTrue(np.any((z.min(1) < 0) & (z.max(1) > 0)))
                for bound in (np.min, np.max):
                    delta = abs(bound(body, axis=(0, 1)) - bound(visible, axis=(0, 1)))
                    self.assertTrue((delta < [0.06, 0.08, 0.10]).all(), delta)

    def test_cart_feet_and_underbody_clearance(self):
        for role, x, y, mid in [("haul", 0.749, 0.386, 0.54), ("trolley", 0.462, 0.303, 0.42)]:
            with self.subTest(role=role):
                for t in (self.art[role], self.proxy[role]):
                    for dx in (-x, x):
                        for dy in (-y, y):
                            foot = np.array([dx + 0.009, mid + dy, 0.03])
                            self.assertTrue(verify.ray_hit(t, foot, [0.0, 0.0, -0.06]))
                    lo, hi = np.array([-0.31, mid - 0.22, 0.0]), np.array([0.31, mid + 0.22, 0.103])
                    self.assertFalse(verify.intersects(verify.near(t, lo, hi), lo, hi))

    def test_sorting_chutes_are_recessed(self):
        # A mismatched starting corner between the hood and throat can
        # fold the visible triangles over an otherwise valid aperture.
        t = self.art["return"]
        angle = radians(27)
        n = np.array([0, -cos(angle), sin(angle)])
        up = np.array([0, sin(angle), cos(angle)])
        for x in (-0.288, 0.288):
            with self.subTest(x=x):
                mouth = np.array([x + 0.002, 0.23, 1.094]) + n * 0.07
                self.assertFalse(verify.ray_hit(t, mouth, -0.12 * n))
                self.assertTrue(verify.ray_hit(t, mouth, -0.16 * n))
                # A 10 cm vertical offset clears the can aperture alone.
                self.assertEqual(verify.ray_hit(t, mouth + up * 0.10, -0.064 * n), x > 0)


if __name__ == "__main__":
    unittest.main()
