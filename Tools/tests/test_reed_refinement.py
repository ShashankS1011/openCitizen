"""Offline regression checks for the Arden bank-plant guide and material."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "SourceAssets/generated/riparian_reeds"
sys.path.insert(0, str(ROOT / "Tools/assets"))
import build_reed_geometry as g
import build_reed_maps as m


def bend(points):
    tangents = g.unit(np.diff(points, axis=0))
    adjacent = np.sum(tangents[:-1]*tangents[1:], axis=1)
    return np.rad2deg(np.arccos(np.clip(adjacent, -1, 1))).max()


def cases():
    for i, tag in enumerate(g.NAMES):
        path = g.SOURCE/f"{tag}.glb"
        for j, (slot, old) in enumerate(g.guide_strips(path)):
            yield tag, slot, old, g.refine(slot, old, i, j)


class GeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sections = list(cases())

    def test_same_guides_and_counts(self):
        slots = Counter()
        lanes = set()
        for tag, slot, old, section in self.sections:
            slots[slot] += 1
            retained = section.pos[section.oldrows[:, None], section.oldcols]
            np.testing.assert_array_equal(retained.astype("f4"), old.astype("f4"), err_msg=tag)
            self.assertIn(section.stats["lane"], g.LANES[slot])
            lanes.add(section.stats["lane"])
        self.assertEqual(slots, Counter({0: 115, 1: 101, 2: 66, 3: 18, 4: 6, 5: 6, 6: 2, 7: 7}))
        self.assertEqual(lanes, set(range(16)))

    def test_curvature_and_contact(self):
        old_bend, new_bend = [], []
        for tag, slot, old, section in self.sections:
            if slot not in (5, 6):
                collar = section.pos[0]
                radius = np.linalg.norm(collar[:, [0, 2]], axis=-1)
                self.assertLessEqual(np.max(collar[:, 1] + g.SLOPE*radius), -.017999)
                self.assertLess(np.max(collar[:, 1]), -.08)
                self.assertGreater(np.min(collar[:, 1]), -.15)
            if slot not in g.SHAPES:
                old_bend.append(bend(old[:, 1]))
                new_bend.append(bend(section.pos[1:, 3]))
                self.assertLess(new_bend[-1], 7.3, tag)
                self.assertLess(new_bend[-1], old_bend[-1]+.3, tag)
        self.assertGreater(max(old_bend), 45.)
        self.assertLess(np.median(new_bend), 5.8)

    def test_normals_seams_and_caps(self):
        caps = 0
        for _, slot, _, section in self.sections:
            np.testing.assert_allclose(np.linalg.norm(section.norm, axis=-1), 1., atol=1.e-7)
            self.assertTrue(np.all(np.diff(section.uv[:, 0, 1]) > 0.))
            if slot in g.SHAPES:
                np.testing.assert_allclose(section.pos[:, 0], section.pos[:, -1], atol=1.e-10)
                np.testing.assert_allclose(section.norm[:, 0], section.norm[:, -1], atol=1.e-10)
                for upper in ((True,) if slot == 4 else (False, True)):
                    q = g.cap(section, upper)
                    self.assertEqual(len(q.faces), section.pos.shape[1]-1)
                    np.testing.assert_array_equal(q.pos[0, 1:], section.pos[-1 if upper else 0, :-1])
                    self.assertEqual(set(q.faces[:, 1]), set(q.faces[:, 2]))
                    caps += 1
        self.assertEqual(caps, 22)

    def test_gltf_layout_scale_and_reproducibility(self):
        with TemporaryDirectory() as scratch:
            for tag in g.NAMES:
                raw, record, stats = g.model(g.SOURCE, tag)
                self.assertEqual(raw, g.model(g.SOURCE, tag)[0])
                path = Path(scratch)/f"{tag}.glb"
                path.write_bytes(raw)
                attrs, tri, doc = g.read_glb(path)
                guide = g.read_glb(g.SOURCE/path.name)[0]["POSITION"]
                self.assertEqual(doc["nodes"], [{"name": tag, "mesh": 0}])
                material, = doc["materials"]
                self.assertTrue(material["doubleSided"])
                self.assertEqual(material["name"], "WaterMargin")
                self.assertEqual(len(doc["meshes"][0]["primitives"]), 1)
                self.assertTrue(doc["accessors"][3]["normalized"])
                self.assertGreater(stats["min_face_agreement"], .72)
                self.assertEqual(record["triangles"], len(tri))
                pos, norm = attrs["POSITION"], attrs["NORMAL"]
                self.assertEqual(len(pos), stats["vertices"])
                np.testing.assert_allclose(pos.max(0), guide.max(0), atol=.0001)
                np.testing.assert_allclose(pos.min(0)[[0, 2]], guide.min(0)[[0, 2]], atol=.0001)
                size = 100*np.ptp(pos, axis=0)[[0, 2, 1]]
                np.testing.assert_allclose(size, record["size_cm"], atol=.00055)
                self.assertAlmostEqual(100*pos[:, 1].min(), record["bottom_cm"], places=2)
                np.testing.assert_allclose(np.linalg.norm(norm, axis=1), 1., atol=1.e-6)
                # The original tissue code must survive FP16 UV import.
                uv = attrs["TEXCOORD_0"].astype("f2").astype("f4")
                slots = np.floor(8.*uv[:, 0])
                self.assertTrue(np.all(np.ptp(slots[tri], axis=1) == 0.))
                colors = attrs["COLOR_0"]
                self.assertTrue(np.all(np.ptp(colors[tri], axis=1) == 0.))
                lanes = np.floor((colors[:, 3]/255.)*16.).astype(int)
                for slot, allowed in g.LANES.items():
                    self.assertTrue(np.isin(lanes[slots == slot], allowed).all())
                p = pos[tri]
                areas = np.linalg.norm(np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]), axis=1)
                self.assertGreater(areas.min(), 1.e-10)
                if (HERE/"clean"/path.name).exists():
                    self.assertEqual(raw, (HERE/"clean"/path.name).read_bytes())


class MapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = m.load(m.SOURCE)
        cls.atlas, cls.lanes = m.assemble(cls.source)

    def test_signed_normal_and_roughness(self):
        for index, entry in enumerate(self.lanes):
            col = index*m.STRIDE+m.PAD
            normal = self.atlas[1][m.PAD:-m.PAD, col:col+m.W]/127.5-1.
            np.testing.assert_allclose(np.linalg.norm(normal, axis=-1), 1., atol=.0067)
            self.assertGreater(normal[..., 2].min(), .75)
            self.assertGreater(m.signed_derivatives(normal, np.ones((m.H, m.W), bool)), .23)
            self.assertLess(np.abs(normal[..., :2].mean((0, 1))).max(), .025)
            self.assertGreater(entry["normal_xy_rms"], .055)
            if index < 14:
                self.assertLess(entry["source_mixed_correlation"], -.4)
                self.assertGreater(entry["source_y_root_tip"][0], entry["source_y_root_tip"][1])
                self.assertGreater(entry["root_median_px"], entry["tip_median_px"])
                r, t, h = entry["response_mean"]
                self.assertTrue(.56 < r < .7 and .001 < t < .16 and .46 < h < .54)
            else:
                self.assertGreater(entry["response_mean"][0], .76)

    def test_flat_normal_and_handedness(self):
        a = np.zeros((43, 65, 3))
        a[...] = (.54, -.18, .82)
        n = m.normalize(a)
        np.testing.assert_allclose(m.reorient(n, 0.), n, atol=1.e-7)
        flat = m.residual_normal(m.reorient(n, .31))
        self.assertLess(np.max(np.abs(flat[..., :2])), 1.e-6)
        self.assertGreater(np.min(flat[..., 2]), .9999)
        y, x = np.mgrid[:59, :53]
        height = .012*np.cos(.35*x+.27*y)
        dy, dx = np.gradient(height)
        dxn = m.normalize(np.stack((-dx, -dy, np.ones_like(x)), -1))
        valid = np.ones_like(x, bool)
        self.assertGreater(m.signed_derivatives(dxn, valid), .999)
        gln = dxn*np.array([1., -1., 1.])
        self.assertLess(m.signed_derivatives(gln, valid), -.999)
        # Positive V on the new atlas is the tip, top of the original.
        self.assertGreater(m.signed_derivatives(m.reorient(gln[::-1], 0.), valid), .999)

    def test_uv_guards_and_closed_ring_seams(self):
        for lane in range(16):
            col = lane*m.STRIDE
            np.testing.assert_allclose(m.swatch_uv(lane, 0., 0.)*m.DIMS, [col+16.5, 16.5])
            np.testing.assert_allclose(m.swatch_uv(lane, 1., 1.)*m.DIMS, [col+111.5, 2031.5])
            for image in self.atlas:
                strip = image[:, col:col+m.STRIDE]
                np.testing.assert_array_equal(strip[0], strip[m.PAD])
                np.testing.assert_array_equal(strip[-1], strip[-m.PAD-1])
                if lane < 12:
                    np.testing.assert_array_equal(strip[:, 0], strip[:, m.PAD])
                    np.testing.assert_array_equal(strip[:, -1], strip[:, -m.PAD-1])
                else:
                    np.testing.assert_array_equal(strip[:, m.PAD], strip[:, -m.PAD-1])
                    np.testing.assert_array_equal(strip[:, m.PAD-1], strip[:, -m.PAD-2])
                    np.testing.assert_array_equal(strip[:, m.PAD+1], strip[:, -m.PAD])

    def test_reproducibility_and_packed_files(self):
        for lane in (0, 7, 13, 14, 15):
            d, n, rt, _ = m.unwrap(self.source, lane) if lane < 14 else m.seed_surface(lane == 15)
            col = m.STRIDE*lane
            for rgb, output in zip(m.encode_lane(d, n, rt, lane), self.atlas):
                np.testing.assert_array_equal(rgb, output[:, col:col+m.STRIDE])
        for idx, (name, rgb) in enumerate(zip(m.FILES, self.atlas)):
            path = HERE/"maps"/name
            if path.exists():
                with Image.open(path) as im:
                    self.assertEqual("srgb" in im.info, idx == 0)
                    self.assertEqual(im.mode, "RGB")
                    self.assertEqual(im.size, (2048, 2048))
                    np.testing.assert_array_equal(np.asarray(im), rgb)


if __name__ == "__main__":
    unittest.main()
