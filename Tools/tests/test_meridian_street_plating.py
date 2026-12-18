"""Exact road-profile, winding, service clearance and export checks for NEXT."""

from __future__ import annotations

import json
import math
import unittest
from unittest.mock import patch

import numpy as np

from ..sites.city_gen_v2 import build_meridian_next_chunks as ground
from ..sites.city_gen_v2 import publish_plating as publish
from ..sites.city_gen_v2 import street_plating as paving
from ..sites.city_gen_v2.streets.roads import Pavement
from ..sites.city_gen_v2.winter_garden import plan
from ..unreal.import_modular_kits import resolve_material_instance_path


class _Survey:
    """Record each original lane slab or curb with its corresponding faces."""

    def __init__(self):
        self.parents = []
        self.faces = []
        self.slots = set()
        self.ids = []
        self.lanes = []

    def accept(self, points, lane):
        self.parents.append([*points, points[0]] if len(points) == 3 else points)
        self.lanes.append(lane)

    def face(self, points, slot, collide=True):
        if not collide:
            self.slots.add(slot)
            for i in range(1, len(points) - 1):
                self.faces.append((points[0], points[i], points[i + 1]))
                self.ids.append(len(self.parents) - 1)


class _Course(paving._Course):
    def face(self, points, slot, collide=True):
        if collide and slot == self.slots["mn_street_road"]:
            self.mesh.accept(points, True)
        super().face(points, slot, collide)


def _edge(sheet, m, dipped, original=paving._edge):
    sheet.mesh.accept([sheet.a, sheet.b, sheet.c, sheet.d], False)
    original(sheet, m, dipped)


class StreetPlating(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chunks = json.loads(ground.DEFAULT_SPEC.read_bytes())["chunks"]
        cls.roads = paving.PlatedStreets(cls.chunks)

    def test_original_grade_and_face_coverage(self):
        """Verify every lane triangle, including tile seams and acute forks."""
        slots = set()
        count = 0
        with patch.object(paving, "_Course", _Course), patch.object(paving, "_edge", _edge):
            for chunk in self.chunks:
                with self.subTest(chunk=chunk["chunk_id"]):
                    rec = _Survey()
                    for road in chunk["streets"]:
                        self.roads.emit(rec, road, ground.SLOT_IDX)
                        count += 1
                    slots.update(rec.slots)
                    if rec.parents:
                        self.check_grade(rec)
        self.assertEqual(count, sum(len(c["streets"]) for c in self.chunks))
        self.assertGreater(count, 12000)
        names = {ground.SLOTS[i][0] for i in slots}
        self.assertFalse(names & {"mn_street_road", "mn_road_marking", "tactile_yellow"})
        self.assertTrue({"mer_gold_trim", "sub_emi_warm", "sub_emi_cyan", "mer_grate_steel"} <= names)
        for name in names:
            path = resolve_material_instance_path(name, "meridian_next_chunks_kit")
            self.assertNotEqual(path.split("/")[-1], "MI_PBR_AsphaltPad")
            self.assertNotEqual(path.split("/")[-1], "MI_PBR_CliffRock")

    def check_grade(self, rec):
        p = np.asarray(rec.faces)
        a, b, c, d = np.asarray(rec.parents).transpose(1, 0, 2)
        n = np.cross(b - a, c - a)
        m = np.cross(c - a, d - a)
        area = (n[:, 2] + m[:, 2]) * 0.5
        orient = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2]
        valid = np.abs(orient) > 1.0e-10
        self.assertTrue(np.isfinite(p).all())
        p, orient = p[valid], orient[valid]
        keys = np.asarray(rec.ids)[valid]
        new_backfaces = (orient < -1.0e-8) & (n[keys, 2] >= -1.0e-8) & (m[keys, 2] >= -1.0e-8)
        self.assertFalse(new_backfaces.any())

        # The source splits on A-C. Each replacement triangle must lie
        # entirely on one original plane plus a constant vertical offset.
        # One old fork has A=B and negative second winding. Keep it exact.
        s = np.cross(p.mean(1) - a[keys], (c - a)[keys])[:, 2]
        first = ((s * n[keys, 2] >= 0.0) & (np.abs(n[keys, 2]) > 1.0e-10)) | (np.abs(m[keys, 2]) < 1.0e-10)
        normal = np.where(first[:, None], n[keys], m[keys])
        h = ((p - a[keys, None]) * normal[:, None]).sum(2) / normal[:, 2, None]
        self.assertTrue(np.isfinite(h).all())
        self.assertLess(np.ptp(h, axis=1).max(), 1.0e-6)
        self.assertGreaterEqual(h.min(), -1.0e-6)
        self.assertLessEqual(h.max(), 0.025)
        grade = np.abs(h).max(1) < 1.0e-6
        cover = np.bincount(keys[grade], weights=orient[grade] * 0.5, minlength=len(area))
        # No holes or double-decking. Curbs retain their old solid face.
        np.testing.assert_allclose(cover, np.where(rec.lanes, area, 0.0), atol=1.0e-6, rtol=0.0)

    def test_bearing_seams_and_materials(self):
        # Commercial square where the road rises in both axes.
        self.assertIn((400.0, 880.0, 11.39), self.roads.hubs)
        self.assertIn((400.0, 880.0, 11.39), self.roads.places)
        for azimuth in (0.0, 0.11, 1.95):
            x, y = 20 * math.cos(azimuth), 20 * math.sin(azimuth)
            for width in (6.0, 10.0, 11.0):
                sheet = paving._Sheet(
                    None,
                    ((2.0, 3.0, 0.4), (x, y, 1.5), (x - width * 0.47, y + width, 1.7), (1.0, width, 0.019)),
                    width,
                )
                for u in (0.005, 0.15, 0.43, 0.9):
                    v = sheet.point(u, u, 0.0)
                    self.assertLess(math.dist(v, sheet.point(u, u - 1.0e-8, 0.0)), 1.0e-6)
                    self.assertLess(math.dist(v, sheet.point(u, u + 1.0e-8, 0.0)), 1.0e-6)
        materials = paving._Metals(ground.SLOT_IDX)
        for water in (False, True):
            profile = paving._section(materials, 10.0, water)
            self.assertEqual(profile[:2], ((0.54, materials.grate), (0.69, materials.housing)))
            self.assertEqual(profile[3], (2.98, materials.bronze))
            self.assertEqual(profile[5], (3.135, materials.blue if water else materials.gold))

    def test_winter_garden_crossing(self):
        row = np.array(
            [
                plan.world(x, plan.ROAD_Y + y, plan.ROAD)
                for x in np.linspace(4.372 - 1.92, 4.372 + 1.92, 11)
                for y in np.linspace(-10.97, 10.97, 437)
            ]
        )
        z = Pavement().sample(row[:, :2])
        self.assertLess(np.abs(z - row[:, 2]).max(), 0.0001)
        p = publish.garden.Part()
        publish.garden.curb.crossing(p)
        files = publish._Files()
        publish.piece(p, "wg01_crossing", files)
        self.assertEqual(
            files.data["wg01_crossing_c.glb"], (publish.garden.KIT / "wg01_crossing_c.glb").read_bytes()
        )


if __name__ == "__main__":
    unittest.main()
