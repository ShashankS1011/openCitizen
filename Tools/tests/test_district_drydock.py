"""Check the real production kit and its mast, saddle and walk clearances."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import drydock
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import HEIGHT, RADIUS, SHOE


class Yard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.models = {}
        for role, draw in drydock.BUILDERS.items():
            m = kit.studio()
            draw(m)
            name = "ub49_drydock_" + role
            record = kit.export(m, name, cls.folder)
            cls.models[role] = (record, verify.faces(cls.folder, name), verify.faces(cls.folder, name, True))

    def test_service_deck_envelope_and_real_materials(self):
        self.assertEqual(
            drydock.SIZES,
            dict(rotor=(9.6, 5.4, 7.8), vanebench=(4.6, 2.4, 2.68), compressor=(5.2, 3.1, 3.32)),
        )
        self.assertEqual(set(drydock.SIZES), set(self.models))
        for role, (item, visible, proxy) in self.models.items():
            with self.subTest(role=role):
                w, d, h = drydock.SIZES[role]
                box = dict(bounds_min=[-w * 0.5, -d * 0.5, 0.0], bounds_max=[w * 0.5, d * 0.5, h])
                verify.geometry(visible, box, role)
                verify.geometry(proxy, box, role, solid=True)
                self.assertEqual(len(visible), item["triangles"])
                self.assertEqual(len(proxy), item["collision_triangles"])
                self.assertLess(len(visible), 24000 if role == "rotor" else 12000)
                self.assertLess(len(proxy), 1100)
                self.assertLessEqual(len(item["materials"]), 12)
                self.assertFalse(item["lights"] or item["glass"] or item["moving"])
                path = self.folder / (item["id"] + ".glb")
                collider = self.folder / (item["id"] + "_c.glb")
                self.assertEqual(
                    item["signature"], sha256(path.read_bytes() + collider.read_bytes()).hexdigest()
                )
                for material, info in measure(path).items():
                    for name, count in info.items():
                        if name not in ("area_m2", "triangles"):
                            self.assertFalse(count, (role, material, name, count))

    def test_each_cluster_physically_touches_the_deck(self):
        for role, (_, visible, proxy) in self.models.items():
            for key, mesh in (("visual", visible), ("collision", proxy)):
                with self.subTest(role=role, kind=key):
                    labels = groups(mesh)
                    # The proxy omits the hoist cable, leaving two separate,
                    # independently grounded parts for the rotor and portal.
                    expect = 2 if role == "rotor" and key == "collision" else 1
                    self.assertEqual(len(set(labels)), expect)
                    for label in set(labels):
                        z = mesh[labels == label, :, 2]
                        self.assertAlmostEqual(float(z.min()), 0.0, places=5)
                        self.assertTrue(np.any((z.min(1) < 0.001) & (z.max(1) > 0.071)))

    def test_operator_access_between_the_rotor_cradle_and_hoist_legs(self):
        for role, (_, visible, proxy) in self.models.items():
            w, d, _ = drydock.SIZES[role]
            x, y = w * 0.5 + RADIUS, d * 0.5 + RADIUS
            corners = [(-x, -y, SHOE), (x, -y, SHOE), (x, y, SHOE), (-x, y, SHOE)]
            open_paths = list(zip(corners, corners[1:] + corners[:1]))
            stops = [0.0]
            if role == "rotor":
                open_paths.extend([((a, -y, SHOE), (a, y, SHOE)) for a in (-2.87, 2.87)])
                stops.extend([-4.07, 4.07])
            for mesh in (visible, proxy):
                with self.subTest(role=role, solid=mesh is proxy):
                    scene = Triangles()
                    scene.index_faces(mesh)
                    self.assertFalse(list(body_hits(scene, open_paths, RADIUS, HEIGHT)))
                    blocked = [((a, -y, SHOE), (a, y, SHOE)) for a in stops]
                    self.assertEqual(
                        {i for i, _, _ in body_hits(scene, blocked, RADIUS, HEIGHT)}, set(range(len(stops)))
                    )
