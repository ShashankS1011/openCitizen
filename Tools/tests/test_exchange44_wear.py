"""Geometry fixtures for the weather halls' tiered wear masks."""

from __future__ import annotations

import unittest

import numpy as np
from scipy.spatial import cKDTree

from ..sites.city_gen_v2.canal_bark import read
from ..sites.city_gen_v2.chunk_mesh import _GLB
from ..sites.city_gen_v2.exchange44 import catalogue as cat
from ..sites.city_gen_v2.exchange44 import forms, kit, wear


def hinge(z, width=0.03):
    # A seam between two strips. Even the positions have independent
    # indices, as they do after a UV or hard normal split in the GLB.
    p = np.array(
        [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, width, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, z)]
    )
    normal = np.array([(0.0, 0.0, 1.0)] * 3 + [(0.0, np.sign(z), 0.0)] * 3)
    return p, normal, np.arange(6)


class TestExchangeWear(unittest.TestCase):
    def test_signed_fold_and_sheet_falloff(self):
        convex = wear.folds(*hinge(-0.03))
        concave = wear.folds(*hinge(0.03))
        self.assertGreater(convex[[0, 1, 3, 4], 0].min(), 0.65)
        self.assertGreater(concave[[0, 1, 3, 4], 1].min(), 0.61)
        self.assertFalse(convex[:, 1].any() or concave[:, 0].any())
        self.assertFalse(convex[[2, 5]].any() or concave[[2, 5]].any())
        self.assertLess(wear.folds(*hinge(-0.35, 0.35))[:, 0].max(), 0.12)
        p, n, idx = hinge(-0.03)
        p[3:, 1] += 0.002
        self.assertFalse(wear.folds(p, n, idx).any())
        p, n, idx = hinge(-0.03)
        self.assertFalse(wear.folds(p, n, np.r_[idx, idx[:3]]).any())

    def test_only_surrounding_fittings_create_sheltered_wear(self):
        p = np.array([[0.0, 0.0, 0.0]])
        n = np.array([[0.0, 0.0, 1.0]])
        cloud = np.array(
            [(0.0, 0.0, 0.0), (0.057, 0.0, 0.0), (-0.057, 0.0, 0.0), (0.0, 0.057, 0.0), (0.0, -0.057, 0.0)]
        )
        self.assertFalse(wear.shelter(p, n, cKDTree(cloud)).any())
        self.assertFalse(wear.shelter(p, n, cKDTree(cloud - 0.067 * n)).any())
        self.assertGreater(wear.shelter(p, n, cKDTree(cloud + 0.067 * n))[0], 0.98)

    def test_only_color_bytes_change_and_pass_is_idempotent(self):
        chart = _GLB("coupon")
        tri = hinge(-0.03)[0].reshape(-1, 3, 3).astype("f4")
        for name in ("wear", "neutral", "protected"):
            chart.primitive(tri, (name, (0.8, 0.27, 0.33)))
        buffers = chart.doc["bufferViews"]
        primitives = chart.doc["meshes"][0]["primitives"]
        flags = np.zeros(len(chart.blob), bool)
        for p in primitives[:2]:
            a = chart.doc["accessors"][p["attributes"]["COLOR_0"]]
            b = buffers[a["bufferView"]]
            flags[b["byteOffset"] : b["byteOffset"] + b["byteLength"]] = True
        before = np.frombuffer(chart.blob, dtype="u1").copy()
        strengths = {"wear": (0.4, 0.4), "neutral": None}
        wear.bake(chart, strengths)
        after = np.frombuffer(chart.blob, dtype="u1").copy()
        np.testing.assert_array_equal(before[~flags], after[~flags])
        self.assertTrue((before[flags] != after[flags]).any())
        wear.bake(chart, strengths)
        np.testing.assert_array_equal(after, np.frombuffer(chart.blob, dtype="u1"))

    def test_archive_limits_and_preview_colours(self):
        expected = dict(forms.STOCK + forms.SURFACES)
        for h in cat.HALLS:
            observed = np.zeros(2)
            area = 0.0
            for mat, attrs, idx in read(kit.DEST / (h.id + ".glb")):
                name = mat["name"]
                c = attrs["COLOR_0"]
                self.assertTrue((c[:, 3] == 255).all())
                if not name.startswith("MI_PBR_"):
                    continue
                np.testing.assert_allclose(mat["pbrMetallicRoughness"]["baseColorFactor"][:3], expected[name])
                limits = kit.FINISH[name]
                if limits is None:
                    self.assertTrue((c == 255).all(), name)
                    continue
                self.assertFalse(c[:, 2].any(), name)
                self.assertTrue((c[:, :2].max(0) <= np.rint(255.0 * np.array(limits))).all(), name)
                ids = idx.reshape(-1, 3)
                p = attrs["POSITION"][ids]
                weights = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
                observed += weights @ c[ids, :2].mean(1)
                area += weights.sum()
            average = observed / (255.0 * area)
            self.assertTrue(((average > 0.005) & (average < 0.1)).all(), (h.id, average))


if __name__ == "__main__":
    unittest.main()
