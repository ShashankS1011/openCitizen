"""Prove the legacy-only bearing set still has no active furniture, posts or people."""

from __future__ import annotations

from collections import Counter
import json
import math
import unittest

import numpy as np

from ..sites.city_gen_v2 import publish_plating as publish
from ..sites.city_gen_v2.conservation.publish import compose
from ..sites.city_gen_v2.streets import plan, plinths, roads
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..sites.city_gen_v2.winter_garden.survey import Volume
from ..unreal import import_meridian_supports


class _Kit(publish._Files):
    def __truediv__(self, name):
        return _Kit(self.data, name)

    def read_text(self):
        return self.read_bytes().decode()


class GroundSupports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chunks = plan.chunks()
        cls.holders = list(plinths.verified(cls.chunks))

    def test_exact_extraction_and_legacy(self):
        fixed = plinths.refit(self.chunks)
        self.assertEqual(Counter(i for i, *_ in self.holders), {14: 2, 17: 5, 18: 3})
        for i, (a, b) in enumerate(zip(self.chunks, fixed)):
            missing = {j for n, j, *_ in self.holders if n == i}
            self.assertEqual(
                b, dict(a, plinths=[v for j, v in enumerate(a["plinths"]) if j not in missing]) if missing else a
            )
        for j in (83, 88, 89, 226):
            self.assertIn(self.chunks[17]["plinths"][j], fixed[17]["plinths"])
        kit = _Kit()
        plinths.backup(self.chunks, kit)
        self.assertEqual(len(import_meridian_supports.validate(kit)), 1)
        faces = read_triangles(kit.data[plinths.NAME + ".glb"])
        solid = read_triangles(kit.data[plinths.NAME + "_c.glb"])
        np.testing.assert_array_equal(faces, solid)
        self.assertEqual(len(solid), 100)
        for i in (14, 17, 18):
            ref = plinths._boxes(self.chunks, i)
            origin = np.asarray(self.chunks[i]["origin"])
            for tris in ref.triangles().values():
                for tri in tris:
                    delta = np.max(np.abs(solid - tri - origin), axis=(1, 2))
                    self.assertLess(delta.min(), 0.00015)

    def test_no_other_face_may_leave_the_tile(self):
        source = plinths._boxes(self.chunks, 17)
        check = publish._Files()
        target = publish.ground.ChunkMesh(source.materials)
        tri = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        for m in (source, target):
            m.face(tri, 0)
        source.export("base", check)
        target.export("ok", check)
        target.faces[0, True] = [tri[::-1]]
        target.export("moved", check)
        old = check.data["base_c.glb"]
        plinths.check_collision(self.chunks, "th01_pier", old, check.data["ok_c.glb"])
        with self.assertRaises(ValueError):
            plinths.check_collision(self.chunks, "th01_pier", old, check.data["moved_c.glb"])
        with self.assertRaises(ValueError):
            plinths.check_collision(self.chunks, "wg01_crossing", old, check.data["ok_c.glb"])

    def test_base_contacts(self):
        city = compose()
        pavement = roads.Pavement()
        residents = [
            record["point"]
            for file in plan.OUT.parent.glob("meridian_next*.json")
            for record in json.loads(file.read_bytes()).get("npc_spots", [])
        ]
        for i, j, a, b, half, depth in self.holders:
            with self.subTest(tile=i, bearing=j):
                origin = 0.5 * (np.array(a) + b)
                axis = np.subtract(b, a)
                angle = math.degrees(math.atan2(axis[1], axis[0]))
                r = np.linalg.norm(axis) * 0.5
                axis /= 2 * r
                cross = np.array([-axis[1], axis[0], 0.0])
                # A moving actor has no need of this shim. A static pose
                # relying on its old height does.
                for pos in residents:
                    p = pos - origin
                    self.assertFalse(
                        abs(p[2]) < 0.36 and abs(p @ axis) < r + 0.55 and abs(p @ cross) < half + 0.55
                    )
                scene = city.local((*origin, angle), 9.0)
                box = np.array([r + 0.001, half + 0.001, 0.042])
                for solid in (False, True):
                    volume = Volume(city.src, scene, -box, box, solid)
                    for k, *_ in volume.modules:
                        pid = city.ids[scene["instances"][k][0]]
                        # mf01 is independently checked to be decoration
                        # only, fitted to the network at actual road Z.
                        self.assertTrue(pid.startswith(("meridian_next_chunk_", "th01_pier", "mf01_")), pid)
                along = np.linspace(-r, r, math.ceil(2 * r / 0.058) + 1)
                side = np.linspace(-half, half, math.ceil(2 * half / 0.058) + 1)
                points = origin + along[:, None, None] * axis + side[None, :, None] * cross
                z = pavement.sample(points[:, :, :2]) - origin[2]
                self.assertGreaterEqual(z.min(), -depth)
                self.assertLess(z.max(), 0.025)
                for n in (0, 1):
                    self.assertLess(np.abs(np.diff(z, axis=n)).max(), 0.17)


if __name__ == "__main__":
    unittest.main()
