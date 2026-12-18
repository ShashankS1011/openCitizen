"""Read the GLBs shipped to the editor, including the annular collision mesh."""

from __future__ import annotations

from collections import Counter
from itertools import pairwise
import math
import unittest

import numpy as np

from ..qa.mesh_uv_report import measure
from ..sites.city_gen_v2.canal_bark import read
from ..sites.city_gen_v2.corona48 import catalogue as cat, kit
from ..sites.city_gen_v2.streets.survey import rays
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_meridian_foundry as importer
from ..world.orbital_decks.clearance import intersects


def glb(key, solid=False):
    return kit.DEST / (key + ("_c" if solid else "") + ".glb")


def near(t, lo, hi):
    return t[((t.max(1) >= lo) & (t.min(1) <= hi)).all(1)]


def contact(t, start, end):
    a, b = np.asarray(start), np.asarray(end)
    hits = rays(t, a, b)
    if not len(hits):
        raise AssertionError(f"No contact between {a} and {b}")
    return a + hits.min() * (b - a)


def segments(path):
    """Rotate the actual triangles into the repeated shoulder clearance box."""
    width = path["width_m"] * 0.5
    for a, b in pairwise(path["points"]):
        d = np.subtract(b, a)
        distance = np.linalg.norm(d)
        u = d / distance
        v = np.array([u[1], -u[0], 0.0])
        matrix = np.column_stack((u, v, [0.0, 0.0, 1.0]))
        yield np.asarray(a), matrix, [0.0, -width, 0.0001], [distance, width, path["height_m"]]


class TestFoundry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = {p["id"]: p for p in importer.validate(kit.DEST, placement=cat.inventory())}
        cls.geometry = {
            (key, solid): read_triangles(glb(key, solid).read_bytes())
            for key in cls.parts
            for solid in (True, False)
        }

    def test_inventory(self):
        self.assertEqual(importer.KIT, kit.DEST)
        self.assertEqual(set(self.parts), {cat.CORE, cat.RING})
        for item in self.parts.values():
            for field, value in cat.entry(item["id"]).items():
                self.assertEqual(item[field], value)
        broken = cat.inventory()
        broken["parts"][1]["exits"][1]["point"][2] += 0.08
        with self.assertRaisesRegex(ValueError, "layout"):
            importer.validate(kit.DEST, placement=broken)
        names = {m for p in self.parts.values() for m in p["materials"]} - set(cat.HEAT)
        names.add(importer.AMBER)
        importer.validate(kit.DEST, names)
        with self.assertRaisesRegex(ValueError, "Missing|not present"):
            importer.validate(kit.DEST, names - {importer.AMBER})

    def test_site_envelope(self):
        for (key, solid), t in self.geometry.items():
            item = self.parts[key]
            self.assertEqual(len(t), item["collision_triangles" if solid else "triangles"])
            np.testing.assert_allclose(t.min((0, 1)), item["bounds_min"], atol=0.00001)
            np.testing.assert_allclose(t.max((0, 1)), item["bounds_max"], atol=0.00001)
            r = np.linalg.norm(t[:, :, :2], axis=2)
            self.assertLessEqual(r.max(), item["radius_m"] + 0.00001)
            if key == cat.RING:
                self.assertGreaterEqual(t[:, :, 2].min(), 4.34999)
                self.assertGreaterEqual(r[t[:, :, 2] >= cat.DECK - 0.02].min(), cat.INNER - 0.00001)
            else:
                self.assertLessEqual(r.max(), 5.18001)
                self.assertAlmostEqual(float(t[:, :, 2].max()), 21.36, places=4)

    def test_full_width_routes(self):
        """Both elbows and openings must admit players side by side."""
        record = self.parts[cat.RING]
        loop, *spurs = record["routes"]
        self.assertEqual(len(spurs), 4)
        self.assertEqual(loop["points"][0], loop["points"][-1])
        for path, gate in zip(spurs, record["exits"]):
            self.assertIn(path["points"][0], loop["points"])
            self.assertEqual(path["points"][-1], gate["point"])
            self.assertEqual(gate["width_m"], 3.6)
        for solid in (True, False):
            t = self.geometry[cat.RING, solid]
            t = t[t[:, :, 2].max(1) > cat.DECK + 0.0001]
            for path in record["routes"]:
                for a, matrix, lo, hi in segments(path):
                    local = (t - a) @ matrix
                    self.assertFalse(intersects(local, lo, hi), (solid, path["role"], a))

    def test_walking_height_and_bridge_handoffs(self):
        for solid in (True, False):
            t = self.geometry[cat.RING, solid]
            floor = t[(t[:, :, 2].min(1) <= cat.DECK + 0.001) & (t[:, :, 2].max(1) > cat.DECK - 0.085)]

            def check(xy):
                point = contact(floor, [*xy, 5.35], [*xy, 5.079])
                self.assertLessEqual(abs(point[2] - cat.DECK), 0.00002 if solid else 0.054)

            for angle in range(120):
                for r in (5.66, cat.LANE, 8.044):
                    check(cat.pt(r, 3 * angle + 0.249, cat.DECK)[:2])
            for i in range(4):
                direction = np.array(cat.pt(1.0, i * 90, 0.0)[:2])
                tangent = np.roll(direction, 1) * np.array([1.0, -1.0])
                for y in np.linspace(-1.799, 1.799, 21):
                    check(direction * (cat.CHORD - 0.003) + tangent * y)
                    check(direction * (cat.CHORD - 0.372) + tangent * y)
                # No projected obstruction on the far side of the mating plane.
                self.assertLessEqual((t[:, :, :2] @ direction).max(), cat.CHORD + 0.00001)

    def test_no_unprotected_gaps_in_gallery(self):
        for solid in (True, False):
            t = self.geometry[cat.RING, solid]
            height = cat.DECK + cat.GUARD - 0.026
            beam = t[(t[:, :, 2].min(1) <= height) & (t[:, :, 2].max(1) >= height)]
            for i in range(360):
                a = i + 0.314
                start = cat.pt(cat.LANE, a, height)
                inner = contact(beam, start, cat.pt(4.9, a, height))
                self.assertTrue(5.30 < math.hypot(*inner[:2]) < 5.55)
                if 14.1 < a % 90 < 75.9:
                    outer = contact(beam, start, cat.pt(8.8, a, height))
                    self.assertTrue(8.14 < math.hypot(*outer[:2]) < 8.52)

    def test_saddles_contact_the_four_bearings(self):
        # Scan overlapping spans on each diagonal, well away from the cup.
        for solid in (True, False):
            core, ring = self.geometry[cat.CORE, solid], self.geometry[cat.RING, solid]
            for a in range(45, 360, 90):

                def edge(t, low, high):
                    begin = np.array(cat.pt(low, a, 4.581))
                    end = np.array(cat.pt(high, a, 4.581))
                    target = near(t, np.minimum(begin, end) - 0.0001, np.maximum(begin, end) + 0.0001)
                    return math.hypot(*contact(target, begin, end)[:2])

                self.assertLess(edge(ring, 3.78, 5.37), edge(core, 5.28, 3.86))

    def test_fixture_origins_and_emissive_sources(self):
        for key, part in self.parts.items():
            self.assertEqual(len(part["lights"]), 4)
            t = self.geometry[key, False]
            for lamp in part["lights"]:
                aim, axis = np.array(lamp["aim"]), np.array(lamp["axis"])
                self.assertLess(abs(np.dot(aim, axis)), 0.000001)
                for vec in (aim, axis):
                    self.assertAlmostEqual(float(np.linalg.norm(vec)), 1.0)
                p = np.array(lamp["point"])
                self.assertFalse(intersects(t, p - 0.002, p + 0.002))
                # Each lamp is just in front of the actual grille or diffuser.
                local = near(t, p - 0.76, p + 0.76)
                hit = contact(local, p, p - 0.76 * aim)
                self.assertLess(np.linalg.norm(hit - p), 0.43 if key == cat.CORE else 0.05)
                self.assertEqual(len(rays(local, p, p + 0.57 * aim)), 0)

    def test_visual_coverage_and_wear(self):
        for key in self.parts:
            path = glb(key)
            report = sum(measure(path).values(), Counter())
            self.assertEqual(report["triangles"], self.parts[key]["triangles"])
            for field in ("flat_xyz", "missing_uv", "flat_uv", "nanite_flat", "nanite_reversed"):
                self.assertEqual(report[field], 0, (key, field))
            for material, arrays, _ in read(path):
                name = material["name"]
                self.assertIn("COLOR_0", arrays)
                c = arrays["COLOR_0"]
                self.assertTrue(np.all(c[:, 3] == 255))
                if kit.FINISH.get(name):
                    self.assertEqual(c[:, 2].max(), 0)
                    if name in ("MI_PBR_SCHull_TitaniumSlate", "MI_PBR_BrushedTitanium"):
                        self.assertGreater(c[:, 0].max(), 47)
                        self.assertGreater(c[:, 1].max(), 36)
                if name in cat.HEAT:
                    np.testing.assert_array_equal(c[0, :3], np.rint(np.array(cat.HEAT[name][2]) * 255))


if __name__ == "__main__":
    unittest.main()
