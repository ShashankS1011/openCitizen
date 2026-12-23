"""Geometry and walk tolerances at the existing river crossings."""

from __future__ import annotations

import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import causeways as water
from Tools.sites.city_gen_v2.districts.causeways import inspection
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import body_hits
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import scene
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


class Bridges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(water.banks.spans())
        cls.spans = {r.theme: r for r in cls.rows}

    def test_stone_returns(self):
        self.assertEqual(len(self.rows), 4)
        self.assertEqual(set(self.spans), {"fan", "arch", "siding", "truss"})
        for river in self.rows:
            for arm, edge in zip(river.halves, (river.left, river.right)):
                for n in range(17):
                    q = n / 16
                    site = arm.outside(q)
                    x = river.halves[0].chainage(site)
                    self.assertLess(math.dist(site, river.edge(edge.sign, x, 0.0, 0.0)), 1e-6)
                self.assertLess(edge.x, edge.start)
                self.assertGreater(edge.end, edge.stop)
        self.assertEqual(sum(len(list(inspection.outlook(r))) for r in self.rows), 13)

    def test_clip_at_both_ground_and_guard(self):
        river = self.spans["arch"]
        edge = river.left

        def face(x, y, z):
            return np.array(
                [
                    [
                        [x, edge.extent(x) + y, edge.height(x) + z],
                        [x + 2.0, edge.extent(x + 2.0) + y, edge.height(x + 2.0) + z + 0.12],
                        [x, edge.extent(x) + y + 0.25, edge.height(x) + z + 0.17],
                    ]
                ]
            )

        x = edge.start + 3.0
        self.assertFalse(list(water.banks.occupied(face(x, 0.0, -5.0), edge)))
        self.assertFalse(list(water.banks.occupied(face(x, 3.0, 0.0), edge)))
        fitted = water.banks.seat(river, [("pier", face(x, 0.2, 0.32))])
        self.assertGreater(fitted.left.start, x + 2.18)
        self.assertAlmostEqual(fitted.right.start, river.right.start, places=5)
        self.assertAlmostEqual(fitted.right.stop, river.right.stop, places=5)
        with self.assertRaisesRegex(ValueError, "Unexpected pier"):
            water.banks.seat(river, [("column", face(river.length * 0.5, 0.1, 0.61))])

    def test_rail_column_detour_and_outlooks(self):
        total = 0
        for river in self.rows:
            for edge in (river.left, river.right):
                paths = dict(inspection.routes(river, edge))
                total += len(paths)
                self.assertTrue({"out", "walk", "back"} <= set(paths))
                for p in paths.values():
                    self.assertTrue(np.all(np.linalg.norm(np.diff(p, axis=0), axis=1) > 0.05))
                if river.theme == "siding" and edge.sign > 0:
                    for points in paths.values():
                        chain = river.origin[0] - points[:, 0]
                        low, high = points[(chain > 106.0) & (chain < 122.0)]
                        # Every lane passes outside the 15.26 m pier face.
                        self.assertLess(max(low[1], high[1]), river.origin[1] - 15.26 - 0.34)
                        self.assertGreater(abs(low[0] - high[0]), 10.0)
                else:
                    self.assertEqual("window" in paths, river.theme in ("fan", "truss"))
        self.assertEqual(total, 28)

    def test_playable_width_survives_export_and_reimport(self):
        with TemporaryDirectory() as temp:
            dest = Path(temp)
            for r in self.rows:
                key = water.PREFIX + r.theme
                kit.export(water.model(r), key, dest)
                up = np.array([-r.axis[1], r.axis[0]])
                rot = np.array([[*r.axis, 0.0], [*up, 0.0], [0.0, 0.0, 1.0]])
                for suffix in (".glb", "_c.glb"):
                    tri = read_triangles((dest / (key + suffix)).read_bytes()) @ rot + r.pose[:3]
                    self.assertTrue(np.isfinite(tri).all())
                    body = scene(tri)
                    for bank in (r.left, r.right):
                        for name, p in inspection.routes(r, bank):
                            legs = np.stack([p[:-1], p[1:]], axis=1) + [0.0, 0.0, 0.06]
                            hits = list(body_hits(body, legs, 0.34, 1.76, tolerance=0.0))
                            self.assertFalse(hits, (key, suffix, bank.sign, name, hits[:1]))
