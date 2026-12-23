"""Check the clear floor under a public shelter with real Meridian tenants."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import awning, pavilions, squares, streetlife
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import HEIGHT, RADIUS, SHOE


def hits(mesh, paths):
    scene = Triangles()
    scene.index_faces(mesh)
    legs = [[(x, y, SHOE) for x, y in leg] for leg in paths]
    return {i for i, _, _ in body_hits(scene, legs, RADIUS, HEIGHT)}


class Arbour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        m = kit.studio()
        awning.BUILDERS["arbour"](m)
        key = "ub49_awning_arbour"
        cls.item = kit.export(m, key, cls.folder)
        cls.meshes = (verify.faces(cls.folder, key), verify.faces(cls.folder, key, True))

    def test_paired_material_and_collision_export(self):
        self.assertEqual(awning.SIZES, {"arbour": (11.80, 5.96, 7.45)})
        self.assertEqual(set(awning.SIZES), set(awning.BUILDERS))
        w, d, h = awning.SIZES["arbour"]
        bounds = dict(bounds_min=[-w * 0.5, -d * 0.5, 0.0], bounds_max=[w * 0.5, d * 0.5, h])
        visible, proxy = self.meshes
        verify.geometry(visible, bounds, "arbour")
        verify.geometry(proxy, bounds, "arbour", solid=True)
        self.assertLess(len(visible), 35000)
        self.assertLess(len(proxy), 1100)
        self.assertLessEqual(len(self.item["materials"]), 12)
        self.assertFalse(self.item["lights"] or self.item["glass"] or self.item["moving"])
        path = self.folder / (self.item["id"] + ".glb")
        collider = self.folder / (self.item["id"] + "_c.glb")
        self.assertEqual(
            self.item["signature"], sha256(path.read_bytes() + collider.read_bytes()).hexdigest()
        )
        for name, info in measure(path).items():
            for key, value in info.items():
                if key not in ("area_m2", "triangles"):
                    self.assertFalse(value, (name, key, value))

    def test_load_paths_and_column_limits(self):
        self.assertEqual(set(awning.COLUMNS), {(a, b) for a in (-5.06, 5.06) for b in (-2.18, 2.18)})
        self.assertEqual(awning.CLEAR, (7.0, 5.0, 5.55))
        w, d, h = awning.CLEAR
        for mesh in self.meshes:
            self.assertEqual(len(set(groups(mesh))), 1)
            # Every part of a triangle reaching the low level must belong
            # to the same reserved column. Edges may not bridge two posts.
            lower = mesh[mesh[:, :, 2].min(1) < 2.90]
            found = np.zeros(len(lower), bool)
            for p in awning.COLUMNS:
                on = (abs(lower[:, :, :2] - p) < 0.45).all((1, 2))
                self.assertTrue(on.any())
                self.assertAlmostEqual(lower[on, :, 2].min(), 0.0, places=5)
                found |= on
            self.assertTrue(found.all())
            # Even the conservative bounding box of each triangle must
            # miss the high central volume, on the real export and proxy.
            over = (mesh.min(1)[:, :2] < [w * 0.5, d * 0.5]).all(1)
            over &= (mesh.max(1)[:, :2] > [-w * 0.5, -d * 0.5]).all(1)
            self.assertGreater(mesh[over, :, 2].min(), h)
            scene = Triangles()
            scene.index_faces(mesh)
            for x in (-2.9, -1.46, 0.06, 1.46, 2.9):
                for y in (-1.51, 0.12, 1.51):
                    distance, _ = scene.ray(np.array([x, y, h]), [0.0, 0.0, 1.0], 2.0)
                    self.assertIsNotNone(distance, (x, y))
            self.assertFalse(hits(mesh, [((-6.0, 0.0), (6.0, 0.0)), ((0.0, -3.5), (0.0, 3.5))]))
            self.assertEqual(
                hits(mesh, [((x, y - 0.74), (x, y + 0.74)) for x, y in awning.COLUMNS]), {0, 1, 2, 3}
            )

    def test_measured_customer_and_server_routes(self):
        # Both furniture sets use their original pivots and unmodified
        # roofs. The tea queue stops at the ordinary counter approach.
        name = "ub49_square_tea"
        tea = squares.SIZES[name]
        self.assertLessEqual(tea.height, awning.CLEAR[2])
        side = [((x, -3.55), (x, 3.55)) for x in (-4.0, 4.0)]
        for role in ("supper", "tea"):
            m = kit.studio()
            if role == "supper":
                for x in (-2.10, 2.10):
                    streetlife.BUILDERS[role](m.moved(x, -1.075))
                lanes = [((0.0, -3.55), (0.0, 3.55))]
            else:
                pavilions.MODELS[name](m.moved(y=0.68))
                lanes = [((0.0, -3.55), (0.0, 0.68 - 0.5 * tea.depth - 0.71))]
            lanes.extend(side)
            lanes.append(((-4.0, -1.7), (4.0, -1.7)))
            lanes.append(((-4.0, 2.34), (4.0, 2.34)))
            parts = m.mesh.triangles()
            for solid, shell in enumerate(self.meshes):
                with self.subTest(role=role, collision=bool(solid)):
                    guest = np.concatenate(
                        [t for (slot, c), t in parts.items() if (c if solid else slot >= 0)]
                    )
                    w, d, h = awning.CLEAR
                    self.assertTrue((abs(guest) < [w * 0.5, d * 0.5, h]).all())
                    self.assertFalse(hits(np.concatenate([shell, guest]), lanes))
