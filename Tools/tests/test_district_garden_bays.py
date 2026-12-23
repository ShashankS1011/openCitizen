"""Physical limits and real GLB export for the garden sections of a retaining wall."""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts.street_edges import gardens
from Tools.sites.city_gen_v2.districts.street_edges.garden_plants import EMERALD, LEAF
from Tools.sites.city_gen_v2.quarters import wards
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


def build(zone, w, left, right, seed):
    m = kit.studio()
    gardens.bay(m, w, left, right, zone, seed)
    return m


def meshes(m):
    groups = m.mesh.triangles()
    visible = np.concatenate([f for (s, _), f in groups.items() if s >= 0])
    physical = np.concatenate([f for (_, hit), f in groups.items() if hit])
    return visible, physical


class GardenBays(unittest.TestCase):
    def check_fit(self, geometry, width, left, right):
        vertices = geometry.reshape(-1, 3)
        x, y, z = vertices.T
        self.assertTrue(np.isfinite(vertices).all())
        self.assertLessEqual(np.max(abs(x)), 0.5 * width)
        self.assertGreaterEqual(y.min(), -1.35)
        self.assertLessEqual(y.max(), 0.00001)
        self.assertLessEqual(z.max(), 0.65)
        # Even a sloping edge of a triangle must stay out of the coping.
        low = geometry.min(1)
        high = geometry.max(1)
        self.assertFalse(np.any((low[:, 2] <= 0.06) & (high[:, 2] >= -0.06) & (high[:, 1] > -0.19)))
        grade = z + (left + right) * 0.5 + (right - left) * x / width
        self.assertGreaterEqual(grade.min(), -0.24)
        # The wall and both corners of the planter touch a graded street.
        for side in (-1, 1):
            self.assertLessEqual(grade[(side * x > 0.5 * width - 0.1) & (y > -0.19)].min(), -0.09)
            self.assertLessEqual(grade[(side * x > width * 0.13) & (y < -0.94)].min(), -0.09)

    def test_steep_and_level_edges_every_district(self):
        self.assertLessEqual(set(wards.NEIGHBOURS), set(gardens.DISTRICTS))
        for zone in wards.NEIGHBOURS:
            for width, left, right in (
                (3.6, 0.8, 0.8),
                (7.0, 4.3, 3.6),
                (7.0, 3.6, 4.3),
                (4.416, 0.8, 1.2416),
                (5.6, 2.0, 1.98),
                (6.461, 1.218, 1.776),
                (3.6, 4.3, 4.3),
            ):
                for seed in (0, 13, 1836):
                    with self.subTest(zone=zone, width=width, seed=seed):
                        m = build(zone, width, left, right, seed)
                        visual, physical = meshes(m)
                        self.assertFalse(m.lights)
                        self.assertGreaterEqual(len(visual), 700)
                        self.assertLessEqual(len(visual), 2200)
                        self.assertLess(len(physical), 0.48 * len(visual))
                        self.assertGreater(
                            sum(
                                len(a)
                                for (k, h), a in m.mesh.faces.items()
                                if k in (EMERALD, LEAF) and not h
                            ),
                            240,
                        )
                        self.assertNotIn((LEAF, True), m.mesh.faces)
                        self.assertNotIn((EMERALD, True), m.mesh.faces)
                        for triangles in (visual, physical):
                            self.check_fit(triangles, width, left, right)

    def test_reject_out_of_range_geometry(self):
        for args in (
            (3.59, 0.8, 0.8),
            (7.01, 0.8, 0.8),
            (4.0, 0.799, 0.9),
            (4.0, 4.301, 4.2),
            (6.0, 1.61, 1.0),
            (6.0, 1.0, 1.61),
            (5.0, float("nan"), 0.9),
        ):
            with self.assertRaises(ValueError):
                build("east_foundry", *args, 22)

    def test_deterministic_shapes_and_export(self):
        zone = "capitol_civic"
        args = (5.99, 2.91, 3.471, 1314)
        m = build(zone, *args)
        a, b = meshes(m)
        repeated = meshes(build(zone, *args))
        for v, w in zip((a, b), repeated):
            np.testing.assert_array_equal(v, w)
        changed = meshes(build(zone, *args[:-1], 113))[0]
        self.assertFalse(np.array_equal(a, changed))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = "ub49_wall_bay"
            part = kit.export(m, name, root)
            self.assertFalse(part["lights"] or part["moving"] or part["glass"])
            self.assertIn("MI_PBR_FoliageGreen", part["materials"])
            for suffix, field, expected in (("", "triangles", a), ("_c", "collision_triangles", b)):
                path = root / (name + suffix + ".glb")
                data = read_triangles(path.read_bytes())
                self.assertEqual(len(data), part[field])
                self.assertEqual(len(data), len(expected))
                self.check_fit(data, *args[:3])
            for key, counts in measure(root / (name + ".glb")).items():
                self.assertFalse(
                    {k: v for k, v in counts.items() if v and k not in ("triangles", "area_m2")},
                    key,
                )


if __name__ == "__main__":
    unittest.main()
