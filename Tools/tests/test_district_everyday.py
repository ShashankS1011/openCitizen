"""The everyday street kit: contracts, contact and what people can do at it."""

from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import everyday, layers
from Tools.sites.city_gen_v2.districts.boroughs import furnish, modules
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.urban_blocks import kit


class Everyday(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.rows, cls.art, cls.body = {}, {}, {}
        for role, build in everyday.BUILDERS.items():
            m = kit.studio()
            build(m)
            name = everyday.name(role)
            cls.rows[role] = kit.export(m, name, cls.folder)
            cls.art[role] = verify.faces(cls.folder, name)
            cls.body[role] = verify.faces(cls.folder, name, True)

    def test_editions_keep_the_contract_of_their_role(self):
        sizes = dict(everyday.SIZES, bundles=modules.streetgoods.SIZES["bundles"])
        for role, rows in everyday.EDITIONS.items():
            w, d, h = sizes[role]
            for edition, build in rows.items():
                with self.subTest(role=role, edition=edition):
                    key = everyday.name(role, edition)
                    self.assertEqual(modules.family(key), role)
                    self.assertIs(everyday.builder(key), build)
                    m = kit.studio()
                    build(m)
                    row = kit.export(m, key, self.folder)
                    self.assertFalse(row["lights"])
                    self.assertLessEqual(row["triangles"], 8000)
                    self.assertTrue(0 < row["collision_triangles"] <= 400)
                    self.assertLessEqual(len(row["materials"]), 10)
                    for slot, values in measure(self.folder / (key + ".glb")).items():
                        for field, count in values.items():
                            if field not in ("area_m2", "triangles"):
                                self.assertFalse(count, (slot, field, count))
                    spec = dict(bounds_min=[-w / 2 + 0.005, 0.005, -0.06], bounds_max=[w / 2 - 0.005, d - 0.005, h])
                    art = verify.faces(self.folder, key)
                    for t in (art, verify.faces(self.folder, key, True)):
                        verify.geometry(t, spec, key)
                    roots = groups(art)
                    for root in np.unique(roots):
                        z = art[roots == root, :, 2]
                        self.assertTrue(z.min() < 0 < z.max(), (z.min(), z.max(), art[roots == root].mean((0, 1))))
                    self.body[key] = verify.faces(self.folder, key, True)
                    if role in everyday.SLOTS:
                        self.assertTrue(0.62 <= self._top(key, 0.0, 0.49) <= 0.92)
                        for _, p, height, _, _, _ in everyday.SLOTS[role]:
                            self.assertAlmostEqual(self._top(key, *p), height, delta=0.03)

    def test_contract(self):
        self.assertEqual(set(everyday.SIZES), set(everyday.BUILDERS))
        for role, row in self.rows.items():
            with self.subTest(role=role):
                self.assertFalse(row["lights"])
                self.assertLessEqual(row["triangles"], 6000)
                self.assertLessEqual(row["collision_triangles"], 256)
                self.assertGreater(row["collision_triangles"], 0)
                self.assertLessEqual(len(row["materials"]), 10)
                self.assertTrue(all(k.startswith(("MI_PBR_", "MI_NL41_")) for k in row["materials"]))
                for slot, values in measure(self.folder / (row["id"] + ".glb")).items():
                    for field, count in values.items():
                        if field not in ("area_m2", "triangles"):
                            self.assertFalse(count, (slot, field, count))

    def test_everything_stands_on_the_paving(self):
        for role, (w, d, h) in everyday.SIZES.items():
            spec = dict(bounds_min=[-w / 2 + 0.005, 0.005, -0.06], bounds_max=[w / 2 - 0.005, d - 0.005, h])
            with self.subTest(role=role):
                for t in (self.art[role], self.body[role]):
                    verify.geometry(t, spec, role)
                roots = groups(self.art[role])
                for root in np.unique(roots):
                    z = self.art[role][roots == root, :, 2]
                    self.assertTrue(z.min() < 0 < z.max())

    def _top(self, role, x, y, above=2.5):
        """Height of the first solid surface under a point."""
        lo, hi = 0.0, above
        t = self.body[role]
        self.assertTrue(verify.ray_hit(t, np.array([x, y, above]), np.array([0, 0, -above - 0.1])))
        for _ in range(14):
            mid = 0.5 * (lo + hi)
            if verify.ray_hit(t, np.array([x, y, above]), np.array([0, 0, mid - above])):
                lo = mid
            else:
                hi = mid
        return hi

    def test_cart_bed_is_level_and_open_where_a_box_goes(self):
        (_, stand, _, _, _, kind), = everyday.SLOTS["flatcart"]
        self.assertEqual(kind, "haul")
        heights = [self._top("flatcart", stand[0] + dx, stand[1] + 0.575 + dy)
                   for dx in (-0.26, 0.0, 0.26) for dy in (-0.17, 0.0, 0.17)]
        self.assertLess(max(heights) - min(heights), 0.015)
        self.assertTrue(0.22 < min(heights) < 0.98)

    def test_repair_plate_is_flat_at_working_height(self):
        (_, stand, _, _, _, kind), = everyday.SLOTS["cabinet"]
        self.assertEqual(kind, "repair")
        for x in (-0.16, 0.0, 0.16):
            for z in (1.12, 1.25, 1.39):
                eye = np.array([x, stand[1], z])
                self.assertFalse(verify.ray_hit(self.body["cabinet"], eye, np.array([0, 0.36, 0.0])))
                self.assertTrue(verify.ray_hit(self.body["cabinet"], eye, np.array([0, 0.56, 0.0])))

    def test_game_table_suits_two_seated_people(self):
        self.assertTrue(0.62 <= self._top("gameboard", 0.0, 0.49) <= 0.92)
        for _, p, height, _, _, _ in everyday.SLOTS["gameboard"]:
            self.assertAlmostEqual(self._top("gameboard", *p), height, delta=0.03)
            self.assertTrue(0.15 <= abs(p[0]) - 0.355 <= 0.40)

    def test_boroughs_know_every_fitting(self):
        used = {q for rows in (*furnish.STRINGS.values(), furnish.DELIVERIES) for r in rows for q in r}
        used |= {q for r in furnish.STANDINS.values() for q in r}
        self.assertLessEqual(set(everyday.SIZES), used)
        self.assertLessEqual(used, set(modules.SIZES))
        for role in everyday.SIZES:
            self.assertEqual(modules.family(everyday.name(role)), role)


class Layers(unittest.TestCase):
    def doc(self):
        a = [["ub49_a", [0, 0, 0, 0]], ["ub49_b", [1, 0, 0, 0]]]
        span = [["ub49_span_x", [0, 0, 9, 0]]]
        tag = dict(name="boroughs", first=1, count=1, sha256=layers.digest(a[1:]))
        return dict(placements=a + span, layers=[tag])

    def test_signed_slice(self):
        doc = self.doc()
        self.assertEqual(layers.verify(doc), 2)
        doc["placements"][1][1][0] = 1.5
        with self.assertRaisesRegex(ValueError, "Changed street layer"):
            layers.verify(doc)

    def test_strip_takes_only_its_own_parts(self):
        doc = self.doc()
        doc["layers"][0]["parts"] = ["ub49_b"]
        doc["parts"] = [dict(id="ub49_a"), dict(id="ub49_b")]
        layers.strip(doc)
        self.assertEqual([k for k, _ in doc["placements"]], ["ub49_a", "ub49_span_x"])
        self.assertEqual(doc["parts"], [dict(id="ub49_a")])
        self.assertNotIn("layers", doc)

    def test_nothing_follows_the_bridges(self):
        doc = self.doc()
        doc["placements"].append(["ub49_c", [0, 0, 0, 0]])
        with self.assertRaisesRegex(ValueError, "Bridges"):
            layers.verify(doc)


if __name__ == "__main__":
    unittest.main()
