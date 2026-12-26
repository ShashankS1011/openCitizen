"""Street surface, material, receipt and legacy-pair checks for the NEXT overlay."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2 import publish_plating as stock
from Tools.sites.city_gen_v2 import publish_quarter_ground as publisher
from Tools.sites.city_gen_v2.boulevards import coating, plates
from Tools.sites.city_gen_v2.boulevards.design import Style
from Tools.sites.city_gen_v2.chunk_mesh import ChunkMesh
from Tools.sites.city_gen_v2.street_plating import _Metals, _Sheet
from Tools.sites.city_gen_v2.street_surface import HalfRoad
from Tools.unreal import import_meridian_ground as ground
from Tools.unreal import quarter_ground_receipt as receipt
from Tools.tests.source_models import needs_models


M = _Metals(stock.ground.SLOT_IDX)


def style(width, *, civic):
    return Style(
        width > 8.0,
        civic,
        not civic,
        M.gold if civic else M.blue,
        4,
        0.1 if civic else 0.87,
        0.95,
    )


class Faces:
    def __init__(self):
        self.items = []

    def face(self, pts, slot, collide=False):
        if collide:
            raise AssertionError("A road inlay cannot add a collider")
        for i in range(1, len(pts) - 1):
            self.items.append((slot, (pts[0], pts[i], pts[i + 1])))


class CastSurface(unittest.TestCase):
    def assert_partition(self, corners, cells):
        """No overlapping faces, inverted normals, absent grade or raised strips."""
        host = s.Polygon(corners)
        self.assertTrue(host.is_valid)
        vertices = np.asarray([q for _, q in cells.items])
        shapes = s.polygons(vertices[:, :, :2])
        # On a nanometre grid: older GEOS (3.12) can lose a whole triangle in a union without one.
        union = s.union_all(shapes, grid_size=1.0e-9)
        self.assertAlmostEqual(float(s.area(shapes).sum()), host.area, places=7)
        self.assertLess(union.symmetric_difference(host).area, 1.0e-8)
        self.assertTrue(s.is_ccw(s.get_exterior_ring(shapes)).all())
        # Each vertex and triangle centre must be on one of the two source planes.
        a, b, c, d = np.asarray(corners)
        normal = np.array([np.cross(b - a, c - a), np.cross(c - a, d - a)])
        for q in (*vertices.transpose(1, 0, 2), vertices.mean(axis=1)):
            delta = q - a
            side = np.cross(np.broadcast_to(c - a, delta.shape), delta)[:, 2] > 0
            error = np.sum(normal[side.astype(int)] * delta, axis=1)
            np.testing.assert_allclose(error, 0.0, atol=1.0e-8)

    def test_flared_graded_crossings_tapers_and_travel_bands(self):
        for w in (6.0, 9.0, 10.0):
            for length in (0.80, 2.80, 5.9, 7.6, 18.1, 53.0, 129.0):
                corners = (
                    (0.0, 0.0, 0.0),
                    (length, 0.0, length * 0.042),
                    (length + 0.23, w, length * 0.042 - 0.16),
                    (-0.19, w, 0.21),
                )
                faces = Faces()
                slab = _Sheet(faces, corners, w)
                self.assertFalse(slab.planar)
                plates.deck(slab, M, style(w, civic=True), length == 2.80)
                with self.subTest(length=length, width=w):
                    self.assert_partition(corners, faces)
                    palette = {slot for slot, _ in faces.items}
                    if length == 2.80:
                        self.assertTrue({M.pearl, M.bronze, M.housing} <= palette)
                    elif length >= 1.0:
                        self.assertTrue({M.grate, M.iron, M.curb, M.gold} <= palette)

    def test_mitres_close_and_folded_forks_retain_the_host(self):
        for width in (6.0, 9.0, 10.0):
            points = [
                (x, y, 0.034 * x + 0.018 * y)
                for x, y in (
                    (3.135, 3.135),
                    (width, 3.135),
                    (width, width - 0.52),
                    (width - 0.52, width - 0.52),
                )
            ]
            faces = Faces()
            self.assertTrue(
                plates.turn(faces.face, points, width, M, style(width, civic=False))
            )
            self.assert_partition(points, faces)
            points[2], points[3] = points[3], points[2]
            folded = Faces()
            self.assertFalse(
                plates.turn(folded.face, points, width, M, style(width, civic=False))
            )
            self.assertFalse(folded.items)

    def test_joint_from_903_to_904_and_other_short_returns(self):
        from Tools.sites.city_gen_v2.boulevards.design import Network
        from Tools.sites.city_gen_v2.boulevards.easing import ease
        from Tools.sites.city_gen_v2.street_surface import StreetNetwork
        from Tools.sites.city_gen_v2.surface_validation import surface_delta

        chunks = json.loads(stock.ground.DEFAULT_SPEC.read_bytes())["chunks"]
        net = StreetNetwork(chunks, district_bridges=True)
        visual = Network(chunks, district_bridges=True)
        road = chunks[12]["streets"][545]
        _, arm = net.halves(road)

        def support():
            a, b, c, d = (
                arm.curb(0.0),
                arm.curb(1.0),
                arm.outside(1.0),
                arm.outside(0.0),
            )
            triangles = np.array(((a, b, c), (a, c, d)))
            return surface_delta(
                np.linspace(
                    (-944.87866, 1522.96792, 48.4939),
                    (-944.80205, 1522.94553, 48.50553),
                    41,
                ),
                [triangles],
            )

        self.assertGreater(np.count_nonzero(~np.isfinite(support())), 0)
        adjusted = ease(net)
        self.assertEqual(adjusted, ease(visual))
        self.assertEqual(len(adjusted), 12)
        self.assertEqual(ease(net), {})
        for (a, p), (b, q) in adjusted.items():
            self.assertEqual((a, p[:2]), (b, q[:2]))
            self.assertLess(abs(p[2] - q[2]), 0.15)
            self.assertEqual(
                sum(
                    end is adjusted[a, p]
                    for item in net.edges.values()
                    for end in (item.start, item.end)
                ),
                2,
            )
        self.assertLess(np.max(abs(support())), 0.10)
        self.assertLess(np.max(abs(np.diff(support()))), 0.002)

    def test_only_the_cast_position_and_material_can_receive_wear(self):
        origin = np.array([-1400.0, 845.0, 31.0])
        mesh = ChunkMesh(stock.ground.SLOTS)
        arm = HalfRoad(tuple(origin), tuple(origin + [8.0, 0.0, 0.0]), 10.0, 2.0)
        wet = coating.Finish(origin)
        road = wet.writer(mesh, arm, style(10.0, civic=False))
        a = origin + np.array([[0.0, 0.54, 0.0], [4.0, 0.54, 0.0], [4.0, 3.45, 0.0]])
        road.face(a, M.iron)
        road.face(a + [0.0, 0.4, 0.0], M.gold)
        mesh.face(a + [0.0, 12.0, 3.0], M.iron)
        mesh.translate(-origin)
        files = stock._Files()
        row = mesh.export("road", files)
        prior = files.data.copy()
        wet.apply(files, row)
        self.assertEqual(prior["road_c.glb"], files.data["road_c.glb"])
        before = np.frombuffer(prior["road.glb"], "u1")
        after = np.frombuffer(files.data["road.glb"], "u1")
        (length,) = unpack_from("<I", before, 12)
        doc = json.loads(prior["road.glb"][20 : 20 + length])
        streams = SimpleNamespace(doc=doc, blob=memoryview(after)[28 + length :])
        for prim in doc["meshes"][0]["primitives"]:
            attr = prim["attributes"]
            name = doc["materials"][prim["material"]]["name"]
            rgba = coating._stream(streams, attr["COLOR_0"], "u1", 4)
            if name == "mn_drain_grate":
                xyz = coating._stream(streams, attr["POSITION"], "<f4", 3)
                used = xyz[:, 1] < 1.0
                self.assertTrue(np.all(rgba[used, 2:] == [0, 255]))
                self.assertGreater(
                    int(rgba[xyz[:, 2] > -1.0, 1].min()),
                    int(rgba[used & (xyz[:, 2] < -1.0), 1].max()),
                )
                self.assertTrue((rgba[~used, 2] != 0).all())
        # Three pilot vertices, at most the three RGB bytes each.
        self.assertGreater(np.count_nonzero(before != after), 0)
        self.assertLessEqual(np.count_nonzero(before != after), 9)
        with self.assertRaisesRegex(ValueError, "authored colour"):
            wet.apply(files, row)


class BoulevardReceipt(unittest.TestCase):
    def test_distinct_approved_generations_and_exact_source_pairs(self):
        old = receipt.read_receipt(publisher.RECIPE, expected=receipt.SHA256)
        new = receipt.read_receipt(
            publisher.BOULEVARD_RECIPE, expected=receipt.BOULEVARD_SHA256
        )
        self.assertEqual(
            (old["schema"], new["schema"]),
            ("meridian_quarter_ground_v1", "meridian_quarter_ground_v2"),
        )
        self.assertEqual(old["bearings"], new["bearings"])
        self.assertEqual(old["geometry"], new["geometry"])
        before = {r["id"]: r for r in old["parts"]}
        after = {r["id"]: r for r in new["parts"]}
        self.assertEqual(len(before), 10)
        self.assertEqual(
            set(after),
            {"th01_pier"} | {f"meridian_next_chunk_{i:02d}" for i in range(33)},
        )
        self.assertEqual(len(after), 34)
        # This comparison is independent of the road shader and panel treatment.
        # Regenerated collision also includes eased joints and removal of obsolete fixture supports.
        changed = {f"meridian_next_chunk_{i:02d}" for i in range(2, 31)} | {
            "th01_pier"
        }
        actual = {
            k
            for k, spec in after.items()
            if spec["collision"] != before.get(k, spec["base"])["collision"]
        }
        self.assertEqual(changed, actual)
        for name, row in before.items():
            for col in ("base", "before", "kit", "materials"):
                self.assertEqual(row[col], after[name][col], (name, col))
            self.assertNotEqual(row["visual"], after[name]["visual"])
        self.assertEqual(len(ground.packages(new["parts"])), 68)
        self.assertEqual(
            ground.layer(new["parts"], receipt.BOULEVARD_SHA256)["parts"], sorted(after)
        )
        with self.assertRaisesRegex(ValueError, "generation"):
            receipt.read_receipt(publisher.RECIPE, expected=receipt.BOULEVARD_SHA256)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / receipt.RECEIPT
            new["parts"].pop(0)
            path.write_text(json.dumps(new, indent=2) + "\n")
            with self.assertRaisesRegex(ValueError, "Unapproved"):
                receipt.verified(path.parent)

    @needs_models("modular_master_registry.json")
    def test_real_corner_tile_and_proxy_replay(self):
        contract = receipt.read_receipt(publisher.BOULEVARD_RECIPE)
        chunks = publisher._streets(contract, publisher.BOULEVARD_TILES, boulevards=True)
        rows = publisher._meshes(chunks, boulevards=True)
        folder, row, files = next(rows)
        self.assertEqual(row["id"], "meridian_next_chunk_00")
        expected = next(v for v in contract["parts"] if v["id"] == row["id"])
        publisher._pair(None, folder, row, files, expected)
        self.assertEqual(
            sha256(files.data[row["collision_glb"]]).hexdigest(),
            expected["base"]["collision"],
        )
        self.assertEqual(row["materials"], expected["materials"])
        rows.close()


if __name__ == "__main__":
    unittest.main()
