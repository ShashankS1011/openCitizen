"""Test the two optional Meridian crowns against the actual shipping GLBs."""

import json
import math
import unittest
import numpy as np

from ..sites.city_gen_v2 import canopy as c
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_meridian_canopy as editor


def primitives(path):
    raw = path.read_bytes()
    end = 20 + int.from_bytes(raw[12:16], "little")
    doc = json.loads(raw[20:end])

    def read(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        dtype = {5121: "u1", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        offset = end + 8 + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(
            raw, dtype, count=v["byteLength"] // np.dtype(dtype).itemsize, offset=offset
        ).reshape((a["count"], -1))

    for p in doc["meshes"][0]["primitives"]:
        ids = read(p["indices"]).reshape(-1, 3)
        yield {key: read(value)[ids] for key, value in p["attributes"].items()}


def cross(t):
    return np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])


def covered(t, center, eye):
    """Pinhole pixel centres on source triangles. Count a hit once at any depth."""
    f = c.unit(center - eye)
    r = c.orthogonal(f)
    up = np.cross(f, r)
    dt = t - eye
    xy = (dt @ np.stack((r, up), axis=1)) * (636.0 / (dt @ f))[:, :, None]
    mask = np.zeros((720, 1280), bool)
    for q in np.array_split(xy, 12):
        lo = np.ceil(q.min(1)).astype(int)
        hi = np.floor(q.max(1)).astype(int)
        w, h = (hi - lo + 1).T
        count = w * h
        ids = np.repeat(np.arange(len(q)), count)
        j = np.arange(len(ids)) - np.repeat(np.cumsum(count) - count, count)
        x = lo[ids, 0] + j % w[ids]
        y = lo[ids, 1] + j // w[ids]
        tri = q[ids]
        delta = np.roll(tri, -1, axis=1) - tri
        area = delta[:, :, 0] * (y[:, None] - tri[:, :, 1]) - delta[:, :, 1] * (x[:, None] - tri[:, :, 0])
        inside = (area.min(1) >= 0.0) | (area.max(1) <= 0.0)
        mask[y[inside] + 360, x[inside] + 640] = True
    return mask.sum()


class MeridianCanopy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hosts = c.ROOT / "SourceAssets/generated/loc_kit/meridian_next_chunks_kit"
        cls.parts = editor.validate(c.OUT, cls.hosts)
        cls.crowns = {name: c.Crown(host) for name, host in c.TYPES.items()}

    def test_original_generator_still_matches_installed_kit(self):
        for host in c.TYPES.values():
            mesh = c.ChunkMesh(c.SLOTS)
            c.quay.make_tree(mesh, c.SLOT_IDX, host)
            groups = mesh.triangles()
            slots = sorted({slot for slot, solid in groups})
            tris = np.concatenate([a for slot in slots for (i, solid), a in groups.items() if slot == i])
            old = read_triangles((self.hosts / (host + ".glb")).read_bytes())
            np.testing.assert_array_equal(old, tris)

    def test_visuals_share_original_collision_and_bounds(self):
        d = json.loads((c.ROOT / "Content/Places/meridian_next_v2.json").read_text())
        for name, host in c.TYPES.items():
            with self.subTest(kit=name):
                asset = editor.HOST + "/SM_" + host
                self.assertEqual(d["blocks"][d["block_part_ids"].index(host)], asset + ".SM_" + host)
                old = read_triangles((self.hosts / (host + ".glb")).read_bytes())
                collider = read_triangles((self.hosts / (host + "_c.glb")).read_bytes())
                new = read_triangles((c.OUT / (name + ".glb")).read_bytes())
                crown = self.crowns[name]
                np.testing.assert_array_equal(collider, crown.solid)
                self.assertFalse((c.OUT / (name + "_c.glb")).exists())
                self.assertEqual(len(new), crown.count)
                self.assertLess(crown.count, 123000 if crown.linden else 42000)
                count = len(crown.indices) // 3
                np.testing.assert_array_equal(new[count : count + len(collider)], collider)
                np.testing.assert_array_equal(new[count:], np.concatenate([crown.wood, crown.twig]))
                np.testing.assert_array_equal(
                    new[:count].reshape(-1, 3), crown.positions.reshape(-1, 3)[crown.indices]
                )
                np.testing.assert_allclose(new.min((0, 1)), old.min((0, 1)), rtol=0.0, atol=1e-6)
                np.testing.assert_allclose(new.max((0, 1)), old.max((0, 1)), rtol=0.0, atol=1e-6)
                self.assertGreaterEqual(new[:count, :, 2].min(), crown.lo[2])

    def test_stems_carry_every_leaf(self):
        for name, crown in self.crowns.items():
            with self.subTest(kit=name):
                joint, t = zip(*crown.joints)
                ends = crown.stem_lines[list(joint)]
                p = ends[:, 0] + (ends[:, 1] - ends[:, 0]) * np.asarray(t)[:, None]
                self.assertEqual(len(p), len(crown.positions))
                np.testing.assert_allclose(crown.positions[:, 0], p, rtol=0.0, atol=5e-7)
                for index, (a, b) in enumerate(crown.stem_lines):
                    if index % 7:
                        parent = index - index % 7 if (index % 7) % 2 else index - 1
                        np.testing.assert_array_equal(a, crown.stem_lines[parent, 1])
                branchpoints = c.scaffold(crown.host)[1]
                np.testing.assert_allclose(
                    crown.stem_lines[::7, 0],
                    np.repeat(np.array([p[3] for p in branchpoints]), 5 if crown.linden else 6, axis=0),
                    rtol=0.0,
                    atol=5e-7,
                )

    def test_chart_integrity_and_cooked_precision(self):
        for name, crown in self.crowns.items():
            with self.subTest(kit=name):
                leaves, wood = primitives(c.OUT / (name + ".glb"))
                for part in (leaves, wood):
                    self.assertTrue(np.all(part["COLOR_0"][:, :, 3] == 255))
                    p = part["POSITION"]
                    fn = cross(p)
                    n = part["NORMAL"]
                    np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1.0, rtol=0.0, atol=2e-6)
                    # Smooth normals must still point into the geometric hemisphere.
                    dot = np.einsum("ijk,ik->ij", n, fn / np.linalg.norm(fn, axis=1)[:, None])
                    self.assertGreater(dot.min(), 0.60)
                    # A margin of one position bit beyond the importer setting.
                    for grid in (1600.0, 3200.0):
                        quantized = cross(np.rint(p * grid))
                        self.assertTrue(np.all((fn * quantized).sum(1) > 0.0))
                    uv = part["TEXCOORD_0"].astype(np.float16).astype(np.float64)
                    self.assertGreater(np.abs(np.linalg.det(uv[:, 1:] - uv[:, :1])).min(), 1e-6)
                self.assertGreater(np.ptp(leaves["COLOR_0"][:, :, 1]), 16)
                tiles = leaves["TEXCOORD_0"].astype(np.float16)
                self.assertTrue(np.all(np.floor(tiles) == np.floor(tiles[:, :1])))
                self.assertTrue(np.all((tiles[:, :, 0] >= 8.0) == crown.linden))
                self.assertGreater(np.abs(tiles - np.rint(tiles)).min(), 0.063)
                np.testing.assert_array_equal(
                    leaves["TEXCOORD_0"].reshape(-1, 2), crown.uv.reshape(-1, 2)[crown.indices]
                )

    def test_projected_area_near_and_medium(self):
        for name, crown in self.crowns.items():
            host = self.hosts / (crown.host + ".glb")
            # Ignore wood in both versions. Old leaves and solid clumps are
            # closed meshes. New leaves are opaque two-sided single shells.
            old = np.concatenate([p["POSITION"] for p in list(primitives(host))[:2]])
            new = next(primitives(c.OUT / (name + ".glb")))["POSITION"]
            self.assertLess(
                2 * np.linalg.norm(cross(new), axis=1).sum(), 1.5 * np.linalg.norm(cross(old), axis=1).sum()
            )
            center = np.array([0.0, 4.85 if crown.linden else 3.45, 0.0])
            for distance, angle, angle_up in ((8.0, 0.93, -0.24), (39.0, 2.12, 0.17)):
                eye = center + distance * c.unit(np.array([math.cos(angle), angle_up, math.sin(angle)]))
                with self.subTest(kit=name, distance=distance):
                    ratio = covered(new, center, eye) / covered(old, center, eye)
                    self.assertGreater(ratio, 0.90)
                    self.assertLess(ratio, 1.1)


if __name__ == "__main__":
    unittest.main()
