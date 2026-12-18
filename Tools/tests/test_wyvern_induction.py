"""Exercise the exported GLBs through the full pressure-gate and radiator travel.

The kinematics use metres and the modelling frame. The UE importer reverses
the lateral axis. All four primary parts can be tested without game assets,
the editor, SciPy or Blender.
"""
from __future__ import annotations

import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT / "Tools" / "blender", ROOT / "Tools" / "unreal"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

try:
    import numpy as np
except ImportError:
    np = None
else:
    from ships_v7 import build_wyvern_induction as kit
    from ships_v7.wyvern_refit_mesh import Glb
    import import_wyvern_refit as importer


def _triangles(path):
    doc = Glb(path)
    chunks = []
    for part in doc.doc["meshes"][0]["primitives"]:
        p = doc.read(part["attributes"]["POSITION"])[:, (0, 2, 1)] * (1., -1., 1.)
        chunks.append(p[doc.read(part["indices"]).reshape(-1, 3)])
    return np.concatenate(chunks)


def _rotate(tris, axis, degrees):
    v = np.asarray(axis, float)
    v /= np.linalg.norm(v)
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return c * tris + s * np.cross(v, tris) + (1. - c) * (tris @ v)[..., None] * v


def _edges_through(a, b):
    """Double-sided segment/triangle intersection. Ignore touches just at an end."""
    def dot(x, y):
        return np.einsum("ij,ij->i", x, y)

    tri, u, v = b.transpose(1, 0, 2)
    e1, e2 = u - tri, v - tri
    for i in range(3):
        ray, offset = a[:, (i + 1) % 3] - a[:, i], a[:, i] - tri
        p, q = np.cross(ray, e2), np.cross(offset, e1)
        det = dot(p, e1)
        inv = np.divide(1., det, where=abs(det) > 1.e-12, out=np.zeros_like(det))
        x, y, t = dot(offset, p) * inv, dot(ray, q) * inv, dot(e2, q) * inv
        if ((x >= 0.) & (y >= 0.) & (x + y <= 1.) & (t > .000001) & (t < .999999)).any():
            return True
    return False


def _crosses(a, b):
    def crop(x, lo, hi):
        return x[((x.min(axis=1) < hi) & (x.max(axis=1) > lo)).all(axis=1)]

    a = crop(a, b.min(axis=(0, 1)), b.max(axis=(0, 1)))
    if len(a) == 0:
        return False
    b = crop(b, a.min(axis=(0, 1)), a.max(axis=(0, 1)))
    if len(b) == 0:
        return False
    b0, b1 = b.min(axis=1), b.max(axis=1)
    for start in range(0, len(a), 128):
        aa = a[start:start + 128]
        a0, a1 = aa.min(axis=1), aa.max(axis=1)
        mask = np.ones((len(aa), len(b)), dtype=bool)
        for i in range(3):
            mask &= a0[:, i, None] < b1[:, i]
            mask &= a1[:, i, None] > b0[:, i]
        i, j = np.nonzero(mask)
        if len(i) and (_edges_through(aa[i], b[j]) or _edges_through(b[j], aa[i])):
            return True
    return False


@unittest.skipIf(np is None, "NumPy required for reading GLB buffers")
class WyvernInductionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.src = Path(tmp.name)
        cls.manifest = kit.build(cls.src)
        cls.skin = _triangles(cls.src / "wyvern_induction.glb")
        cls.gate = _triangles(cls.src / "wyvern_shutter.glb")
        cls.panel = _triangles(cls.src / "wyvern_radiator.glb")
        cls.rotor = _triangles(cls.src / "wyvern_impeller.glb")

    def test_collision_probe(self):
        a = np.array([[[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]]])
        b = np.array([[[.3, .4, -.3], [.5, .4, .2], [.3, .55, .4]]])
        self.assertTrue(_crosses(a, b))
        self.assertFalse(_crosses(a, b + [.45, .25, 0.]))

    def test_import_and_budget(self):
        _, items = importer.prepare(self.src, induction_only=True)
        self.assertEqual({r["suffix"] for r in items}, {"induction", "radiator", "shutter", "impeller"})
        self.assertLessEqual(len(self.skin) + 2 * (len(self.gate) + len(self.panel)) + 4 * len(self.rotor), 63000)
        for tris in (self.skin, self.gate, self.panel, self.rotor):
            self.assertTrue(np.isfinite(tris).all())
            a, b, c = tris.transpose(1, 0, 2)
            self.assertGreater(np.linalg.norm(np.cross(b - a, c - a), axis=1).min(), 1.e-11)

    def test_shutter_sweep(self):
        px, py, pz = kit.PIVOT
        for pitch in np.linspace(0., kit.OPEN_DEG, 13):
            doors = []
            for side in (-1, 1):
                moved = _rotate(self.gate * (1., side, side), (0., 1., 0.), side * pitch)
                moved += (px, 0., pz + side * kit.HINGE)
                self.assertGreater(moved[:, :, 0].min() - kit.ROTOR_X - self.rotor[:, :, 0].max(), .018)
                # The shutter mesh contains the port and starboard doors.
                # Test one throat at a time to avoid a ship-wide bounds box.
                for sign in (-1, 1):
                    part = moved[moved[:, 0, 1] * sign > py - 1.]
                    self.assertEqual(len(part) * 2, len(moved))
                    self.assertFalse(_crosses(part, self.skin), (pitch, side, sign))
                doors.append(moved)
            self.assertFalse(_crosses(*doors), pitch)

    def test_radiator_sweep(self):
        root = np.array(kit.RAD_AXIS) * (1., -1., 1.)
        # The bearing spindle is captive in the stator. Test exposed fins.
        fins = self.panel[self.panel[:, :, 1].min(axis=1) < -.238]
        self.assertGreater(len(fins), 1000)
        for tilt in np.linspace(*kit.RAD_TRAVEL, 13):
            moved = _rotate(fins, (1., 0., 0.), -tilt) + root
            self.assertFalse(_crosses(moved, self.skin), tilt)
            opposite = _rotate(fins, (1., 0., 0.), 180. + tilt) + root * (1., -1., 1.)
            self.assertFalse(_crosses(opposite, self.skin), tilt)

    def test_impeller_sweep(self):
        radius = np.linalg.norm(self.rotor[:, :, 1:], axis=2).max()
        self.assertLessEqual(radius, .30)
        self.assertGreater(kit.ROTOR_SEPARATION - 2 * radius, .11)
        # The narrow boss meets the shaft. Check every exposed surface
        # against the stators and the paired lip on both engine banks.
        blades = self.rotor[self.rotor[:, :, 0].min(axis=1) > .001]
        px, py, pz = self.manifest["rotor_bl_m"]
        inside = self.skin[self.skin[:, :, 0].max(axis=1) > px]
        for i in (-1, 1):
            for j in (-1, 1):
                mount = (px, i * (py + kit.ROTOR_SEPARATION * .5 * j), pz)
                for deg in np.linspace(0., 40., 6):
                    moved = _rotate(blades, (1., 0., 0.), deg) + mount
                    self.assertFalse(_crosses(moved, inside), (i, j, deg))

    def test_service_and_spoiler_sweeps(self):
        cover = importer.SOURCE / "wyvern_service_cover.glb"
        spoiler = importer.SOURCE / "wyvern_spoiler_stbd.glb"
        if not (cover.is_file() and spoiler.is_file()):
            self.skipTest("Original Wyvern refit GLBs absent")
        hatch = _triangles(cover)
        blade = _triangles(spoiler)
        root = np.array(kit.RAD_AXIS) * (1., -1., 1.)
        panels = [_rotate(self.panel, (1., 0., 0.), -tilt) + root for tilt in kit.RAD_TRAVEL]
        for f in np.linspace(0., 1., 7):
            self.assertFalse(_crosses(hatch + (0., .024 * f, -.743 * f), self.skin), f)
            raised = _rotate(blade, (-.268, -1., -.147), -52. * f) + (-4.726, -5.35, 1.675)
            self.assertFalse(_crosses(raised, self.skin), f)
            for panel in panels:
                self.assertFalse(_crosses(raised, panel), f)


if __name__ == "__main__":
    unittest.main()
