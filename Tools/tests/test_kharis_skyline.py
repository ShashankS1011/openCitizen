"""Check Mos Karris roofs against real host geometry and the installed plazas."""
from __future__ import annotations

from collections import Counter
import json
from unittest import TestCase

import numpy as np

from .test_kharis_windworks import _attributes
from ..sites.city_gen_v2.kharis_skyline import build, layout
from ..sites.city_gen_v2.kharis_windworks import clearance
from ..unreal.import_kharis_skyline import REQUIRED
from ..world.orbital_decks.deck_survey import mesh


def section(t, at):
    """Intersections of the actual triangle edges and a horizontal plane."""
    a, b = t.reshape(-1, 3), np.roll(t, 1, 1).reshape(-1, 3)
    keep = (a[:, 2] <= at) & (b[:, 2] > at)
    a, b = a[keep], b[keep]
    return a + (at-a[:, 2:])/(b[:, 2:]-a[:, 2:])*(b-a)


class MosKarrisSkyline(TestCase):
    @classmethod
    def setUpClass(cls):
        if not build.KIT.exists() and not build.OUT.exists():
            raise unittest.SkipTest("Generate the optional Mos Karris skyline first")
        cls.parts = build.installed(build.KIT)
        cls.plan = json.loads(build.OUT.read_text())

    def test_uv_normals_palette_and_proxy(self):
        self.assertEqual({r["id"] for r in self.parts}, REQUIRED)
        for r in self.parts:
            name = r["id"]
            with self.subTest(name=name):
                self.assertFalse(r["moving"] or r["glass"])
                self.assertLessEqual(len(r["materials"]), 16)
                self.assertLess(r["collision_triangles"], r["triangles"])
                for suffix in (".glb", "_c.glb"):
                    t, n, uv, c = (np.concatenate(x) for x in zip(*_attributes(build.KIT/(name+suffix))))
                    self.assertTrue(np.all(c[:, :, 3] == 255))
                    np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1., atol=2.e-6)
                    face = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
                    area = np.linalg.norm(face, axis=1)
                    self.assertGreater(area.min(), 1.e-9)
                    agreement = np.einsum("ijk,ik->ij", n, face/area[:, None])
                    self.assertGreater(agreement.min(), .12)
                    u, v = uv[:, 1]-uv[:, 0], uv[:, 2]-uv[:, 0]
                    self.assertGreater(np.min(abs(u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0])/area), .05)

    def test_installed_roof_collars(self):
        # Align the paired mesh floors, then slice the existing roof at that
        # level. A tall thin ornament alone cannot support a wide building.
        street = clearance.survey.survey()
        models = self.plan["block_part_ids"]
        support = {}
        for row, seat in zip(self.plan["instances"], self.plan["anchors"]):
            i, pid = seat[:2]
            model = street.rows[i][0]
            self.assertEqual(street.ids[model], pid)
            self.assertEqual(row[2:4], seat[2:4])
            self.assertEqual(row[5], seat[5])
            scale = seat[8] if len(seat) == 9 else 1.
            name = models[row[0]]
            with self.subTest(mount=i, part=name):
                lo = []
                for suffix in (".glb", "_c.glb"):
                    t = mesh(build.KIT/(name+suffix))
                    lo.append(float(t[:, :, 2].min()))
                self.assertAlmostEqual(lo[0], lo[1], places=4)
                at = round((row[4]-seat[4]+lo[0]+.013)/scale, 4)
                key = (model, at)
                if key not in support:
                    footprint = section(mesh(street.files[model]), at)[:, :2]
                    support[key] = footprint
                # Test support in each of eight directions, in the host frame.
                xy = support[key]*scale
                angles = np.arange(8)*np.pi/4
                bearings = np.stack((np.cos(angles), np.sin(angles)), axis=0)
                self.assertGreater(len(xy), 8)
                self.assertGreater(float(np.max(xy@bearings, axis=0).min()), 1.04)

    def test_placement_and_reserved_approaches(self):
        report = {}
        self.assertEqual(self.plan, build.layer(build.KIT, report))
        anchors = self.plan["anchors"]
        self.assertEqual(len(anchors), len(self.plan["instances"]))
        self.assertEqual(len({r[0] for r in anchors}), 109)
        self.assertEqual(len(report["groups"]), 7)
        self.assertGreaterEqual(report["tested_envelopes"], 19491)
        self.assertGreaterEqual(report["exclusions"], 18)
        self.assertTrue(set(layout.HEADS) <= {q[0] for q in anchors})
        self.assertEqual(Counter(a[1] for a in anchors)[layout.WALL], 11)
        self.assertEqual(len({r[0] for r in self.plan["instances"]}), 10)
