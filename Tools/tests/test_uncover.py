"""What one face covers in the plane of another is cut out, and nothing else changes."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np

READY = all(importlib.util.find_spec(k) for k in ("shapely", "scipy"))


@unittest.skipUnless(READY, "needs shapely")
class Uncover(unittest.TestCase):
    def setUp(self):
        from Tools.blender.ships_v7.wyvern_refit_mesh import Glb
        from Tools.qa import coplanar
        from Tools.sites.city_gen_v2 import uncover

        self.Glb, self.coplanar, self.uncover = Glb, coplanar, uncover

    def glb(self, sheets):
        """sheets: name, x0, y0, x1, y1, height."""
        doc = self.Glb()
        prims, seen = [], {}
        for name, x0, y0, x1, y1, z in sheets:
            p = np.array([[x0, z, -y0], [x1, z, -y0], [x1, z, -y1], [x0, z, -y1]], "<f4")
            uv = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], "<f4") * 0.25
            n = np.tile(np.array([[0, 1, 0]], "<f4"), (4, 1))
            i = np.array([0, 1, 2, 0, 2, 3], "<u4")
            if name in seen:  # one paint, one primitive
                was = seen[name]
                p, n, uv, i = np.r_[was[0], p], np.r_[was[1], n], np.r_[was[2], uv], np.r_[was[3], i + len(was[0])]
            seen[name] = p, n, uv, i
        for name, (p, n, uv, i) in seen.items():
            prims.append(
                dict(
                    attributes=dict(
                        POSITION=doc.add(p, "POSITION"), NORMAL=doc.add(n, "NORMAL"), TEXCOORD_0=doc.add(uv, "TEXCOORD_0")
                    ),
                    indices=doc.add(i, "indices"),
                    material=doc.material(name),
                )
            )
        doc.doc["meshes"].append(dict(primitives=prims))
        doc.doc["nodes"].append(dict(mesh=0))
        doc.doc["scenes"][0]["nodes"].append(0)
        return doc

    def run_on(self, sheets):
        with tempfile.TemporaryDirectory() as where:
            a, b = Path(where) / "a.glb", Path(where) / "b.glb"
            self.glb(sheets).write(a)
            gone = self.uncover.file(a, b)
            doc = self.Glb(b)
            out = {}
            for p in (p for m in doc.doc["meshes"] for p in m["primitives"]):
                at = np.array(doc.read(p["attributes"]["POSITION"]), float)
                uv = np.array(doc.read(p["attributes"]["TEXCOORD_0"]), float)
                faces = np.array(doc.read(p["indices"]), int).reshape(-1, 3)
                name = doc.doc["materials"][p["material"]]["name"]
                was = out.get(name, (np.zeros((0, 3, 3)), np.zeros((0, 3, 2))))
                out[name] = (np.r_[was[0], at[faces]], np.r_[was[1], uv[faces]])
            return gone, out

    @staticmethod
    def area(tri):
        return np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum() / 2

    def left(self, out):
        part = self.coplanar.patches([(k, v[0]) for k, v in out.items()])
        return sum(q[3] for q in self.coplanar.match(part, part, same=True))

    def test_a_panel_on_a_wall(self):
        gone, out = self.run_on([("Wall", 0, 0, 10, 10, 0), ("Panel", 2, 3, 5, 7, 0)])
        self.assertAlmostEqual(gone, 2.996 * 3.996, 3)
        self.assertAlmostEqual(self.area(out["Panel"][0]), 12, 4)
        self.assertAlmostEqual(self.area(out["Wall"][0]), 100 - gone, 3)
        self.assertLess(self.left(out), 0.04)
        at, uv = out["Wall"]
        np.testing.assert_allclose(uv[..., 0], at[..., 0] * 0.25, atol=1e-5)
        np.testing.assert_allclose(uv[..., 1], -at[..., 2] * 0.25, atol=1e-5)
        up = np.cross(at[:, 1] - at[:, 0], at[:, 2] - at[:, 0])[:, 1]
        self.assertTrue((up > 0).all())

    def test_of_two_alike_the_tiles_stay(self):
        gone, out = self.run_on([("PaverTile", 0, 0, 6, 6, 0), ("Concrete", 0, 0, 6, 6, 0)])
        self.assertAlmostEqual(self.area(out["PaverTile"][0]), 36, 4)
        self.assertLess(self.area(out["Concrete"][0]), 0.06)

    def test_glass_takes_nothing_away(self):
        gone, _ = self.run_on([("Wall", 0, 0, 10, 10, 0), ("CurtainGlass", 2, 3, 5, 7, 0)])
        self.assertEqual(gone, 0)

    def test_a_layer_in_front_leaves_a_wider_rim(self):
        gone, out = self.run_on([("Panel", 2, 3, 5, 7, 0), ("Wall", 0, 0, 10, 10, 0.004), ("Slab", 0, 0, 3, 3, 0.008)])
        self.assertAlmostEqual(self.area(out["Slab"][0]), 9, 4)
        for name, height, area in (("Wall", 0.004, 100), ("Panel", 0.0, 12)):
            up = out[name][0][..., 1]
            front = np.all(abs(up - height) < 1e-5, axis=1)
            self.assertTrue(np.all(abs(up[~front] - height + 0.02) < 1e-5))  # (all else is set back)
            self.assertAlmostEqual(self.area(out[name][0]), area, 3)
        up = out["Wall"][0][..., 1]
        self.assertAlmostEqual(self.area(out["Wall"][0][np.all(abs(up - 0.004) < 1e-5, axis=1)]), 100 - (3 - 0.096) ** 2, 3)

    def test_a_tilted_sheet_covers_only_where_it_is_close(self):
        from Tools.sites.city_gen_v2 import uncover

        square = uncover.sh.box(0, 0, 4, 4)  # rises by a centimetre each metre, touches at x = 1
        strip, most = uncover._close(square, np.array([0.01, 0.0]), -0.01)
        self.assertAlmostEqual(strip.bounds[0], 0.92, 6)
        self.assertAlmostEqual(strip.bounds[2], 2.01, 6)
        self.assertAlmostEqual(strip.area, 1.09 * 4, 6)
        self.assertAlmostEqual(most, 0.0101, 6)

    def test_two_layers_of_one_paint(self):
        gone, out = self.run_on([("Steel", 0, 0, 4, 4, 0), ("Steel", 1, 1, 3, 3, 0.0012)])
        self.assertAlmostEqual(self.area(out["Steel"][0]), 20, 3)
        self.assertGreater(gone, 3.5)
        self.assertLess(gone, 4)

    def test_three_in_a_ring_leave_one(self):
        # B is smaller than A and A than C, all within the tie, but C stands clearly in front of B.
        gone, out = self.run_on([("A", 0, 0, 8, 8, 0.0005), ("B", 1, 1, 7, 7, 0), ("C", 0, 0, 9, 9, 0.001)])
        for x, y in ((2.5, 2.4), (4.1, 4.3), (6.2, 5.9)):
            over = 0
            for at, _ in out.values():
                p = at[..., (0, 2)] * (1, -1)
                a, b, c = p[:, 0], p[:, 1], p[:, 2]
                side = [(q[:, 0] - o[:, 0]) * (y - o[:, 1]) - (q[:, 1] - o[:, 1]) * (x - o[:, 0]) for o, q in ((a, b), (b, c), (c, a))]
                over += int(((np.stack(side) >= 0).all(0) | (np.stack(side) <= 0).all(0)).sum())
            self.assertGreaterEqual(over, 1)

    def test_old_corners_do_not_move(self):
        x = 7.12345678
        _, out = self.run_on([("Wall", 0.00001234, 0, x, 9.87654321, 0), ("Panel", 1, 1, 8, 5, 0)])
        for want in (0.00001234, x):
            self.assertIn(np.float32(want), out["Wall"][0][..., 0].astype(np.float32))

    def test_what_lies_apart_stays(self):
        gone, _ = self.run_on([("Wall", 0, 0, 10, 10, 0), ("Panel", 2, 3, 5, 7, 0.012)])
        self.assertEqual(gone, 0)

    def test_a_face_set_back_into_a_third_one(self):
        """Under the panel, 2 mm in front, the wall goes 2 cm back: just there lies the lining. The next pass has to find that."""
        doc = self.glb([("panel", 0, 0, 2, 2, 0.0), ("wall", -1, -1, 3, 3, -0.002), ("lining", -1, -1, 3, 3, -0.022)])
        one = self.uncover.cut(doc)
        self.assertGreater(one, 3.0)
        rest = self.uncover.until_done(doc)
        self.assertGreater(rest[0], 3.0)  # what a single pass would have left in the game
        self.assertLess(rest[-1], self.uncover.DONE)
        self.assertLess(self.uncover.cut(doc), self.uncover.DONE)

    def test_a_part_without_paints(self):
        """Six old town parts name no paint: the hidden face goes all the same, and no paint is invented."""
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder, "a.glb"), Path(folder, "b.glb")
            doc = self.glb([("wall", 0, 0, 4, 4, 0.0), ("panel", 1, 1, 3, 3, 0.0)])
            del doc.doc["materials"]
            for mesh in doc.doc["meshes"]:
                for prim in mesh["primitives"]:
                    prim.pop("material", None)
            doc.write(a)
            self.assertAlmostEqual(self.uncover.file(a, b), 4.0, delta=0.1)
            self.assertNotIn("materials", self.uncover._open(b).doc)

    def test_three_in_one_place(self):
        gone, out = self.run_on([("Wall", 0, 0, 10, 10, 0), ("Panel", 2, 2, 8, 8, 0), ("Plate", 4, 4, 6, 6, 0)])
        self.assertLess(self.left(out), 0.15)
        self.assertAlmostEqual(self.area(out["Plate"][0]), 4, 4)
        self.assertAlmostEqual(sum(self.area(v[0]) for v in out.values()), 100, delta=0.15)


if __name__ == "__main__":
    unittest.main()
