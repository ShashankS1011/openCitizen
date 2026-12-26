"""Terrace collision must agree with the precinct the buildings sit on."""

from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
import json
import unittest

import shapely as s

from Tools.sites.city_gen_v2.districts import terrace_rings
from Tools.sites.city_gen_v2.quarters import survey


class TerraceRings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads(survey.GEOMETRY.read_bytes())
        blocks, shapes = survey.terraces(cls.world)
        cls.expected = {
            q["block_id"]: mask for q, mask in zip(blocks, shapes, strict=True)
        }
        cls.raw = {q["block_id"]: q for q in blocks}

    def test_all_rendered_parcels_match_survey_and_preserve_feature_identity(self):
        grouped = defaultdict(list)
        changes = set()
        for old in self.world["chunks"]:
            new = terrace_rings.repair_chunk(old)
            for key in old.keys() - {"terraces"}:
                self.assertIs(new[key], old[key])
            self.assertIs(terrace_rings.repair_chunk(new), new)
            for sheet in new.get("terraces", ()):
                i = sheet["block_id"]
                if sheet is not self.raw[i]:
                    changes.add(i)
                self.assertEqual(sheet["z"], self.raw[i]["z"])
                self.assertEqual(
                    sheet.get("skirt_depth_m"), self.raw[i].get("skirt_depth_m")
                )
                ring = s.Polygon(sheet["poly"])
                self.assertTrue(ring.is_valid and ring.exterior.is_ccw)
                cells = [
                    s.Polygon([sheet["poly"][k] for k in tri]) for tri in sheet["tris"]
                ]
                self.assertTrue(all(t.exterior.is_ccw and t.area > 0 for t in cells), i)
                self.assertAlmostEqual(
                    sum(t.area for t in cells), ring.area, places=5, msg=str(i)
                )
                self.assertLess(
                    s.symmetric_difference(s.union_all(cells), ring).area, 1e-5, i
                )
                grouped[i].append(ring)
        self.assertEqual(set(grouped), self.expected.keys())
        self.assertEqual(len(changes), 156)
        for i, p in self.expected.items():
            self.assertLess(
                s.symmetric_difference(p, s.union_all(grouped[i])).area, 1e-5, i
            )
        # Never prune the smaller component of a divided parcel because of area.
        for i in (65, 266, 1172, 1180, 1211):
            self.assertEqual(len(grouped[i]), 2)

    def test_footway_and_carriageway_clear_at_both_difficult_sites(self):
        for lot, x, y in (
            (111, 1115.15, 491.14),
            (703, -375.338, 703.736),
            (958, 1805.426, 871.265),
        ):
            t = self.raw[lot]
            p = s.Point(x, y)

            def caps(sheet):
                ring = sheet["poly"]
                return s.union_all(
                    [s.Polygon([ring[j] for j in face]) for face in sheet["tris"]]
                )

            self.assertTrue(caps(t).covers(p), lot)
            for part in terrace_rings.repair(t):
                self.assertFalse(caps(part).covers(p), lot)

    def test_preserve_unselected_and_clean_sheets(self):
        original = deepcopy(self.raw[111])
        valid = self.raw[1]
        chunk = dict(terraces=[original, valid])
        self.assertIs(terrace_rings.repair_chunk(chunk, []), chunk)
        out = terrace_rings.repair_chunk(chunk, {111})
        self.assertEqual(original, self.raw[111])
        self.assertIs(out["terraces"][1], valid)
        self.assertIsNot(out["terraces"][0], original)

    def test_cannot_pave_over_an_authored_station_cut(self):
        saved = dict(self.raw[1], cut_surface=[])
        self.assertIs(terrace_rings.repair(saved)[0], saved)
        with self.assertRaisesRegex(ValueError, "aperture"):
            terrace_rings.repair(dict(self.raw[703], cut_surface=[]))
        with self.assertRaisesRegex(ValueError, "Empty parcel"):
            terrace_rings.repair(
                dict(self.raw[1], poly=[[1, 1], [2, 2], [3, 3]], tris=[[0, 1, 2]])
            )
