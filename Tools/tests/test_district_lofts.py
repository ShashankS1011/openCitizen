"""Local-frame and aperture regression tests for the retained four-pitch workshop."""

from __future__ import annotations

from collections import Counter
import hashlib
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts.lofts import BOUNDS, HOST, fittings
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles


def apertures():
    """Three heights between every pair of original glazing bars."""
    for x in (-9.6, 0, 9.6):
        for i in range(5):
            for h in (8.0, 9.75, 10.8):
                yield np.array((x + (i - 2) * 1.36, -13, h)), (0, 1, 0)
    for side in (-1, 1):
        for y in (-6.5, 0, 6.5):
            for i in range(4):
                for h in (7.1, 8.65, 10.15):
                    yield np.array((side * 17, y + (i - 1.5) * 1.15, h)), (-side, 0, 0)


def lower_glass(t):
    z = t[:, :, 2]
    face = (
        (z.min(1) < 11.4)
        & (z.max(1) > 6.45)
        & ((t[:, :, 1].min(1) < -11.7) | (np.abs(t[:, :, 0]).max(1) > 15.7))
    )
    mesh = Triangles()
    mesh.index_faces(t[face])
    return mesh, np.flatnonzero(face)


def intersects(tri, lo, hi, eps=1e-5):
    """Separating axis test. Face normal and nine edge crosses, after AABB broadphase."""
    lo = np.array(lo) + eps
    hi = np.array(hi) - eps
    keep = (tri.max(1) > lo).all(1) & (tri.min(1) < hi).all(1)
    idx = np.flatnonzero(keep)
    if not len(idx):
        return idx
    v = tri[idx] - (lo + hi) * 0.5
    e = np.roll(v, 1, axis=1) - v
    axes = np.concatenate(
        [np.cross(e[:, :1], e[:, 1:2]), np.cross(e[:, :, None, :], np.eye(3)).reshape(-1, 9, 3)], axis=1
    )
    p = axes @ v.swapaxes(1, 2)
    r = np.abs(axes) @ ((hi - lo) * 0.5)
    return idx[(p.max(2) >= -r).all(1) & (p.min(2) <= r).all(1)]


class Workshop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = {}
        for key, draw in fittings():
            m = studio()
            draw(m)
            groups = m.mesh.triangles()
            faces = np.concatenate(list(groups.values()))
            slots = np.repeat([slot for slot, _ in groups], [len(t) for t in groups.values()])
            cls.parts[key] = m, faces, slots

    def test_anchor_glb(self):
        src = survey.files().get(HOST)
        if src is None:
            self.skipTest("Source art is not present on this checkout")
        raw = src.read_bytes()
        self.assertEqual(
            hashlib.sha256(raw).hexdigest(),
            "5953091f227d59f029c8216c6c1b33f4050be31a108d08b667f708307aa2a4fc",
            "Host changed. Measure doors, the four glazed pitches and lower faces again.",
        )
        # The stock sawtooth shell's exterior steel seals these glazed
        # bays. All 117 rays must land on the steel datum used by the repair.
        mesh, _ = lower_glass(read_triangles(raw))
        for eye, dir_ in apertures():
            self.assertAlmostEqual(mesh.ray(eye, dir_, 1.25)[0], 1.0, places=4)

    def test_faces_bounds_and_visual_only_contract(self):
        self.assertEqual(set(BOUNDS), set(self.parts))
        self.assertEqual(len(self.parts), 3)
        for key, (m, t, slots) in self.parts.items():
            with self.subTest(key=key):
                self.assertGreaterEqual(len(t), 25000)
                self.assertLessEqual(len(t), 60000)
                self.assertFalse(m.lights)
                self.assertFalse(any(solid for _, solid in m.mesh.triangles()))
                self.assertTrue(np.all(slots >= 0))
                self.assertTrue(np.isfinite(t).all())
                lo, hi = t.min((0, 1)), t.max((0, 1))
                np.testing.assert_allclose([lo, hi], BOUNDS[key], atol=6e-6, rtol=0.0)
                self.assertTrue(np.all(lo >= (-16.864, -15.270801, 0.0)))
                self.assertTrue(np.all(hi <= (16.864, 12.836347, 22.44)))
                # No degenerate triangles or doubled faces in either winding.
                double_area = np.linalg.norm(np.cross(t[:, 2] - t[:, 1], t[:, 0] - t[:, 1]), axis=1)
                self.assertGreater(double_area.min(), 1e-5)
                points = np.ascontiguousarray(t.astype(np.float32)).view("V12").reshape(-1, 3)
                ordered = np.sort(points, axis=1).view("V36")
                self.assertEqual(len(np.unique(ordered)), len(t))

    def test_finished_kit(self):
        """Test the full wear, UV, index and visual-only export path."""
        from Tools.sites.city_gen_v2.urban_blocks.kit import export

        for key, (m, t, _) in self.parts.items():
            with self.subTest(key=key), tempfile.TemporaryDirectory() as path:
                target = Path(path)
                name = "ub49_" + key
                record = export(m, name, target)
                file = target / (name + ".glb")
                self.assertEqual(list(target.iterdir()), [file])
                self.assertEqual(record["collision_triangles"], 0)
                self.assertEqual(record["triangles"], len(t))
                self.assertEqual(len(read_triangles(file.read_bytes())), len(t))
                quality = sum(measure(file).values(), Counter())
                for defect in (
                    "missing_uv",
                    "flat_xyz",
                    "flat_uv",
                    "half_flat",
                    "half_reversed",
                    "half_distorted",
                    "nanite_flat",
                    "nanite_reversed",
                    "nanite_distorted",
                ):
                    self.assertEqual(quality[defect], 0, defect)

    def test_repeatable_kit(self):
        for key, draw in fittings():
            m = studio()
            draw(m)
            groups = m.mesh.triangles()
            reference = self.parts[key][0].mesh.triangles()
            self.assertEqual(groups.keys(), reference.keys())
            for group, faces in groups.items():
                np.testing.assert_array_equal(faces, reference[group])

    def test_lower_relief(self):
        """The nine-millimetre tolerance applies to the face, never the whole AABB."""
        for key, (_, t, _) in self.parts.items():
            with self.subTest(key=key):
                # A triangle touching the pedestrian band must have all
                # three vertices on one concrete field or one steel flange.
                tri = t[t[:, :, 2].min(1) < 3.25]
                x, y, _ = tri.transpose(2, 0, 1)
                side = (np.abs(y) <= 11.955) & (np.abs(x) > 15.989) & (np.abs(x) <= 16.019)
                yard = (np.abs(x) <= 15.951) & (np.abs(y) > 11.989) & (np.abs(y) <= 12.019)
                supported = (side.all(1) & (np.ptp(x, axis=1) < 0.03)) | (
                    yard.all(1) & (np.ptp(y, axis=1) < 0.03)
                )
                for c in (3.2, 6.4, 12.8, 15.8):
                    for sign in (-1, 1):
                        supported |= ((np.abs(x - c * sign) < 0.123) & (y >= -12.369) & (y <= -12.36)).all(
                            1
                        )
                self.assertTrue(supported.all(), tri[~supported][:1])

    def test_interior_doors_and_gantry(self):
        for key, (_, t, _) in self.parts.items():
            with self.subTest(key=key):
                self.assertFalse(len(intersects(t, (-15.63, -11.63, 0.0), (15.63, 11.63, 12.95))))
                for x in (-9.6, 0.0, 9.6):
                    self.assertFalse(len(intersects(t, (x - 2.4, -15.0, 0.0), (x + 2.4, -11.63, 3.8))))
                # Current trolley location and clear running flange.
                self.assertFalse(len(intersects(t, (2.25, -14.88, 5.11), (3.35, -12.93, 5.49))))
                self.assertFalse(len(intersects(t, (-15.37, -13.99, 5.46), (15.37, -13.71, 5.51))))

    def test_steep_glass_and_gable_clearances(self):
        for key, (_, t, _) in self.parts.items():
            with self.subTest(key=key):
                for x in (-9.6, -1.6, 6.4, 14.4):
                    # Local normal, run along the ridge and 4:1 direction
                    # down the steep glass. The test covers its full gauge.
                    uv = t - [x, 0, 19.6]
                    norm = np.hypot(1.0, 0.25)
                    a = np.stack(
                        (
                            (uv[:, :, 0] + uv[:, :, 2] * 0.25) / norm,
                            uv[:, :, 1],
                            (uv[:, :, 0] * 0.25 - uv[:, :, 2]) / norm,
                        ),
                        axis=2,
                    )
                    self.assertFalse(len(intersects(a, (-0.044, -11.704, -0.004), (0.044, 11.704, 6.601))))
                for y in (-1.0, 1.0):
                    face = t * [1.0, y, 1.0]
                    for x in (-11.84, -3.84, 4.16, 12.16):
                        self.assertFalse(
                            len(intersects(face, (x - 1.7, 11.919, 14.25), (x + 1.7, 14.6, 16.45)))
                        )

    def test_exposed_curtain_wall(self):
        for key, (m, t, slots) in self.parts.items():
            with self.subTest(key=key):
                mesh, ix = lower_glass(t)
                self.assertEqual(m.mesh.materials[m.pane][0], "MI_PBR_ArchGlass_CurtainWall")
                for eye, dir_ in apertures():
                    d, j = mesh.ray(eye, dir_, 1.25)
                    self.assertAlmostEqual(d, 0.969, places=4)
                    self.assertEqual(slots[ix[j]], m.pane)


if __name__ == "__main__":
    unittest.main()
