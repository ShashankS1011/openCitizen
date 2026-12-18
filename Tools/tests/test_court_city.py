"""Physical contract for the Meridian court kit, measured on final GLBs."""

from __future__ import annotations

from itertools import product
import json
import struct
import unittest

import numpy as np

from ..sites.city_gen_v2.courtcity import catalog, kit
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..sites.city_gen_v2.mesh_contacts import groups
from ..unreal import import_court_city as importer
from ..world.orbital_decks.clearance import intersects


# A 0.90 m wide, 1.90 m tall capsule, substantially wider than the pawn.
R = 0.45
HEAD = 1.9
# Measured into each lot from its own street line. This centreline works
# across a party-wall joint even if the two porch depths differ.
ALLEY = 1.995


def triangles(b, solid):
    return read_triangles((kit.DEST / (b.id + ("_c" if solid else "") + ".glb")).read_bytes())


def mesh_sections(path):
    packet = path.read_bytes()
    n = struct.unpack_from("<I", packet, 12)[0]
    doc = json.loads(packet[20 : 20 + n])

    def arr(index, fields):
        item = doc["accessors"][index]
        view = doc["bufferViews"][item["bufferView"]]
        off = 28 + n + view.get("byteOffset", 0) + item.get("byteOffset", 0)
        fmt = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[item["componentType"]]
        return np.ndarray(
            (item["count"], fields),
            fmt,
            packet,
            off,
            strides=(view.get("byteStride", fields * np.dtype(fmt).itemsize), np.dtype(fmt).itemsize),
        )

    for prim in doc["meshes"][0]["primitives"]:
        mat = doc["materials"][prim["material"]]["name"]
        a = prim["attributes"]
        ids = arr(prim["indices"], 1).reshape(-1, 3)
        yield mat, arr(a["POSITION"], 3)[ids], arr(a["NORMAL"], 3)[ids], arr(a["TEXCOORD_0"], 2)[ids]


def reserved(route):
    """The full posted width, not just an actor's centre ray."""
    points = np.array(route["points"])
    low = points.min(0)
    high = points.max(0)
    direction = int(np.argmax(high[:2] - low[:2]))
    low[1 - direction] -= route["width_m"] * 0.5
    high[1 - direction] += route["width_m"] * 0.5
    high[2] += route["height_m"]
    return low, high


def swept(a, b):
    """A conservative swept capsule for a horizontal, straight segment.

    Minkowski sum with a circumscribed square footprint covers the caps
    and all points between consecutive centres. There is no sample step.
    """
    return (np.minimum(a, b) - [R, R, 0.0], np.maximum(a, b) + [R, R, HEAD])


class TestCourtCity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = importer.validate(kit.DEST)

    def test_inventory(self):
        lots = list(catalog.lots())
        self.assertEqual(len(lots), 39)
        self.assertEqual({b.id for b in lots}, importer.NAMES)
        self.assertEqual(len(set(p["signature"] for p in self.parts)), len(lots))
        for b, p in zip(lots, self.parts, strict=True):
            self.assertEqual(b.entry(), {k: p[k] for k in b.entry()})
            self.assertLessEqual(p["floors"], 14)
            self.assertGreaterEqual(p["floors"], 3 if b.low else 5)
            self.assertLessEqual(len(p["materials"]), 22)
            self.assertLess(p["collision_triangles"], 12000)
            self.assertEqual(len(p["doors"]), len(b.rooms))
            self.assertEqual(len(p["exits"]), 2 + 2 * int(b.through) + len(b.rooms))
            self.assertEqual([g["point"][0] for g in p["doors"]], list(b.door_x))
        self.assertEqual(sum(p["through"] for p in self.parts), 18)
        self.assertEqual(sum(len(p["doors"]) for p in self.parts), 63)

    def test_collision_and_render_bounds_include_crown_and_foot(self):
        for b, solid in product(catalog.lots(), (False, True)):
            with self.subTest(lot=b.id, collision=solid):
                v = triangles(b, solid)
                np.testing.assert_allclose(
                    [v.min(axis=(0, 1)), v.max(axis=(0, 1))], b.bounds, rtol=0.0, atol=1.0e-5
                )
                a, t, c = v.transpose(1, 0, 2)
                self.assertTrue(np.all(np.linalg.norm(np.cross(t - a, c - a), axis=1) > 1.0e-6))

    def test_watertight_paving_and_physical_rooms(self):
        for b in catalog.lots():
            t = triangles(b, True)
            with self.subTest(lot=b.id):
                slab = t[np.all(np.abs(t[:, :, 2] - catalog.PAVING) < 1.0e-5, axis=1)]
                a, u, v = slab.transpose(1, 0, 2)
                signed = np.cross(u - a, v - a)[:, 2] * 0.5
                self.assertTrue((signed > 0.0).all())
                self.assertEqual(len(slab), 2)
                self.assertAlmostEqual(float(signed.sum()), b.width * b.depth, places=4)
                self.assertEqual(
                    {tuple(a) for a in slab[:, :, :2].reshape(-1, 2)}, set(product((-b.a, b.a), (-b.b, b.b)))
                )
                self.assertEqual(intersects(t, [-R, -b.b, 0.06], [R, b.b, HEAD]), not b.through)
                # A real partition, not a silhouette or a door cut through the back.
                for door in b.entry()["doors"]:
                    x, y, _ = door["point"]
                    self.assertTrue(
                        intersects(
                            t,
                            [x - 0.1, y + b.retail_depth - 0.242, 0.18],
                            [x + 0.1, y + b.retail_depth + 0.113, 2.01],
                        )
                    )

    def test_passage_exits_entrances_and_covered_walk(self):
        for b, solid in product(catalog.lots(), (True, False)):
            v = triangles(b, solid)
            # Visual drip grooves and threshold trim stand at most 16 mm
            # above a continuous collision slab. No such margin on collision.
            floor_gap = 0.0001 if solid else 0.016
            checked = [(g["role"], *reserved(g)) for g in b.entry()["routes"]]
            z = catalog.PAVING
            y = ALLEY - b.b
            pairs = [((-b.a - R, y, z), (b.a + R, y, z))]  # Beyond both party walls
            if b.through:
                pairs.append(((0.0, -b.b - R, z), (0.0, b.b + R, z)))
            for x in b.door_x:
                pairs.append(((x, -b.b - R, z), (x, b.wall_y + b.customer_stop, z)))
            checked.extend(("capsule", *swept(a, c)) for a, c in pairs)
            # Restrict only by height, so a thin rail or brace still fails.
            v = v[(v[:, :, 2].min(1) < 3.28) & (v[:, :, 2].max(1) > z + floor_gap)]
            for role, lo, hi in checked:
                with self.subTest(lot=b.id, collision=solid, route=role, lo=lo):
                    self.assertFalse(intersects(v, lo + [0.0, 0.0, floor_gap], hi))

    def test_continuity_at_every_kind_of_party_wall(self):
        # The two physical sweeps above include the 450 mm runout on
        # both sides. Check all width/depth pairs at a shared street line.
        for left, right in product(catalog.lots(), repeat=2):
            for b, which in ((left, 1), (right, 0)):
                a = b.entry()["exits"][which]
                x, y, z = a["point"]
                self.assertEqual(x, (2 * which - 1) * b.a)
                self.assertEqual(z, catalog.PAVING)
                self.assertGreaterEqual(a["width_m"] * 0.5 - abs(y + b.b - ALLEY), R)

    def test_crowns_have_real_bearings(self):
        # Every roof member must be connected to the structure below
        # the roof line. A shaded pane or a luminous strip cannot serve
        # as a supporting member. Check the exported triangle soup, not
        # the collision proxies or a box containing the entire building.
        for b in catalog.lots():
            with self.subTest(lot=b.id):
                below = b.roof - 0.4
                parts = []
                for slot, pos, _, _ in mesh_sections(kit.DEST / (b.id + ".glb")):
                    if slot == importer.BAY or slot.startswith("MI_Emissive_"):
                        continue
                    # glTF uses +Y as its up vector.
                    parts.append(pos[pos[:, :, 1].max(axis=1) > below])
                t = np.concatenate(parts)
                self.assertGreater(len(t), 0)
                support = groups(t, gap=0.00008)
                seated = t[:, :, 1].min(axis=1) <= below
                self.assertTrue(np.isin(support, support[seated]).all())

    def test_windows_winding_and_half_precision_uv(self):
        for entry in self.parts:
            bays = 0
            for slot, p, n, uv in mesh_sections(kit.DEST / (entry["id"] + ".glb")):
                with self.subTest(lot=entry["id"], material=slot):
                    self.assertTrue(np.isfinite(n).all() and np.isfinite(uv).all())
                    cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
                    self.assertTrue(((cross * n[:, 0]).sum(1) > 0.0).all())

                    def determinant(points):
                        u = points[:, 1] - points[:, 0]
                        v = points[:, 2] - points[:, 0]
                        return u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]

                    packed = uv.astype("f2").astype("f4")
                    self.assertTrue((determinant(packed) * determinant(uv) > 0.0).all())
                    if slot == importer.BAY:
                        # Each triangle uses exactly one of the sealed,
                        # cropped 5 x 3.1 m Meridian room charts.
                        ids = np.floor(packed * 0.5 + 0.125)
                        self.assertTrue((ids[:, 0:1] == ids).all())
                        self.assertTrue(((ids >= 0.0) & (ids < [16, 4])).all())
                        crop = packed - 2.0 * ids
                        self.assertTrue(((crop >= 0.0) & (crop <= 1.0)).all())
                        bays += len(ids) // 2
            self.assertEqual(bays, entry["bays"])


if __name__ == "__main__":
    unittest.main()
