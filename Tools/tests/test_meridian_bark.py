"""Protect the surveyed linden, its garden footprint and the two materials."""

from hashlib import sha256
import unittest

import numpy as np

from ..sites.city_gen_v2 import canal_bark as b
from ..unreal import import_meridian_bark as editor
from .test_meridian_canopy import cross, primitives


def section(t, level):
    """Horizontal cut of the stem in glTF coordinates. Y is up."""
    a = t.reshape(-1, 3)
    d = np.roll(t, -1, axis=1).reshape(-1, 3)
    hit = (a[:, 1] < level) != (d[:, 1] < level)
    a = a[hit].astype(float)
    step = d[hit] - a
    pts = a + step * ((level - a[:, 1]) / step[:, 1])[:, None]
    return pts[:, [0, 2]].reshape(-1, 2, 2)


def clearance(edges, points):
    """Signed distance in metres. Positive winding-independent inside test."""
    start = edges[:, 0]
    v = edges[:, 1] - start
    delta = points[:, None, :] - start
    along = np.sum(delta * v, axis=-1)
    t = np.clip(along / np.maximum(np.sum(v * v, axis=-1), 1.0e-20), 0.0, 1.0)
    distance = np.linalg.norm(delta - t[:, :, None] * v, axis=-1).min(1)
    crossings = (delta[:, :, 1] > 0.0) != (delta[:, :, 1] > v[:, 1])
    right = (delta[:, :, 1] * v[:, 0] - delta[:, :, 0] * v[:, 1]) * v[:, 1] > 0.0
    inside = np.count_nonzero(crossings & right, axis=1) % 2 == 1
    return np.where(inside, distance, -distance)


class MeridianBark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.part = editor.validate(b.KIT, b.COLLISION.parent)
        cls.leaves, cls.bark = primitives(b.KIT / (b.PART + ".glb"))
        cls.old_leaves, cls.old_bark = primitives(b.SOURCE)
        cls.graft = len(cls.bark["POSITION"]) - len(cls.old_bark["POSITION"]) + b.GRAFT
        cls.stem = cls.bark["POSITION"][: cls.graft - b.LANDINGS]

    def test_release_and_shared_collision(self):
        self.assertEqual(self.part["materials"], [b.LEAF, b.MI])
        self.assertEqual(sha256(b.SOURCE.read_bytes()).hexdigest(), b.BASE)
        self.assertEqual(self.part["triangles"], len(self.leaves["POSITION"]) + len(self.bark["POSITION"]))
        self.assertLess(self.part["triangles"], 124000)
        (proxy,) = primitives(b.COLLISION)
        np.testing.assert_array_equal(proxy["POSITION"], self.old_bark["POSITION"][: b.STEM])
        # The improved trunk is strictly visual. The published branch and
        # leaf surfaces, charts, normals and indices remain unmodified.
        for k, old in self.old_leaves.items():
            np.testing.assert_array_equal(self.leaves[k], old)
        for k, old in self.old_bark.items():
            np.testing.assert_array_equal(self.bark[k][self.graft :], old[b.GRAFT :])
        for f in (np.min, np.max):

            def bound(mesh):
                return f(np.concatenate((self.leaves["POSITION"], mesh["POSITION"])), axis=(0, 1))

            np.testing.assert_array_equal(bound(self.bark), bound(self.old_bark))
        for scan in (editor.COLOR, editor.NORMAL):
            self.assertTrue((b.crowns.ROOT / "Content" / (scan.removeprefix("/Game/") + ".uasset")).is_file())

    def test_rebuild(self):
        old, new = b.replacement()
        for installed, (_, values, index) in ((self.leaves, old), (self.bark, new)):
            for name, a in values.items():
                np.testing.assert_allclose(installed[name], a[index.reshape(-1, 3)], rtol=0.0, atol=1.0e-6)

    def test_closed_flare(self):
        # Weld only identical positions. Each directed edge must have
        # one reverse. A pocket or hidden duplicate inside the stump fails.
        p, i = np.unique(self.stem.reshape(-1, 3), axis=0, return_inverse=True)
        indices = i.reshape(-1, 3)
        a, b1 = indices.ravel(), np.roll(indices, -1, axis=1).ravel()
        directed = np.sort(a * len(p) + b1)
        self.assertTrue(np.all(np.diff(directed) > 0))
        np.testing.assert_array_equal(directed, np.sort(b1 * len(p) + a))
        self.assertEqual(len(p) - len(a) // 2 + len(self.stem), 2)
        self.assertAlmostEqual(float(p[:, 1].min()), -0.16, 6)
        self.assertLess(np.linalg.norm(p[:, [0, 2]], axis=1).max(), 0.79)

    def test_branch_connections(self):
        t = self.bark["POSITION"]
        limbs = t[self.graft : self.graft + 204 * b.BOUGHS].reshape(-1, 204, 3, 3)
        for p in limbs[:, :14:2, 0].reshape(-1, 3):
            margin = clearance(section(self.stem, p[1]), p[[0, 2]][None])
            self.assertGreater(float(margin[0]), 0.008)
        # Recessed caps share the exact five edges of their terminal fork.
        caps = t[self.graft - b.LANDINGS : self.graft].reshape(-1, 5, 3, 3)
        np.testing.assert_array_equal(caps[:, :, 2], limbs[:, 84:94:2, 0])
        np.testing.assert_array_equal(caps[:, :, 1], limbs[:, 84:94:2, 1])
        for cap, limb in zip(caps, limbs):
            joint = limb[70:84:2, 2].mean(0)
            toward = limb[70:84:2, 0].mean(0) - joint
            np.testing.assert_allclose(
                cap[0, 0], joint + 0.017 * toward / np.linalg.norm(toward), rtol=0.0, atol=1.0e-6
            )

    def test_collision_fit(self):
        old = self.old_bark["POSITION"][: b.STEM]
        for h in np.linspace(0.38, 2.43, 28):
            for visual, reference in ((self.stem, old), (old, self.stem)):
                residual = clearance(section(reference, h), section(visual, h).reshape(-1, 2))
                self.assertLess(abs(residual).max(), 0.09 if h < 0.72 else 0.03)

    def test_charts_and_orientation(self):
        t = self.bark["POSITION"]
        uv = self.bark["TEXCOORD_0"].astype(np.float16).astype(float)
        normal = self.bark["NORMAL"]
        np.testing.assert_allclose(np.linalg.norm(normal, axis=2), 1.0, atol=2.0e-6)
        n = cross(t)
        for precision in (1600.0, 3200.0):
            quantized = cross(np.rint(t * precision))
            self.assertTrue(np.all((n * quantized).sum(1) > 0.0))
        direction = np.einsum("ijk,ik->ij", normal, n / np.linalg.norm(n, axis=1)[:, None])
        self.assertGreater(direction.min(), 0.60)
        area = np.linalg.det(uv[:, 1:] - uv[:, :1])
        self.assertGreater(abs(area).min(), 1.0e-6)
        sides = len(self.stem) - 2 * b.RINGS
        self.assertLess(area[:sides].max(), 0.0)
        turns = uv[:sides].reshape(-1, b.RINGS, 2, 3, 2)
        for first, last in ((turns[:, 0, 0, 0], turns[:, -1, 0, 1]), (turns[:, 0, 1, 2], turns[:, -1, 1, 1])):
            np.testing.assert_array_equal(first + (1.0, 0.0), last)
        normals = normal[:sides].reshape(-1, b.RINGS, 2, 3, 3)
        np.testing.assert_allclose(normals[:, 0, 0, 0], normals[:, -1, 0, 1], atol=1.0e-6)
        np.testing.assert_allclose(normals[:, 0, 1, 2], normals[:, -1, 1, 1], atol=1.0e-6)


if __name__ == "__main__":
    unittest.main()
