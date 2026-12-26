"""Measure the actual tower cap triangles, door openings and original bearings."""

from __future__ import annotations

import unittest

import numpy as np
import shapely as s
from Tools.sites.city_gen_v2.districts.crowns.saddle import SLATE
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio
from Tools.sites.city_gen_v2.waterfront_mesh import rect

from Tools.sites.city_gen_v2.districts.podia import (
    banks,
    piers,
    portico,
    shopfront,
    survey,
    ziggurat,
)
from Tools.sites.city_gen_v2.districts.podia.ziggurat import causeway


def floor(m, z, *slots):
    pieces = []
    for (slot, _), faces in m.mesh.faces.items():
        if slot >= 0 and (not slots or slot in slots):
            raw = np.asarray(faces, dtype="f8")
            pieces.append(raw[raw[:, :, 2].min(1) > z - 0.01])
    return np.concatenate(pieces)


class TowerStone(unittest.TestCase):
    def check_cap(self, m, before, z, relief):
        # Exact winding and coordinates, including the old buried skirt.
        raw = next(iter(before.mesh.triangles().values()))
        parts = m.mesh.triangles()
        physical = np.concatenate([a for (_, solid), a in parts.items() if solid])
        np.testing.assert_array_equal(physical, raw)
        visible = np.concatenate([a for (slot, _), a in parts.items() if slot >= 0])
        np.testing.assert_array_equal(
            visible[visible[:, :, 2].min(1) < z - 0.01], raw[raw[:, :, 2].min(1) < z - 0.01]
        )
        cap = floor(m, z)
        self.assertGreaterEqual(cap[:, :, 2].min(), z - relief - 1.0e-10)
        self.assertLessEqual(cap[:, :, 2].max(), z + 1.0e-10)
        # Positive winding and an independently closed partition, so no
        # coincident cap is hidden beneath the new sloping bevels.
        edge = np.roll(cap, -1, axis=1) - cap
        normal = np.cross(edge[:, 0], edge[:, 1])
        self.assertGreater(np.min(normal[:, 2] / np.linalg.norm(normal, axis=1)), 0.95)
        self.assertGreater(np.min(normal[:, 2] / np.linalg.norm(edge, axis=2).max(1)), 0.006)
        old = s.convex_hull(s.multipoints(floor(before, z)[:, :, :2].reshape(-1, 2)))
        triangles = s.polygons(cap[:, :, :2])
        self.assertAlmostEqual(s.area(triangles).sum(), old.area, places=7)
        paved = s.union_all(triangles, grid_size=1.0e-7)
        self.assertLess(s.symmetric_difference(paved, old, grid_size=1.0e-7).area, 1.0e-5)

    def check_fronts(self, m, leases, insert, outer_y=None):
        slip = s.union_all(s.polygons(floor(m, 0.157, insert)[:, :, :2]), grid_size=1.0e-7)
        flags = s.union_all(s.polygons(floor(m, 0.157, insert, SLATE)[:, :, :2]), grid_size=1.0e-7)
        for lease in leases:
            width = banks.USES[lease.name][0]
            for w, _, shift, mouth, _ in banks.USES.values():
                if w != width:
                    continue
                for dx in (-0.49 * mouth, 0.0, 0.49 * mouth):
                    x = lease.x - lease.facing * (shift + dx)
                    self.assertTrue(s.intersects_xy(slip, x, lease.y + lease.facing * 0.29), lease)
                if lease.outer:
                    lane = lease.y + lease.facing * 1.68 if outer_y is None else outer_y * lease.facing
                    self.assertTrue(s.intersects_xy(flags, lease.x - lease.facing * shift, lane), lease)

    def test_civic_terrace_clears_the_town_at_both_scales(self):
        old = studio()
        old.loft(
            [
                rect(0.0, 0.0, z, 2 * x, 2 * x, r)
                for z, x, r in (
                    (-28.0, 97.9352, 22.0),
                    (-0.27, 93.278, 21.39),
                    (0.238, 93.19, 21.32),
                    (0.34, 93.04, 21.26),
                )
            ],
            piers.STONE,
            True,
        )
        m = studio()
        causeway.plinth(m)
        self.check_cap(m, old, 0.34, 0.008)
        for scale in (0.439, 0.482):
            self.assertGreater(floor(m, 0.34)[:, :, 2].min() * scale, 0.144)

    def test_inlaid_corner_follows_actual_through_walk_in_each_wing(self):
        m = studio()
        causeway.plinth(m)
        strip = floor(m, 0.34, causeway.TILE, SLATE)
        flags = s.union_all(s.polygons(strip[:, :, :2]), grid_size=1.0e-7)
        scale = 0.482
        layout = ziggurat.branches(38, 748, "capitol_civic", (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, scale))
        turns = 0
        for label, walk in zip(layout["labels"], layout["walks"], strict=True):
            if not label.endswith(" corner"):
                continue
            points = np.asarray(walk[2:]).reshape(-1, 3)[:, :2] / scale
            # The original central aisle has its own insets at the mouths.
            # Between them keep a capsule-width strip on the inner flags.
            for a, b in zip(points[:-1], points[1:], strict=True):
                if np.linalg.norm(a - b) < 0.1:
                    continue
                normal = (b - a) @ np.array([[0.0, 1.0], [-1.0, 0.0]]) / np.linalg.norm(b - a)
                for offset in (-0.41, 0.0, 0.41):
                    xy = np.linspace(a, b, 64) + normal * offset / scale
                    xy = xy[np.min(abs(xy), axis=1) > 9.0]
                    self.assertTrue(np.all(s.intersects_xy(flags, *xy.T)), (label, a, b, offset))
            turns += 1
        self.assertEqual(turns, 4)

    def test_all_four_bearing_sections(self):
        for r in survey.HOSTS.values():
            with self.subTest(r.tag):
                field, inset = (
                    (piers.TILE, piers.STONE)
                    if r.tag in ("ridge", "cape")
                    else (piers.STONE, piers.MATT)
                )
                old = studio()
                old.taper(
                    0.0,
                    0.0,
                    -20.0,
                    r.x * 2.0,
                    r.y * 2.0,
                    r.r,
                    [(0.0, 0.246), (20.067, 0.246), (20.135, 0.24), (20.0 + 0.157, 0.335)],
                    field,
                    True,
                    n=r.n,
                )
                m = studio()
                shopfront.standard(m, r, 0.157, field, inset)
                self.check_cap(m, old, 0.157, 0.004)
                self.check_fronts(m, banks.lettings(r, 100, "east_foundry"), inset)
                pad = s.union_all(s.polygons(floor(m, 0.157, inset, SLATE)[:, :, :2]), grid_size=1.0e-7)
                for wall in banks.design(r):
                    x = wall.side * (wall.start + wall.length + 2.27)
                    y = wall.end * (wall.front + wall.depth + 1.68)
                    self.assertTrue(s.intersects_xy(pad, x, y))

    def test_wide_and_narrow_porticoes(self):
        for section in portico.FAMILIES.values():
            with self.subTest(section.name):
                field = piers.TILE
                stone = section.name in ("consulate", "solarium", "laguna", "observatory")
                inset = piers.STONE if stone else piers.MATT
                old = studio()
                old.moved(x=section.ox).box(
                    0.0,
                    0.0,
                    0.099,
                    section.width * 2,
                    section.depth * 2,
                    0.116,
                    field,
                    True,
                    cut=2.24,
                    segments=5,
                )
                m = studio()
                shopfront.portico(m.moved(x=section.ox), section, field, inset)
                self.check_cap(m, old, 0.157, 0.004)
                self.check_fronts(m, portico.plan.tenants(section, 100, "capitol_civic"), inset, 17.08)
