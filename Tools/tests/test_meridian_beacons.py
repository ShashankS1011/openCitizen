"""Physical, chart and contact tests for the three walk-through beacons."""

from __future__ import annotations

import tempfile
import unittest

import numpy as np

from ..sites.city_gen_v2.meridian_beacons import catalog, kit
from ..sites.city_gen_v2.meridian_conservatory import casting
from ..sites.city_gen_v2.mesh_contacts import _components, groups
from ..sites.city_gen_v2.streets.survey import rays
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_meridian_beacons as importer
from ..world.orbital_decks.clearance import intersects
from .test_kharis_windworks import _attributes
from .test_meridian_conservatory import crossing, rigid_volumes, sections, supported

KIT = importer.KIT


def source(part, physical):
    return KIT / (part["id"] + ("_c" if physical else "") + ".glb")


def contacts(t, gap=0.00015):
    """Return exact contact labels without checking a whole tower at once.

    Split on the most balanced local axis, carrying full triangles across
    every slab they touch. Shared face IDs join the local SAT components.
    """
    if len(t) < 90000:
        return groups(t, gap)
    lo, hi = t.min(1), t.max(1)
    c = 0.5 * (lo + hi)
    left, right = [], []

    def visit(ix):
        if len(ix) > 72000:
            med = np.median(c[ix], axis=0)
            quality = np.maximum((lo[ix] <= med + gap).sum(0), (hi[ix] >= med - gap).sum(0))
            axis = np.argmin(quality)
            if quality[axis] < 0.78 * len(ix):
                visit(ix[lo[ix, axis] <= med[axis] + gap])
                visit(ix[hi[ix, axis] >= med[axis] - gap])
                return
        tag = groups(t[ix], gap)
        _, f = np.unique(tag, return_index=True)
        left.append(ix)
        right.append(ix[f[tag]])

    visit(np.arange(len(t)))
    return _components(np.concatenate(left), np.concatenate(right), len(t))[1]


class PublicBeacons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = importer.validate(KIT, placement=catalog.inventory())

    def test_contract_and_replay(self):
        self.assertEqual({p["id"] for p in self.parts}, importer.NAMES)
        self.assertEqual(len(self.parts), 3)
        placement = catalog.inventory()
        placement["parts"][1]["doors"][0]["point"][0] += 0.05
        with self.assertRaisesRegex(ValueError, "Placement changed"):
            importer.validate(KIT, placement=placement)
        for g, record in zip(catalog.lots(), self.parts, strict=True):
            with self.subTest(tower=g.key), tempfile.TemporaryDirectory() as directory:
                # Exact replay within one environment. Across platforms
                # allow the last few bits of sampled curve coordinates.
                fresh = kit.export(g, directory)
                self.assertEqual(fresh, kit.export(g, directory))
                self.assertEqual(set(fresh), set(record))
                for k in set(record) - {"signature"}:
                    self.assertEqual(record[k], fresh[k], k)
                self.assertLess(record["triangles"], 380000)
                self.assertLess(record["collision_triangles"], 42000)

    def test_material_sections(self):
        slots = {key for key, color in casting.FINISH.values()} | {importer.BAY}
        for part in self.parts:
            self.assertLessEqual(len(part["materials"]), 18)
            attrs = _attributes(source(part, False))
            for key, (x, n, uv, color) in zip(part["materials"], attrs, strict=True):
                with self.subTest(tower=part["id"], surface=key):
                    self.assertIn(key, slots)
                    self.assertTrue(np.isfinite(x).all() and np.isfinite(uv).all())
                    self.assertTrue(np.all(color[:, :, 3] == 255))
                    np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1.0, rtol=0.0, atol=0.0001)
                    winding = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
                    self.assertGreater(np.linalg.norm(winding, axis=1).min(), 1.0e-9)
                    self.assertGreater(np.sum(n.mean(axis=1) * winding, axis=1).min(), 0.0)
                    # Detect collapsed inlay tips and UV islands at storage
                    # precision, including the smaller upper throats.
                    snap = np.rint(x * (100.0 * 2**importer.PRECISION))
                    face = np.cross(snap[:, 1] - snap[:, 0], snap[:, 2] - snap[:, 0])
                    self.assertGreater(np.sum(n.mean(axis=1) * face, axis=1).min(), 0.0)
                    half = uv.astype(np.float16).astype(float)
                    for chart in (uv, half):
                        u, v = chart[:, 1] - chart[:, 0], chart[:, 2] - chart[:, 0]
                        self.assertGreater(np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]).min(), 0.0)
                    if key == importer.LEAF:
                        cell = np.floor(uv)
                        # No blade interpolates from one age or pigment
                        # family into the neighbouring chart.
                        self.assertTrue(np.all(cell == cell[:, :1]))
                        self.assertTrue(np.all((cell >= 0) & (cell < [16.0, 4.0])))
                        self.assertEqual(set(cell[:, :, 0].ravel().astype(int)), set(range(16)))
                        self.assertGreater(len(uv), 6000)

    def test_solid_contacts(self):
        for part in self.parts:
            for physical in (True, False):
                with self.subTest(tower=part["id"], physical=physical):
                    file = source(part, physical)
                    faces = read_triangles(file.read_bytes())
                    self.assertEqual(len(faces), part["collision_triangles" if physical else "triangles"])
                    np.testing.assert_allclose(
                        [faces.min((0, 1)), faces.max((0, 1))],
                        [part["bounds_min"], part["bounds_max"]],
                        rtol=0.0,
                        atol=0.00001,
                    )
                    # Triangle SAT includes the floor, canopy, struts, trays,
                    # risers, seeds and the individual folded plant blades.
                    self.assertEqual(len(np.unique(contacts(faces))), 1)
                    if not physical:
                        faces = faces[~np.isin(sections(file, part), [importer.LEAF, importer.BAY])]
                    self.assertGreater(rigid_volumes(faces).min(), 0.0)
                    del faces

    def test_aisles_and_seating(self):
        for part in self.parts:
            for physical in (True, False):
                faces = read_triangles(source(part, physical).read_bytes())
                high = faces.max(1)
                low = faces.min(1)
                floor = faces[(high[:, 2] < 0.045) & (high[:, 2] > 0.020)]
                # Aisles keep the advertised headroom even under a low
                # collector. Check the standing surface on three tracks.
                # The extra cross aisle and rear walk prove access to
                # both sides of the displays, including the back of each.
                paths = [
                    dict(
                        role="cross",
                        points=[[-7.66, 0.37, 0.04], [7.66, 0.37, 0.04]],
                        width_m=1.66,
                        height_m=2.19,
                    ),
                    dict(
                        role="rear",
                        points=[[-8.735, 5.453, 0.04], [8.735, 5.453, 0.04]],
                        width_m=0.791,
                        height_m=2.112,
                    ),
                ]
                for item in [*part["routes"], *paths]:
                    with self.subTest(tower=part["id"], physical=physical, lane=item["role"]):
                        start, end = np.array(item["points"])
                        width = 0.5 * item["width_m"]
                        lo = start + [-width, -width, 0.001]
                        hi = end + [width, width, item["height_m"]]
                        self.assertFalse(intersects(faces, lo, hi))
                        across = np.array(
                            [0.0, 1.0, 0.0] if item["role"] in ("arcade", "cross", "rear") else [1.0, 0.0, 0.0]
                        )
                        for offset in (-0.92 * width, 0.0, 0.92 * width):
                            for pt in np.linspace(start, end, 25)[1:-1]:
                                self.assertTrue(supported(floor, pt + offset * across))
                obstacles = faces[(high[:, 2] > 0.043) & (low[:, 2] < 2.125)]
                for seat in part["seats"]:
                    with self.subTest(tower=part["id"], physical=physical, seat=seat["point"]):
                        point = np.array(seat["point"])
                        approach = np.array(seat["approach"])
                        u, v, _ = seat["facing"]
                        self.assertAlmostEqual(u * u + v * v, 1.0, delta=0.00002)
                        frame = np.array([[-v, u, 0.0], [u, v, 0.0], [0.0, 0.0, 1.0]])
                        near = np.all(
                            (low <= point + [1.36, 1.36, 1.8]) & (high >= point - [1.36, 1.36, 0.45]), axis=1
                        )
                        here = faces[near]
                        local = (here - point) @ frame.T
                        for lower, upper in (
                            ([-0.342, 0.478, -0.442], [0.342, 1.162, 1.6]),
                            ([-0.226, -0.167, 0.017], [0.226, 0.22, 1.17]),
                            ([-0.217, 0.292, -0.42], [0.217, 0.604, 0.217]),
                        ):
                            self.assertFalse(intersects(local, lower, upper))
                        self.assertTrue(supported(here, point, 0.002, 0.002))
                        self.assertTrue(supported(floor, approach))
                        self.assertTrue(
                            any(
                                crossing(obstacles, approach, approach * mask)
                                for mask in ([0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0])
                            )
                        )

    def test_light_anchors(self):
        for part in self.parts:
            file = source(part, False)
            faces = read_triangles(file.read_bytes())
            labels = sections(file, part)
            low, high = faces.min(1), faces.max(1)
            self.assertEqual([x["id"] for x in part["lights"]], ["task", "rack", "cross"])
            for lamp in part["lights"]:
                with self.subTest(tower=part["id"], source=lamp["id"]):
                    u = np.array(lamp["axis"])
                    ray = np.array(lamp["aim"])
                    point = np.array(lamp["point"])
                    unit = np.stack([u, np.cross(ray, u), ray])
                    np.testing.assert_allclose(unit @ unit.T, np.eye(3), rtol=0.0, atol=2.0e-6)
                    self.assertEqual(
                        (lamp["kind"], lamp["priority"]), ("rect", 3 if lamp["id"] == "cross" else 4)
                    )
                    self.assertTrue(point[2] < lamp["reach_m"] <= 7.0)
                    self.assertTrue(0 < lamp["lumens"] <= 6800)
                    colour = lamp["colour"]
                    self.assertTrue(all(0.0 <= x <= 1.0 for x in colour))
                    source_slot = (
                        "MI_Emissive_WarmLantern" if colour[0] == 1.0 else "MI_Emissive_ClinicWhite4800K"
                    )
                    # Check the actual luminous face across both dimensions,
                    # with a clear path below the aperture to the paving.
                    for dx, dy in ((0.0, 0.0), (-0.37, 0.0), (0.37, 0.0), (0.0, -0.31), (0.0, 0.31)):
                        q = point + u * dx * lamp["width_m"] + unit[1] * dy * lamp["height_m"]
                        near = np.all((low[:, :2] <= q[:2] + 0.001) & (high[:, :2] >= q[:2] - 0.001), axis=1)
                        back = rays(faces[near & (labels == source_slot)], q, q - 0.10 * ray)
                        self.assertTrue(len(back) > 0)
                        self.assertAlmostEqual(float(back.min() * 0.10), 0.027, delta=0.00015)
                        self.assertEqual(len(rays(faces[near], q, q + (q[2] - 0.045) * ray)), 0)

    def test_occupied_bays(self):
        """Decode the sealed Windward room sections in each actual export."""
        for part in self.parts:
            with self.subTest(tower=part["id"]):
                visual = source(part, False)
                rooms = _attributes(visual)
                attrs = None
                for material in part["materials"]:
                    data = next(rooms)
                    if material == importer.BAY:
                        attrs = data
                self.assertIsNotNone(attrs)
                pos, n, uv, _ = attrs
                self.assertEqual(len(pos), part["bays"] * 2)
                self.assertGreater(part["bays"], 135)
                # The display frame in each group of six is split at the
                # diagonal. A reflected elevation must preserve chart parity.
                faces = pos[:, :, [0, 2, 1]] * [1.0, -1.0, 1.0]
                first, second = faces[::2], faces[1::2]
                np.testing.assert_array_equal(first[:, [0, 2]], second[:, :2])
                np.testing.assert_array_equal(uv[::2, [0, 2]], uv[1::2, :2])
                h = first[:, 2, 2] - first[:, 1, 2]
                w = np.linalg.norm(first[:, 1] - first[:, 0], axis=1)
                self.assertTrue(np.all((0.54 <= w) & (w <= 8.0) & (0.54 <= h) & (h <= 8.0)))
                self.assertGreater(faces[:, :, 2].min(), 6.12)
                cells = np.floor(0.5 * uv.reshape(-1, 6, 2))
                self.assertTrue(np.all(cells == cells[:, :1]))
                self.assertTrue(np.all((cells >= 0.0) & (cells < [16.0, 4.0])))
                self.assertEqual(set(cells[:, 0, 1]), set(range(4)))
                self.assertGreaterEqual(len(set(cells[:, 0, 0])), 8)
                self.assertTrue(np.all(uv[::2, 0, 0] < uv[::2, 1, 0]))
                self.assertTrue(np.all(uv[::2, 1, 1] > uv[::2, 2, 1]))
                directions = n[::2, 0][:, [0, 2, 1]] * [1.0, -1.0, 1.0]
                self.assertTrue(np.all(np.abs(directions[:, 2]) < 1.0e-6))
                # Every bay faces away from an actual wall, including the
                # narrowed floors and the splayed ends of the upper bridge.
                # The exposed proportion allows structural ribs in front.
                body = read_triangles(source(part, True).read_bytes())
                low, high = body[:, :, 2].min(1), body[:, :, 2].max(1)
                open_count = 0
                for c, d in zip(0.5 * (first[:, 0] + first[:, 2]), directions, strict=True):
                    layer = body[(low < c[2]) & (high > c[2])]
                    back = rays(layer, c, c - 0.091 * d)
                    self.assertTrue(len(back) and np.min(abs(back * 0.091 - 0.051)) < 0.0001)
                    open_count += not len(rays(layer, c, c + 2.711 * d))
                self.assertGreater(open_count, part["bays"] * 0.78)

    def test_silhouettes(self):
        # The sight lines pass through the surveying aperture, the long
        # foundry opening and between the orchard's high collecting leaves.
        visible = {
            "sound": [(-3.94, 34.74), (-4.0, 29.0), (-4.0, 41.2), (1.5, 54.0)],
            "crucible": [(x, z) for x in (-2.1, 0.0, 2.1) for z in (22.0, 29.0, 36.0, 42.0, 68.0)],
            "orchard": [(3.65, 62.0), (4.11, 70.0), (4.86, 73.0), (-3.07, 73.0)],
        }
        occupied = {
            "sound": [(4.23, 29.0), (0.61, 47.13), (-8.98, 29.0)],
            "crucible": [(-7.06, 29.0), (6.97, 29.0), (-0.586, 61.1)],
            "orchard": [(-1.816, 29.0), (0.005, 62.0), (0.0, 70.0)],
        }
        for part in self.parts:
            k = part["family"]
            for physical in (True, False):
                tri = read_triangles(source(part, physical).read_bytes())
                low, high = tri.min(1), tri.max(1)
                for targets, blocked in ((visible[k], False), (occupied[k], True)):
                    for x, z in targets:
                        with self.subTest(tower=k, physical=physical, x=x, z=z):
                            pick = (low[:, 0] <= x) & (x <= high[:, 0]) & (low[:, 2] <= z) & (z <= high[:, 2])
                            hits = rays(tri[pick], np.array([x, -8.0, z]), np.array([x, 8.0, z]))
                            self.assertEqual(bool(len(hits)), blocked)

    def test_underside(self):
        from ..sites.city_gen_v2.meridian_beacons import (
            atelier,
            crucible,
            orchard,
            sound,
        )

        for g in catalog.lots():
            for col in (False, True):
                with self.subTest(tower=g.key, physical=col):
                    p = atelier.Hall(col)
                    shell = {"sound": sound, "crucible": crucible, "orchard": orchard}[g.family]
                    shell.build(p, g)
                    # Stops descending foliage and broad truss shoes from
                    # punching through the gallery ceiling at the first tier.
                    z = min(t[:, :, 2].min() for _, t in p.triangles())
                    self.assertGreater(z, 5.158)
                    self.assertLess(z, 5.951)
                    del p


if __name__ == "__main__":
    unittest.main()
