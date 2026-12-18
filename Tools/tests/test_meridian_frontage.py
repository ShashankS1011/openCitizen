"""Check actual exported shops at renderer, collision and human dimensions."""

from __future__ import annotations

import unittest
from tempfile import TemporaryDirectory

import numpy as np

from ..sites.city_gen_v2.meridian_conservatory.casting import FINISH
from ..sites.city_gen_v2.meridian_frontage import catalog, kit
from ..sites.city_gen_v2.meridian_frontage.joinery import lamp_colour
from ..sites.city_gen_v2.streets.survey import rays
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_meridian_frontage as importer
from ..world.orbital_decks.clearance import intersects
from .test_kharis_windworks import _attributes
from .test_meridian_beacons import contacts
from .test_meridian_conservatory import rigid_volumes, sections, supported


class ShopAudit:
    """Shared tests for straight and returning street walls."""

    @classmethod
    def setUpClass(cls):
        cls.parts = cls.loader.validate(cls.loader.KIT, placement=cls.catalog.inventory())

    def source(self, p, collision=False):
        return self.loader.KIT / (p["id"] + ("_c" if collision else "") + ".glb")

    def test_replay(self):
        self.assertEqual({p["id"] for p in self.parts}, set(self.loader.SIZES))
        for g, p in zip(self.catalog.lots(), self.parts, strict=True):
            with self.subTest(shop=g.family), TemporaryDirectory() as folder:
                actual = self.builder.export(g, folder)
                # Allow only binary signatures to vary by platform. Rebuild one
                # representative per kit twice on the same hardware as well.
                if p == self.parts[0]:
                    self.assertEqual(actual, self.builder.export(g, folder))
                self.assertEqual(list(actual), list(p))
                for k in set(actual) - {"signature"}:
                    self.assertEqual(actual[k], p[k], k)
                self.assertLess(p["triangles"], self.visual_budget)
                self.assertLess(p["collision_triangles"], self.physical_budget)
                self.assertLessEqual(len(p["materials"]), 18)

    def test_stale_door(self):
        stale = self.catalog.inventory()
        stale["parts"][0]["doors"][0]["point"][0] += 0.22
        with self.assertRaisesRegex(ValueError, "Placement changed"):
            self.loader.validate(self.loader.KIT, placement=stale)

    def test_architectural_contacts(self):
        # Face contact, including leaves and window overlays. A component not
        # joined through other geometry to the ground is a floating object.
        for p in self.parts:
            for solid in (True, False):
                with self.subTest(shop=p["id"], collision=solid):
                    file = self.source(p, solid)
                    t = read_triangles(file.read_bytes())
                    np.testing.assert_allclose(
                        [t.min((0, 1)), t.max((0, 1))],
                        [p["bounds_min"], p["bounds_max"]],
                        atol=0.00001,
                        rtol=0.0,
                    )
                    self.assertEqual(len(np.unique(contacts(t))), 1)
                    if not solid:
                        t = t[~np.isin(sections(file, p), [importer.LEAF, importer.BAY])]
                    self.assertGreater(rigid_volumes(t).min(), 0.0)

    def test_renderer_precision(self):
        for p in self.parts:
            for m, (x, n, uv, ink) in zip(p["materials"], _attributes(self.source(p)), strict=True):
                with self.subTest(shop=p["id"], material=m):
                    self.assertTrue(np.isfinite(x).all() and np.isfinite(uv).all())
                    np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1.0, atol=0.0001, rtol=0.0)
                    self.assertTrue(np.all(ink[:, :, 3] == 255))
                    snap = np.rint(x * (100.0 * 2**importer.PRECISION))
                    for coords in (x, snap):
                        normal = np.cross(coords[:, 1] - coords[:, 0], coords[:, 2] - coords[:, 0])
                        self.assertTrue(np.all((n.mean(1) * normal).sum(1) > 0.0))
                    for chart in (uv, uv.astype(np.float16).astype(float)):
                        u, v = chart[:, 1] - chart[:, 0], chart[:, 2] - chart[:, 0]
                        self.assertTrue(np.all(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0] != 0.0))
                    if m == importer.LEAF:
                        cell = np.floor(uv)
                        self.assertTrue(np.all(cell == cell[:, :1]))
                        self.assertTrue(np.all((cell >= 0) & (cell < [16.0, 4.0])))

    def test_bay_backing(self):
        for p in self.parts:
            with self.subTest(shop=p["id"]):
                self.assertEqual(p["materials"][-1], importer.BAY)
                for attrs in _attributes(self.source(p)):
                    pass
                pos, n, uv, _ = attrs
                self.assertEqual(len(pos), 2 * p["bays"])
                self.assertGreaterEqual(p["bays"], 3)
                paired = pos[:, :, [0, 2, 1]] * [1.0, -1.0, 1.0]
                np.testing.assert_array_equal(paired[::2, [0, 2]], paired[1::2, :2])
                np.testing.assert_array_equal(uv[::2, [0, 2]], uv[1::2, :2])
                self.assertGreater(paired[:, :, 2].min(), 3.0)
                cells = np.floor(0.5 * uv.reshape(-1, 6, 2))
                self.assertTrue(np.all(cells == cells[:, :1]))
                self.assertTrue(np.all((cells >= 0.0) & (cells < [16.0, 4.0])))
                self.assertTrue(np.all(uv[::2, 0, 0] < uv[::2, 1, 0]))
                self.assertTrue(np.all(uv[::2, 1, 1] > uv[::2, 2, 1]))
                normals = n[::2, 0][:, [0, 2, 1]] * [1.0, -1.0, 1.0]
                colliders = read_triangles(self.source(p, True).read_bytes())
                for centre, direction in zip(paired[::2, [0, 2]].mean(1), normals, strict=True):
                    hits = rays(colliders, centre, centre - 0.091 * direction)
                    self.assertTrue(len(hits) > 0)
                    self.assertLess(np.min(np.abs(0.091 * hits - 0.051)), 0.0001)

    def test_lamp_mounts(self):
        for p in self.parts:
            file = self.source(p)
            t = read_triangles(file.read_bytes())
            lo, hi = t.min(1), t.max(1)
            palette = sections(file, p)
            for lamp in p["lights"]:
                with self.subTest(shop=p["id"], lamp=lamp["id"]):
                    point, u, forward = [np.array(lamp[k]) for k in ("point", "axis", "aim")]
                    material = FINISH[lamp_colour(lamp["colour"])][0]
                    v = np.cross(forward, u)
                    np.testing.assert_allclose(
                        np.stack([u, v, forward]) @ np.stack([u, v, forward]).T,
                        np.eye(3),
                        atol=1.0e-6,
                        rtol=0,
                    )
                    for i, j in ((0.0, 0.0), (-0.37, 0.0), (0.37, 0.0), (0.0, -0.31), (0.0, 0.31)):
                        at = point + i * lamp["width_m"] * u + j * lamp["height_m"] * v
                        nearby = np.all((lo[:, :2] < at[:2] + 0.001) & (hi[:, :2] > at[:2] - 0.001), axis=1)
                        distances = rays(t[nearby & (palette == material)], at, at - 0.1 * forward)
                        self.assertTrue(len(distances) > 0)
                        self.assertAlmostEqual(0.1 * distances.min(), 0.027, delta=0.00015)
                        self.assertFalse(len(rays(t[nearby], at, at + forward * 0.31)))

    def assert_walk(self, t, points, width, height):
        # Sweep the whole prism, including the turn and both ends. A
        # square is stricter in the corners than a capsule of this width.
        p = np.asarray(points, dtype=float)
        self.assertTrue(np.all(p[:, 2] == 0.04))
        lo, hi = t.min(1), t.max(1)
        floor = t[(hi[:, 2] >= 0.025) & (lo[:, 2] < 0.05)]
        walls = t[(hi[:, 2] > 0.099) & (lo[:, 2] < 2.25)]
        r = width * 0.5
        for a, b in zip(p[:-1], p[1:], strict=True):
            length = np.linalg.norm(b - a)
            self.assertGreater(length, 0.02)
            u = (b - a) / length
            v = np.array([-u[1], u[0], 0.0])
            local = (walls - a) @ np.stack([u, v, [0.0, 0.0, 1.0]]).T
            self.assertFalse(intersects(local, [-r, -r, 0.06], [length + r, r, height]))
            for centre in np.linspace(a, b, 1 + int(np.ceil(length / 0.104))):
                for off in (-0.86 * r, 0.0, 0.86 * r):
                    self.assertTrue(supported(floor, centre + off * v))

    def test_foot_and_hand(self):
        for p in self.parts:
            for solid in (True, False):
                t = read_triangles(self.source(p, solid).read_bytes())
                for route in p["routes"]:
                    with self.subTest(shop=p["id"], collision=solid, route=route["role"]):
                        self.assert_walk(t, route["points"], route["width_m"], route["height_m"])
                        if route["role"] == "corner":
                            continue
                        # A visitor can reach the real surface from the
                        # final point of the public route.
                        wrist = np.array(route["points"][-1]) + [0.0, 0.0, 0.70]
                        front = rays(t, wrist, wrist + [0.0, 0.76, 0.0])
                        self.assertTrue(len(front) > 0)
                        self.assertGreater(0.76 * front.min(), 0.4)
                for seat in p["seats"]:
                    with self.subTest(shop=p["id"], collision=solid, seat=seat["point"]):
                        point = np.array(seat["point"])
                        self.assertTrue(supported(t, point, 0.002, 0.002))
                        self.assertEqual(seat["facing"], [0.0, -1.0, 0.0])
                        here = t - point
                        self.assertFalse(intersects(here, [-0.226, -0.22, 0.017], [0.226, 0.167, 1.17]))
                        self.assertFalse(intersects(here, [-0.217, -0.604, -0.42], [0.217, -0.292, 0.217]))
                        origin = p["exits"][0]["point"]
                        approach = seat["approach"]
                        self.assert_walk(
                            t,
                            [[0.0, origin[1] + 0.041, 0.04], [0.0, approach[1], 0.04], approach],
                            0.8,
                            1.82,
                        )


class MeridianFrontage(ShopAudit, unittest.TestCase):
    catalog = catalog
    builder = kit
    loader = importer
    visual_budget = 125000
    physical_budget = 7000


if __name__ == "__main__":
    unittest.main()
